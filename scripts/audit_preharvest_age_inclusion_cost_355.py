#!/usr/bin/env python3
"""PR355: compare omission cost of competing source-age use strategies.

All 2000/2005/2010 SLU ages are original model estimates, not ground truth.
Use the EXACT same first recorded 2003-2018 SKS harvest cells and 25m EPSG3006
grid as PR354, preserving event-date and native EPSG3021 metadata safeguards.

A STRICT: >=2 valid BEFORE-cut age epochs, their max-min gap <=15 years;
B BALANCED: per-cell median of all valid pre-cut model-age projections;
C INCLUSIVE: per-cell arithmetic mean of ALL valid pre-cut projections.
15 years is a declared diagnostic scenario, not an empirical accuracy limit.
A and B/C must be compared both on each strategy's available cells and on
the intersection of A and D support: changes driven by selection cannot be misread as accuracy.
Primary PR354 (most recent pre-event model epoch) is also reported as D baseline.
Never claim field MAE, calibrated weights, optimal method, or true cut age.
"""
from __future__ import annotations
import argparse, json, math
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_preharvest_age_2003_2018_354 import (
 AGES,YEAR0,YEAR1,first_event,anchor_for,prior_event_mask,arr,require,sha)
from fetch_and_compare_biomass_native import matches_expected_crs

STATUS="SOURCE_VERIFIED_PREHARVEST_AGE_DATA_INCLUSION_OPPORTUNITY_COST_SCENARIOS_355_NOT_FIELD_ACCURACY"
SCENARIOS=("A_strict","B_balanced","C_inclusive","D_nearest_pre_event_354")
MAX_DISAGREEMENT=15.0
YEAR_BUCKETS=((0,40,"under40"),(40,65,"40to64"),(65,80,"65to79"),
              (80,100,"80to99"),(100,999,"100plus"))

def calculate_scenarios(age_candidates):
 """Input (n_age_sources x n_cells) with np.nan missing; output vectors."""
 vals=np.asarray(age_candidates,dtype="float64")
 assert vals.ndim==2 and vals.shape[0]==3
 valid=np.isfinite(vals)&(vals>0)&(vals<350)
 n=valid.sum(axis=0)
 # Explicit np.ma prevents benign all-NaN warnings; missing stays nan.
 masked=np.ma.array(vals,mask=~valid)
 lo=np.ma.min(masked,axis=0).filled(np.nan)
 hi=np.ma.max(masked,axis=0).filled(np.nan)
 median=np.ma.median(masked,axis=0).filled(np.nan)
 average=np.ma.mean(masked,axis=0).filled(np.nan)
 strict=(n>=2)&((hi-lo)<=MAX_DISAGREEMENT)
 return {"A_strict":np.where(strict,median,np.nan),
         "B_balanced":np.where(n>0,median,np.nan),
         "C_inclusive":np.where(n>0,average,np.nan)},n,hi-lo

def common_support(estimates):
 """All four strategies must have a finite estimate on every matched cell."""
 return np.logical_and.reduce([np.isfinite(estimates[s]) for s in SCENARIOS])

def empty():
 return Counter()
def add_stats(s,values):
 if not len(values):return
 x=np.asarray(values,dtype="float64")
 require(np.isfinite(x).all(),"Non-finite age in selected cohort")
 s["n"]+=int(len(x));s["sum"]+=float(x.sum())
 s["sumsq"]+=float(np.dot(x,x))
 for lo,hi,label in YEAR_BUCKETS:
  s["class_"+label]+=int(np.sum((x>=lo)&(x<hi)))
def summarise(s):
 n=int(s["n"])
 return {"cells":n,"area_ha":n*.0625,"mean_modelled_age_years":s["sum"]/n if n else None,
         "sd_modelled_age_years":math.sqrt(max(0.,s["sumsq"]/n-(s["sum"]/n)**2)) if n else None,
         "age_class_counts":{label:int(s["class_"+label]) for _,_,label in YEAR_BUCKETS}}
def run(args):
 original=json.loads(args.source354.read_text(encoding="utf-8"))
 require(original["status"]=="REAL_FIRST_REGISTERED_HARVEST_2003_2018_MODEL_AGE_ANCHORED_2000_2005_2010_354_NOT_MEASURED_CUT_AGE"
         and original["total_first_event_cells"]>0
         and not original["model_age_at_harvest_equals_measured_harvest_age"],
         "PR354 genuine event age baseline missing")
 qa=json.loads(args.harvest_qa.read_text(encoding="utf-8"))
 require(qa["status"]=="REGISTERED_HARVEST_EVENT_TIMELINE_NOT_GROUND_TRUTH"
         and qa["date_field"]=="Avvdatum"
         and qa["crs"]=="EPSG:3006"
         and qa["first_year"]==YEAR0 and qa["last_year"]==YEAR1,
         "Historical SKS event contract changed")
 byyear={y:{s:empty() for s in SCENARIOS} for y in range(YEAR0,YEAR1+1)}
 annual_extra={y:Counter() for y in range(YEAR0,YEAR1+1)}
 year_common={y:{s:empty() for s in SCENARIOS} for y in range(YEAR0,YEAR1+1)}
 blocks=defaultdict(lambda:{s:empty() for s in SCENARIOS})
 total={s:empty() for s in SCENARIOS}
 total_common={s:empty() for s in SCENARIOS}
 all_events=Counter()
 with ExitStack() as st:
  event=st.enter_context(rasterio.open(args.timeline))
  require(matches_expected_crs(event.crs,3006) and event.count==4
          and all(abs(abs(x)-25)<.01 for x in event.res)
          and event.tags().get("YEAR_ZERO")==str(YEAR0)
          and event.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)",
          "Expected original 25m EPSG3006 SKS rasterized event-mask")
  views={}
  source_qa={}
  for y in AGES:
   folder=args.age2010 if y==2010 else args.age_history
   f=folder/f"lulea_forest_age_{y}_source_crs_clip.tif"
   check=folder/f"lulea_forest_age_{y}_SHA256SUMS.txt"
   require(f.is_file() and check.is_file(),"Missing SLU original age release "+str(y))
   lines=dict((line.split(maxsplit=1)[1],line.split(maxsplit=1)[0])
              for line in check.read_text().splitlines() if len(line.split(maxsplit=1))==2)
   require(lines.get(f.name)==sha(f),"SLU original AGE SHA256 changed "+str(y))
   src=st.enter_context(rasterio.open(f))
   require(matches_expected_crs(src.crs,3021) and src.nodata==-9999 and src.count==1
           and all(abs(abs(x)-25)<.05 for x in src.res),"Native EPSG3021/25m source changed")
   source_qa[str(y)]={"original_epsg":3021,"resolution_m":25,"sha256":sha(f)}
   require(source_qa[str(y)]["sha256"]==original["historic_age_source_SHA256"][str(y)]["sha256"],
           "Age raster differs from PR354: "+str(y))
   views[y]=st.enter_context(WarpedVRT(src,crs=event.crs,transform=event.transform,
            width=event.width,height=event.height,resampling=Resampling.nearest,
            src_nodata=src.nodata,nodata=-9999,dtype="float32"))
  for _,w in event.block_windows(1):
   inside=event.read(3,window=w)!=0
   bits=event.read(1,window=w).astype("uint32")
   unknown=event.read(2,window=w)!=0
   mask=inside&(bits!=0)
   if not mask.any():continue
   require(not ((bits[mask]>>np.uint32(16))!=0).any(),"Unexpected SKS year bit")
   years=first_event(bits)
   ages={y:arr(views[y],w) for y in AGES}
   rr,cc=np.indices(bits.shape)
   e=event.transform.c+(w.col_off+cc+.5)*25
   n=event.transform.f-(w.row_off+rr+.5)*25
   blocks25=np.floor(e/20000).astype("int32")*1000+np.floor(n/20000).astype("int32")
   for year in range(YEAR0,YEAR1+1):
    eventmask=inside&(years==year)
    if not eventmask.any():continue
    ev=annual_extra[year]
    ev["registered_first_cut_cells"]+=int(eventmask.sum())
    all_events["total_first_cut_cells"]+=int(eventmask.sum())
    ev["undated_overlap_excluded"]+=int((eventmask&unknown).sum())
    base=eventmask&~unknown
    if not base.any():continue
    rrsel,ccsel=np.nonzero(base)
    # The same selected set for A/B/C/D: a source is eligible only when
    # its model reference epoch precedes this registered cutting year.
    source_list=[]
    for anchor in AGES:
     age=ages[anchor][base]
     valid=(anchor<year)&np.isfinite(age)&(age>0)&(age<300)
     prior=prior_event_mask(bits,anchor,year)[base]
     valid &= ~prior
     source_list.append(np.where(valid,age+(year-anchor),np.nan))
    a=np.stack(source_list,axis=0)
    estimates,n_sources,disagreement=calculate_scenarios(a)
    nearest=anchor_for(year)
    primary=a[AGES.index(nearest)]
    estimates["D_nearest_pre_event_354"]=primary
    ev["no_valid_pre_event_model"]+=int(np.sum(n_sources==0))
    ev["single_eligible_source_only"]+=int(np.sum(n_sources==1))
    ev["two_or_more_eligible_sources"]+=int(np.sum(n_sources>=2))
    ev["two_or_more_eligible_but_disagree_over_15y"]+=int(np.sum(
        (n_sources>=2)&(disagreement>MAX_DISAGREEMENT)))
    ev["strict_eligible"]+=int(np.isfinite(estimates["A_strict"]).sum())
    ev["nearest_anchor_missing_with_an_alternate_valid"]+=int(np.sum(
        ~np.isfinite(primary)&(n_sources>0)))
    # A can be valid using two older sources even when the nearest is absent.
    # Compare methods only on cells valid for ALL four, within the strict subset.
    # Keep every other eligible cell in its own strategy population.
    common=common_support(estimates)
    ev["strict_missing_nearest"]+=int(np.sum(np.isfinite(estimates["A_strict"])&~common))
    for s,x in estimates.items():
     sel=np.isfinite(x)
     add_stats(byyear[year][s],x[sel])
     add_stats(total[s],x[sel])
     add_stats(year_common[year][s],x[common])
     add_stats(total_common[s],x[common])
     for block in np.unique(blocks25[base][sel]):
      current=(blocks25[base]==block)&sel
      add_stats(blocks[(year,int(block))][s],x[current])
 year_output=[]
 original_by_year={x["year"]:x for x in original["annual"]}
 for year in range(YEAR0,YEAR1+1):
  d=annual_extra[year]
  by=byyear[year]
  strict=by["A_strict"]["n"]
  assert strict<=by["B_balanced"]["n"]==by["C_inclusive"]["n"]
  assert d["registered_first_cut_cells"]==d["undated_overlap_excluded"]+(
      d["no_valid_pre_event_model"]+by["B_balanced"]["n"])
  assert d["strict_eligible"]==strict
  prior=original_by_year[year]
  d_stats=summarise(by["D_nearest_pre_event_354"])
  require(d["registered_first_cut_cells"]==prior["first_registered_event_cells"]
          and d_stats["cells"]==prior["modelled_pre_event_age_usable_cells"]
          and (d_stats["cells"]==0 or math.isclose(d_stats["mean_modelled_age_years"],
            prior["mean_modelled_age_at_first_registered_cut_years"],rel_tol=1e-8,abs_tol=1e-6)),
          "PR354 annual baseline count or mean changed: "+str(year))
  common_n=year_common[year]["A_strict"]["n"]
  assert all(year_common[year][s]["n"]==common_n for s in SCENARIOS)
  assert common_n==strict-d["strict_missing_nearest"]
  year_output.append({
   "year":year,
   "age_model_reference_for_primary":anchor_for(year),
   "registered_first_cut_cells":int(d["registered_first_cut_cells"]),
   "undated_overlap_excluded":int(d["undated_overlap_excluded"]),
   "single_valid_source_cells":int(d["single_eligible_source_only"]),
   "two_or_more_valid_source_cells":int(d["two_or_more_eligible_sources"]),
   "no_valid_pre_event_model_cells":int(d["no_valid_pre_event_model"]),
   "alternate_recovered_when_primary_missing_cells":int(d["nearest_anchor_missing_with_an_alternate_valid"]),
   "multisource_disagreement_gt_15_years_cells":int(d["two_or_more_eligible_but_disagree_over_15y"]),
   "strict_cells_missing_nearest_reference":int(d["strict_missing_nearest"]),
   "by_strategy":{s:summarise(v) for s,v in by.items()},
   "on_identical_strict_support":{s:summarise(v) for s,v in year_common[year].items()},
   "strategy_accuracy_identified":False
  })
 require(sum(x["registered_first_cut_cells"] for x in year_output)==all_events["total_first_cut_cells"],
         "First cut annual sum mismatch")
 require(all_events["total_first_cut_cells"]==original["total_first_event_cells"],
         "Fresh original SKS timeline differs from PR354; report change instead of silent population replacement")
 require(sum(x["by_strategy"]["D_nearest_pre_event_354"]["cells"] for x in year_output)
         ==original["total_usable_modelled_age_at_first_cut_cells"],
         "Exact PR354 nearest pre-event baseline changed")
 require(sum(x["by_strategy"]["A_strict"]["cells"] for x in year_output)
         ==total["A_strict"]["n"],"Strict cohort not closed")
 result={
  "status":STATUS,"source_PR354_status":original["status"],
  "source_PR354_total_registered_cells":original["total_first_event_cells"],
  "source_original_years":[2000,2005,2010],
  "analysis_crs":"EPSG:3006","cell_size_m":25,"original_age_crs":"EPSG:3021",
  "all_original_age_raster_grids_fully_reprojected_to_harvest_grid":True,
  "original_age_source_sha256":source_qa,
  "spatial_harvest_source":"Skogsstyrelsen Utförd avverkning, Avvdatum NOT Arendear",
  "first_recorded_harvest_per_pixel_only":True,
  "undated_polygons_excluded_from_all_strategy_groups":True,
  "source_before_first_recorded_event_only":True,
  "source_candidates_must_have_no_registered_intervening_event":True,
  "A_strict_max_source_disagreement_years":MAX_DISAGREEMENT,
  "A_strict_threshold_is_empirically_validated":False,
  "B_balanced_method":"median_of_valid_pre_event_source_age_projections_unweighted",
  "C_inclusive_method":"arithmetic_mean_of_valid_pre_event_source_age_projections_unweighted",
  "D_baseline":"most_recent_nominal_pre_event_source_age_PR354",
  "balanced_weights_derived_from_independent_field_accuracy":False,
  "actual_field_truth_used":False,"empirical_accuracy_ranking_available":False,
  "2000_2002_harvest_events_complete":False,"2000_model_imagery_date_verified":False,
  "no_source_scenario_is_selected_as_objectively_best":True,
  "exclusion_cost_measured_as_coverage_and_selection_difference_not_prediction_error":True,
  "annual":year_output,
  "aggregate_on_each_strategy_support":{s:summarise(v) for s,v in total.items()},
  "identical_strict_support_definition":"intersection_of_all_four_finite_estimates_within_A_strict",
  "aggregate_on_identical_strict_support":{s:summarise(v) for s,v in total_common.items()},
  "registered_first_cut_cells":all_events["total_first_cut_cells"],
  "20km_age_by_strategy":[
   {"year":year,"block_code":str(block),
    "by_strategy":{s:summarise(v) for s,v in stats.items()}}
   for (year,block),stats in sorted(blocks.items())
  ],
  "blocks_are_independent_field_validation":False,
  "biomass_A0_A2_modified":False,"V2_V3_changed":False,"physical_V4_authorized":False,
  "decision":"COMPETING_DATA_INCLUSION_STRATEGIES_COMPARE_COVERAGE_SELECTION_AND_STABILITY_NO_EMPIRICAL_ACCURACY_RANKING"
 }
 require(result["aggregate_on_each_strategy_support"]["B_balanced"]["cells"]>=
         result["aggregate_on_each_strategy_support"]["D_nearest_pre_event_354"]["cells"],
         "Balanced source set paradoxically smaller than nearest-only")
 args.output.parent.mkdir(exist_ok=True,parents=True)
 args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
 print("PASS_REAL_COMPETING_INCLUSION_COST_355",
       json.dumps({"registered":result["registered_first_cut_cells"],
       "strict":total["A_strict"]["n"],"balanced":total["B_balanced"]["n"],
       "inclusive":total["C_inclusive"]["n"],"baseline":total["D_nearest_pre_event_354"]["n"]}))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for name in ("timeline","age-history","age2010","source354","harvest-qa","output"):
  p.add_argument("--"+name,required=True,type=Path)
 a=p.parse_args()
 run(a)
