#!/usr/bin/env python3
"""#286: Quantify existing M3 age/SIS evidence without pretending shared-cell fit."""
import argparse
import json
from pathlib import Path

ROOT = Path("docs/data")

def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))

def require(test, message):
    if not test:
        raise ValueError(message)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    opt = parser.parse_args()
    age = load("biomass_full_forest_historic_age_272.json")
    sis = load("biomass_sis_same_cohort_201.json")
    ready = load("biomass_historical_regression_readiness_223.json")
    anchor = load("biomass_full_forest_locked_anchor_backcast_275.json")
    predictors = load("biomass_full_forest_structure_block_validation_277.json")
    require(all(x["analysis_crs"]=="EPSG:3006" and x["cell_size_m"]==25
                for x in (age,sis,ready,anchor,predictors)), "CRS or working grid mismatch")
    require(age["source_age_grids_fully_reprojected_to_actual_analysis_grid"], "Age grid not reprojected")
    require(anchor["locked_2003_2018_no_registered_harvest_cells"]==1286044, "Locked cohort drift")
    require(predictors["locked_2003_2018_same_cell_cohort"]==1286044, "Predictor cohort drift")
    require(sis["joint_valid_cells"]+sis["joint_missing_or_invalid_cells"]==sis["base_cells"], "SIS count mismatch")
    require(age["age_products_are_model_estimates_not_observed_growth"], "Age source unexpectedly independently measured")
    require(not age["biomass_components_comparable_verified"] and not age["physical_historical_growth_model_approved"], "Historical model gate unexpected")
    require(not sis["unit_and_source_year_verified"] and not sis["age_site_index_relationship_calibrated"], "SIS calibration gate changed")
    require(not ready["physical_units_validation_sufficient"] and not ready["GIS_target_independent_biomass_reference"], "Independent validation gate changed")
    require(not ready["historical_growth_rate_estimated"], "Observed growth not available")
    require({x["anchor"] for x in predictors["anchors"]}=={2015,2018}, "Wrong anchors")
    cohorts=[]
    for a in age["by_anchor_and_harvest_cohort"]:
        require(a["all_three_age_valid"]<=a["eligible_anchor_cells"], "Invalid age population")
        cohorts.append({
            "biomass_anchor":a["anchor"],"source_group":a["group"],
            "eligible_anchor_cells":a["eligible_anchor_cells"],
            "age_valid_all_three_2000_2005_2010":a["all_three_age_valid"],
            "age_triple_coverage_in_source_group":a["all_three_age_valid"]/a["eligible_anchor_cells"] if a["eligible_anchor_cells"] else None,
            "note":"This age source group is not proven identical to the #275 locked cohort."
        })
    report={
        "status":"M3_AGE_SIS_NUMERIC_READINESS_NOT_COMPARABLE_MODEL_FIT_286",
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "biomass_anchors":[2015,2018],
        "SGD2_nominal_year_is_not_verified_pixelwise_scan_year":True,
        "locked_parent_cells":1286044,
        "age_source_native_crs":age["age_native_crs"],
        "age_source_native_cell_m":age["age_native_cell_m"],
        "age_full_grid_reprojection_verified":True,
        "age_cohort_coverage_diagnostics":cohorts,
        "SIS_separate_pilot_parent_cells":sis["base_cells"],
        "SIS_separate_pilot_joint_valid_cells":sis["joint_valid_cells"],
        "SIS_separate_pilot_joint_valid_share":sis["joint_valid_cells"]/sis["base_cells"],
        "SIS_source_year_and_units_verified":False,
        "age_2000_2002_harvest_record_complete":False,
        "independent_biomass_field_target_verified":False,
        "M3_same_cells_with_M1_M2_and_both_predictors_measured":False,
        "M3_RMSE_calculated":False,
        "M3_approved":False,
        "no_inferred_intersection_count_from_disjoint_cohorts":True,
        "decision":"Do not fit or select M3 from these aggregate outputs. SIS is a separate pilot, historic ages use different cohort definitions, and time/units are not independently validated. First build a same-cell intersection and source-year QA for both anchors, then test M3 with 20-km held-out blocks against M1/M2.",
        "next_test_requirements":[
            "Join actual SIS and source-year-appropriate age rasters to #275 exact 1286044-cell population, not aggregated counts.",
            "Document unit/meaning, observation dates and possible source-product leakage.",
            "No 2025 age inputs used retrospectively unless separately labelled an explicitly retrospective sensitivity.",
            "Fit M1/M2/M3 on exactly same observed rows and same spatial held-out blocks.",
            "M3 must improve block holdout RMSE by >=2% and improve majority of >=1000-cell blocks; otherwise stop.",
            "Predicting a biomass map remains distinct from validating biological growth."
        ],
        "input_reports":["#201","#223","#272","#275","#277"]
    }
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("PASS_M3_EXISTING_AGE_SIS_COVERAGE_286")
    print("SIS_COVERAGE",round(100*report["SIS_separate_pilot_joint_valid_share"],2))
    print("AGE_GROUPS",len(cohorts))
    print("PASS_NO_FALSE_COMMON_M3_COHORT_286")
    print("PASS_M3_NOT_PREMATURELY_APPROVED_286")

if __name__=="__main__":
    main()
