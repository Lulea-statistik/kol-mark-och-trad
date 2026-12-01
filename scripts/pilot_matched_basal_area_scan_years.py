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

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mask",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--max-windows",type=int,default=8)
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
        "harvest_history_used":False,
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
      "nmd2018_class_counts":report.get("nmd2018_landcover_class_counts")}))

if __name__=="__main__":
    main()
