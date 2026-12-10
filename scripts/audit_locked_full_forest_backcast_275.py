#!/usr/bin/env python3
"""PR275: strict locked 2003-2018 no-registered-harvest same-cell 2015/SGD2 2018 cohort.

Uses original 10m NMD indicators and genuine 2015/SGD2 model raster clips;
2003-2018 Avvdatum bitmask only. Never infers original stand on cut cells,
2025, unobserved harvest 2000-02, removed mass or calibrated growth.
"""
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
# Historical analysis needs no GSHHG/coast-distance or scipy dependency.
# Mirror PR265's exact verified strict NMD forest thresholds and raster CRS checks.
FOREST_MIN=.99
KNOWN_MIN=.99
WATER_MAX=.001

def check_coordinate_system(src,size,label):
    if (not matches_expected_crs(src.crs,3006)
            or any(abs(float(v)-size)>0.01 for v in src.res)):
        raise ValueError(f"{label} must use verified EPSG:3006 {size}m raster grid")
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from fetch_and_compare_biomass_native import matches_expected_crs

YEAR_ZERO=2003
YEARS=tuple(range(YEAR_ZERO,2019))
ANCHORS=(2015,2018)
HISTORY_MASK=(1<<16)-1

def classify(valid,cutbits,undated,target,anchor):
    if target>anchor:raise ValueError("Target cannot be after anchor")
    # 'Target year' means condition at END of that year. Events strictly after it
    # and through anchor determine whether the anchor can be backcast.
    mask=sum(1<<(yr-YEAR_ZERO) for yr in range(target+1,anchor+1))
    intervene=(cutbits&mask)!=0
    undated_mask=undated!=0
    unknown=valid&undated_mask
    blocked=valid&~undated_mask&intervene
    noevent=valid&~undated_mask&~intervene
    assert np.count_nonzero(unknown)+np.count_nonzero(blocked)+np.count_nonzero(noevent)==np.count_nonzero(valid)
    return unknown,blocked,noevent

def main():
    p=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018","prior270","assumptions235","workdir","output"):
        p.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    prior=json.loads(a.prior270.read_text(encoding="utf-8"))
    assumptions=json.loads(a.assumptions235.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS":
        raise ValueError("Verified original PR270 forest cohort required")
    if assumptions["status"]!="REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY":
        raise ValueError("Published PR235 assumption provenance required")
    rates=assumptions["result"]["assumed_relative_annual_net_growth_parameters"]
    a.workdir.mkdir(parents=True,exist_ok=True)
    blocks=defaultdict(Counter)
    count=Counter()
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(target,25,"2003-2018 recorded harvest")
        check_coordinate_system(native,10,"NMD2018 native")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003" or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Wrong Avvdatum source provenance or bands")
        make_indicators(native,a.workdir/"nmd_native_275.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_275.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"nmd_water_native_275.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"nmd_water_native_275.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        products={}
        for year,path,size in ((2015,a.biomass2015,12.5),(2018,a.biomass2018,10)):
            src=st.enter_context(rasterio.open(path))
            check_coordinate_system(src,size,str(year)+" original biomass")
            if src.nodata is None or src.count!=1 or src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Biomass product scale/nodata not verified")
            products[year]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,
                nodata=-9999,resampling=Resampling.average,dtype="float32"))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                &(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            n=int(strict.sum())
            count["full_strict"]+=n
            if not n:continue
            rr,cc=np.nonzero(strict)
            bits=target.read(1,window=window)[rr,cc]
            undated=target.read(2,window=window)[rr,cc]
            if np.any((bits>>np.uint32(16))!=0):raise ValueError("Unexpected harvest dates outside 2003-2018")
            values={}
            good={}
            for year,vrt in products.items():
                v=np.ma.asarray(vrt.read(1,window=window,masked=True),dtype="float64").filled(np.nan)[rr,cc]
                values[year]=v
                good[year]=np.isfinite(v)&(v>=0)
                count["valid_"+str(year)]+=int(good[year].sum())
            joint=good[2015]&good[2018]
            count["joint_valid"]+=int(joint.sum())
            count["joint_with_any_registered_2003_2018"]+=int(np.sum(joint&(bits!=0)))
            count["joint_with_undated"]+=int(np.sum(joint&(undated!=0)))
            locked=joint&(bits==0)&(undated==0)
            count["locked"]+=int(locked.sum())
            count["sum_2015"]+=float(values[2015][locked].sum(dtype="float64"))
            count["sum_2018"]+=float(values[2018][locked].sum(dtype="float64"))
            count["paired_raw_product_delta_sum"]+=float(
                (values[2018][locked]-values[2015][locked]).sum(dtype="float64"))
            eb=np.floor((target.transform.c+(window.col_off+cc+.5)*25)/20000).astype(int)
            nb=np.floor((target.transform.f-(window.row_off+rr+.5)*25)/20000).astype(int)
            for x,y in np.unique(np.column_stack((eb[locked],nb[locked])),axis=0):
                m=locked&(eb==x)&(nb==y)
                b=blocks[(int(x),int(y))]
                b["cells"]+=int(m.sum())
                b["sum2015"]+=float(values[2015][m].sum(dtype="float64"))
                b["sum2018"]+=float(values[2018][m].sum(dtype="float64"))
                b["paired_delta"]+=float((values[2018][m]-values[2015][m]).sum(dtype="float64"))
    if count["full_strict"]!=prior["full_strict_NMD2018_forest_cells"] or count["full_strict"]!=1425058:
        raise ValueError("Full forest grid differs from #270")
    for year in (2015,2018):
        if count["valid_"+str(year)]!=prior["valid_original_"+str(year)+"_cells"]:
            raise ValueError("Original product coverage differs from #270")
    if count["joint_valid"]!=prior["joint_valid_original_cells"]:
        raise ValueError("Original joint product validity changed")
    if not (0<count["locked"]<=count["joint_valid"]):
        raise ValueError("Locked cohort empty or invalid")
    for key,source in (("locked","cells"),("sum_2015","sum2015"),("sum_2018","sum2018"),
                       ("paired_raw_product_delta_sum","paired_delta")):
        total=sum(b[source] for b in blocks.values())
        if key=="locked":
            if total!=count[key]:raise ValueError("20km block count not closed")
        elif not np.isclose(total,count[key],rtol=1e-10,atol=1e-3):
            raise ValueError("20km block sum did not close: "+key)
    if not np.isclose(count["sum_2018"]-count["sum_2015"],
                      count["paired_raw_product_delta_sum"],rtol=1e-10,atol=1e-3):
        raise ValueError("Same-cell 2015/2018 difference not closed")
    annual=[]
    for anchor in (2015,2018):
        raw=count["sum_"+str(anchor)]
        for year in range(2003,anchor+1):
            dt=anchor-year
            scenarios={}
            for label,par in sorted(rates.items()):
                lo=min(float(par["pine"]),float(par["spruce"]))
                hi=max(float(par["pine"]),float(par["spruce"]))
                if not 0<=lo<=hi<.1:raise ValueError("Growth assumption outside permitted bounds")
                small=raw/(1+hi)**dt
                large=raw/(1+lo)**dt
                scenarios[label]={
                  "source_assumed_rate_min":lo,"source_assumed_rate_max":hi,
                  "lower_raw_product_sum":small,"upper_raw_product_sum":large,
                  "lower_raw_product_mean":small/count["locked"],
                  "upper_raw_product_mean":large/count["locked"],
                  "lower_index_anchor100":100*small/raw,
                  "upper_index_anchor100":100*large/raw}
            annual.append({"anchor":anchor,"year":year,
                           "locked_cells":count["locked"],
                           "fixed_area_ha":count["locked"]*.0625,
                           "same_source_anchor_sum_all_years":raw,
                           "scenarios":scenarios})
    for anchor in (2015,2018):
        rows=[x for x in annual if x["anchor"]==anchor]
        if len(set(r["locked_cells"] for r in rows))!=1:
            raise ValueError("Annual population is not locked")
        at=rows[-1]
        for scenario in at["scenarios"].values():
            if abs(scenario["lower_index_anchor100"]-100)>1e-8 or abs(scenario["upper_index_anchor100"]-100)>1e-8:
                raise ValueError("Source anchor index not fixed at 100")
    out={
      "status":"REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "strict_NMD2018_forest_cells":count["full_strict"],
      "joint_valid_biomass_product_cells":count["joint_valid"],
      "locked_2003_2018_no_registered_harvest_cells":count["locked"],
      "locked_area_ha":count["locked"]*.0625,
      "locked_cohort_definition":"strict NMD2018 forest; both model products valid; NO recorded Avvdatum 2003 through 2018; NO undated event polygons",
      "locked_2015_model_product_raw_sum":count["sum_2015"],
      "locked_2018_model_product_raw_sum":count["sum_2018"],
      "locked_2015_model_product_raw_mean":count["sum_2015"]/count["locked"],
      "locked_2018_model_product_raw_mean":count["sum_2018"]/count["locked"],
      "same_cells_2018_minus_2015_raw_product_sum_not_growth":count["paired_raw_product_delta_sum"],
      "same_cells_2018_minus_2015_raw_product_mean_not_growth":count["paired_raw_product_delta_sum"]/count["locked"],
      "year_2003_harvest_polygons_excluded_even_for_2003_end_year":True,
      "cohort_is_fixed_across_all_target_years":True,
      "annual":annual,
      "geographic_20km_blocks":[{"east_block":k[0],"north_block":k[1],**dict(v)}
                                for k,v in sorted(blocks.items())],
      "2015_and_2018_biomass_product_components_harmonized":False,
      "2025_data_used":False,
      "2000_2002_harvest_history_verified":False,
      "historical_year2000_numeric_result":None,
      "registered_harvest_absence_proves_no_harvest":False,
      "model_input_net_growth_rates_are_assumptions_not_validated":True,
      "same_cell_raw_product_difference_is_observed_biological_growth":False,
      "physical_historical_biomass_tonnes_calibrated":False,
      "physical_v2_approved":False,
      "next_step":"Compare model-specific structural covariates on exact locked common cells and independent historical source; no 2018-vs-2015 product difference as training label"
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_LOCKED_FULL_CITY_ANCHORS_275",count["locked"],count["sum_2015"],count["sum_2018"])

def test():
    # One cell lost after any cut in 2003-2018; no 2003 event leakage.
    b=np.array([0,1,1<<15],dtype=np.uint32)
    good=np.ones(3,bool)
    undated=np.array([0,0,0],dtype=np.uint8)
    locked=good&(b==0)&(undated==0)
    assert locked.tolist()==[True,False,False]
    # Genuine 20km block merge and fixed-count conditions tested on real raster.
    print("PASS_SYNTHETIC_275_FULL_PERIOD_LOCKED_COHORT")

if __name__=="__main__":
    test()
    main()
