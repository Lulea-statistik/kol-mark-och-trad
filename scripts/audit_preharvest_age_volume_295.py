#!/usr/bin/env python3
"""#295: Date-valid historic age and wood-volume on actual registered-cut cells.

For each post-2003 cut cell, choose most recent SLU 2000/2005/2010 AGE product strictly
BEFORE first recorded harvest year. Volume is read from the SAME product year.
The products are model estimates, not ground-truth, and their ages should not
be mistaken for contemporary 2015 ages. Original grids EPSG3021/25m are
fully warped by VRT to the EPSG3006/25m event and forest analysis grid.
"""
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
ANCHORS=(2015,2018)
CUT_YEAR_ZERO=2003
AGE_PRIORS=(65,80,100)

def age_good(x):
    return np.isfinite(x)&(x>0)&(x<300)

def main():
    p=argparse.ArgumentParser()
    for name in ("timeline","nmd","biomass2015","biomass2018",
                 "age2000","age2005","age2010",
                 "volume2000","volume2005","volume2010",
                 "prior270","workdir","output"):
        p.add_argument("--"+name.replace("_","-"),type=Path,required=True)
    opt=p.parse_args()
    prior=json.loads(opt.prior270.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS":
        raise ValueError("Verified full-city event cohort #270 required")
    opt.workdir.mkdir(parents=True,exist_ok=True)
    counted=defaultdict(Counter)
    geography=defaultdict(Counter)
    city=Counter()
    def update(store,mask,age,volume,cutyear,chosen):
        n=int(mask.sum())
        if not n:return
        store["recorded_cut_cells"]+=n
        store["valid_preharvest_age"]+=int((mask&np.isfinite(age)).sum())
        store["valid_same_year_volume"]+=int((mask&np.isfinite(volume)).sum())
        good=mask&np.isfinite(age)&np.isfinite(volume)
        store["both_age_volume"]+=int(good.sum())
        if good.any():
            a=age[good];v=volume[good]
            store["predicted_age_at_cut_sum"]+=float(a.sum(dtype="float64"))
            store["predicted_age_at_cut_sq_sum"]+=float(np.square(a).sum(dtype="float64"))
            store["source_volume_sum"]+=float(v.sum(dtype="float64"))
            store["age_below_65"]+=int((a<65).sum())
            store["age_65_to_79"]+=int(((a>=65)&(a<80)).sum())
            store["age_80_to_99"]+=int(((a>=80)&(a<100)).sum())
            store["age_100_or_more"]+=int((a>=100).sum())
            store["age_within_15_of_80"]+=int((np.abs(a-80)<=15).sum())
            for expected in AGE_PRIORS:
                store["sum_abs_error_"+str(expected)]+=float(np.abs(a-expected).sum(dtype="float64"))
                store["sum_squared_error_"+str(expected)]+=float(np.square(a-expected).sum(dtype="float64"))
        store["chosen_age_source_"+str(chosen)]+=n
        if chosen==2000:store["age_before_first_known_harvest_registration"]+=n
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(opt.timeline))
        native=st.enter_context(rasterio.open(opt.nmd))
        check_coordinate_system(target,25,"2003-2018 dated harvest grid")
        check_coordinate_system(native,10,"native NMD2018")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003" or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Official harvest-date raster metadata mismatch")
        make_indicators(native,opt.workdir/"nmd_native_295.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(opt.workdir/"nmd_native_295.tif"))
        make_water_indicators_263(native,indicator,opt.workdir/"nmd_water_native_295.tif")
        nativewater=st.enter_context(rasterio.open(opt.workdir/"nmd_water_native_295.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        biomass={}
        for year,size in ((2015,12.5),(2018,10)):
            src=st.enter_context(rasterio.open(getattr(opt,"biomass"+str(year))))
            check_coordinate_system(src,size,f"biomass {year}")
            if src.nodata is None:raise ValueError("Missing biomass nodata")
            biomass[year]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32"))
        historic={}
        for year in YEARS:
            age=st.enter_context(rasterio.open(getattr(opt,"age"+str(year))))
            vol=st.enter_context(rasterio.open(getattr(opt,"volume"+str(year))))
            for src,name in ((age,"AGE"),(vol,"TOTALVOL")):
                if not matches_expected_crs(src.crs,3021) or src.count!=1 or src.nodata is None or any(abs(z-25)>.05 for z in src.res):
                    raise ValueError(f"{name} {year} source CRS or resolution mismatch")
            historic[year]=(
                st.enter_context(WarpedVRT(age,crs=target.crs,transform=target.transform,
                    width=target.width,height=target.height,src_nodata=age.nodata,
                    nodata=-9999,resampling=Resampling.nearest,dtype="float32")),
                st.enter_context(WarpedVRT(vol,crs=target.crs,transform=target.transform,
                    width=target.width,height=target.height,src_nodata=vol.nodata,
                    nodata=-9999,resampling=Resampling.average,dtype="float32")))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window);w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)&(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            city["strict"]+=int(strict.sum())
            if not strict.any():continue
            bits=target.read(1,window=window)
            undated=target.read(2,window=window)!=0
            if np.any((bits[strict]>>np.uint32(16))!=0):raise ValueError("Harvest bitmask out of permitted years")
            # First registered cut AFTER 2003, matching exactly PR270's end-of-2003 target.
            # Earlier 2003 events are not falsely counted as later cuts.
            first=np.full(bits.shape,9999,dtype="int16")
            for year in range(CUT_YEAR_ZERO+1,2019):
                first=np.where(((bits>>np.uint32(year-CUT_YEAR_ZERO))&1!=0)&(first==9999),year,first)
            agevals={};volvals={}
            for yr,(age,vol) in historic.items():
                ag=np.ma.asarray(age.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
                vo=np.ma.asarray(vol.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
                agevals[yr]=ag
                volvals[yr]=vo
            rr,cc=np.indices(bits.shape)
            east=np.floor((target.transform.c+(window.col_off+cc+.5)*25)/20000).astype("int32")
            north=np.floor((target.transform.f-(window.row_off+rr+.5)*25)/20000).astype("int32")
            for anchor in ANCHORS:
                bio=np.ma.asarray(biomass[anchor].read(1,window=window,masked=True),dtype="float64").filled(np.nan)
                relevant=strict&np.isfinite(bio)&(bio>=0)
                city["anchor_valid_"+str(anchor)]+=int(relevant.sum())
                # Target 2003 END, so only cut dates 2004..anchor count towards backcast.
                eligible=relevant&~undated&(first>2003)&(first<=anchor)
                city["cut_"+str(anchor)]+=int(eligible.sum())
                if not eligible.any():continue
                for cut in range(2004,anchor+1):
                    dated=eligible&(first==cut)
                    if not dated.any():continue
                    remain=dated.copy()
                    # Select nearest valid age strictly prior to cut. Age2000 may predate
                    # unobserved 2000-02 harvests: flag that caveat explicitly.
                    for srcyear in sorted(YEARS,reverse=True):
                        if srcyear>=cut:continue
                        usable=remain&age_good(agevals[srcyear])
                        if not usable.any():continue
                        projected=agevals[srcyear]+(cut-srcyear)
                        # Volume may be missing even when an age source is valid;
                        # do not change age source just to complete volume.
                        v=volvals[srcyear]
                        volume=np.where(np.isfinite(v)&(v>=0),v,np.nan)
                        counts=cut
                        update(counted[(anchor,cut)],usable,projected,volume,cut,srcyear)
                        for bx,by in np.unique(np.column_stack((east[usable],north[usable])),axis=0):
                            region=usable&(east==bx)&(north==by)
                            update(geography[(anchor,int(bx),int(by))],region,projected,volume,cut,srcyear)
                        remain&=~usable
                    missing=int(remain.sum())
                    if missing:
                        counted[(anchor,cut)]["missing_preharvest_age"]+=missing
                        for bx,by in np.unique(np.column_stack((east[remain],north[remain])),axis=0):
                            geography[(anchor,int(bx),int(by))]["missing_preharvest_age"]+=int((remain&(east==bx)&(north==by)).sum())
    if city["strict"]!=prior["full_strict_NMD2018_forest_cells"]:raise ValueError("Strict forest does not match PR270")
    for anchor in ANCHORS:
        a=next(x for x in prior["annual"] if x["anchor"]==anchor and x["target_year"]==2003)
        if city["anchor_valid_"+str(anchor)]!=a["anchor_valid"] or city["cut_"+str(anchor)]!=a["registered_cut_between"]:
            raise ValueError("Event cohort mismatched #270: "+str(anchor))
        n=sum(v["recorded_cut_cells"]+v["missing_preharvest_age"] for (y,_),v in counted.items() if y==anchor)
        if n!=city["cut_"+str(anchor)]:raise ValueError("Cut year/age source partition failed")
    def report(key,v):
        o={"anchor":key[0],"cut_year":key[1],**dict(v)}
        n=v["both_age_volume"]
        o["mean_projected_age_for_paired_cells"]=v["predicted_age_at_cut_sum"]/n if n else None
        o["fraction_65_or_older_among_paired"]=1-v["age_below_65"]/n if n else None
        for expected in AGE_PRIORS:
            o["MAE_vs_"+str(expected)+"_years"]=v["sum_abs_error_"+str(expected)]/n if n else None
            o["RMSE_vs_"+str(expected)+"_years"]=(v["sum_squared_error_"+str(expected)]/n)**.5 if n else None
        return o
    totals={}
    for anchor in ANCHORS:
        full=Counter()
        for (year,_),v in counted.items():
            if year==anchor:full.update(v)
        aggregate=report((anchor,"2004_to_"+str(anchor)),full)
        aggregate["total_registered_cut_cells"]=city["cut_"+str(anchor)]
        aggregate["observed_2000_2005_2010_age_used_as_source_only_not_field_truth"]=True
        aggregate["age_inferred_from_2015_biomass"]=False
        totals[str(anchor)]=aggregate
    return_output={
      "status":"DATE_VALID_PREHARVEST_HISTORICAL_AGE_AND_VOLUME_295_PRODUCT_DIAGNOSTIC_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "age_native_crs":"EPSG:3021","volume_native_crs":"EPSG:3021",
      "full_raster_grid_reprojection_performed":True,
      "age_raster_years":[2000,2005,2010],
      "biomass_anchors":[2015,2018],
      "actual_harvest_date_field":"Avvdatum",
      "age_is_model_product_not_direct_field_measurement":True,
      "first_registered_cut_may_not_be_first_actual_cut":True,
      "harvest_2000_2002_not_complete":True,
      "multi_cut_or_thinning_severity_not_resolved":True,
      "age_2015_is_not_in_SLU2015":True,
      "volumes_are_source_indicators_not_biomass_anchors":True,
      "independent_validation_of_growth":False,
      "physical_historical_biomass_totals_calibrated":False,
      "strict_forest_cells":city["strict"],
      "by_anchor":totals,
      "cut_years":[report(k,v) for k,v in sorted(counted.items())],
      "geographic_20km_blocks":[{"anchor":k[0],"east_block":k[1],"north_block":k[2],**dict(v)}
                               for k,v in sorted(geography.items())],
      "decision":"Use pre-event historical product ages to evaluate 65/80/100-year priors and same-year wood volume. Do not select or calibrate biological harvest biomass solely from age products or assume 2015 age for cut stands."
    }
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(return_output,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_PRE_CUT_HISTORICAL_AGE_VOLUME_295",json.dumps({k:{"cut":v["total_registered_cut_cells"],"age_volume_paired":v["both_age_volume"],"mean_age":v["mean_projected_age_for_paired_cells"]} for k,v in totals.items()}))

if __name__=="__main__":
    main()
