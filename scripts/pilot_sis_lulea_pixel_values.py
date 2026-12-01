#!/usr/bin/env python3
"""Read real SIS tall/gran pixels in a bounded Lulea diagnostic sample.

Values are raw model output; neither physical SI units nor history are inferred.
Municipal mask is built independently from the explicitly EPSG:4326 working GeoJSON; it does not depend on Skogsstyrelsen harvest services.
"""
from __future__ import annotations
import argparse,contextlib,json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window
from audit_sis_norrbotten_raster_headers import FEEDS,source_url
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs
import zipfile

def stats(vals):
    if not vals:return {"valid_count":0}
    a=np.concatenate(vals).astype("float64")
    return {"valid_count":int(len(a)),"min_raw":float(a.min()),
            "p10_raw":float(np.quantile(a,.1)),
            "median_raw":float(np.median(a)),
            "mean_raw":float(a.mean()),
            "p90_raw":float(np.quantile(a,.9)),
            "max_raw":float(a.max()),
            "share_zero":float(np.mean(a==0)),
            "share_negative":float(np.mean(a<0))}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--grid",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--max-windows",type=int,default=8)
    args=parser.parse_args()
    if not 1<=args.max_windows<=32:raise ValueError("max-windows outside QA cap")
    report={"status":"REAL_SIS_LULEA_BOUNDED_PIXEL_DIAGNOSTIC_NOT_GROWTH",
       "source_physical_units_verified":False,
       "source_observation_year_verified":False,
       "historical_2003_2010_stock_estimated":False,
       "2010_old_biomass_used":False,"2025_age_used":False,
       "nmd2018_forest_used":False,
       "harvest_service_used":False,
       "working_geometry_not_official_boundary":True,
       "sampling_not_territory_estimate":True,
       "datasets":{}}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
             CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
             GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
             GDAL_CACHEMAX=128):
      with contextlib.ExitStack() as stack:
        grid=stack.enter_context(rasterio.open(args.grid))
        if not matches_expected_crs(grid.crs,3006) or grid.res!=(25.,25.) or grid.count!=1:
            raise ValueError("Municipality grid must be 25m EPSG:3006 3 band")
        report["analysis_crs"]="EPSG:3006"
        report["grid_resolution_m"]=25
        # Select spread-out 128x128 windows on a common deterministic grid.
        candidates=[]
        step=512
        for row in range(0,grid.height,step):
            for col in range(0,grid.width,step):
                w=Window(col,row,min(128,grid.width-col),min(128,grid.height-row))
                inside=grid.read(1,window=w)==1
                if inside.sum()>=100:candidates.append((w,inside))
        if not candidates:raise ValueError("No municipal sampling windows")
        pick=np.unique(np.linspace(0,len(candidates)-1,
                       min(args.max_windows,len(candidates)),dtype=int))
        windows=[candidates[int(i)] for i in pick]
        report["eligible_windows"]=len(candidates)
        report["sampled_windows"]=len(windows)
        for species,(feed,filename) in FEEDS.items():
            item={"status":"UNVERIFIED","raw_values_not_physical_units":True}
            try:
                url=source_url(feed,filename)
                with zipfile.ZipFile(HTTPRangeFile(url)) as arc:
                    members=[x.filename for x in arc.infolist()
                             if x.filename.lower().endswith((".tif",".tiff"))]
                if len(members)!=1:raise ValueError("Expected exactly one TIFF")
                path="/vsizip//vsicurl/"+url+"/"+members[0]
                src=stack.enter_context(rasterio.open(path))
                if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                    raise ValueError("Unexpected original raster CRS/bands/NoData")
                item["source_resolution_m"]=list(map(float,src.res))
                # Warp complete source-grid coordinates to exact 25m target grid,
                # not just reprojected corner bounds.
                vrt=stack.enter_context(WarpedVRT(src,crs=grid.crs,
                  transform=grid.transform,width=grid.width,height=grid.height,
                  src_nodata=src.nodata,nodata=-9999.,
                  resampling=Resampling.nearest,dtype="float32"))
                collected=[];inside_total=0;valid_total=0
                for w,inside in windows:
                    raster=np.ma.asarray(vrt.read(1,window=w,masked=True),
                                       dtype="float64").filled(np.nan)
                    valid=inside&np.isfinite(raster)&(raster!=-9999.)
                    inside_total+=int(inside.sum())
                    valid_total+=int(valid.sum())
                    if valid.any():collected.append(raster[valid])
                item["status"]="REAL_SAMPLED_RAW_VALUES_NOT_YET_SI_UNIT_VERIFIED"
                item["municipal_cells_sampled"]=inside_total
                item["valid_cells_sampled"]=valid_total
                item["valid_share"]=valid_total/inside_total if inside_total else None
                item["values"]=stats(collected)
            except Exception as e:
                item["status"]="SOURCE_OR_PIXEL_ACCESS_FAILURE"
                item["error"]=str(e)[:600]
            report["datasets"][species]=item
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SIS_LULEA_REAL_VALUE_QA",json.dumps({
      k:{"status":v["status"],"valid_cells":v.get("valid_cells_sampled"),
         "median":v.get("values",{}).get("median_raw")}
      for k,v in report["datasets"].items()}))
if __name__=="__main__":main()
