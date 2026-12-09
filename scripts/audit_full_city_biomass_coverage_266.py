#!/usr/bin/env python3
"""PR266: biomass product coverage on full strict 2018 NMD forest population.

No modeled future age, no 2025 scan index, no stride. Real 10m NMD masks
classified before full grid reprojection to EPSG:3006 25m. Comparisons among
different product generations are NOT observed growth or valid annual rates.
"""
from collections import Counter,defaultdict
import argparse,contextlib,json,math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_full_city_forest_coast_265 import (marine_distances,zone_for_grid,
    check_coordinate_system,COAST_LABELS,FOREST_MIN,KNOWN_MIN,WATER_MAX)
from audit_real_marine_distance_261 import MarineCoast261
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from fetch_and_compare_biomass_native import matches_expected_crs

KEYS=("2015","2018","2025")
def new_counter():
    return Counter()

def fill_group(group,valid,vals,old,new,undated):
    n=len(old)
    if len(new)!=n or len(undated)!=n or any(len(vals[y])!=n for y in KEYS):
        raise ValueError("Group mask and already-sliced source arrays do not match")
    group["strict"]+=n
    group["no_recorded_events"]+=int(np.sum((old==0)&(new==0)&(undated==0)))
    finite={}
    for y in KEYS:
        v=vals[y]
        m=np.isfinite(v)&(v>=0)
        finite[y]=m
        group["valid_"+y]+=int(m.sum())
        group["sum_"+y]+=float(np.sum(v[m],dtype="float64"))
    for left,right in (("2015","2018"),("2018","2025"),("2015","2025")):
        m=finite[left]&finite[right]
        tag=left+"_"+right
        group["paired_"+tag]+=int(m.sum())
        group["paired_diff_sum_"+tag]+=float(np.sum(vals[right][m]-vals[left][m],dtype="float64"))
    all3=finite["2015"]&finite["2018"]&finite["2025"]
    group["all_three_valid"]+=int(all3.sum())
    # No-event subset explicitly excludes undated recorded harvest.
    eligible=all3&(old==0)&(new==0)&(undated==0)
    group["all_three_no_recorded_events"]+=int(eligible.sum())
    for y in KEYS:
        group["all_three_no_events_sum_"+y]+=float(np.sum(vals[y][eligible],dtype="float64"))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--timeline",type=Path,required=True)
    parser.add_argument("--nmd",type=Path,required=True)
    parser.add_argument("--post2018-events",type=Path,required=True)
    parser.add_argument("--biomass2015",type=Path,required=True)
    parser.add_argument("--biomass2018",type=Path,required=True)
    parser.add_argument("--biomass2025",type=Path,required=True)
    parser.add_argument("--marine-coast",type=Path,required=True)
    parser.add_argument("--prior-265",type=Path,required=True)
    parser.add_argument("--workdir",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    prior=json.loads(a.prior_265.read_text(encoding="utf-8"))
    if prior.get("status")!="REAL_FULL_25M_LULEA_GRID_STRICT_NMD_FOREST_COVERAGE_NOT_GROWTH":
        raise ValueError("Original real #265 prerequisite missing")
    a.workdir.mkdir(parents=True,exist_ok=True)
    bins=defaultdict(new_counter)
    ns=defaultdict(new_counter)
    blocks=defaultdict(new_counter)
    all_group=Counter()
    coast=MarineCoast261(a.marine_coast)
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        recent=st.enter_context(rasterio.open(a.post2018_events))
        check_coordinate_system(target,25,"2003-2018 original timeline")
        check_coordinate_system(native,10,"NMD2018 native")
        check_coordinate_system(recent,25,"2019-2025 events")
        if (target.width,target.height,target.transform)!=(recent.width,recent.height,recent.transform):
            raise ValueError("Registered 2019-2025 event grid does not match target")
        make_indicators(native,a.workdir/"nmd_native_266.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_266.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"water_native_266.tif")
        water_native=st.enter_context(rasterio.open(a.workdir/"water_native_266.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(water_native,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        sources={}
        for y,path,size in (("2015",a.biomass2015,12.5),("2018",a.biomass2018,10),("2025",a.biomass2025,10)):
            src=st.enter_context(rasterio.open(path))
            check_coordinate_system(src,size,y+" biomass")
            if src.count!=1 or src.nodata is None:
                raise ValueError("Biomass product must have original nodata and 1 band")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected biomass product scaling")
            sources[y]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,
                nodata=-9999,resampling=Resampling.average,dtype="float32"))
        shoreline_affine,shoreline_dist=marine_distances(coast,target.bounds)
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not np.any(area):continue
            fractions=forest.read([1,4],window=window)
            waterfr=water.read([1,2],window=window)
            strict=(area&(fractions[0]>=FOREST_MIN)&(fractions[1]>=KNOWN_MIN)
                    &(waterfr[0]<=WATER_MAX)&(waterfr[1]<=WATER_MAX))
            if not np.any(strict):continue
            rr,cc,e,n,zones=zone_for_grid(shoreline_affine,shoreline_dist,target.transform,window,strict)
            vals={y:np.ma.asarray(view.read(1,window=window,masked=True),dtype="float64").filled(np.nan)[rr,cc]
                  for y,view in sources.items()}
            old=target.read(1,window=window)[rr,cc]
            new=recent.read(1,window=window)[rr,cc]
            undated=target.read(2,window=window)[rr,cc]
            fill_group(all_group,np.ones(len(rr),dtype=bool),vals,old,new,undated)
            east=np.floor(e/20000).astype(int)
            north=np.floor(n/20000).astype(int)
            halves=(n>=7300000)
            for k,label in enumerate(COAST_LABELS):
                m=(zones==k)
                if not np.any(m):continue
                fill_group(bins[label],m, {y:v[m] for y,v in vals.items()},old[m],new[m],undated[m])
                for north_half in (False,True):
                    q=m&(halves==north_half)
                    if not np.any(q):continue
                    fill_group(ns[(label,"north" if north_half else "south")],q,
                               {y:v[q] for y,v in vals.items()},old[q],new[q],undated[q])
                pair=np.unique(np.column_stack((east[m],north[m])),axis=0)
                for en in pair:
                    q=m&(east==en[0])&(north==en[1])
                    label_key=(int(en[0]),int(en[1]),label)
                    fill_group(blocks[label_key],q,{y:v[q] for y,v in vals.items()},
                               old[q],new[q],undated[q])
    def serialize(group):
        n=group["strict"]
        d={"strict_forest_cells":n,"no_recorded_events":group["no_recorded_events"],
           "all_three_valid":group["all_three_valid"],
           "all_three_no_recorded_events":group["all_three_no_recorded_events"],
           "individual_product_valid_counts":{y:group["valid_"+y] for y in KEYS},
           "individual_product_valid_share":{y:group["valid_"+y]/n if n else None for y in KEYS},
           "individual_product_means_on_valid_cells_tonTSha":{
             y:group["sum_"+y]/group["valid_"+y] if group["valid_"+y] else None for y in KEYS},
           "all_three_no_event_same_cell_product_means_tonTSha":{
             y:group["all_three_no_events_sum_"+y]/group["all_three_no_recorded_events"]
                 if group["all_three_no_recorded_events"] else None for y in KEYS}}
        d["paired_product_contrasts"]={}
        for left,right in (("2015","2018"),("2018","2025"),("2015","2025")):
            key=left+"_"+right
            c=group["paired_"+key]
            d["paired_product_contrasts"][key]={
               "paired_cells":c,"mean_product_difference_tonTSha":group["paired_diff_sum_"+key]/c if c else None}
        return d
    expected={z["zone"]:z for z in prior["zones"]}
    if all_group["strict"]!=prior["strict_NMD2018_forest_cells"]:
        raise ValueError(f"PR265 strict mask mismatch: {all_group['strict']} vs {prior['strict_NMD2018_forest_cells']}")
    if all_group["no_recorded_events"]!=prior["strict_forest_no_registered_2003_2025_events"]:
        raise ValueError("PR265 no-event mask mismatch")
    for label in COAST_LABELS:
        if bins[label]["strict"]!=expected[label]["strict_forest_cells"]:
            raise ValueError("Full grid coast zone numbers no longer match PR265 "+label)
        if bins[label]["no_recorded_events"]!=expected[label]["strict_no_registered_events"]:
            raise ValueError("No-event coastal zone counts no longer match PR265 "+label)
    if sum(g["strict"] for g in ns.values())!=all_group["strict"]:
        raise ValueError("North-south strict forest closure mismatch")
    if sum(g["strict"] for g in blocks.values())!=all_group["strict"]:
        raise ValueError("20km block strict forest closure mismatch")
    for y in KEYS:
        if sum(g["valid_"+y] for g in bins.values())!=all_group["valid_"+y]:
            raise ValueError("Product coverage does not close "+y)
    output={
      "status":"REAL_FULL_CITY_2015_2018_2025_BIOMASS_PRODUCT_COVERAGE_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "original_biomass_source_cell_m":{"2015":12.5,"2018":10,"2025":10},
      "nmd_original_cell_m":10,
      "same_full_city_NMD_strict_land_population_as_265":True,
      "no_stride_and_no_2025_age_or_scan_date_filter":True,
      "all_grid_coast_distance_is_100m_approximation":True,
      "all_city":serialize(all_group),
      "zones":[{"zone":k,**serialize(bins[k])} for k in COAST_LABELS],
      "north_south":[{"zone":k[0],"half":k[1],**serialize(v)} for k,v in sorted(ns.items())],
      "geographic_20km_blocks":[{"east_block":k[0],"north_block":k[1],"zone":k[2],**serialize(v)}
                 for k,v in sorted(blocks.items())],
      "all_three_product_means_reflect_model_generation_not_measured_growth":True,
      "no_registered_harvest_does_not_prove_undisturbed":True,
      "NMD2018_strict_land_not_verified_at_2015_or_2025":True,
      "source_biomass_component_and_time_equivalence_not_verified":True,
      "no_2025_model_age_used_as_predictor":True,
      "model_selection_or_physical_biomass_v2_approved":False,
      "next_step":"Assess common-support geography and sample representativeness before block-validated contrasts"
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_FULL_CITY_THREE_PRODUCT_COVERAGE_266",all_group["strict"],
          "valid",*[all_group["valid_"+y] for y in KEYS])

def synthetic_test_266():
    q=Counter()
    valid=np.ones(5,dtype=bool)
    vals={"2015":np.array([10.,20.,30.,np.nan,50.]),
          "2018":np.array([11.,22.,33.,44.,55.]),
          "2025":np.array([12.,24.,np.nan,48.,60.])}
    old=np.array([0,0,0,1,0])
    new=np.array([0,0,0,0,1])
    undated=np.array([0,0,0,0,0])
    fill_group(q,valid,vals,old,new,undated)
    assert q["strict"]==5
    assert q["valid_2015"]==4 and q["valid_2018"]==5 and q["valid_2025"]==4
    assert q["all_three_valid"]==3
    assert q["all_three_no_recorded_events"]==2
    assert q["paired_2015_2018"]==4
    assert q["paired_2018_2025"]==4
    assert q["paired_2015_2025"]==3
    assert q["no_recorded_events"]==3
    # Regression: a subgroup is already sliced from a larger full-grid window.
    # The length of its original boolean selection mask must NOT be counted.
    subgroup=np.array([True,False,True,False,False])
    selected={year:values[subgroup] for year,values in vals.items()}
    coastal=Counter()
    fill_group(coastal,subgroup,selected,old[subgroup],new[subgroup],undated[subgroup])
    assert coastal["strict"]==2,coastal
    assert coastal["all_three_valid"]==1,coastal
    assert coastal["valid_2015"]==2 and coastal["valid_2018"]==2
    assert coastal["valid_2025"]==1,coastal
    assert coastal["no_recorded_events"]==2,coastal
    assert coastal["paired_2018_2025"]==1,coastal
    print("PASS_SYNTHETIC_266_COMMON_CELLS_NODATA_HARVEST_AND_ZONE_CLOSURE")

if __name__=="__main__":
    synthetic_test_266()
    main()

