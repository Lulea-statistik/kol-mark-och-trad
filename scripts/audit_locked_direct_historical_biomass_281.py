#!/usr/bin/env python3
"""PR281: direct real historical 2005/2010 biomass (not volume) on PR275 forest.

Native EPSG:3021/25m raster products fully warped to EPSG:3006/25m.
2005 and 2010 kNN biomasses may include above+below ground; 2015 is a
distinct product. Original units and biomass system boundaries remain to audit.
"""
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_full_city_numeric_anchor_stock_271 import FOREST_MIN,KNOWN_MIN,WATER_MAX,check_coordinate_system
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263

YEARS=(2005,2010)
PAIRS=((2005,2010),)

def accumulate(store,arr,mask):
    store["locked"]+=int(mask.sum())
    if not mask.any():return
    good={y:mask&np.isfinite(arr[y])&(arr[y]>=0) for y in YEARS}
    for y in YEARS:
        store[f"valid_{y}"]+=int(good[y].sum())
        store[f"sum_{y}"]+=float(arr[y][good[y]].sum(dtype="float64"))
    common=good[2005]&good[2010]
    store["common_two"]+=int(common.sum())
    for y in YEARS:store[f"common_sum_{y}"]+=float(arr[y][common].sum(dtype="float64"))
    for y0,y1 in PAIRS:
        pair=good[y0]&good[y1]
        k=f"pair_{y0}_{y1}"
        store[k+"_count"]+=int(pair.sum())
        if not pair.any():continue
        x=arr[y0][pair];y=arr[y1][pair]
        store[k+"_sum_early"]+=float(x.sum(dtype="float64"))
        store[k+"_sum_later"]+=float(y.sum(dtype="float64"))
        store[k+"_lower_later"]+=int(np.sum(y<x))
        store[k+"_equal"]+=int(np.sum(y==x))

def main():
    p=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018",
                "historicbiomass2005","historicbiomass2010","prior275","workdir","output"):
        p.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    prior=json.loads(a.prior275.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH":
        raise ValueError("Verified PR275 exact locked forest cohort required")
    a.workdir.mkdir(parents=True,exist_ok=True)
    total=Counter()
    blocks=defaultdict(Counter)
    count=Counter()
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(target,25,"2003-2018 harvest timeline")
        check_coordinate_system(native,10,"NMD2018 native")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003" or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Wrong official harvest timeline provenance")
        make_indicators(native,a.workdir/"nmd_native_281.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_281.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"nmd_water_native_281.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"nmd_water_native_281.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        model={}
        for year,path,size in ((2015,a.biomass2015,12.5),(2018,a.biomass2018,10)):
            src=st.enter_context(rasterio.open(path))
            check_coordinate_system(src,size,f"biomass{year}")
            if src.nodata is None or src.count!=1 or src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected native model biomass scale/NoData")
            model[year]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32"))
        hist={}
        for year in YEARS:
            src=st.enter_context(rasterio.open(getattr(a,"historicbiomass"+str(year))))
            if not matches_expected_crs(src.crs,3021) or src.count!=1 or any(abs(z-25)>.05 for z in src.res) or src.nodata!=-9999:
                raise ValueError(f"Original historic biomass{year} must be native EPSG:3021/25m with verified NoData")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError(f"Historic biomass{year} nonidentity scale/offset")
            hist[year]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32"))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                &(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            count["strict"]+=int(strict.sum())
            if not strict.any():continue
            bits=target.read(1,window=window)
            undated=target.read(2,window=window)
            if np.any((bits[strict]>>np.uint32(16))!=0):raise ValueError("Invalid 2003-2018 date bits")
            modelarr={y:np.ma.asarray(z.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
                      for y,z in model.items()}
            locked=(strict&(bits==0)&(undated==0)&
                np.isfinite(modelarr[2015])&(modelarr[2015]>=0)&
                np.isfinite(modelarr[2018])&(modelarr[2018]>=0))
            count["locked"]+=int(locked.sum())
            if not locked.any():continue
            values={y:np.ma.asarray(z.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
                    for y,z in hist.items()}
            accumulate(total,values,locked)
            rr,cc=np.nonzero(locked)
            bx=np.floor((target.transform.c+(window.col_off+cc+.5)*25)/20000).astype(int)
            by=np.floor((target.transform.f-(window.row_off+rr+.5)*25)/20000).astype(int)
            for x,y in np.unique(np.column_stack((bx,by)),axis=0):
                subset=np.zeros_like(locked)
                idx=(bx==x)&(by==y)
                subset[rr[idx],cc[idx]]=True
                accumulate(blocks[(int(x),int(y))],values,subset)
    if count["strict"]!=1425058 or count["strict"]!=prior["strict_NMD2018_forest_cells"]:
        raise ValueError("Full source forest cohort changed")
    if count["locked"]!=1286044 or count["locked"]!=prior["locked_2003_2018_no_registered_harvest_cells"]:
        raise ValueError("Locked same-cell cohort differs from #275")
    if total["locked"]!=count["locked"]:raise ValueError("Root count mismatch")
    for k in total:
        x=sum(b[k] for b in blocks.values())
        if k.endswith("count") or k.startswith("valid_") or k in ("locked","common_two") or k.endswith("lower_later") or k.endswith("equal"):
            if x!=total[k]:raise ValueError("Geographical block integer closure failed "+k)
        elif not np.isclose(x,total[k],rtol=1e-10,atol=.01):
            raise ValueError("Geographical block sum closure failed "+k)
    rows=[]
    for y0,y1 in PAIRS:
        k=f"pair_{y0}_{y1}"
        n=total[k+"_count"]
        if not n:raise ValueError("Missing real paired historical biomass product values")
        old=total[k+"_sum_early"];new=total[k+"_sum_later"]
        rows.append({
            "from_year":y0,"to_year":y1,"paired_valid_cells":n,
            "early_modelled_source_raw_sum":old,
            "later_modelled_source_raw_sum":new,
            "later_minus_early_product_raw_sum":new-old,
            "later_over_early_raw_ratio":new/old if old>0 else None,
            "fraction_later_lower":total[k+"_lower_later"]/n,
            "fraction_equal":total[k+"_equal"]/n
        })
    out={
      "status":"REAL_FULL_CITY_LOCKED_DIRECT_2005_2010_BIOMASS_PRODUCT_COMPARISON_281_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "historic_biomass_native_crs":"EPSG:3021","historic_biomass_native_resolution_m":25,
      "historic_biomass_full_grid_warp_done":True,
      "strict_NMD2018_forest_cells":count["strict"],
      "locked_dual_anchor_cells":count["locked"],
      "locked_area_ha":count["locked"]*.0625,
      "historical_biomass_both_valid_cells":total["common_two"],
      "historical_biomass_two_year_common_product_raw_sums":{str(y):total[f"common_sum_{y}"] for y in YEARS},
      "historical_biomass_valid_by_year":{str(y):total[f"valid_{y}"] for y in YEARS},
      "original_historical_biomass_products_not_field_observed":True,
      "original_biomass_components_and_units_cross_year_harmonized_verified":False,
      "2005_and_2010_product_documentation_mentions_above_and_below_ground":True,
      "2015_anchor_above_ground_product_is_not_directly_comparable":True,
      "independent_historical_2000_forest_mask_verified":False,
      "harvest_record_2000_2002_complete":False,
      "2005_2010_direct_biomass_source_difference_is_observed_growth":False,
      "biomass2000_direct_raster_verified":False,
      "biomass2000_result":None,
      "no_volume_to_biomass_conversion_performed":True,
      "2015_2018_product_biomass_comparable_verified":False,
      "2025_data_used":False,
      "historical_physical_biomass_2000_or_2003_computed":False,
      "physical_v2_approved":False,
      "paired_product_comparisons":rows,
      "geographic_20km_blocks":[{"east_block":k[0],"north_block":k[1],**dict(v)}
                                for k,v in sorted(blocks.items())],
      "next_step":"Quantify direct 2005/2010 biomass-product vintage divergence against historical wood-volume changes on matched cells; obtain documented original units and components before physical historic biomass 2000."
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    if json.loads(a.output.read_text(encoding="utf-8"))["status"]!=out["status"]:
        raise ValueError("Invalid output JSON")
    print("PASS_REAL_LOCKED_DIRECT_HISTORIC_BIOMASS_281",total["common_two"],len(blocks))

if __name__=="__main__":main()
