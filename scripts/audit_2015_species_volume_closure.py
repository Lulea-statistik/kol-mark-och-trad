#!/usr/bin/env python3
"""Real 2015 species/total volume closure test; no historical growth."""
from __future__ import annotations
import argparse,contextlib,json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators

BASE="https://gis.slu.se/data/slu_forest_map/2015/data/"
FILES={"total":"VolTot_leaf.tif","pine":"TallVol_leaf.tif",
       "spruce":"GranVol_leaf.tif","deciduous":"LovVol_leaf.tif"}

def summarize(total,parts):
    """The sum-of-components QA uses raw raster units, not converted biomass."""
    t=np.asarray(total,dtype=np.float64)
    p=np.asarray(parts,dtype=np.float64)
    if t.ndim!=1 or p.shape!=(3,t.size):
        raise ValueError("Invalid paired array dimensions")
    valid=np.isfinite(t)&(t>=0)&np.all(np.isfinite(p)&(p>=0),axis=0)
    if not valid.any():return {"paired_cells":0}
    t=t[valid];p=p[:,valid];s=p.sum(axis=0);d=s-t
    tol=np.maximum(1.,.05*np.maximum(t,1.))
    positive=s>0
    dominant=np.argmax(p[:,positive],axis=0)
    return {
      "paired_cells":int(t.size),
      "total_raw_mean":float(t.mean()),
      "parts_sum_raw_mean":float(s.mean()),
      "signed_sum_minus_total_mean":float(d.mean()),
      "absolute_difference_median":float(np.median(np.abs(d))),
      "absolute_difference_p90":float(np.quantile(np.abs(d),.9)),
      "share_within_max_1raw_or_5pct":float(np.mean(np.abs(d)<=tol)),
      "share_species_sum_positive":float(np.mean(positive)),
      "dominant_species_among_positive":{
          "pine":int(np.sum(dominant==0)),
          "spruce":int(np.sum(dominant==1)),
          "deciduous":int(np.sum(dominant==2))},
      "large_mismatch_gt_5pct_and_gt_1raw":int(np.sum(np.abs(d)>tol))}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--timeline",required=True,type=Path)
    a.add_argument("--nmd",required=True,type=Path)
    a.add_argument("--workdir",required=True,type=Path)
    a.add_argument("--report",required=True,type=Path)
    a.add_argument("--stride",type=int,default=3)
    args=a.parse_args()
    if not 1<=args.stride<=16:raise ValueError("stride must be 1..16")
    args.workdir.mkdir(parents=True,exist_ok=True)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
         CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
         GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",GDAL_CACHEMAX=256):
      with contextlib.ExitStack() as st:
        ev=st.enter_context(rasterio.open(args.timeline))
        nmd=st.enter_context(rasterio.open(args.nmd))
        if not matches_expected_crs(ev.crs,3006) or ev.res!=(25.,25.) or ev.count<3:
            raise ValueError("Expected 25 m EPSG:3006 harvest timeline")
        if not matches_expected_crs(nmd.crs,3006) or nmd.res!=(10.,10.):
            raise ValueError("Expected NMD2018 native 10 m EPSG:3006")
        native=args.workdir/"nmd_indicators_10m.tif"
        make_indicators(nmd,native,ev.bounds)
        indicators=st.enter_context(rasterio.open(native))
        cover=st.enter_context(WarpedVRT(indicators,crs=ev.crs,
            transform=ev.transform,width=ev.width,height=ev.height,
            resampling=Resampling.average,dtype="float32"))
        views={}
        for name,filename in FILES.items():
            src=st.enter_context(rasterio.open("/vsicurl/"+BASE+filename))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("Source invalid: "+filename)
            if any(abs(x-12.5)>.1 for x in src.res):
                raise ValueError("Source unexpected raster resolution: "+filename)
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Nonidentity source scale: "+filename)
            views[name]=st.enter_context(WarpedVRT(src,crs=ev.crs,
               transform=ev.transform,width=ev.width,height=ev.height,
               resampling=Resampling.average,src_nodata=src.nodata,
               nodata=-9999.,dtype="float32"))
        chunks={"forest":[],"other":[]}
        in_sample=0
        count_forested=0
        sampled_blocks=0
        for _,w in ev.block_windows(1):
            if (int(w.row_off)//256)%args.stride or (int(w.col_off)//256)%args.stride:
                continue
            inside=(ev.read(3,window=w)!=0)&(ev.read(2,window=w)==0)
            if not inside.any():continue
            sampled_blocks+=1;in_sample+=int(inside.sum())
            cover4=cover.read([1,2,3,4],window=w)
            forest=(cover4[3]>=.99)&(cover4[0]>=.5)
            count_forested+=int((inside&forest).sum())
            raw={}
            for name,vrt in views.items():
                raw[name]=np.ma.asarray(vrt.read(1,window=w,masked=True),
                    dtype=np.float64).filled(np.nan)
            valid=inside.copy()
            for v in raw.values():
                valid&=np.isfinite(v)&(v>=0)
            for key,mask in (("forest",valid&forest),("other",valid&~forest)):
                if mask.any():
                    chunks[key].append(np.column_stack(
                      [raw[name][mask] for name in ("total","pine","spruce","deciduous")]))
        def group(key):
            if not chunks[key]:return {"paired_cells":0}
            data=np.concatenate(chunks[key],axis=0)
            return summarize(data[:,0],data[:,1:].T)
        report={
          "status":"REAL_2015_SPECIES_VOLUME_CLOSURE_DIAGNOSTIC_NOT_GROWTH",
          "crs":"EPSG:3006","grid_m":25,
          "nmd_original_crs":"EPSG:3006","nmd_original_grid_m":10,
          "source_files":FILES,"2015_species_sum_is_not_historical_biomass":True,
          "physical_units_independently_verified":False,
          "age_2025_used":False,"site_index_used":False,
          "old_2010_biomass_used":False,"historical_2003_2010_estimated":False,
          "systematic_spatial_sample_not_unbiased_area_estimate":True,
          "sampled_blocks":sampled_blocks,
          "inside_cells_without_undated_harvest":in_sample,
          "nmd_forest_cells_before_all_four_volume_validity":count_forested,
          "forest2018":group("forest"),"other2018":group("other"),
          "note":"Dominant species represents larger modelled 2015 volume component, not a verified historical tree-species map."}
        if report["forest2018"]["paired_cells"]<1000:
            raise ValueError("Insufficient valid paired forest pixels")
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
        print("REAL_SPECIES_VOLUME_CLOSURE",json.dumps({
          "forest_pairs":report["forest2018"]["paired_cells"],
          "forest_closure_share":report["forest2018"]["share_within_max_1raw_or_5pct"],
          "sampled_blocks":sampled_blocks}))
if __name__=="__main__":main()
