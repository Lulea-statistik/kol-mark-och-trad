#!/usr/bin/env python3
"""Pair actual SKS basal-area pixels with spatially joined official scan-year grids.

A shared EPSG:3006 25-m target raster is used for both basal-area omdrev and
the official 2.5-km scan-year polygons. This is diagnostic only: a difference
over nine scan-calendar years is NOT a verified annual forest growth rate.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import zipfile
from pathlib import Path
import fiona
from pyproj import CRS, Transformer
from shapely.geometry import shape as shapely_shape
from shapely.ops import transform as transform_geom
from rasterio.windows import bounds as window_bounds
from build_harvest_timeline_2003_2018 import year_from_date

import numpy as np
import rasterio
from rasterio.enums import MergeAlg, Resampling
from rasterio.features import rasterize
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window, transform as window_transform
from shapely.geometry import box

from audit_basal_area_norrbotten_raster_headers import FEEDS, FILENAMES, official_url
from audit_lulea_spatial_scan_year_join import ROUNDS, load_metadata
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators, land_class, LAND_CLASSES

def summaries(parts):
    if not parts:
        return {"count":0}
    data=np.concatenate(parts).astype("float64",copy=False)
    return {
        "count":int(data.size),
        "min_raw":float(data.min()),
        "median_raw":float(np.median(data)),
        "mean_raw":float(data.mean()),
        "p10_raw":float(np.quantile(data,.1)),
        "p90_raw":float(np.quantile(data,.9)),
    }

def classify(a,b):
    if len(a)!=len(b):raise ValueError("Unpaired arrays")
    groups={
        "positive_both": (a>0)&(b>0),
        "positive_first_only":(a>0)&(b==0),
        "positive_second_only":(a==0)&(b>0),
        "zero_both":(a==0)&(b==0),
        "negative_either":(a<0)|(b<0),
    }
    if np.any(np.sum(np.stack(list(groups.values())),axis=0)!=1):
        raise ValueError("Positive/zero transition groups do not partition sample")
    return groups

def scan_year_raster(metadata, window, transform, shape):
    """Rasterize exact official polygon geometries and count ambiguous overlaps."""
    xmin,ymax=transform*(0,0)
    xmax,ymin=transform*(shape[1],shape[0])
    area=box(xmin,ymin,xmax,ymax)
    clipped=[(g,int(y)) for g,y in metadata if g.intersects(area)]
    if not clipped:
        return np.zeros(shape,dtype="int16"),np.zeros(shape,dtype="uint16")
    years=rasterize(clipped,out_shape=shape,transform=transform,
                    dtype="int16",fill=0)
    counts=rasterize([(g,1) for g,_ in clipped],out_shape=shape,
                     transform=transform,fill=0,dtype="uint16",
                     merge_alg=MergeAlg.add)
    return years,counts

def matched_25m_vs_nested_50m_differences(a,b,eligible,scan1,scan2):
    """Compare four same-cell 25m raw differences with their 50m mean.

    All 4 cells in each 2x2 group must have both positive basal values,
    2018 forest cover, no registered harvest polygon, and identical metadata
    years per omdrev. This is a *nested aggregation sensitivity*, not a
    direct 50m resampling of the source rasters or a measured growth rate.
    The group grid is anchored to the shared 25m working-mask origin.
    """
    if any(v.shape!=a.shape for v in (b,eligible,scan1,scan2)):
        raise ValueError("Non-identical 25m source grids")
    h=2*(a.shape[0]//2);w=2*(a.shape[1]//2)
    if h==0 or w==0:
        return np.empty(0,dtype="float64"),np.empty(0,dtype="float64")
    def q(v):
        return v[:h,:w].reshape(h//2,2,w//2,2)
    g=q(eligible).all(axis=(1,3))
    for years in (scan1,scan2):
        x=q(years)
        g &= (x.min(axis=(1,3))==x.max(axis=(1,3)))
    if not g.any():
        return np.empty(0,dtype="float64"),np.empty(0,dtype="float64")
    # q has axes (block_row, subrow, block_col, subcol); transpose to
    # (block_row, block_col, subrow, subcol) before applying the 2D block mask.
    diffs=q(b-a).transpose(0,2,1,3)[g]  # (selected_blocks, 2, 2)
    values_25m=diffs.reshape(-1)
    values_50m=diffs.mean(axis=(1,2))
    if values_25m.size!=4*values_50m.size:
        raise ValueError("Nested 25m/50m sample must cover the exact same area")
    return values_25m,values_50m


def four_anchor_phases(a,b,eligible,scan1,scan2):
    """Test 50m nested 2x2 groups with all 4 origins on the 25m grid.

    Each phase uses the identical source arrays/filters and its own complete
    four-of-four 25m blocks. Phase populations need NOT be identical;
    differences between phase medians include selection effects. No independent
    original-raster 50m warp or physical-unit verification.
    """
    phases={}
    for row in (0,1):
        for col in (0,1):
            key=f"row{row}_col{col}"
            s=(slice(row,None),slice(col,None))
            fine,coarse=matched_25m_vs_nested_50m_differences(
                a[s],b[s],eligible[s],scan1[s],scan2[s])
            phases[key]=(fine,coarse)
    return phases


def direct_original_source_50m_vs_nested(
        originals, target_crs, local_transform_25m, a25, b25,
        eligible, scan1, scan2):
    """Compare native-source->50m average vs nested source->25m->50m.

    For each 25m phase, use precisely the same *complete* eligible 2x2
    blocks. Each new WarpedVRT targets a true 50m EPSG:3006 raster,
    reading the ORIGINAL source dataset at native resolution. The reference
    nested 50m value is the arithmetic mean of four 25m analyses.

    The two paths are numerically distinct under masks, nodata and partial
    source coverage; source-vs-pixel identity is NOT presumed.
    """
    from affine import Affine
    if set(originals)!= {"omdrev1","omdrev2"}:
        raise ValueError("Both original GeoTIFF sources are required")
    if any(v.shape!=a25.shape for v in (b25,eligible,scan1,scan2)):
        raise ValueError("Different 25m source grid shapes")
    if abs(local_transform_25m.a-25)>1e-8 or abs(local_transform_25m.e+25)>1e-8:
        raise ValueError("Expected north-up local EPSG3006 25m grid")
    result={}
    for row in (0,1):
        for col in (0,1):
            key=f"row{row}_col{col}"
            s=(slice(row,None),slice(col,None))
            a=a25[s];b=b25[s]
            allowed=eligible[s]
            y1=scan1[s];y2=scan2[s]
            h=2*(a.shape[0]//2);w=2*(a.shape[1]//2)
            if not h or not w:
                result[key]=(np.empty(0),np.empty(0))
                continue
            def blocks(v):
                return v[:h,:w].reshape(h//2,2,w//2,2)
            keep=blocks(allowed).all(axis=(1,3))
            for years in (y1,y2):
                blockyears=blocks(years)
                keep&=(blockyears.min(axis=(1,3))==
                       blockyears.max(axis=(1,3)))
            origin_x,origin_y=local_transform_25m*(col,row)
            transform_50=Affine(50.0,0.0,origin_x,
                                0.0,-50.0,origin_y)
            direct={}
            for name in ("omdrev1","omdrev2"):
                src=originals[name]
                with WarpedVRT(
                    src,crs=target_crs,transform=transform_50,
                    width=w//2,height=h//2,
                    src_nodata=src.nodata,nodata=-9999.0,
                    dtype="float32",resampling=Resampling.average) as v:
                    direct[name]=np.ma.asarray(
                        v.read(1,masked=True),dtype="float64").filled(np.nan)
                keep &= np.isfinite(direct[name])
                keep &= (direct[name]!=-9999.0)
            if not keep.any():
                result[key]=(np.empty(0),np.empty(0))
                continue
            nested=blocks(b-a).mean(axis=(1,3))[keep]
            native=(direct["omdrev2"]-direct["omdrev1"])[keep]
            if nested.size!=native.size:
                raise ValueError("Native/nested arrays cover different target blocks")
            if not np.all(np.isfinite(native)) or not np.all(np.isfinite(nested)):
                raise ValueError("Nonfinite native-to-50m comparison")
            result[key]=(nested,native)
    return result


def registered_harvest_flags(source, win, grid_transform, target_crs):
    """Classify SKS event dates without claiming absence proves no harvest.

    Bits: 1=dated within 2010-2017, 2=boundary year 2009 or 2018,
    4=undated polygon. No events is class 0, not proof of no logging.
    """
    shape=(int(win.height),int(win.width))
    bounds=window_bounds(win,grid_transform)
    source_crs=CRS.from_user_input(source.crs_wkt or source.crs)
    target=CRS.from_user_input(target_crs)
    to_source=Transformer.from_crs(target,source_crs,always_xy=True).transform
    to_target=Transformer.from_crs(source_crs,target,always_xy=True).transform
    query_box=transform_geom(to_source,box(*bounds))
    prop_names={k.lower():k for k in source.schema["properties"]}
    if "avvdatum" not in prop_names:raise ValueError("Missing real harvest field Avvdatum")
    geoms={1:[],2:[],4:[]}
    source_polygon_features=[]
    records=collections.Counter()
    for feature in source.filter(bbox=query_box.bounds):
        if not feature["geometry"]:
            records["no_geometry"]+=1
            continue
        geom=transform_geom(to_target,shapely_shape(feature["geometry"]))
        if geom.is_empty or not geom.is_valid:
            records["invalid_geom"]+=1
            continue
        if not geom.intersects(box(*bounds)):continue
        year=year_from_date(feature["properties"].get(prop_names["avvdatum"]))
        if year is None:
            bit=4
            records["undated_features"]+=1
        elif 2010<=year<=2017:
            bit=1
            records["interior_features"]+=1
        elif year in (2009,2018):
            bit=2
            records["boundary_features"]+=1
        else:
            records["outside_2009_2018"]+=1
            continue
        geoms[bit].append((geom,1))
        fid=feature["properties"].get(prop_names.get("objectid","OBJECTID"))
        if fid is None and bit==1:
            raise ValueError("Missing stable OBJECTID for dated source polygon")
        source_polygon_features.append((bit,str(fid) if fid is not None else "",geom))
    flags=np.zeros(shape,dtype=np.uint8)
    from rasterio.windows import transform as window_transform_local
    t=window_transform_local(win,grid_transform)
    for bit,geom in geoms.items():
        if geom:
            present=rasterize(geom,out_shape=shape,transform=t,
                              dtype="uint8",fill=0)
            flags|=(present*bit).astype("uint8")
    return flags,records,source_polygon_features

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mask",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--max-windows",type=int,default=8)
    parser.add_argument("--harvest",type=Path,default=None)
    parser.add_argument("--harvest-layer",default="Harvest")
    parser.add_argument("--nmd",type=Path,default=None)
    parser.add_argument("--nmd-native-indicators",type=Path,default=None)
    args=parser.parse_args()
    if not 1<=args.max_windows<=16:raise ValueError("Invalid sample limit")
    report={
        "status":"REAL_SAME_CELL_BASAL_AREA_AND_SCAN_YEAR_QA_NOT_GROWTH",
        "sample_nonrepresentative":True,
        "working_boundary_not_official":True,
        "source_units_physically_verified":False,
        "exact_pixel_acquisition_date_verified":False,
        "scan_polygons_may_contain_multiple_dates":True,
        "biological_growth_per_year_calculated":False,
        "historic_stock_2003_2010_calculated":False,
        "harvest_history_used":bool(args.harvest),
        "harvest_source_is_incomplete_register":True,
        "without_registered_harvest_not_proof_of_no_harvest":True,
        "nmd2018_forest_mask_used":bool(args.nmd),
        "nmd2018_is_2018_not_historical_2009_landcover":True,
        "differences_are_unscaled_raw_values":True,
    }
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
        GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
        GDAL_CACHEMAX=128):
      with contextlib.ExitStack() as stack:
        mask=stack.enter_context(rasterio.open(args.mask))
        if not matches_expected_crs(mask.crs,3006) or mask.count!=1 or mask.res!=(25.0,25.0):
            raise ValueError("Require one-band EPSG3006 25m mask")
        features,invalid,object_count=load_metadata(mask)
        report["metadata_object_count"]=object_count
        report["invalid_scan_date_records"]=invalid
        report["analysis_crs"]="EPSG:3006"
        report["analysis_pixel_m"]=25

        vrt={}
        original_sources={}
        original_source_resolutions={}
        for name in ("omdrev1","omdrev2"):
            url=official_url(FEEDS[name],FILENAMES[name])
            with zipfile.ZipFile(HTTPRangeFile(url)) as archive:
                files=[i.filename for i in archive.infolist()
                    if not i.is_dir() and i.filename.lower().endswith((".tif",".tiff"))]
            if len(files)!=1 or files[0].startswith("/") or ".." in files[0].split("/"):
                raise ValueError(f"{name}: ambiguous raster")
            src=stack.enter_context(rasterio.open("/vsizip//vsicurl/"+url+"/"+files[0]))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError(f"{name}: unexpected source raster metadata")
            original_sources[name]=src
            original_source_resolutions[name]=[float(v) for v in src.res]
            vrt[name]=stack.enter_context(WarpedVRT(
                src,crs=mask.crs,transform=mask.transform,
                width=mask.width,height=mask.height,
                src_nodata=src.nodata,nodata=-9999.0,
                dtype="float32",resampling=Resampling.average))
        nmd_view=None
        if args.nmd:
            if args.nmd_native_indicators is None:
                raise ValueError("Provide --nmd-native-indicators when using NMD")
            nmd_source=stack.enter_context(rasterio.open(args.nmd))
            native_qa=make_indicators(nmd_source,args.nmd_native_indicators,mask.bounds)
            report["nmd_native_qa"]=native_qa
            native=stack.enter_context(rasterio.open(args.nmd_native_indicators))
            nmd_view=stack.enter_context(WarpedVRT(
                native,crs=mask.crs,transform=mask.transform,
                width=mask.width,height=mask.height,
                resampling=Resampling.average,nodata=None,dtype="float32"))
            report["nmd_classification_method"]="10m source class binary indicators; actual raster grid averaged to EPSG3006 25m"
        nmd_counts=collections.Counter()
        nmd_positive_counts=collections.Counter()
        nmd_positive_differences=collections.defaultdict(list)
        harvest_source=None
        if args.harvest:
            harvest_source=stack.enter_context(
                fiona.open(args.harvest,layer=args.harvest_layer))
            if not (harvest_source.crs_wkt or harvest_source.crs):
                raise ValueError("Registered harvest source missing CRS")
            report["harvest_source_field"]="Avvdatum"
            report["harvest_Arendear_used_as_date"]=False
            report["harvest_years_strict_interior"]=[2010,2017]
            report["harvest_years_boundary_uncertain"]=[2009,2018]
        harvest_group_counts=collections.Counter()
        harvest_positive_counts=collections.Counter()
        harvest_forest_positive_counts=collections.Counter()
        harvest_forest_positive_diffs=collections.defaultdict(list)
        aggregation_25m_pieces=[]
        aggregation_50m_pieces=[]
        aggregation_windows=0
        phase_fine=collections.defaultdict(list)
        phase_coarse=collections.defaultdict(list)
        phase_window_counts=collections.Counter()
        direct_50m_nested=collections.defaultdict(list)
        direct_50m_source=collections.defaultdict(list)
        direct_50m_windows=collections.Counter()
        harvest_polygon_metadata=collections.Counter()
        feature_ids_touching_positive_2018_forest=set()
        window_harvest_forest_summary=[]
        candidates=[]
        for row in range(0,mask.height,512):
            for col in range(0,mask.width,512):
                w=Window(col,row,min(128,mask.width-col),min(128,mask.height-row))
                inside=mask.read(1,window=w)==1
                if inside.sum()>=100:candidates.append((w,inside))
        if not candidates:raise ValueError("No municipal sampling windows")
        picks=np.unique(np.linspace(0,len(candidates)-1,
                       min(args.max_windows,len(candidates)),dtype=int))
        totals=collections.Counter()
        groups_total=collections.Counter()
        year_intervals=collections.Counter()
        group_by_interval=collections.defaultdict(collections.Counter)
        paired_parts_a=[];paired_parts_b=[];positive_diffs=[]
        blocks_positive=0;blocks_with_dates=0
        for index in picks:
            window,inside=candidates[int(index)]
            shape=(int(window.height),int(window.width))
            geo=window_transform(window,mask.transform)
            scans={}
            for rd in ROUNDS:
                years,cov=scan_year_raster(features[rd],window,geo,shape)
                scans[rd]=(years,cov)
                totals[rd+"_overlap"]+=int((inside&(cov>1)).sum())
                totals[rd+"_date_missing"]+=int((inside&(cov==0)).sum())
            y1,c1=scans["Omdrev 1"];y2,c2=scans["Omdrev 2"]
            valid_dates=inside&(c1==1)&(c2==1)&(y1>0)&(y2>y1)
            if np.any(valid_dates):blocks_with_dates+=1
            base={}
            for name in ("omdrev1","omdrev2"):
                base[name]=np.ma.asarray(
                    vrt[name].read(1,window=window,masked=True),
                    dtype="float64").filled(np.nan)
            both=valid_dates.copy()
            for a in base.values():
                both &= np.isfinite(a)&(a!=-9999.0)
            n=int(both.sum())
            totals["same_cell_valid_basals_and_both_dates"]+=n
            totals["date_pairs_without_valid_basals"]+=int(valid_dates.sum())-n
            totals["mask_cells"]+=int(inside.sum())
            if not n:continue
            if nmd_view is not None:
                frac=nmd_view.read(window=window,masked=True)
                # The NMD indicator has no nodata: source-code validity is
                # explicit in band 4 and missing fractions remain unknown.
                fdata=np.asarray(np.ma.filled(frac,np.nan),dtype=np.float64)
                if fdata.shape[0]!=4:
                    raise ValueError("Expected 4 native binary NMD indicators")
                class_ids=np.full(shape,4,dtype=np.uint8)
                for rr,cc in zip(*np.where(both)):
                    cell=fdata[:,rr,cc]
                    if np.all(np.isfinite(cell)):
                        class_ids[rr,cc]=land_class(cell)
                baseline=base["omdrev1"]
                followup=base["omdrev2"]
                for i,label in enumerate(LAND_CLASSES):
                    m=both&(class_ids==i)
                    nmd_counts[label]+=int(m.sum())
                    positive=m&(baseline>0)&(followup>0)
                    nmd_positive_counts[label]+=int(positive.sum())
                    if np.any(positive):
                        nmd_positive_differences[label].append(
                           followup[positive]-baseline[positive])
            if harvest_source is not None:
                flags,feature_counts,polygon_features=registered_harvest_flags(
                    harvest_source,window,mask.transform,mask.crs)
                harvest_polygon_metadata.update(feature_counts)
                classes={
                    "no_registered_polygon":flags==0,
                    "dated_2010_2017_only":flags==1,
                    "boundary_year_only":flags==2,
                    "undated_only":flags==4,
                    "mixed_or_ambiguous":(flags!=0)&~np.isin(flags,[1,2,4]),
                }
                if np.any(np.sum(np.stack(list(classes.values())),axis=0)!=1):
                    raise ValueError("Harvest event categories overlap")
                forest_positive_2018=(both&(class_ids==0)&
                    (base["omdrev1"]>0)&(base["omdrev2"]>0)) if nmd_view is not None else np.zeros(shape,dtype=bool)
                dated_forest=forest_positive_2018&(flags==1)
                forest_diffs=base["omdrev2"]-base["omdrev1"]
                touching_ids=set()
                for bit,pid,geom in polygon_features:
                    if bit!=1 or not dated_forest.any():
                        continue
                    present=rasterize([(geom,1)],out_shape=shape,
                                      transform=geo,fill=0,dtype="uint8")
                    if np.any((present>0)&dated_forest):
                        if not pid:raise ValueError("Missing source polygon id")
                        touching_ids.add(pid)
                feature_ids_touching_positive_2018_forest.update(touching_ids)
                window_harvest_forest_summary.append({
                   "diagnostic_window_index":int(index),
                   "forest_positive_both":int(forest_positive_2018.sum()),
                   "interior_harvest_forest_positive_cells":int(dated_forest.sum()),
                   "unique_interior_harvest_polygon_ids":len(touching_ids),
                   "interior_harvest_raw_difference_median":(
                        float(np.median(forest_diffs[dated_forest]))
                        if dated_forest.any() else None),
                   "no_registered_polygon_forest_positive_cells":int(
                        (forest_positive_2018&(flags==0)).sum()),
                })
                if nmd_view is not None:
                    # Only *fully homogeneous* 2018 forest 2x2 blocks with
                    # valid paired dated basal values and no registered SKS
                    # harvest polygon contribute to the scale sensitivity.
                    candidates_50m=(forest_positive_2018&(flags==0))
                    raw_25,raw_50=matched_25m_vs_nested_50m_differences(
                        base["omdrev1"],base["omdrev2"],
                        candidates_50m,y1,y2)
                    if raw_50.size:
                        aggregation_25m_pieces.append(raw_25)
                        aggregation_50m_pieces.append(raw_50)
                        aggregation_windows+=1
                    for phase,(nested,native) in direct_original_source_50m_vs_nested(
                        original_sources,mask.crs,geo,
                        base["omdrev1"],base["omdrev2"],
                        candidates_50m,y1,y2).items():
                        if nested.size:
                            direct_50m_nested[phase].append(nested)
                            direct_50m_source[phase].append(native)
                            direct_50m_windows[phase]+=1
                    for phase,(fine,coarse) in four_anchor_phases(
                        base["omdrev1"],base["omdrev2"],
                        candidates_50m,y1,y2).items():
                        if coarse.size:
                            phase_fine[phase].append(fine)
                            phase_coarse[phase].append(coarse)
                            phase_window_counts[phase]+=1
                for name,selector in classes.items():
                    matched=both&selector
                    positive=matched&(base["omdrev1"]>0)&(base["omdrev2"]>0)
                    harvest_group_counts[name]+=int(matched.sum())
                    harvest_positive_counts[name]+=int(positive.sum())
                    if nmd_view is not None:
                        in_forest=positive&(class_ids==0)
                        harvest_forest_positive_counts[name]+=int(in_forest.sum())
                        if in_forest.any():
                            harvest_forest_positive_diffs[name].append(
                              base["omdrev2"][in_forest]-base["omdrev1"][in_forest])
            a=base["omdrev1"][both];b=base["omdrev2"][both]
            dt=(y2-y1)[both]
            g=classify(a,b)
            for name,m in g.items():
                groups_total[name]+=int(m.sum())
                for yr,nn in zip(*np.unique(dt[m],return_counts=True)):
                    group_by_interval[str(int(yr))][name]+=int(nn)
            for yr,nn in zip(*np.unique(dt,return_counts=True)):
                year_intervals[str(int(yr))]+=int(nn)
            paired_parts_a.append(a);paired_parts_b.append(b)
            if np.any(g["positive_both"]):
                blocks_positive+=1
                positive_diffs.append(b[g["positive_both"]]-a[g["positive_both"]])
        n=totals["same_cell_valid_basals_and_both_dates"]
        if n<1000 or blocks_with_dates<2 or blocks_positive<2:
            raise ValueError("Insufficient true dated, paired basal-area windows")
        if sum(groups_total.values())!=n or sum(year_intervals.values())!=n:
            raise ValueError("Group/scan interval mismatch")
        if sum(sum(x.values()) for x in group_by_interval.values())!=n:
            raise ValueError("Stratified groups do not sum to true matches")
        a=np.concatenate(paired_parts_a);b=np.concatenate(paired_parts_b)
        if nmd_view is not None:
            if sum(nmd_counts.values())!=n:
                raise ValueError("NMD2018 classes must partition all dated basal-area pairs")
            if sum(nmd_positive_counts.values())!=groups_total["positive_both"]:
                raise ValueError("NMD2018 classes must partition all positive basal-area pairs")
            report["nmd2018_landcover_class_counts"]=dict(nmd_counts)
            report["nmd2018_positive_both_by_class"]=dict(nmd_positive_counts)
            report["nmd2018_raw_positive_differences_by_class"]={
                label:summaries(nmd_positive_differences[label])
                for label in LAND_CLASSES}
        if harvest_source is not None:
            if sum(harvest_group_counts.values())!=n:
                raise ValueError("Harvest flags do not partition dated basal pairs")
            if sum(harvest_positive_counts.values())!=groups_total["positive_both"]:
                raise ValueError("Harvest flags do not partition positive pairs")
            if nmd_view is not None and sum(harvest_forest_positive_counts.values())!=nmd_positive_counts["forest_tree_cover_2018"]:
                raise ValueError("Harvest flags do not partition 2018 forest positive pairs")
            report["recorded_harvest_strata_dated_basals"]=dict(harvest_group_counts)
            report["recorded_harvest_strata_positive_pairs"]=dict(harvest_positive_counts)
            report["recorded_harvest_strata_2018_forest_positive_pairs"]=dict(harvest_forest_positive_counts)
            report["recorded_harvest_strata_2018_forest_positive_raw_differences"]={
                name:summaries(harvest_forest_positive_diffs[name])
                for name in ("no_registered_polygon","dated_2010_2017_only",
                 "boundary_year_only","undated_only","mixed_or_ambiguous")}
            report["recorded_harvest_feature_window_queries"]=dict(harvest_polygon_metadata)
            if sum(x["interior_harvest_forest_positive_cells"]
                   for x in window_harvest_forest_summary)!=harvest_forest_positive_counts["dated_2010_2017_only"]:
                raise ValueError("Window harvest counts mismatch")
            if nmd_view is not None:
                count_50=sum(a.size for a in aggregation_50m_pieces)
                count_25=sum(a.size for a in aggregation_25m_pieces)
                if count_25!=4*count_50:
                    raise ValueError("Nested 25m/50m areas differ")
                if count_50<20 or aggregation_windows<2:
                    raise ValueError("Insufficient true full-forest 2x2 blocks across windows")
                raw_25=np.concatenate(aggregation_25m_pieces)
                raw_50=np.concatenate(aggregation_50m_pieces)
                phases_summary={}
                for phase in ("row0_col0","row0_col1","row1_col0","row1_col1"):
                    fine_parts=phase_fine[phase]
                    coarse_parts=phase_coarse[phase]
                    nf=sum(x.size for x in fine_parts)
                    nc=sum(x.size for x in coarse_parts)
                    if nf!=4*nc or nc<20 or phase_window_counts[phase]<2:
                        raise ValueError(f"{phase}: insufficient true full-forest blocks")
                    fine=np.concatenate(fine_parts)
                    coarse=np.concatenate(coarse_parts)
                    if not np.isclose(fine.mean(),coarse.mean(),rtol=0,atol=1e-10):
                        raise ValueError(f"{phase}: inconsistent mean across same-area quads")
                    phases_summary[phase]={
                        "nested_50m_quads":nc,
                        "same_area_25m_cells":nf,
                        "sample_windows":phase_window_counts[phase],
                        "fine_raw_difference":summaries([fine]),
                        "coarse_raw_difference":summaries([coarse])}
                if phases_summary["row0_col0"]["nested_50m_quads"]!=count_50:
                    raise ValueError("Phase row0_col0 must equal previous baseline")
                direct_report={}
                for phase in ("row0_col0","row0_col1","row1_col0","row1_col1"):
                    nested_parts=direct_50m_nested[phase]
                    native_parts=direct_50m_source[phase]
                    n_same=sum(v.size for v in nested_parts)
                    if n_same!=sum(v.size for v in native_parts):
                        raise ValueError(f"{phase}: direct-native/nested coverage mismatch")
                    if n_same<20 or direct_50m_windows[phase]<2:
                        raise ValueError(f"{phase}: insufficient direct-native 50m test coverage")
                    arr_nested=np.concatenate(nested_parts)
                    arr_native=np.concatenate(native_parts)
                    discrepancy=arr_native-arr_nested
                    direct_report[phase]={
                        "valid_same_area_50m_blocks":n_same,
                        "sample_windows":int(direct_50m_windows[phase]),
                        "source_native_to_50m_raw_difference":summaries([arr_native]),
                        "source_via_25m_to_50m_raw_difference":summaries([arr_nested]),
                        "direct_minus_nested_50m_raw":summaries([discrepancy]),
                        "absolute_difference_p90_raw":float(np.quantile(np.abs(discrepancy),.9)),
                    }
                report["direct_original_50m_vs_nested_50m"]={
                    "status":"REAL_NATIVE_SOURCE_TO_50M_VS_VIA_25M_SAME_CELL_QA",
                    "two_distinct_raster_resampling_paths":True,
                    "both_original_rasters_opened":True,
                    "both_50m_paths_same_target_grid_within_each_phase":True,
                    "same_complete_2x2_25m_eligibility_filter":True,
                    "source_pixel_resolution_m":original_source_resolutions,
                    "crs":"EPSG:3006",
                    "source_zip_units_physically_verified":False,
                    "biological_growth_rate_estimated":False,
                    "source_nodata_handled_by_masked_warp":True,
                    "different_anchor_phases_can_select_different_areas":True,
                    "phases":direct_report,
                }
                report["four_phase_nested_50m_sensitivity"]={
                    "status":"REAL_FOUR_ANCHOR_NESTED_50M_SENSITIVITY_NOT_GROWTH",
                    "phase_row_col_offsets_in_25m_cells":[[0,0],[0,1],[1,0],[1,1]],
                    "phase_block_areas_and_selection_are_not_identical":True,
                    "same_source_basal_rasters_all_phases":True,
                    "same_nmd2018_and_recorded_harvest_rules_all_phases":True,
                    "grid_crs":"EPSG:3006",
                    "source_pixel_resolutions_m":original_source_resolutions,
                    "physical_zip_units_verified":False,
                    "forest_growth_estimated":False,
                    "phases":phases_summary,
                    "max_minus_min_coarse_median_raw":(
                        max(s["coarse_raw_difference"]["median_raw"] for s in phases_summary.values())
                       -min(s["coarse_raw_difference"]["median_raw"] for s in phases_summary.values()))
                }
                report["nested_25m_50m_sensitivity"]={
                    "status":"TRUE_MATCHED_25M_NESTED_50M_RAW_SENSITIVITY_NOT_GROWTH",
                    "source_pixel_resolution_m":original_source_resolutions,
                    "source_pixel_resolution_verified_from_current_files":True,
                    "same_source_data_and_same_covered_area":True,
                    "nested_50m_grid_anchor":"working_25m_mask_origin_not_independent_official_50m_grid",
                    "four_of_four_positive_both":True,
                    "four_of_four_nmd2018_forest":True,
                    "four_of_four_no_registered_harvest_polygon":True,
                    "four_of_four_have_same_scan_metadata_years":True,
                    "no_record_is_not_proof_of_no_harvest":True,
                    "original_raster_to_50m_direct_warp_tested":False,
                    "positive_forest_25m_cells_in_matched_50m_quads":count_25,
                    "nested_50m_quads":count_50,
                    "geographic_sample_windows_with_quads":aggregation_windows,
                    "raw_25m_difference_on_same_quads":summaries([raw_25]),
                    "raw_50m_area_mean_difference_on_same_quads":summaries([raw_50]),
                    "zip_physical_units_verified":False,
                    "true_growth_rate_estimated":False,
                }
            report["forest_harvest_geographic_concentration"]={
                "positive_forest_sample_windows":sum(
                    x["forest_positive_both"]>0 for x in window_harvest_forest_summary),
                "windows_with_interior_registered_harvest_in_positive_forest":sum(
                    x["interior_harvest_forest_positive_cells"]>0
                    for x in window_harvest_forest_summary),
                "unique_registered_polygon_ids_touching_selected_forest_cells":len(
                    feature_ids_touching_positive_2018_forest),
                "per_window_counts":window_harvest_forest_summary,
                "unique_polygon_ids_not_independent_harvest_events":True,
                "no_harvest_record_not_proof_of_no_cut":True,
            }
        report.update({
            "sampled_windows":len(picks),
            "windows_with_dated_metadata":blocks_with_dates,
            "windows_with_positive_basal_area_both":blocks_positive,
            "counts":dict(totals),
            "transition_groups":dict(groups_total),
            "scan_year_intervals_of_true_matched_basals":dict(sorted(year_intervals.items())),
            "transition_groups_by_interval":{k:dict(v) for k,v in sorted(group_by_interval.items())},
            "same_cell_raw_omdrev1":summaries([a]),
            "same_cell_raw_omdrev2":summaries([b]),
            "same_cell_raw_difference":summaries([b-a]),
            "positive_both_raw_difference":summaries(positive_diffs),
        })
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                           encoding="utf-8")
    print("SAME_CELL_BASAL_AND_SCAN_QA",json.dumps({
      "paired":n,"year_intervals":report["scan_year_intervals_of_true_matched_basals"],
      "groups":report["transition_groups"],
      "positive_difference_median":report["positive_both_raw_difference"].get("median_raw"),
      "nmd2018_class_counts":report.get("nmd2018_landcover_class_counts"),
      "recorded_harvest_in_2018_forest_positive_pairs":report.get("recorded_harvest_strata_2018_forest_positive_pairs"),
      "harvest_forest_geography":{k:v for k,v in report.get("forest_harvest_geographic_concentration",{}).items() if k!="per_window_counts"},
      "four_phase_50m_anchor":report.get("four_phase_nested_50m_sensitivity"),
      "direct_50m_vs_25m_then_50m":report.get("direct_original_50m_vs_nested_50m"),
      "nested_25m_vs_50m":({k:v for k,v in report.get("nested_25m_50m_sensitivity",{}).items()
                              if k in ("nested_50m_quads","positive_forest_25m_cells_in_matched_50m_quads",
                                  "geographic_sample_windows_with_quads","raw_25m_difference_on_same_quads",
                                  "raw_50m_area_mean_difference_on_same_quads")}),
      "recorded_harvest_forest_positive_raw_medians":{k:x.get("median_raw") for k,x in report.get("recorded_harvest_strata_2018_forest_positive_raw_differences",{}).items()}}))

if __name__=="__main__":
    main()
