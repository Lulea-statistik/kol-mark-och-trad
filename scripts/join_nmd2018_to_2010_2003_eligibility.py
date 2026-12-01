#!/usr/bin/env python3
"""NMD2018 real, native-class-before-reproject forest fractions and anchor coverage.

Input official NMD2018 Norrbotten BD ogeneraliserat v1.1 EPSG3006 10m.
Native NMD classes -> 3/4 native binary masks, THEN fully area-averaged to
actual registered-harvest 25m EPSG3006 grid. No categorical averaging!
NMD2018 land cover cannot establish land cover in 2003 or 2010.
No 2010 biomass raster is opened, no historical biomass is predicted.
"""
from __future__ import annotations
import argparse,collections,contextlib,json,math
from pathlib import Path
import numpy as np,rasterio
from fetch_and_compare_biomass_native import matches_expected_crs
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window,from_bounds,transform as window_transform
from rasterio.warp import reproject

FOREST_CODES=tuple(list(range(111,118))+list(range(121,128)))
TEMP_CODES=(118,128)
YEAR_ZERO=2003
POSSIBLE=["both_anchor_models_no_registered_intervening_cut",
          "only_2015_model_no_registered_intervening_cut",
          "only_2018_model_no_registered_intervening_cut"]
LAND_CLASSES=["forest_tree_cover_2018","temporarily_nonforest_2018",
              "other_landcover_2018","mixed_landcover_2018",
              "nmd_missing_or_partial_2018"]

def make_indicators(src,output,bounds):
    if not matches_expected_crs(src.crs,3006):raise ValueError("NMD source must be verified EPSG3006 including WKT1 authority")
    if src.count!=1 or tuple(round(x,3) for x in src.res)!=(10.,10.):
        raise ValueError(f"NMD must be native 10m one-band raster, got {src.res}")
    raw=from_bounds(*bounds,transform=src.transform)
    left=max(0,math.floor(raw.col_off)-2)
    top=max(0,math.floor(raw.row_off)-2)
    right=min(src.width,math.ceil(raw.col_off+raw.width)+2)
    bottom=min(src.height,math.ceil(raw.row_off+raw.height)+2)
    if right<=left or bottom<=top:raise ValueError("NMD has no local coverage")
    window=Window(left,top,right-left,bottom-top)
    profile={"driver":"GTiff","height":int(window.height),
      "width":int(window.width),"count":4,"dtype":"uint8",
      "crs":src.crs,"transform":window_transform(window,src.transform),
      "nodata":None,"compress":"DEFLATE","tiled":True,
      "blockxsize":256,"blockysize":256}
    output.parent.mkdir(parents=True,exist_ok=True)
    source_hist=collections.Counter()
    with rasterio.open(output,"w",**profile) as out:
        for row in range(0,int(window.height),256):
            for col in range(0,int(window.width),256):
                h=min(256,int(window.height)-row)
                w=min(256,int(window.width)-col)
                local=Window(col,row,w,h)
                arr=src.read(1,window=Window(left+col,top+row,w,h),masked=True)
                values=np.ma.asarray(arr)
                valid=~np.ma.getmaskarray(values)
                valid&=np.isfinite(np.asarray(values.data,dtype=np.float64))
                a=np.asarray(values.filled(0),dtype=np.int32)
                # Unknown class codes should not silently be counted as valid
                # other land cover. NMD2018 basskikt official categories.
                known=np.isin(a,[2,3,41,42,51,52,53,61,62,
                                   *FOREST_CODES,*TEMP_CODES])
                unknown=valid&~known
                if unknown.any():
                    counts=np.unique(a[unknown],return_counts=True)
                    for value,n in zip(*counts):source_hist[str(value)]+=int(n)
                good=valid&known
                f=good&np.isin(a,FOREST_CODES)
                t=good&np.isin(a,TEMP_CODES)
                o=good&~f&~t
                for band,mask in enumerate((f,t,o,good),start=1):
                    out.write(mask.astype("uint8"),band,window=local)
        out.update_tags(SOURCE="NMD2018 ogeneraliserat BD v1.1",
            NATIVE_CRS="EPSG:3006",NATIVE_PIXEL="10m",
            LABELS="1 forest trees;2 temporary treeless;3 other;4 known",
            NOTES="Class indicators made BEFORE 10->25m reprojection; area-average with source valid fraction")
    return {"unknown_codes_in_local_bbox":dict(source_hist),
            "native_crop_pixels":int(window.width*window.height),
            "crop_bounds_source_crs":list(rasterio.windows.bounds(window,src.transform))}

def land_class(frac):
    # Fraction per full target-cell area (NMD coverage is separately tracked).
    f,t,o,known=frac
    if known<0.99:return 4
    if max(f,t,o)<0.5:return 3
    return int(np.argmax((f,t,o))) # 0 forest; 1 temp; 2 other.

def produce(a):
    from screen_2010_2003_anchor_eligibility import classify
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        if not target.crs or target.crs.to_epsg()!=3006 or target.res!=(25.,25.) or target.count<3:
            raise ValueError("Expected real registered 25m EPSG3006 target grid")
        if str(target.tags().get("YEAR_ZERO",""))!="2003":raise ValueError("Incorrect harvest bit base")
        nmd=st.enter_context(rasterio.open(a.nmd))
        if not matches_expected_crs(nmd.crs,3006):raise ValueError("Wrong official NMD CRS including WKT1 authority")
        src15=st.enter_context(rasterio.open(a.biomass2015))
        src18=st.enter_context(rasterio.open(a.biomass2018))
        for src in (src15,src18):
            if not matches_expected_crs(src.crs,3006) or src.nodata is None:
                raise ValueError("Nonverified original SLU/SGD2 model source")
        crop_meta=make_indicators(nmd,a.native_indicators,target.bounds)
        # WarpedVRT to *actual* target grid, not just corner-bound changes.
        native=st.enter_context(rasterio.open(a.native_indicators))
        nmd_vrt=st.enter_context(WarpedVRT(native,crs=target.crs,
            transform=target.transform,width=target.width,height=target.height,
            nodata=None,resampling=Resampling.average,dtype="float32"))
        views={2015:st.enter_context(WarpedVRT(src15,crs=target.crs,
                    transform=target.transform,width=target.width,height=target.height,
                    resampling=Resampling.average,src_nodata=src15.nodata,
                    nodata=-9999,dtype="float32")),
               2018:st.enter_context(WarpedVRT(src18,crs=target.crs,
                    transform=target.transform,width=target.width,height=target.height,
                    resampling=Resampling.average,src_nodata=src18.nodata,
                    nodata=-9999,dtype="float32"))}
        by_year={2010:collections.defaultdict(collections.Counter),
                 2003:collections.defaultdict(collections.Counter)}
        global_counts=collections.Counter()
        sums=collections.Counter()
        for _,window in target.block_windows(1):
            inside=target.read(3,window=window)!=0
            if not inside.any():continue
            bits=target.read(1,window=window)
            undated=target.read(2,window=window)!=0
            vals=nmd_vrt.read([1,2,3,4],window=window)
            obs={}
            for yr,view in views.items():
                m=view.read(1,window=window,masked=True)
                v=np.ma.asarray(m,dtype="float64").filled(np.nan)
                obs[yr]=inside&np.isfinite(v)&(v>=0)
            # Class code calculated from fractional coverage at 25m.
            frac=vals.reshape((4,-1)).T
            categories=np.empty(frac.shape[0],dtype=np.uint8)
            coverage=np.clip(frac[:,3],0,1)
            insufficient=coverage<0.99
            shares=np.maximum(frac[:,:3],0)
            maximum=shares.max(axis=1)
            categories[:]=np.argmax(shares,axis=1).astype("uint8")
            categories[(~insufficient)&(maximum<0.5)]=3
            categories[insufficient]=4
            categories=categories.reshape(inside.shape)
            for i,label in enumerate(LAND_CLASSES):
                pick=inside&(categories==i)
                global_counts[label]+=int(pick.sum())
            sums["known_land_area_ha"]+=float(np.sum(vals[3][inside],dtype=np.float64))*0.0625
            sums["forest_tree_cover_area_ha"]+=float(np.sum(vals[0][inside],dtype=np.float64))*0.0625
            sums["temporarily_nonforest_area_ha"]+=float(np.sum(vals[1][inside],dtype=np.float64))*0.0625
            sums["other_landcover_area_ha"]+=float(np.sum(vals[2][inside],dtype=np.float64))*0.0625
            global_counts["inside_cells"]+=int(inside.sum())
            global_counts["undated_event_cells"]+=int((inside&undated).sum())
            for year in (2010,2003):
                c=classify(bits,obs[2015],obs[2018],year)
                # For each 2018 land class, full exclusive 2010/2003
                # identifiability classes, original source anchors unchanged.
                for i,label in enumerate(LAND_CLASSES):
                    land=inside&(categories==i)
                    if not land.any():continue
                    local=land&~undated
                    for category,pick in c.items():
                        by_year[year][label][category]+=int((local&pick).sum())
                    by_year[year][label]["missing_date_harvest_polygons"]+=int((land&undated).sum())
        if global_counts["inside_cells"]!=7926380:raise ValueError("Changed original municipal 25m grid")
        if sum(global_counts[label] for label in LAND_CLASSES)!=global_counts["inside_cells"]:
            raise ValueError("Non-exclusive NMD2018 land class partition")
        result={"status":"REAL_NMD2018_AREA_WEIGHTED_LAND_COVER_AND_HISTORICAL_ANCHOR_ELIGIBILITY",
          "source":"Naturvardsverket NMD2018 BD_lan_nmd2018bas_ogeneraliserad_v1_1.zip",
          "nmd_original_crs":"EPSG:3006","nmd_original_resolution_m":10,
          "analysis_crs":"EPSG:3006","analysis_resolution_m":25,
          "method":"Native 10m class-code -> binary indicators in verified source CRS; full raster area-average to EXACT 25m EPSG3006 real event grid. Sums count source class fractional area; dominant categories are visualization bins only.",
          "forest_codes":list(FOREST_CODES),"temporary_nonforest_codes":list(TEMP_CODES),
          "native_crop_qa":crop_meta,
          "landcover_dominance_threshold":0.5,
          "valid_nmd_coverage_threshold":0.99,
          "entire_municipal_cell_counts":dict(global_counts),
          "area_weighted_hectares":{k:round(v,2) for k,v in sums.items()},
          "eligibility_by_target_and_landcover":{
            str(y):{land:dict(rows) for land,rows in data.items()} for y,data in by_year.items()},
          "uses_2010_model":False,"reconstructs_biomass":False,
          "forest_2018_is_2003_2010_ground_truth":False,
          "physical_source_units_confirmed":False,
          "observation_dates_independently_validated":False,
          "caveats":[
            "NMD2018 is approximate circa 2018 land cover, NOT historical 2010/2003 land cover",
            "Temporarily nonforest 118/128 should remain in the forestry historical investigation",
            "A majority-forest 25m cell is not 100 percent forest; use fractional areas for area totals",
            "25m municipality edge raster cells may be only partly inside polygon; hectares are grid area, not exact boundary intersection",
            "NMD and the SKS event dataset have distinct acquisition dates and classification uncertainties",
            "Categorical raster class values are never averaged; binary masks are created in native 10m first",
            "2003/2010 anchor eligibility does not prove biological possibility or supply biomass in tons",
            "NoData and unknown classes remain unknown; not interpreted as nonforest"]}
        for year in (2010,2003):
            for land in LAND_CLASSES:
                if sum(by_year[year][land].values())!=global_counts[land]:
                    raise ValueError(f"Incomplete exclusive join for {year}/{land}")
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        print("REAL_NMD2018_LULEA_JOIN_QA",json.dumps({
          "landcover_counts":dict(global_counts),
          "weighted_areas_ha":result["area_weighted_hectares"]},ensure_ascii=False))
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeline",type=Path,required=True)
    p.add_argument("--biomass2015",type=Path,required=True)
    p.add_argument("--biomass2018",type=Path,required=True)
    p.add_argument("--nmd",type=Path,required=True)
    p.add_argument("--native-indicators",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    produce(p.parse_args())
if __name__=="__main__":main()
