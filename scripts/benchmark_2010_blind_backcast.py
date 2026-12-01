#!/usr/bin/env python3
"""Blind 2010 validation of two deliberately simple backward extrapolations.

2010 reference model is used ONLY to measure error, never to construct a
prediction. Predictors = real biomass source model estimates 2015 and 2018,
restricted to mutually valid cells on the same FULLY reprojected 25m EPSG3006
grid. Registered harvests 2011-18 are NOT backcast with the naive model:
those sites get a distinct, explicitly unavailable historical-stock status.

Diagnostic only: slopes of different raster PRODUCTS cannot be interpreted as
calibrated biological growth or physical tons. NoData NEVER becomes zero.
"""
from __future__ import annotations
import argparse,contextlib,json,math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from fetch_and_compare_biomass_native import matches_expected_crs

FIRST=2003
HARVEST_2011_2015=sum(1<<(y-FIRST) for y in range(2011,2016))
HARVEST_2016_2018=sum(1<<(y-FIRST) for y in range(2016,2019))
HARVEST_2011_2018=HARVEST_2011_2015|HARVEST_2016_2018
ALL_YEARS=sum(1<<(y-FIRST) for y in range(2003,2019))

def predict(v15,v18):
    """No 2010 values are used. Two proxies, not an actual site growth model.

    static 2015: 2010 := 2015
    trend 2015-18: 2010 := max(0, v2015 - (5/3)*(v2018-v2015))
    Floor zero constrains a mathematical proxy, it does not assert a biological
    minimum for harvested cells (which are excluded from eligible hindcasts).
    """
    return {"unchanged_2015":v15,
            "linear_extrapolation_2015_2018":np.maximum(
                0.0,v15-(5.0/3.0)*(v18-v15)),
            "unchanged_2018":v18}

def eval_stats(ref,pred):
    if ref.size==0:raise ValueError("Empty subgroup")
    delta=pred-ref
    return (int(ref.size),float(np.abs(delta).sum(dtype=np.float64)),
        float(np.square(delta).sum(dtype=np.float64)),
        float(delta.sum(dtype=np.float64)),int(np.count_nonzero(pred<ref)),
        int(np.count_nonzero(pred>ref)))

def accumulate(acc,key,ref,pred):
    n,ab,sq,bias,lower,higher=eval_stats(ref,pred)
    d=acc.setdefault(key,[0,0.,0.,0.,0,0])
    for i,x in enumerate((n,ab,sq,bias,lower,higher)):d[i]+=x

def summary(acc):
    ans={}
    for (group,method),v in sorted(acc.items()):
        n,ab,sq,bias,lower,higher=v
        ans.setdefault(group,{})[method]={
            "comparable_cells":n,"area_ha":round(n*0.0625,2),
            "mae_source_raw":round(ab/n,4),
            "rmse_source_raw":round(math.sqrt(sq/n),4),
            "mean_signed_error_source_raw":round(bias/n,4),
            "share_underestimated_pct":round(100*lower/n,2),
            "share_overestimated_pct":round(100*higher/n,2)}
    return ans

def test_mask(flags,undated,valid):
    """Exclusive post-2010 registered harvest classes plus pre-2010 flag."""
    x=(flags & np.uint32(HARVEST_2011_2015))!=0
    y=(flags & np.uint32(HARVEST_2016_2018))!=0
    return {
     "no_registered_2011_2018":valid&~x&~y,
     "recorded_2011_2015_only":valid&x&~y,
     "recorded_2016_2018_only":valid&~x&y,
     "recorded_both_2011_15_and_2016_18":valid&x&y}

def analyze(a):
    paths={"2010":a.biomass2010,"2015":a.biomass2015,"2018":a.biomass2018}
    counts={"inside_boundary":0,"valid_all_three_excluding_undated":0,
            "excluded_undated_harvest_cell":0,"excluded_model_nodata":0}
    acc={}
    by_group={}
    with contextlib.ExitStack() as stack:
        timeline=stack.enter_context(rasterio.open(a.timeline))
        if not timeline.crs or timeline.crs.to_epsg()!=3006 or timeline.res!=(25.0,25.0) or timeline.count<3:
            raise ValueError("Expected 25m EPSG:3006 real event-year timeline")
        if str(timeline.tags().get("YEAR_ZERO",""))!="2003":
            raise ValueError("Unverified event bit base year")
        inputs={year:stack.enter_context(rasterio.open(p)) for year,p in paths.items()}
        for year,src in inputs.items():
            epsg=3021 if year=="2010" else 3006
            if not matches_expected_crs(src.crs,epsg):
                raise ValueError(f"{year} product source CRS not verified")
            if src.nodata is None or src.count!=1:
                raise ValueError(f"{year} must have 1 verified band and explicit NoData")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected scale/offset; units must be independently verified")
        views={year:stack.enter_context(WarpedVRT(src,crs=timeline.crs,
               transform=timeline.transform,width=timeline.width,height=timeline.height,
               resampling=Resampling.average,src_nodata=src.nodata,
               nodata=-9999,dtype="float32"))
               for year,src in inputs.items()}
        for _,window in timeline.block_windows(1):
            flags=timeline.read(1,window=window)
            undated=timeline.read(2,window=window)!=0
            inside=timeline.read(3,window=window)!=0
            if not inside.any():continue
            if np.any(flags & np.uint32((~ALL_YEARS)&0xFFFFFFFF)):
                raise ValueError("Unrecognized registered harvest year bits")
            values={}
            good=inside&~undated
            all_model_good=inside.copy()
            for year,vrt in views.items():
                m=vrt.read(1,window=window,masked=True)
                values[year]=np.ma.asarray(m,dtype=np.float64).filled(np.nan)
                ok=np.isfinite(values[year])&(values[year]>=0)
                all_model_good &= ok
                good &= ok
            counts["inside_boundary"]+=int(inside.sum())
            counts["excluded_undated_harvest_cell"]+=int(np.count_nonzero(inside&undated))
            counts["excluded_model_nodata"]+=int(np.count_nonzero(inside&~all_model_good))
            counts["valid_all_three_excluding_undated"]+=int(good.sum())
            if not good.any():continue
            masks=test_mask(flags,undated,good)
            pre2010=(flags & np.uint32(sum(1<<(y-FIRST) for y in range(2003,2011))))!=0
            stable=masks["no_registered_2011_2018"]
            masks["no_registered_2011_2018_and_none_2003_2010"]=stable&~pre2010
            masks["no_registered_2011_2018_but_recorded_2003_2010"]=stable&pre2010
            pred=predict(values["2015"],values["2018"])
            # Store only aggregate errors; reference 2010 NEVER enters predict().
            for group,pick in masks.items():
                n=int(pick.sum())
                by_group[group]=by_group.get(group,0)+n
                if n==0:continue
                if "recorded_2011" in group or "recorded_2016" in group or "recorded_both" in group:
                    # Historical 2010 stand may be different generation.
                    # Evaluate naive models diagnostically only; disallow
                    # treating them as actual historical reconstructions.
                    permissible=False
                else:
                    permissible=True
                ref=values["2010"][pick]
                for method,arr in pred.items():
                    accumulate(acc,(group,method),ref,arr[pick])
    stable=by_group.get("no_registered_2011_2018",0)
    if stable<1000:raise ValueError("Insufficient stable candidate cells")
    result={"status":"REAL_2010_BLIND_REFERENCE_BENCHMARK_NOT_VERIFIED_RECONSTRUCTION",
       "modelled_years":[2010,2015,2018],"predictors":["2015","2018"],
       "reference_2010_used_for_prediction":False,
       "analysis_crs":"EPSG:3006","cell_size_m":25,
       "model_source_crs":{"2010":"EPSG:3021","2015":"EPSG:3006","2018":"EPSG:3006"},
       "units":"unverified physical raw source raster values",
       "candidate_formula":{
           "unchanged_2015":"p2010 = p2015",
           "unchanged_2018":"p2010 = p2018",
           "linear_extrapolation_2015_2018":"p2010 = max(0,p2015-(5/3)*(p2018-p2015))"},
       "comparison_counts":counts,"exclusive_harvest_class_counts":{
          k:by_group.get(k,0) for k in ("no_registered_2011_2018",
             "recorded_2011_2015_only","recorded_2016_2018_only",
             "recorded_both_2011_15_and_2016_18")},
       "subgroup_counts":by_group,
       "errors_against_2010_model":summary(acc),
       "model_use_restrictions":{
           "no_registered_2011_2018":"Only diagnostic hindcast eligible; absence of registered harvest does not prove undisturbed forest",
           "recorded_2011_2015_only":"Historical 2010 stand cannot be derived from post-harvest 2015 alone",
           "recorded_2016_2018_only":"2018 is likely post-harvest; 2015 may represent pre-harvest stand, but observation date must be verified",
           "recorded_both_2011_15_and_2016_18":"Multiple events: historical stand not identifiable from available products"},
       "interpretation":[
           "2010 is an independent MODEL comparison, not ground truth or field calibration",
           "A 2015-2018 mathematical trend is not an empirically validated biological growth curve",
           "2018 scan index metadata date does not automatically date SLU Skogskarta 2015, nor prove 2018 source pixel-date",
           "Calendar-year Avvdatum and model nominal year can misorder events within year",
           "Zeros in true source are retained; NoData cells excluded; mathematical prediction floor at 0 is not a biological minimum",
           "Year 2003 reconstruction is not attempted until the 2010 benchmark is assessed",
           "No use of 2010 target values in either candidate; this is a blind reference diagnostic",
           "Source units and definitions differ across products and must be harmonized before physical carbon conclusions"]
       }
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("REAL_2010_BLIND_VALIDATION",json.dumps({
      "counts":result["exclusive_harvest_class_counts"],
      "stable_metrics":result["errors_against_2010_model"]["no_registered_2011_2018"]},ensure_ascii=False))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeline",type=Path,required=True)
    for yr in (2010,2015,2018):p.add_argument("--biomass"+str(yr),type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    analyze(p.parse_args())
if __name__=="__main__":main()
