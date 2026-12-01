#!/usr/bin/env python3
"""Compare modelled SIS and modelled 2015 pine/spruce volume on identical cells.

Diagnostic associations only: no SI unit, growth rate, or historical biomass inferred.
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

BASE="https://gis.slu.se/data/slu_forest_map/2015/data/"
VOLUMES={"pine":"TallVol_leaf.tif","spruce":"GranVol_leaf.tif","deciduous":"LovVol_leaf.tif","total":"VolTot_leaf.tif"}

def describe(pair):
    if not pair:return {"cells":0}
    x=np.concatenate(pair,axis=0)
    sis=x[:,0];share=x[:,1]
    result={"cells":int(len(x)),"sis_median_raw":float(np.median(sis)),
      "sis_p10_raw":float(np.quantile(sis,.1)),
      "sis_p90_raw":float(np.quantile(sis,.9)),
      "species_volume_share_median":float(np.median(share))}
    if len(x)>5 and np.std(sis)>0 and np.std(share)>0:
        result["raw_sis_species_share_pearson"]=float(np.corrcoef(sis,share)[0,1])
    else:result["raw_sis_species_share_pearson"]=None
    return result

def run(mask_path,output,max_windows):
    if not 1<=max_windows<=24:raise ValueError("Invalid sample limit")
    report={"status":"PAIRED_REAL_SIS_2015_SPECIES_VOLUME_DIAGNOSTIC",
      "study_years_are_not_identical":True,
      "historical_2003_2010_stock_estimated":False,
      "2010_old_biomass_used":False,"2025_age_used":False,
      "raw_SIS_unit_verified":False,
      "raw_2015_volume_unit_verified":False,
      "sample_not_official_municipal_estimate":True,
      "working_boundary_not_legal_boundary":True,"strata":{}}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
       CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
       GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
       GDAL_CACHEMAX=128):
      with contextlib.ExitStack() as st:
        mask=st.enter_context(rasterio.open(mask_path))
        if not matches_expected_crs(mask.crs,3006) or mask.res!=(25.,25.) or mask.count!=1:
            raise ValueError("Expected 25m EPSG:3006 1-band municipal working mask")
        views={}
        for name,(feed,archive) in FEEDS.items():
            url=source_url(feed,archive)
            with zipfile.ZipFile(HTTPRangeFile(url)) as z:
                members=[i.filename for i in z.infolist() if i.filename.lower().endswith((".tif",".tiff"))]
            if len(members)!=1:raise ValueError("Missing or duplicate SIS TIFF")
            src=st.enter_context(rasterio.open("/vsizip//vsicurl/"+url+"/"+members[0]))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("Invalid SIS source header")
            views["sis_"+name]=st.enter_context(WarpedVRT(src,crs=mask.crs,
                transform=mask.transform,width=mask.width,height=mask.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.nearest,
                dtype="float32"))
        for name,filename in VOLUMES.items():
            src=st.enter_context(rasterio.open("/vsicurl/"+BASE+filename))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("Invalid SLU2015 volume raster")
            views["volume_"+name]=st.enter_context(WarpedVRT(src,crs=mask.crs,
                transform=mask.transform,width=mask.width,height=mask.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,
                dtype="float32"))
        candidates=[]
        for row in range(0,mask.height,512):
            for col in range(0,mask.width,512):
                w=Window(col,row,min(128,mask.width-col),min(128,mask.height-row))
                inside=mask.read(1,window=w)==1
                if inside.sum()>=100:candidates.append((w,inside))
        if not candidates:raise ValueError("No municipal sampling windows")
        picks=np.unique(np.linspace(0,len(candidates)-1,min(max_windows,len(candidates)),dtype=int))
        output_arrays={name:{group:[] for group in ("dominant_pine","dominant_spruce","other")}
                       for name in FEEDS}
        total_pairs=0
        for i in picks:
            w,inside=candidates[int(i)]
            vals={name:np.ma.asarray(vrt.read(1,window=w,masked=True),
                                   dtype="float64").filled(np.nan)
                  for name,vrt in views.items()}
            base=inside.copy()
            for v in vals.values():base&=np.isfinite(v)&(v>=0)
            total=vals["volume_total"]
            volsum=vals["volume_pine"]+vals["volume_spruce"]+vals["volume_deciduous"]
            base&=(total>0)&(volsum>0)
            base&=np.abs(volsum-total)<=np.maximum(1,0.05*np.maximum(total,1))
            total_pairs+=int(base.sum())
            maximum=np.maximum.reduce([vals["volume_pine"],vals["volume_spruce"],vals["volume_deciduous"]])
            dominant={
              "dominant_pine":base&(vals["volume_pine"]==maximum)&(vals["volume_pine"]>vals["volume_spruce"]),
              "dominant_spruce":base&(vals["volume_spruce"]==maximum)&(vals["volume_spruce"]>vals["volume_pine"])}
            dominant["other"]=base&~(dominant["dominant_pine"]|dominant["dominant_spruce"])
            for name in FEEDS:
                share=vals["volume_"+name]/np.maximum(volsum,1e-12)
                for group,selector in dominant.items():
                    if selector.any():
                        output_arrays[name][group].append(np.column_stack(
                          [vals["sis_"+name][selector],share[selector]]))
        report["analysis_crs"]="EPSG:3006";report["analysis_grid_m"]=25
        report["sampled_windows"]=len(picks);report["paired_valid_cells"]=total_pairs
        report["strata"]={name:{group:describe(output_arrays[name][group])
                 for group in ("dominant_pine","dominant_spruce","other")}
                 for name in FEEDS}
        if total_pairs<1000:raise ValueError("Insufficient true paired valid cells")
    Path(output).parent.mkdir(parents=True,exist_ok=True)
    Path(output).write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SIS_SPECIES_PAIRED_QA",json.dumps({
      "paired_cells":report["paired_valid_cells"],
      "by_species":{name:{grp:obj["cells"] for grp,obj in groups.items()}
       for name,groups in report["strata"].items()}}))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mask",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--max-windows",type=int,default=8)
    a=p.parse_args()
    run(a.mask,a.output,a.max_windows)
if __name__=="__main__":main()
