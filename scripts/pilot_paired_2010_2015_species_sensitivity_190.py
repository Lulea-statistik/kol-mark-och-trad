#!/usr/bin/env python3
"""Same-cell 2010 versus 2015 species weight sensitivity using later biomass anchors.

Use original SLU 2015 species volume and *both* real anchored biomass
products on exact 25m EPSG:3006 harvest timeline, with NMD2018 forest
classification made in native 10m CRS before area reprojection.

2010 pine/spruce source is historical context, not ground truth or fitting
target; only 2015/2018 biomass sources anchor the algebra. No v2 published.
"""
from __future__ import annotations
import argparse,collections,contextlib,json,math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from fetch_and_compare_biomass_native import matches_expected_crs
from pilot_independent_2015_species_share_188 import volume_share_masks
from pilot_sis_2015_species_volume_pairs import BASE,VOLUMES
from bonitet_backcast_scenarios import SCENARIOS

START=2003
EARLY=int(sum(1<<(y-START) for y in range(2011,2016)))
LATE=int(sum(1<<(y-START) for y in range(2016,2019)))
ALL=int(sum(1<<(y-START) for y in range(2003,2019)))
HARVEST_CLASSES=("no_registered_2011_2018",
   "registered_2011_2015_only","registered_2016_2018_only",
   "registered_both_2011_2015_and_2016_2018")

def harvest_class(flags):
    early=(flags & np.uint32(EARLY))!=0
    late=(flags & np.uint32(LATE))!=0
    return early.astype(np.uint8)+2*late.astype(np.uint8)

def accumulator_add(acc,group,ref15,ref18,spruce):
    count=ref15.size
    if not count:return
    if any(v.size!=count for v in (ref18,spruce)):
        raise ValueError("A paired group has different source-cell populations")
    if any(not np.isfinite(v).all() for v in (ref15,ref18,spruce)):
        raise ValueError("Nonfinite source product values")
    d=acc[group]
    d["cells"]+=int(count)
    d["sum_biomass2015_source_tTS"]+=float(ref15.sum(dtype=np.float64)*.0625)
    d["sum_biomass2018_source_tTS"]+=float(ref18.sum(dtype=np.float64)*.0625)
    d["sum_spruce_fraction"]+=float(spruce.sum(dtype=np.float64))
    d["sum_difference_density_raw"]+=float((ref18-ref15).sum(dtype=np.float64))
    d["sum_squared_difference_density_raw"]+=float(np.square(ref18-ref15).sum(dtype=np.float64))

def _new_acc():
    return {"cells":0,"sum_biomass2015_source_tTS":0.,
            "sum_biomass2018_source_tTS":0.,"sum_spruce_fraction":0.,
            "sum_difference_density_raw":0.,"sum_squared_difference_density_raw":0.}

def bin_species(spruce):
    # Edge 1.0 belongs in final 90-100% bin
    return np.minimum(np.asarray(spruce*10,dtype=np.int8),9)

def per_cell_assumed_gain(spruce_share,scenario):
    x=np.asarray(spruce_share,dtype="float64")
    if not np.isfinite(x).all() or np.any((x<0)|(x>1)):
        raise ValueError("Invalid pine/spruce fraction")
    p=SCENARIOS[scenario]
    potential=((1-x)*p["pine_bonitet_m3sk_ha_year"]+
               x*p["spruce_bonitet_m3sk_ha_year"])
    return .0625*potential*p["realized_fraction_of_bonitet"]*p["tTS_per_m3sk"]

def diagnostics(old_share,new_share,model15,model18):
    old=np.asarray(old_share,dtype="float64")
    new=np.asarray(new_share,dtype="float64")
    b15=np.asarray(model15,dtype="float64")
    b18=np.asarray(model18,dtype="float64")
    if old.size==0 or any(a.shape!=old.shape for a in (new,b15,b18)):
        raise ValueError("Empty or misaligned same-cell subset")
    if any(not np.isfinite(a).all() for a in (old,new,b15,b18)):
        raise ValueError("Nonfinite selected original source values")
    if np.any((old<0)|(old>1)|(new<0)|(new>1)|(b15<0)|(b18<0)):
        raise ValueError("Nonphysical source values")
    return {scenario:{
        "annual_gain_assumed_using_2010_share_tTS":float(per_cell_assumed_gain(old,scenario).sum()),
        "annual_gain_assumed_using_2015_share_tTS":float(per_cell_assumed_gain(new,scenario).sum()),
    } for scenario in SCENARIOS}

def analyze(args):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
       CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
       GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",GDAL_CACHEMAX=128):
      with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(args.timeline))
        if not matches_expected_crs(target.crs,3006) or target.res!=(25.,25.) or target.count<3:
            raise ValueError("Timeline must be 25m EPSG:3006, 3+ bands")
        if str(target.tags().get("YEAR_ZERO",""))!="2003":
            raise ValueError("Harvest date-bit base not verified")
        nmd=st.enter_context(rasterio.open(args.nmd))
        if not matches_expected_crs(nmd.crs,3006) or nmd.res!=(10.,10.):
            raise ValueError("Original NMD2018 native 10m EPSG3006 required")
        nmd_meta=make_indicators(nmd,args.workdir/"nmd_native_10m_indicators.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(args.workdir/"nmd_native_10m_indicators.tif"))
        land=st.enter_context(WarpedVRT(indicator,crs=target.crs,
            transform=target.transform,width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        views={}
        for name,path in (("biomass2015",args.biomass2015),
                          ("biomass2018",args.biomass2018)):
            src=st.enter_context(rasterio.open(path))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("Biomass source missing georeferencing/nodata: "+name)
            expected=12.5 if name=="biomass2015" else 10.
            if any(abs(float(r)-expected)>.1 for r in src.res):
                raise ValueError("Unexpected original biomass resolution: "+name)
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected biomass scaling")
            views[name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,
                dtype="float32"))
        for name,path in (("volume_pine_2010",args.pine2010),
                          ("volume_spruce_2010",args.spruce2010)):
            src=st.enter_context(rasterio.open(path))
            if not matches_expected_crs(src.crs,3021) or src.count!=1 or src.nodata is None:
                raise ValueError("2010 historical species reference must have verified EPSG3021 and NoData")
            if any(abs(float(r)-25)>.1 for r in src.res):
                raise ValueError("Unexpected 2010 historical native resolution")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected 2010 historical source scaling")
            views[name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,
                dtype="float32"))
        for name,filename in VOLUMES.items():
            src=st.enter_context(rasterio.open("/vsicurl/"+BASE+filename))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("2015 species raster missing CRS/nodata: "+filename)
            if any(abs(float(r)-12.5)>.1 for r in src.res):
                raise ValueError("Unexpected 2015 species raster cell size")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected 2015 species scaling")
            views["volume_"+name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,
                dtype="float32"))
        accum=collections.defaultdict(_new_acc)
        model_sensitivity=collections.defaultdict(lambda:{
            "cells":0,"sum_2010_share":0.,"sum_2015_share":0.,
            "sum_2015_mass":0.,"sum_2018_mass":0.,
            "annual_assumed_2010_share":{key:0. for key in SCENARIOS},
            "annual_assumed_2015_share":{key:0. for key in SCENARIOS}})
        mismatches=collections.Counter()
        counts=collections.Counter()
        windows=0
        for index,w in target.block_windows(1):
            # Spatially systematic, not a population-wide probability sample.
            if (int(w.row_off)//256)%args.stride!=0 or (
                    int(w.col_off)//256)%args.stride!=0:
                continue
            inside=target.read(3,window=w)!=0
            if not inside.any():continue
            windows+=1
            yearbits=target.read(1,window=w).astype("uint32")
            undated=target.read(2,window=w)!=0
            if np.any((yearbits & np.uint32(~ALL & 0xFFFFFFFF))!=0):
                raise ValueError("Unrecognized dated harvest bit outside 2003-2018")
            fractions=land.read([1,2,3,4],window=w)
            forest=(fractions[3]>=.99)&(fractions[0]>=.5)
            counts["sample_inside_cells"]+=int(inside.sum())
            counts["sample_2018_forest_majority_cells"]+=int(np.sum(inside&forest))
            counts["sample_undated_harvest_cells"]+=int(np.sum(inside&forest&undated))
            val={}
            for name,src in views.items():
                masked=src.read(1,window=w,masked=True)
                val[name]=np.ma.asarray(masked,dtype="float64").filled(np.nan)
            ok_s,share=volume_share_masks(
                val["volume_pine"],val["volume_spruce"],
                val["volume_deciduous"],val["volume_total"],inside)
            base=ok_s&forest&~undated
            v15=val["biomass2015"];v18=val["biomass2018"]
            base &= np.isfinite(v15)&np.isfinite(v18)&(v15>=0)&(v18>=0)
            counts["sample_paired_forest_biomass_and_species_cells_before_2010_share"]+=int(base.sum())
            pine10=val["volume_pine_2010"];spruce10=val["volume_spruce_2010"]
            denom10=pine10+spruce10
            old_valid=(np.isfinite(pine10)&np.isfinite(spruce10)&
                (pine10>=0)&(spruce10>=0)&(denom10>0))
            mismatches["eligible_2015_without_2010_share"]+=int(np.sum(base&~old_valid))
            base &= old_valid
            oldshare=np.divide(spruce10,denom10,
                out=np.full(denom10.shape,np.nan),where=old_valid)
            counts["sample_paired_forest_biomass_and_species_cells"]+=int(base.sum())
            if not base.any():continue
            harvest=harvest_class(yearbits)
            bins=bin_species(np.nan_to_num(share,nan=0.))
            for h,label in enumerate(HARVEST_CLASSES):
                pick=base&(harvest==h)
                counts["sample_"+label]+=int(pick.sum())
                if not pick.any():continue
                accumulator_add(accum,(label,"all_species"),v15[pick],v18[pick],share[pick])
                old=oldshare[pick];new=share[pick]
                sensitivity=diagnostics(old,new,v15[pick],v18[pick])
                record=model_sensitivity[label]
                record["cells"]+=int(pick.sum())
                record["sum_2010_share"]+=float(old.sum(dtype=np.float64))
                record["sum_2015_share"]+=float(new.sum(dtype=np.float64))
                record["sum_2015_mass"]+=float(v15[pick].sum(dtype=np.float64)*.0625)
                record["sum_2018_mass"]+=float(v18[pick].sum(dtype=np.float64)*.0625)
                for key,d in sensitivity.items():
                    record["annual_assumed_2010_share"][key]+=d["annual_gain_assumed_using_2010_share_tTS"]
                    record["annual_assumed_2015_share"][key]+=d["annual_gain_assumed_using_2015_share_tTS"]
                for i in range(10):
                    selected=pick&(bins==i)
                    if selected.any():
                        accumulator_add(accum,(label,f"spruce_fraction_{i*10:02d}_{(i+1)*10:02d}"),
                            v15[selected],v18[selected],share[selected])
        if windows<2 or counts["sample_paired_forest_biomass_and_species_cells"]<1000:
            raise ValueError("Insufficient true same-cell forest biomass/species pairs")
        if sum(counts["sample_"+x] for x in HARVEST_CLASSES)!=counts["sample_paired_forest_biomass_and_species_cells"]:
            raise ValueError("Harvest groups not an exhaustive partition")
        results={}
        for (h,group),v in sorted(accum.items()):
            n=v["cells"]
            row={"cells":n,"area_ha":n*.0625,
                "modelled_mass2015_tTS_on_selected_cells":v["sum_biomass2015_source_tTS"],
                "modelled_mass2018_tTS_on_selected_cells":v["sum_biomass2018_source_tTS"],
                "mean_spruce_fraction_2015":v["sum_spruce_fraction"]/n,
                "mean_model_product_difference_density_raw":v["sum_difference_density_raw"]/n,
                "rmse_of_model_product_difference_density_raw":
                    math.sqrt(v["sum_squared_difference_density_raw"]/n)}
            results.setdefault(h,{})[group]=row
        for label in HARVEST_CLASSES:
            if "all_species" not in results.get(label,{}):continue
            total=results[label]["all_species"]
            split=[v for k,v in results[label].items() if k!="all_species"]
            if sum(v["cells"] for v in split)!=total["cells"]:
                raise ValueError("Species fraction bins do not cover matched cohort")
            for key in ("modelled_mass2015_tTS_on_selected_cells",
                        "modelled_mass2018_tTS_on_selected_cells"):
                if not math.isclose(sum(v[key] for v in split),total[key],
                                    rel_tol=1e-10,abs_tol=.05):
                    raise ValueError("Same-cell mass did not reconcile by spruce share")
        scenario_rows={}
        for label,record in sorted(model_sensitivity.items()):
            n=record["cells"]
            if n==0:continue
            outcomes={}
            for key in SCENARIOS:
                old=record["annual_assumed_2010_share"][key]
                new=record["annual_assumed_2015_share"][key]
                anchors={}
                for anchor,mass in ((2015,record["sum_2015_mass"]),
                                    (2018,record["sum_2018_mass"])):
                    anchors[str(anchor)]={
                        "illustrative_backcast_2003_old_share_tTS":mass-(anchor-2003)*old,
                        "illustrative_backcast_2003_new_share_tTS":mass-(anchor-2003)*new,
                        "difference_new_minus_old_2003_tTS":-(anchor-2003)*(new-old),
                        "illustrative_backcast_2010_old_share_tTS":mass-(anchor-2010)*old,
                        "illustrative_backcast_2010_new_share_tTS":mass-(anchor-2010)*new,
                        "difference_new_minus_old_2010_tTS":-(anchor-2010)*(new-old)
                    }
                outcomes[key]={
                    "assumed_annual_gain_old_2010_species_tTS":old,
                    "assumed_annual_gain_new_2015_species_tTS":new,
                    "annual_assumption_delta_new_minus_old_tTS":new-old,
                    "backcast_sensitivity_same_anchor_same_cells":anchors}
            scenario_rows[label]={
                "cells":n,"area_ha":n*.0625,
                "mean_old_2010_model_spruce_share":record["sum_2010_share"]/n,
                "mean_new_2015_model_spruce_share":record["sum_2015_share"]/n,
                "difference_of_share_means_new_minus_old":
                    (record["sum_2015_share"]-record["sum_2010_share"])/n,
                "same_cell_biomass_anchor_2015_tTS":record["sum_2015_mass"],
                "same_cell_biomass_anchor_2018_tTS":record["sum_2018_mass"],
                "illustrative_only":outcomes}
        if sum(v["cells"] for v in scenario_rows.values())!=counts[
              "sample_paired_forest_biomass_and_species_cells"]:
            raise ValueError("Sensitivity cohorts do not match same-cell source count")
        report={
            "status":"REAL_SAME_CELL_2010_VS_2015_SPECIES_ASSUMPTION_SENSITIVITY_NOT_GROWTH",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "nmd_original_crs":"EPSG:3006","nmd_original_resolution_m":10,
            "nmd_binary_classes_before_reprojection":True,
            "forest_threshold_source_fraction":.5,
            "forest_known_fraction_required":.99,
            "biomass2015_native_cell_m":12.5,"biomass2018_native_cell_m":10.,
            "2015_species_native_cell_m":12.5,
            "2010_species_model_used_for_historical_comparison_only":True,
            "2010_biomass_used_as_calibration_or_target":False,
            "2010_age_used":False,
            "source_2010_species_native_crs":"EPSG:3021",
            "source_2010_species_native_resolution_m":25,
            "source_2015_species_native_crs":"EPSG:3006",
            "2010_reference_may_be_used_after_independent_model":True,
            "actual_2015_2018_modelled_biomass_same_cells":True,
            "biomass_product_difference_is_measured_growth":False,
            "sample_is_unbiased_municipal_total":False,
            "sampled_block_windows":windows,"sampling_stride":args.stride,
            "no_registered_harvest_proves_no_harvest":False,
            "same_cell_mask_comparable_to_v1_population":False,
            "new_versioned_biomass_v2_created":False,
            "species_2015_source_model_are_independent_field_observations":False,
            "harvest_strata_with_different_stand_history_not_combined_for_backcast":True,
            "source_2015_2018_biomass_component_equivalence_verified":False,
            "original_nmd_crop_metadata":nmd_meta,
            "original_2010_species_source_has_independent_field_validation":False,
            "source_2010_species_2015_species_model_difference_is_biological_change":False,
            "scenario_physical_conversion_and_growth_are_assumed":True,
            "scenario_comparable_with_v1_original_population":False,
            "historical_2003_2010_biomass_published":False,
            "excluded_2015_valid_no_2010_species_share":dict(mismatches),
            "species_weight_sensitivity_same_cells":scenario_rows,
            "counts":dict(counts),
            "strata":results,
        }
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                               encoding="utf-8")
        print("SAME_CELL_2010_VS_2015_SPECIES_ASSUMPTION_QA",json.dumps({
            "matched":counts["sample_paired_forest_biomass_and_species_cells"],
            "windows":windows,
            "harvest_strata":{k:counts["sample_"+k] for k in HARVEST_CLASSES},
            "no_new_biomass_v2":True,
            "stable_sample":scenario_rows.get("no_registered_2011_2018",{}).get("cells",0),
            "stable_mean_spruce_old":scenario_rows.get("no_registered_2011_2018",{}).get("mean_old_2010_model_spruce_share"),
            "stable_mean_spruce_new":scenario_rows.get("no_registered_2011_2018",{}).get("mean_new_2015_model_spruce_share")
        }))
        return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--timeline",required=True,type=Path)
    p.add_argument("--nmd",required=True,type=Path)
    p.add_argument("--biomass2015",required=True,type=Path)
    p.add_argument("--biomass2018",required=True,type=Path)
    p.add_argument("--pine2010",required=True,type=Path)
    p.add_argument("--spruce2010",required=True,type=Path)
    p.add_argument("--workdir",required=True,type=Path)
    p.add_argument("--report",required=True,type=Path)
    p.add_argument("--stride",type=int,default=3)
    a=p.parse_args()
    if not 1<=a.stride<=16:raise ValueError("Invalid spatial stride")
    a.workdir.mkdir(parents=True,exist_ok=True)
    analyze(a)
if __name__=="__main__":
    main()
