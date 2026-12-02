#!/usr/bin/env python3
"""Audit candidate 2010 backcasts only as agreement with an imperfect model.

Never call the archived SLU 2010 product ground truth, validate physiological
growth, infer a physical tonne, or fit model weights on its benchmark errors.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

CANDIDATES=("unchanged_2015","unchanged_2018","linear_extrapolation_2015_2018")
STABLE="no_registered_2011_2018"
STABLE_RESTRICTED="no_registered_2011_2018_and_none_2003_2010"

def audit(r):
    if r.get("status")!="REAL_2010_BLIND_REFERENCE_BENCHMARK_NOT_VERIFIED_RECONSTRUCTION":
        raise ValueError("Unexpected real biomass benchmark identity")
    if r.get("reference_2010_used_for_prediction") is not False:
        raise ValueError("Prediction target leaked into backcast")
    if r.get("analysis_crs")!="EPSG:3006" or r.get("cell_size_m")!=25:
        raise ValueError("Unverified common biomass raster grid")
    if r.get("model_source_crs")!={"2010":"EPSG:3021",
        "2015":"EPSG:3006","2018":"EPSG:3006"}:
        raise ValueError("Native source coordinate systems not verified")
    counts=r.get("comparison_counts",{})
    total=counts.get("valid_all_three_excluding_undated",0)
    if not isinstance(total,int) or total<1000:
        raise ValueError("Insufficient true three-year model overlap")
    grouped=r.get("exclusive_harvest_class_counts",{})
    if sum(grouped.values())!=total:
        raise ValueError("Harvest strata are not exclusive")
    d=r.get("errors_against_2010_model",{})
    if STABLE not in d or STABLE_RESTRICTED not in d:
        raise ValueError("No restricted stable-like reference sample")
    rows={}
    for group in (STABLE,STABLE_RESTRICTED):
        src=d[group]
        if set(src)!=set(CANDIDATES):
            raise ValueError(f"{group} has missing candidate methods")
        n=grouped[STABLE] if group==STABLE else r["subgroup_counts"][group]
        if not isinstance(n,int) or n<1000:
            raise ValueError(f"{group} has insufficient model comparisons")
        ordered=[]
        for candidate in CANDIDATES:
            item=src[candidate]
            if item.get("comparable_cells")!=n:
                raise ValueError(f"{group} uses differing cell populations")
            for key in ("mae_source_raw","rmse_source_raw",
                "mean_signed_error_source_raw","share_underestimated_pct",
                "share_overestimated_pct"):
                if not math.isfinite(item[key]):
                    raise ValueError(f"{group}: nonfinite diagnostic value")
            if item["mae_source_raw"]<0 or item["rmse_source_raw"]<0:
                raise ValueError(f"{group}: impossible error")
            if not (0<=item["share_underestimated_pct"]<=100):
                raise ValueError(f"{group}: impossible share")
            ordered.append({"candidate":candidate,
                "model_reference_mae_raw":item["mae_source_raw"],
                "model_reference_rmse_raw":item["rmse_source_raw"],
                "model_reference_mean_signed_error_raw":item["mean_signed_error_source_raw"],
                "cells":n})
        rows[group]={
            "comparable_cells":n,
            "sorted_by_model_reference_mae_not_biological_accuracy":
                sorted(ordered,key=lambda x:(x["model_reference_mae_raw"],x["candidate"])),
        }
    return {
       "status":"REAL_2010_MODEL_REFERENCE_DIAGNOSTIC_NOT_GROUND_TRUTH",
       "model_reference_year":2010,
       "independent_biomass_observation_for_2010_verified":False,
       "2010_model_has_known_anomalies":True,
       "2010_model_used_for_prediction_or_calibration":False,
       "2010_reference_disagreement_is_biological_error":False,
       "historical_2010_product_may_be_used_as_context":True,
       "historical_2010_product_is_ground_truth":False,
       "2010_historical_context_allowed_roles":[
          "compare_geographic_patterns_after_independent_reconstruction",
          "screen_order_of_magnitude_and_outliers",
          "explain_differences_by_water_nonforest_coverage_and_product_method",
          "flag_areas_for_independent_validation"],
       "2010_historical_context_prohibited_roles":[
          "force_reconstruction_to_equal_2010_pixel_values",
          "choose_growth_parameters_by_minimizing_error_to_2010_alone",
          "treat_unreliable_2010_cells_as_field_measurements",
          "backfill_missing_independent_growth_age_or_harvest_evidence"],
       "using_2010_for_optional_post_hoc_sensitivity_does_not_make_it_truth":True,
       "independent_2010_context_comparison_after_backcast_allowed":True,
       "candidate_ranking_can_select_growth_model":False,
       "source_physical_units_verified":False,
       "modelled_2010_biomass_reconstructed_or_published":False,
       "biomass_2003_reconstructed_or_published":False,
       "no_registered_harvest_proves_no_harvest":False,
       "source_product_model_dates_interchangeable":False,
       "comparison_populations_are_systematic_not_necessarily_representative":True,
       "benchmark_sample_totals":counts,
       "reference_agreement_only":rows,
       "next_requires":"Independent biological inputs for primary backcast; archived 2010 may be compared as uncertain historical context after reconstruction, never as forced target",
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--benchmark",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    o=audit(json.loads(args.benchmark.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                          encoding="utf-8")
    print("2010_REFERENCE_NOT_TRUTH_QA",json.dumps({
       "total_model_overlap":o["benchmark_sample_totals"]["valid_all_three_excluding_undated"],
       "reference_only_rankings":{k:x["sorted_by_model_reference_mae_not_biological_accuracy"]
           for k,x in o["reference_agreement_only"].items()},
       "2010_field_ground_truth":False,
       "growth_model_selected":False,
    }))
if __name__=="__main__":
    main()
