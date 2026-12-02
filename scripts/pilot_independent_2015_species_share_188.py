#!/usr/bin/env python3
"""Measure pine/spruce volume fractions directly from SLU Forest Map 2015.

Same-cell modelled volume fractions on a verified 25m EPSG:3006 working grid.
Only an exploratory nonprobability geographic sample. No 2010 source is read,
no forest growth/biomass backcast computed and no replacement of the v1
versioned biomass series before exact geographic cohort identity is established.
"""
from __future__ import annotations
import argparse,contextlib,json,math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window
from fetch_and_compare_biomass_native import matches_expected_crs
from pilot_sis_2015_species_volume_pairs import (
    BASE,VOLUMES,stratified_window_indices)

BIN_LABELS=tuple(f"{i*10:02d}-{(i+1)*10:02d}%" for i in range(10))
SAMPLES=("uniform","species-stratified")

def volume_share_masks(pine,spruce,deciduous,total,inside):
    if any(v.shape!=inside.shape for v in (pine,spruce,deciduous,total)):
        raise ValueError("2015 species grids differ")
    ok=np.asarray(inside,dtype=bool).copy()
    for v in (pine,spruce,deciduous,total):
        ok &= np.isfinite(v)&(v>=0)
    components=pine+spruce+deciduous
    denominator=pine+spruce
    ok &= (total>0)&(denominator>0)
    ok &= np.abs(components-total)<=np.maximum(1.,.05*np.maximum(total,1.))
    spruce_fraction=np.full(pine.shape,np.nan,dtype="float64")
    spruce_fraction[ok]=spruce[ok]/denominator[ok]
    if np.any((spruce_fraction[ok]<0)|(spruce_fraction[ok]>1)):
        raise ValueError("Impossible spruce share")
    return ok,spruce_fraction

def bin_summary(fractions):
    arr=np.asarray(fractions,dtype="float64")
    if arr.ndim!=1 or not np.isfinite(arr).all() or np.any((arr<0)|(arr>1)):
        raise ValueError("Invalid 2015 spruce share array")
    counts=np.bincount(np.minimum((arr*10).astype("int32"),9),minlength=10)
    if int(counts.sum())!=arr.size:
        raise ValueError("Species percentage bins do not cover the sample")
    return {
        "valid_cells":int(arr.size),
        "area_ha_if_every_sample_cell_is_25m":float(arr.size*.0625),
        "spruce_fraction_mean":float(arr.mean()) if arr.size else None,
        "spruce_fraction_median":float(np.median(arr)) if arr.size else None,
        "spruce_fraction_p10":float(np.quantile(arr,.1)) if arr.size else None,
        "spruce_fraction_p90":float(np.quantile(arr,.9)) if arr.size else None,
        "spruce_fraction_10pct_bins":dict(zip(BIN_LABELS,map(int,counts))),
    }

def audit(mask_path,out,max_windows):
    if not 4<=max_windows<=24:
        raise ValueError("Need between 4 and 24 geographic pilot windows")
    report={"status":"REAL_2015_SPECIES_SHARE_PILOT_NOT_2003_2010_BIOMASS",
       "2010_biomass_or_species_raster_read":False,
       "independent_of_2010_raster_species_weights":True,
       "actual_2015_species_model_volume_on_identical_cells":True,
       "sample_is_unbiased_municipal_estimate":False,
       "selected_2015_sampling_strata_are_not_original_v1_same_cells":True,
       "2015_species_fraction_directly_replaces_v1_cohort_weights":False,
       "historical_2003_2010_biomass_computed":False,
       "forest_2018_nmd_mask_used":False,
       "harvest_complete_and_excluded":False,
       "species_2015_model_is_tree_species_field_observation":False,
       "stand_growth_physical_unit_verified":False,
       "2010_context_reference_would_be_allowed_but_not_target":True,
       "analysis_crs":"EPSG:3006","cell_size_m":25,
       "native_species_source_expected_crs":"EPSG:3006",
       "native_species_source_expected_cell_m":12.5,
       "sampling":{}}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
       CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
       GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",GDAL_CACHEMAX=128):
      with contextlib.ExitStack() as stack:
        mask=stack.enter_context(rasterio.open(mask_path))
        if not matches_expected_crs(mask.crs,3006) or any(
                abs(float(v)-25)>1e-6 for v in mask.res) or mask.count!=1:
            raise ValueError("Working mask must be EPSG3006 at 25m")
        views={}
        for name,filename in VOLUMES.items():
            src=stack.enter_context(rasterio.open("/vsicurl/"+BASE+filename))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError(f"{filename} lacks verified source CRS/nodata")
            if any(abs(float(v)-12.5)>.1 for v in src.res):
                raise ValueError(f"{filename} unexpected native 2015 resolution")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError(f"{filename} nonidentity scale or offset")
            views["volume_"+name]=stack.enter_context(WarpedVRT(
                src,crs=mask.crs,transform=mask.transform,
                width=mask.width,height=mask.height,src_nodata=src.nodata,
                nodata=-9999.,resampling=Resampling.average,dtype="float32"))
        candidates=[]
        for row in range(0,mask.height,512):
            for col in range(0,mask.width,512):
                w=Window(col,row,min(128,mask.width-col),min(128,mask.height-row))
                inside=mask.read(1,window=w)==1
                if np.count_nonzero(inside)>=100:
                    candidates.append((w,inside))
        if len(candidates)<max_windows:
            raise ValueError("Not enough separate geographic working windows")
        picks_uniform=np.unique(np.linspace(
            0,len(candidates)-1,max_windows,dtype=int)).tolist()
        picks_stratified,screening=stratified_window_indices(
            candidates,views,max_windows)
        groups={"uniform":picks_uniform,"species-stratified":picks_stratified}
        cache={}
        for sample in SAMPLES:
            observed=[]
            per_window=[]
            for idx in groups[sample]:
                if idx not in cache:
                    w,inside=candidates[idx]
                    vals={name:np.ma.asarray(
                        views["volume_"+name].read(1,window=w,masked=True),
                        dtype="float64").filled(np.nan)
                        for name in VOLUMES}
                    eligible,frac=volume_share_masks(
                        vals["pine"],vals["spruce"],vals["deciduous"],
                        vals["total"],inside)
                    cache[idx]=frac[eligible]
                arr=cache[idx]
                if arr.size:
                    observed.append(arr)
                per_window.append({"window_index":int(idx),
                    "valid_species_pair_cells":int(arr.size),
                    "spruce_fraction_median":float(np.median(arr)) if arr.size else None})
            if len(observed)<2 or sum(x.size for x in observed)<1000:
                raise ValueError(f"{sample} lacks real source species samples")
            summary=bin_summary(np.concatenate(observed))
            summary["sampled_windows"]=len(groups[sample])
            summary["selected_window_indices"]=[int(i) for i in groups[sample]]
            summary["per_window_diagnostics"]=per_window
            report["sampling"][sample]=summary
        report["selection_method"]={
           "uniform":"Spatially distributed candidate windows, not area-probability sampling",
           "species-stratified":"Purposive balanced pine/spruce windows from real modelled 2015 components",
           "working_geometry_not_official_boundary":True,
           "screened_windows":screening["screened_windows"],
           "spruce_dominant_candidate_windows_verified":
              screening["screened_with_modelled_vegetation"],
        }
        report["comparison"]={
          "uniform_median_spruce_fraction":
              report["sampling"]["uniform"]["spruce_fraction_median"],
          "species_stratified_median_spruce_fraction":
              report["sampling"]["species-stratified"]["spruce_fraction_median"],
          "do_not_interpret_sampling_difference_as_2010_to_2015_change":True,
          "2015_species_share_can_be_used_only_after_matching_v1_population":True,
        }
    p=Path(out);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                 encoding="utf-8")
    print("REAL_2015_SPECIES_SHARE_QA",json.dumps({
       "samples":{k:{"cells":v["valid_cells"],
                 "median_spruce_fraction":v["spruce_fraction_median"],
                 "windows":v["sampled_windows"]}
                 for k,v in report["sampling"].items()},
       "new_2003_2010_biomass":False},ensure_ascii=False))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mask",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--max-windows",type=int,default=16)
    a=parser.parse_args()
    audit(a.mask,a.output,a.max_windows)

if __name__=="__main__":
    main()
