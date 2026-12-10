#!/usr/bin/env python3
"""PR272: historical SLU age 2000/2005/2010 on full #270/#271 forest and harvest cohorts.

Original ages are EPSG:3021/25m, fully warped to EPSG:3006/25m nearest
neighbour, NOT just transformed bounds. No 2025 selection, growth fit or 2000
harvest assumption. Age series are different remote model products.
"""
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_full_city_historical_harvest_270 import (FOREST_MIN,KNOWN_MIN,WATER_MAX,
    classify,check_coordinate_system)
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263

AGES=(2000,2005,2010)
ANCHORS=(2015,2018)
PAIRS=((2000,2005,5),(2005,2010,5),(2000,2010,10))

def age_good(value):
    return np.isfinite(value)&(value>0)&(value<300)

def update(bucket,ages,valid,eligible):
    bucket["eligible_anchor_cells"]+=int(eligible.sum())
    good={yr:eligible&valid[yr] for yr in AGES}
    for yr in AGES:
        bucket["age_"+str(yr)+"_valid"]+=int(good[yr].sum())
    bucket["all_three_age_valid"]+=int(np.sum(good[2000]&good[2005]&good[2010]))
    for yr1,yr2,years in PAIRS:
        pair=good[yr1]&good[yr2]
        n=int(pair.sum())
        k=f"age_{yr1}_{yr2}"
        bucket[k+"_pairs"]+=n
        if n:
            delta=ages[yr2][pair]-ages[yr1][pair]-years
            bucket[k+"_departure_sum"]+=float(delta.sum(dtype="float64"))
            bucket[k+"_absolute_departure_sum"]+=float(np.abs(delta).sum(dtype="float64"))
            bucket[k+"_departure_sq_sum"]+=float(np.square(delta).sum(dtype="float64"))
            bucket[k+"_later_age_lower"]+=int((ages[yr2][pair]<ages[yr1][pair]).sum())
            bucket[k+"_within_10"]+=int((np.abs(delta)<=10).sum())

def main():
    p=argparse.ArgumentParser()
    for name in ("timeline","nmd","biomass2015","biomass2018",
                 "age2000","age2005","age2010","prior270","workdir","output"):
        p.add_argument("--"+name.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    prior=json.loads(a.prior270.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS":
        raise ValueError("Verified PR270 same-population cohort required")
    a.workdir.mkdir(parents=True,exist_ok=True)
    stats=defaultdict(Counter)
    blocks=defaultdict(Counter)
    global_count=Counter()
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        nmd=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(target,25,"2003-2018 year-bit timeline")
        check_coordinate_system(nmd,10,"NMD2018 native")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003":
            raise ValueError("Harvest provenance mismatch")
        make_indicators(nmd,a.workdir/"nmd_native_272.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_272.tif"))
        make_water_indicators_263(nmd,indicator,a.workdir/"nmd_water_native_272.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"nmd_water_native_272.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        product={}
        for year,path,size in ((2015,a.biomass2015,12.5),(2018,a.biomass2018,10)):
            src=st.enter_context(rasterio.open(path))
            check_coordinate_system(src,size,str(year)+" anchor")
            if src.nodata is None:raise ValueError("Missing biomass source NoData")
            product[year]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32"))
        agesrc={}
        for year in AGES:
            src=st.enter_context(rasterio.open(getattr(a,"age"+str(year))))
            if not matches_expected_crs(src.crs,3021) or any(abs(z-25)>.01 for z in src.res) or src.count!=1 or src.nodata is None:
                raise ValueError(f"Original age {year} must be EPSG:3021/25m and specify NoData")
            agesrc[year]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,
                nodata=-9999,resampling=Resampling.nearest,dtype="float32"))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                    &(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            if not strict.any():continue
            rr,cc=np.nonzero(strict)
            n=len(rr)
            global_count["strict"]+=n
            bits=target.read(1,window=window)[rr,cc]
            undated=target.read(2,window=window)[rr,cc]
            if np.any((bits>>np.uint32(16))!=0):raise ValueError("Harvest year bits exceed 2003-2018")
            e=target.transform.c+(window.col_off+cc+.5)*25
            north=target.transform.f-(window.row_off+rr+.5)*25
            eastblock=np.floor(e/20000).astype(int);northblock=np.floor(north/20000).astype(int)
            valid_anchor={}
            for year,vrt in product.items():
                vals=np.ma.asarray(vrt.read(1,window=window,masked=True),dtype="float64").filled(np.nan)[rr,cc]
                valid_anchor[year]=np.isfinite(vals)&(vals>=0)
                global_count["anchor_"+str(year)] += int(valid_anchor[year].sum())
            ages={}
            valid_ages={}
            for year,vrt in agesrc.items():
                vals=np.ma.asarray(vrt.read(1,window=window,masked=True),dtype="float64").filled(np.nan)[rr,cc]
                ages[year]=vals
                valid_ages[year]=age_good(vals)
            # Fixed 2003 target year ensures NO harvest after 2003 through each anchor.
            # Age2000 predates register start. We do not infer no 2000-02 harvest.
            for anchor in ANCHORS:
                unknown,cut,clean=classify(valid_anchor[anchor],bits,undated,2003,anchor)
                if anchor==2015:global_count["anchor2015_clean"]+=int(clean.sum())
                else:global_count["anchor2018_clean"]+=int(clean.sum())
                update(stats[(anchor,"clean_after_2003")],ages,valid_ages,clean)
                update(stats[(anchor,"recorded_cut_after_2003")],ages,valid_ages,cut)
                update(stats[(anchor,"undated_polygon")],ages,valid_ages,unknown)
                for x,y in np.unique(np.column_stack((eastblock,northblock)),axis=0):
                    q=(eastblock==x)&(northblock==y)
                    update(blocks[(anchor,"clean_after_2003",int(x),int(y))],ages,valid_ages,clean&q)
    if global_count["strict"]!=prior["full_strict_NMD2018_forest_cells"]:
        raise ValueError("Original full strict forest cohort changed")
    for anchor in ANCHORS:
        if global_count["anchor_"+str(anchor)]!=prior["valid_original_"+str(anchor)+"_cells"]:
            raise ValueError("Original anchored 2015/2018 product coverage changed")
        row=next(z for z in prior["annual"] if z["anchor"]==anchor and z["target_year"]==2003)
        for group,source in (("clean_after_2003","no_registered_intervening_cut"),
                             ("recorded_cut_after_2003","registered_cut_between"),
                             ("undated_polygon","undated_unknown")):
            if stats[(anchor,group)]["eligible_anchor_cells"]!=row[source]:
                raise ValueError("Exact PR270 2003 harvest partition mismatch "+group)
        clean=stats[(anchor,"clean_after_2003")]
        for k in clean:
            if k.endswith("_departure_sum") or k.endswith("_absolute_departure_sum") or k.endswith("_departure_sq_sum"):
                if not np.isclose(sum(b[k] for (ay,group,x,y),b in blocks.items() if ay==anchor and group=="clean_after_2003"),
                                  clean[k],rtol=1e-10,atol=1e-3):
                    raise ValueError("20km block age deviation mismatch "+k)
            else:
                if sum(b[k] for (ay,group,x,y),b in blocks.items() if ay==anchor and group=="clean_after_2003")!=clean[k]:
                    raise ValueError("20km block age cohort mismatch "+k)
    def report(bucket):
        v=dict(bucket)
        for a,b,elapsed in PAIRS:
            key=f"age_{a}_{b}"
            n=bucket[key+"_pairs"]
            v[key+"_mean_deviation_from_elapsed_years"]=bucket[key+"_departure_sum"]/n if n else None
            v[key+"_mae_from_elapsed_years"]=bucket[key+"_absolute_departure_sum"]/n if n else None
            v[key+"_rmse_from_elapsed_years"]=(bucket[key+"_departure_sq_sum"]/n)**.5 if n else None
        return v
    out={
      "status":"REAL_FULL_FOREST_2015_2018_ANCHOR_HISTORIC_AGE2000_2005_2010_COVERAGE_NOT_GROWTH_272",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "age_native_crs":"EPSG:3021","age_native_cell_m":25,
      "source_age_grids_fully_reprojected_to_actual_analysis_grid":True,
      "age_resampling":"nearest",
      "forest_cohort":"strict NMD2018 10m native forest/land mask area-averaged on 25m EPSG3006 grid",
      "historical_harvest_years_verified":"2003-2018 only",
      "2000_2002_harvest_registration_unknown":True,
      "2010_reference_biomass_used":False,
      "2025_data_used":False,
      "age_products_are_model_estimates_not_observed_growth":True,
      "biomass_components_comparable_verified":False,
      "physical_historical_growth_model_approved":False,
      "strict_forest_cells":global_count["strict"],
      "by_anchor_and_harvest_cohort":[{"anchor":k[0],"group":k[1],**report(v)}
                                       for k,v in sorted(stats.items())],
      "geographic_20km_blocks":[{"anchor":k[0],"group":k[1],"east_block":k[2],"north_block":k[3],**report(v)}
                                  for k,v in sorted(blocks.items())],
      "decision":"Use actual age coverage and pair inconsistency diagnostics before fitting age-dependent backward growth function; do not treat product-age changes as observed increment."
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_FULL_CITY_2000_2005_2010_AGE_ANCHOR_272",
          out["strict_forest_cells"],len(out["geographic_20km_blocks"]))

def synthetic_test():
    assert age_good(np.array([2.,299.,0.,300.,np.nan])).tolist()==[True,True,False,False,False]
    ages={2000:np.array([20.,30.,np.nan]),2005:np.array([25.,10.,15.]),2010:np.array([30.,20.,20.])}
    valid={k:age_good(v) for k,v in ages.items()}
    c=Counter();update(c,ages,valid,np.array([True,True,True]))
    assert c["eligible_anchor_cells"]==3 and c["all_three_age_valid"]==2
    assert c["age_2000_2005_pairs"]==2 and c["age_2000_2005_later_age_lower"]==1
    print("PASS_SYNTHETIC_272_HISTORICAL_AGES_AND_BLOCK_STATS")

if __name__=="__main__":
    synthetic_test()
    main()
