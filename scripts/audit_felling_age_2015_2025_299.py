#!/usr/bin/env python3
"""PR299: provisional area-weighted age at registered cuts 2015–2025.

Every selected 25m cell has an original 2010 age estimate (native EPSG3021)
which is warped in full to EPSG3006, 25m. Actual Avvdatum year is used to
project this PRE-event modeled age. Exclude cells with registered cut 2010–14
or undated earlier polygons because 2010 stand continuity is unverified.
Not a field-measured mean, and excludes unrecorded or 2026 events.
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

YEARS=range(2015,2026)
def first_year(bits,first,last):
    out=np.full(bits.shape,9999,dtype="int16")
    for year in range(first,last+1):
        bit=np.uint32(1<<(year-first))
        out=np.where(((bits.astype("uint32")&bit)!=0)&(out==9999),year,out)
    return out

def main():
    parser=argparse.ArgumentParser()
    for arg in ("historical_timeline","post_timeline","nmd","age2010","volume2010",
                "workdir","output"):
        parser.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    opt=parser.parse_args()
    opt.workdir.mkdir(parents=True,exist_ok=True)
    by_year=defaultdict(Counter)
    blocks=defaultdict(Counter)
    counts=Counter()
    with contextlib.ExitStack() as st:
        old=st.enter_context(rasterio.open(opt.historical_timeline))
        post=st.enter_context(rasterio.open(opt.post_timeline))
        native=st.enter_context(rasterio.open(opt.nmd))
        age=st.enter_context(rasterio.open(opt.age2010))
        volume=st.enter_context(rasterio.open(opt.volume2010))
        check_coordinate_system(old,25,"2003-2018 Avvdatum")
        check_coordinate_system(post,25,"2019-2025 Avvdatum")
        check_coordinate_system(native,10,"NMD2018")
        if old.count!=4 or old.tags().get("YEAR_ZERO")!="2003" or old.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Original registered harvest source invalid")
        if post.count!=1 or post.tags().get("YEAR_ZERO")!="2019" or post.tags().get("YEAR_FIELD")!="Avvdatum":
            raise ValueError("Post2018 registered harvest source invalid")
        if (old.width!=post.width or old.height!=post.height or old.transform!=post.transform
            or old.crs!=post.crs):
            raise ValueError("Both dated event rasters must share exact EPSG3006 grid")
        for ds,label in ((age,"AGE2010"),(volume,"TOTALVOL2010")):
            if (not matches_expected_crs(ds.crs,3021) or ds.count!=1
                or ds.nodata is None or any(abs(z-25)>.05 for z in ds.res)):
                raise ValueError(f"{label} source native grid is not EPSG3021/25m")
        make_indicators(native,opt.workdir/"nmd_native_299.tif",old.bounds)
        indicator=st.enter_context(rasterio.open(opt.workdir/"nmd_native_299.tif"))
        make_water_indicators_263(native,indicator,opt.workdir/"nmd_water_native_299.tif")
        nativewater=st.enter_context(rasterio.open(opt.workdir/"nmd_water_native_299.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,resampling=Resampling.average,dtype="float32"))
        aged=st.enter_context(WarpedVRT(age,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,src_nodata=age.nodata,nodata=-9999,
            resampling=Resampling.nearest,dtype="float32"))
        vold=st.enter_context(WarpedVRT(volume,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,src_nodata=volume.nodata,nodata=-9999,
            resampling=Resampling.average,dtype="float32"))
        for _,window in old.block_windows(1):
            area=old.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            waterfr=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                &(waterfr[0]<=WATER_MAX)&(waterfr[1]<=WATER_MAX))
            counts["strict_nmd2018_cells"]+=int(strict.sum())
            if not strict.any():continue
            original=old.read(1,window=window).astype("uint32")
            new=post.read(1,window=window).astype("uint32")
            undated=old.read(2,window=window)!=0
            if ((original[strict]>>np.uint32(16))!=0).any() or ((new[strict]>>np.uint32(7))!=0).any():
                raise ValueError("Unexpected event bits outside permitted years")
            # Earliest recorded 2015..2018 or 2019..2025, keeping each cell once.
            first_old=np.full(original.shape,9999,dtype="int16")
            for year in range(2015,2019):
                first_old=np.where(((original&np.uint32(1<<(year-2003)))!=0)&(first_old==9999),year,first_old)
            first_post=first_year(new,2019,2025)
            first=np.minimum(first_old,first_post)
            # Original 2010 AGE could be recorded after a 2010–2014 harvest.
            # Exclude to avoid treating potentially postcut age as 2010 preharvest age.
            prior_mask=np.uint32(sum(1<<(year-2003) for year in range(2010,2015)))
            interrupted=(original&prior_mask)!=0
            eligible=strict&(first<9999)&~undated
            ageval=np.ma.asarray(aged.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            volval=np.ma.asarray(vold.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            ageok=np.isfinite(ageval)&(ageval>0)&(ageval<300)
            volok=np.isfinite(volval)&(volval>=0)
            rr,cc=np.indices(original.shape)
            eb=np.floor((old.transform.c+(window.col_off+cc+.5)*25)/20000).astype("int32")
            nb=np.floor((old.transform.f-(window.row_off+rr+.5)*25)/20000).astype("int32")
            for year in YEARS:
                event=eligible&(first==year)
                if not event.any():continue
                safe=event&~interrupted
                usable=safe&ageok
                pair=usable&volok
                ages=ageval+(year-2010)
                bucket=by_year[year]
                bucket["registered_cut_cells_strict_NMD2018"]+=int(event.sum())
                bucket["excluded_known_intervening_2010_2014_event"]+=int((event&interrupted).sum())
                bucket["valid_pre_event_2010_age"]+=int(usable.sum())
                bucket["valid_same_cell_2010_volume"]+=int(pair.sum())
                if usable.any():
                    bucket["sum_estimated_age_at_first_registered_cut"]+=float(ages[usable].sum(dtype="float64"))
                    bucket["sum_squared_age_at_first_registered_cut"]+=float(np.square(ages[usable]).sum(dtype="float64"))
                    for mn,mx,k in ((0,65,"under65"),(65,80,"65_79"),(80,100,"80_99"),(100,999,"100plus")):
                        bucket["age_class_"+k]+=int((usable&(ages>=mn)&(ages<mx)).sum())
                if pair.any():
                    bucket["sum_same_cell_2010_source_volume"]+=float(volval[pair].sum(dtype="float64"))
                for bx,by in np.unique(np.column_stack((eb[event],nb[event])),axis=0):
                    m=event&(eb==bx)&(nb==by)
                    u=m&~interrupted&ageok
                    block=blocks[(year,int(bx),int(by))]
                    block["registered"]+=int(m.sum())
                    block["valid"]+=int(u.sum())
                    if u.any():block["sum_age"]+=float(ages[u].sum(dtype="float64"))
    if counts["strict_nmd2018_cells"]!=1425058:
        raise ValueError("Changed forest cohort from verified PR270")
    result={}
    overall=Counter()
    for year in YEARS:
        c=by_year[year]
        n=c["valid_pre_event_2010_age"]
        alln=c["registered_cut_cells_strict_NMD2018"]
        overall.update(c)
        result[str(year)]={
          **dict(c),
          "registered_area_ha":alln*.0625,
          "usable_area_ha":n*.0625,
          "mean_estimated_pre_event_age":c["sum_estimated_age_at_first_registered_cut"]/n if n else None,
          "age_source_year":2010,
          "age_projection_years":year-2010
        }
    valid=overall["valid_pre_event_2010_age"]
    nregistered=overall["registered_cut_cells_strict_NMD2018"]
    if valid<=0:raise ValueError("No verifiable age samples")
    mean=overall["sum_estimated_age_at_first_registered_cut"]/valid
    result2026_known=False
    out={
      "status":"REGISTERED_CUT_2015_2025_2010_AGE_SOURCE_PRE_EVENT_PROJECTION_299_NOT_FIELD_MEAN",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "age_native_crs":"EPSG:3021","age_native_resolution_m":25,
      "full_original_age_raster_reprojected_to_analysis_grid":True,
      "years_included":[2015,2025],
      "registered_harvest_source_years":[2003,2025],
      "2026_harvest_records_verified_complete":result2026_known,
      "original_age_source_year":2010,
      "original_age_product_is_model_not_field_measured":True,
      "single_source_year_2010_reduces_cross_generation_method_break":True,
      "biomass_products_2015_and_2018_are_age_observations":False,
      "post2018_registered_harvest_complete":False,
      "unregistered_harvest_proven_absent":False,
      "intervening_known_2010_2014_cuts_excluded":True,
      "2025_age_on_harvested_pixels_backcast_to_pre_cut":False,
      "harvest_type_final_felling_vs_thinning_verified":False,
      "historical_forest_state_for_2015_verified":False,
      "estimated_age_is_actual_harvest_age":False,
      "cell_means_are_area_weighted_for_equal_25m_raster_cells":True,
      "strict_nmd2018_forest_cells":counts["strict_nmd2018_cells"],
      "by_harvest_year":result,
      "overall":{
         "registered_event_cells_on_strict_NMD2018":nregistered,
         "registered_event_area_ha":nregistered*.0625,
         "usable_pre_event_age_cells":valid,
         "usable_area_ha":valid*.0625,
         "valid_fraction_registered":valid/nregistered,
         "mean_projected_age_at_first_registered_cut_years":mean,
         "source_age2010_coverage_and_event_continuity_screen_not_field_validation":True,
         "age_10yr_lower_sensitivity_years":mean-10,
         "age_10yr_upper_sensitivity_years":mean+10,
         "10year_shift_is_assumption_not_confidence_interval":True,
         "mean_age2010_raw_on_selected_pixels":(overall["sum_estimated_age_at_first_registered_cut"]-
             sum((year-2010)*by_year[year]["valid_pre_event_2010_age"] for year in YEARS))/valid
       },
      "spatial_20km_blocks":[{"cut_year":yr,"east_block":x,"north_block":y,
         "registered_cells":c["registered"],"valid_pre_event_age_cells":c["valid"],
         "projected_mean_age":c["sum_age"]/c["valid"] if c["valid"] else None}
         for (yr,x,y),c in sorted(blocks.items())],
      "decision":"Use only as single-2010-product, actual-date and area-weighted sensitivity. Not an observed average age of final felling: source age model uncertain, 2025 registry lag, some post2010 events unregistered, historical 2018 NMD forest mask selection and harvest types unresolved. No 2026 result."
    }
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_REGISTERED_2015_2025_AGE_MODEL_SCREEN_299",json.dumps(out["overall"],ensure_ascii=False))
    for year in YEARS:
        row=result[str(year)]
        print("PR299_YEAR",year,row["registered_cut_cells_strict_NMD2018"],row["valid_pre_event_2010_age"],row["mean_estimated_pre_event_age"])

if __name__=="__main__":
    main()
