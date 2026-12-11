#!/usr/bin/env python3
"""PR297: same-cell historical AGE and TOTALVOL 2000,2005,2010.

Only compare paired snapshots that BOTH PRECEDE the actual registered cut.
Focus 2016-2018 (all 3 historical snapshots pre-cut), report earlier
registered cuts separately. Historic model-product differences ≠ real growth.
Actual whole EPSG3021 grids warped to verified EPSG3006/25m event grid.
"""
from __future__ import annotations
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_full_city_historical_harvest_270 import FOREST_MIN,KNOWN_MIN,WATER_MAX,check_coordinate_system
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263

YEARS=(2000,2005,2010)
PAIRS=((2000,2005),(2005,2010),(2000,2010))
ANCHORS=(2015,2018)
CUTOFF=2003

def good_age(v):return np.isfinite(v)&(v>0)&(v<300)
def good_vol(v):return np.isfinite(v)&(v>=0)
def period(year):
    if 2004<=year<=2009:return "2004_2009"
    if 2010<=year<=2015:return "2010_2015"
    if 2016<=year<=2018:return "2016_2018"
    raise ValueError(f"Bad cut year {year}")

def update(store,mask,ages,vol,cutyr):
    if not mask.any():return
    store["cut_cells"]+=int(mask.sum())
    valid={yr:mask&good_age(ages[yr])&good_vol(vol[yr])&(yr<cutyr) for yr in YEARS}
    for yr in YEARS:store[f"valid_pair_same_snapshot_{yr}"]+=int(valid[yr].sum())
    common=valid[2000]&valid[2005]&valid[2010]
    store["triple_complete_before_cut"]+=int(common.sum())
    if common.any():
        for yr in YEARS:
            store[f"triple_age_sum_{yr}"]+=float(ages[yr][common].sum(dtype="float64"))
            store[f"triple_volume_sum_{yr}"]+=float(vol[yr][common].sum(dtype="float64"))
    for early,later in PAIRS:
        name=f"{early}_{later}"
        paired=valid[early]&valid[later]
        n=int(paired.sum())
        store[f"pair_{name}_cells"]+=n
        if not n:continue
        ae=ages[early][paired];al=ages[later][paired]
        ve=vol[early][paired];vl=vol[later][paired]
        elapsed=later-early
        age_err=al-ae-elapsed
        vol_delta=vl-ve
        store[f"pair_{name}_age_departure_sum"]+=float(age_err.sum(dtype="float64"))
        store[f"pair_{name}_age_abs_departure_sum"]+=float(np.abs(age_err).sum(dtype="float64"))
        store[f"pair_{name}_age_departure_sq_sum"]+=float(np.square(age_err).sum(dtype="float64"))
        store[f"pair_{name}_age_later_younger"]+=int((al<ae).sum())
        store[f"pair_{name}_age_within_5_of_elapsed"]+=int((np.abs(age_err)<=5).sum())
        store[f"pair_{name}_volume_early_sum"]+=float(ve.sum(dtype="float64"))
        store[f"pair_{name}_volume_later_sum"]+=float(vl.sum(dtype="float64"))
        store[f"pair_{name}_volume_later_lower"]+=int((vl<ve).sum())
        store[f"pair_{name}_volume_equal"]+=int((vl==ve).sum())
        store[f"pair_{name}_age_vs_vol_delta_xy_sum"]+=float((age_err*vol_delta).sum(dtype="float64"))

def finish(store):
    out=dict(store)
    for yr in YEARS:
        n=int(store["triple_complete_before_cut"])
        out[f"triple_mean_age_{yr}"]=store[f"triple_age_sum_{yr}"]/n if n else None
        out[f"triple_mean_volume_{yr}"]=store[f"triple_volume_sum_{yr}"]/n if n else None
    for early,later in PAIRS:
        k=f"pair_{early}_{later}";n=int(store[f"{k}_cells"])
        out[f"{k}_mean_age_departure_from_elapsed"]=store[f"{k}_age_departure_sum"]/n if n else None
        out[f"{k}_mae_age_departure_from_elapsed"]=store[f"{k}_age_abs_departure_sum"]/n if n else None
        out[f"{k}_rmse_age_departure_from_elapsed"]=(store[f"{k}_age_departure_sq_sum"]/n)**.5 if n else None
        out[f"{k}_fraction_age_younger_later"]=store[f"{k}_age_later_younger"]/n if n else None
        out[f"{k}_fraction_age_within_5_years_expected"]=store[f"{k}_age_within_5_of_elapsed"]/n if n else None
        out[f"{k}_fraction_volume_lower_later"]=store[f"{k}_volume_later_lower"]/n if n else None
        earlysum=store[f"{k}_volume_early_sum"]
        out[f"{k}_source_product_volume_ratio"]=store[f"{k}_volume_later_sum"]/earlysum if earlysum else None
    return out

def main():
    parser=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018",
        "age2000","age2005","age2010","volume2000","volume2005","volume2010",
        "prior270","workdir","output"):
        parser.add_argument("--"+arg.replace("_","-"),required=True,type=Path)
    p=parser.parse_args()
    prior=json.loads(p.prior270.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS":
        raise ValueError("Source cohort PR270 not verified")
    p.workdir.mkdir(parents=True,exist_ok=True)
    stats=defaultdict(Counter)
    blocks=defaultdict(Counter)
    totals=Counter()
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(p.timeline))
        native=st.enter_context(rasterio.open(p.nmd))
        check_coordinate_system(target,25,"dated harvest grid")
        check_coordinate_system(native,10,"NMD original")
        if (target.count!=4 or target.tags().get("YEAR_ZERO")!="2003"
           or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)"):
            raise ValueError("Harvest provenance not from real dated Avvdatum")
        make_indicators(native,p.workdir/"nmd_native_297.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(p.workdir/"nmd_native_297.tif"))
        make_water_indicators_263(native,indicator,p.workdir/"nmd_water_native_297.tif")
        nativewater=st.enter_context(rasterio.open(p.workdir/"nmd_water_native_297.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        bio={}
        for anchor,size in ((2015,12.5),(2018,10)):
            src=st.enter_context(rasterio.open(getattr(p,"biomass"+str(anchor))))
            check_coordinate_system(src,size,f"biomass source {anchor}")
            if src.nodata is None or src.count!=1:
                raise ValueError("Invalid source biomass bands")
            bio[anchor]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,
                nodata=-9999,resampling=Resampling.average,dtype="float32"))
        sources={}
        for year in YEARS:
            age=st.enter_context(rasterio.open(getattr(p,"age"+str(year))))
            vol=st.enter_context(rasterio.open(getattr(p,"volume"+str(year))))
            for src,label in ((age,"AGE"),(vol,"TOTALVOL")):
                if (not matches_expected_crs(src.crs,3021) or src.count!=1 or src.nodata is None
                   or any(abs(z-25)>.05 for z in src.res)):
                    raise ValueError(f"{label} {year} must be native EPSG:3021 25m")
            sources[year]=(
               st.enter_context(WarpedVRT(age,crs=target.crs,transform=target.transform,
                   width=target.width,height=target.height,src_nodata=age.nodata,
                   nodata=-9999,resampling=Resampling.nearest,dtype="float32")),
               st.enter_context(WarpedVRT(vol,crs=target.crs,transform=target.transform,
                   width=target.width,height=target.height,src_nodata=vol.nodata,
                   nodata=-9999,resampling=Resampling.average,dtype="float32")))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                &(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            totals["strict"]+=int(strict.sum())
            if not strict.any():continue
            bits=target.read(1,window=window)
            undated=target.read(2,window=window)!=0
            if np.any((bits[strict]>>np.uint32(16))!=0):
                raise ValueError("Unexpected cut-year outside timeline range")
            # Match PR270's target END 2003. 2003 harvests are NOT later cut.
            first=np.full(bits.shape,9999,dtype="int16")
            for year in range(CUTOFF+1,2019):
                first=np.where((((bits>>np.uint32(year-CUTOFF))&1)!=0)&(first==9999),year,first)
            agevals={};volvals={}
            for yr,(age,vol) in sources.items():
                agevals[yr]=np.ma.asarray(age.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
                volvals[yr]=np.ma.asarray(vol.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            rr,cc=np.indices(bits.shape)
            eb=np.floor((target.transform.c+(window.col_off+cc+.5)*25)/20000).astype("int32")
            nb=np.floor((target.transform.f-(window.row_off+rr+.5)*25)/20000).astype("int32")
            for anchor,vrt in bio.items():
                vals=np.ma.asarray(vrt.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
                valid=strict&np.isfinite(vals)&(vals>=0)
                totals[f"anchor_valid_{anchor}"]+=int(valid.sum())
                cut=valid&~undated&(first>2003)&(first<=anchor)
                totals[f"cut_{anchor}"]+=int(cut.sum())
                if not cut.any():continue
                for cutyr in range(2004,anchor+1):
                    subset=cut&(first==cutyr)
                    if not subset.any():continue
                    key=(anchor,period(cutyr))
                    update(stats[key],subset,agevals,volvals,cutyr)
                    for bx,by in np.unique(np.column_stack((eb[subset],nb[subset])),axis=0):
                        local=subset&(eb==bx)&(nb==by)
                        update(blocks[(anchor,period(cutyr),int(bx),int(by))],
                               local,agevals,volvals,cutyr)
    if totals["strict"]!=1425058 or totals["strict"]!=prior["full_strict_NMD2018_forest_cells"]:
        raise ValueError("Changed forest cohort")
    for anchor in ANCHORS:
        sample=next(z for z in prior["annual"] if z["anchor"]==anchor and z["target_year"]==2003)
        if totals[f"anchor_valid_{anchor}"]!=sample["anchor_valid"] or totals[f"cut_{anchor}"]!=sample["registered_cut_between"]:
            raise ValueError("Changed real registered-cut population")
        if sum(v["cut_cells"] for (y,_),v in stats.items() if y==anchor)!=totals[f"cut_{anchor}"]:
            raise ValueError("Missing or repeated cut cells")
    # Blocks are exact partitions of all reporting groups and shared cells.
    for (anchor,periodname),v in stats.items():
        local=[b for (y,g,_,_),b in blocks.items() if y==anchor and g==periodname]
        for k,value in v.items():
            total=sum(x[k] for x in local)
            if isinstance(value,int):
                if total!=value:raise ValueError(f"20 km block count mismatch: {anchor} {periodname} {k}")
            elif not np.isclose(total,value,rtol=1e-10,atol=.01):
                raise ValueError(f"20 km block sum mismatch: {anchor} {periodname} {k}")
    focus=stats[(2018,"2016_2018")]
    nfocus=focus["triple_complete_before_cut"]
    if nfocus<=0:raise ValueError("No complete real 2016-2018 age-volume matched cohort")
    out={
      "status":"DATE_SAFE_SAME_CELL_AGE_VOLUME_2000_2005_2010_REAL_CUT_COHORT_297_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "age_native_crs":"EPSG:3021","volume_native_crs":"EPSG:3021",
      "full_source_raster_grids_warped_to_analysis_crs":True,
      "analysis_biomass_anchors":[2015,2018],
      "real_2004_to_2018_harvest_from_Avvdatum":True,
      "harvest_2000_2002_status":"UNKNOWN",
      "same_cells_for_age_and_volume_pairs":True,
      "for_each_pair_both_source_years_strictly_precede_registered_cut":True,
      "historic_age_products_are_model_estimates_not_field_truth":True,
      "historical_volume_is_control_not_extra_biomass_anchor":True,
      "observed_biological_growth_estimated":False,
      "unregistered_events_and_multiple_harvests_ruled_out":False,
      "field_validated_age_at_actual_harvest":False,
      "numeric_reported_mean_differences_are_measured_age_increments":False,
      "strict_NMD2018_forest_cells":totals["strict"],
      "recorded_cut_cells_by_anchor":{str(a):totals[f"cut_{a}"] for a in ANCHORS},
      "group_results":[{"anchor":a,"cut_period":g,**finish(stats[(a,g)])}
         for a in ANCHORS for g in ("2004_2009","2010_2015","2016_2018")],
      "geographic_20km_blocks":[{"anchor":a,"cut_period":g,"east_block":e,"north_block":n,
          **finish(v)} for (a,g,e,n),v in sorted(blocks.items())],
      "focus_2016_2018":{
        "registered_cut_cells":focus["cut_cells"],
        "same_cell_triple_age_and_volume":nfocus,
        "fraction_complete":nfocus/focus["cut_cells"] if focus["cut_cells"] else None,
        "age_2000_mean":focus["triple_age_sum_2000"]/nfocus,
        "age_2005_mean":focus["triple_age_sum_2005"]/nfocus,
        "age_2010_mean":focus["triple_age_sum_2010"]/nfocus,
        "volume_2000_mean":focus["triple_volume_sum_2000"]/nfocus,
        "volume_2005_mean":focus["triple_volume_sum_2005"]/nfocus,
        "volume_2010_mean":focus["triple_volume_sum_2010"]/nfocus,
        "age_2005_2010_mae_departure_from_elapsed":
           focus["pair_2005_2010_age_abs_departure_sum"]/focus["pair_2005_2010_cells"] if focus["pair_2005_2010_cells"] else None,
        "volume_2005_2010_source_ratio":
           focus["pair_2005_2010_volume_later_sum"]/focus["pair_2005_2010_volume_early_sum"] if focus["pair_2005_2010_volume_early_sum"] else None
      },
      "decision":"Compare all three model-product ages and volumes on exactly the same preharvest 2016-2018 cells, report 20km block variation and 2005-2010 product breaks. Do not select V4 from unvalidated product changes, nor treat uncut-cohort regression as field truth."
    }
    p.output.parent.mkdir(parents=True,exist_ok=True)
    p.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_SAME_CELLS_HISTORICAL_AGE_AND_VOLUME_297",out["focus_2016_2018"])
    print("PASS_CUT_COHORT_CLOSURE_297",out["recorded_cut_cells_by_anchor"])

if __name__=="__main__":
    main()
