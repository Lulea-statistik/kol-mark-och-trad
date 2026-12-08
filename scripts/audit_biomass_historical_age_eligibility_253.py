#!/usr/bin/env python3
"""PR253: source-grounded candidate-cohort funnel and temporal feature policy.
No new raster join and NO modelled biological growth.
"""
import json
from pathlib import Path

R=Path(__file__).resolve().parents[1]
def load(path):
    with (R/path).open(encoding="utf-8") as f:
        return json.load(f)
def require(cond,why):
    if not cond: raise AssertionError(why)
def main():
    q225=load("docs/data/biomass_historical_common_pixels_225.json")
    q237=load("docs/data/biomass_fixed_joint_growth_sources_237.json")["result"]
    q238=load("docs/data/biomass_age2025_fixed_cohort_238.json")["result"]
    q239=load("docs/data/biomass_post2018_harvest_age_239.json")["result"]
    q248=load("docs/data/biomass_model_decision_248.json")
    q249=load("docs/data/biomass_physical_version_gate_249.json")
    q199=load("docs/data/biomass_age_si_readiness_199.json")
    q200=load("docs/data/biomass_sis_source_reconciliation_200.json")
    require(q225["analysis_crs"]=="EPSG:3006" and q225["source2010_native_crs"]=="EPSG:3021","2010 CRS")
    require(q225["source2010_pixels_fully_reprojected_to_actual_analysis_grid"] is True,"2010 reprojection")
    require(q237["analysis_crs"]==q238["analysis_crs"]==q239["analysis_crs"]==q248["analysis_crs"]=="EPSG:3006","common CRS")
    require(q237["cell_size_m"]==q238["cell_size_m"]==q239["cell_size_m"]==q248["cell_size_m"]==25,"target cell")
    require(q237["exact_joint_fixed_overlap_cells"]==130623,"joint 2015/SGD2")
    require(q238["matched_fixed_joint_237_cells"]==130623,"2025 age parent")
    require(q238["pine_and_spruce_valid_cells"]==120344,"2025 age coverage")
    require(q239["original_pilot_fixed_joint_cells"]==130623,"harvest parent")
    require(q239["both2025_age_on_fixed"]==120344,"age/hist")
    require(q239["both2025_age_without_registered_2019_2025"]==109651,"2019-2025")
    require(q248["original_matched_cells"]==75423,"M1-M3 population")
    require(q249["model_governance"]["physical_annual_biomass_2003_2025_accepted"] is False,"no physical time series")
    require(q200["source_years_or_physical_SI_units_validated"] is False,"SIS uncertainty")
    require(q199["2025_modelled_age_is_observed_age_2018"] is False,"no 2025 leakage")
    require(q225["cohorts"]["five_structural_variables"]["counts"]["biomass2010_valid"]==116935,"2010 biomass coverage");
    steps=[
      {"id":"fixed_2015_2018_structure","cells":130623,"condition":"joint #237 cohort, no recorded harvest 2003-2018","measured_in":"#237"},
      {"id":"both_2025_age_valid","cells":120344,"condition":"two 2025 modelled age products present; not historical predictors","measured_in":"#238"},
      {"id":"both_2025_age_no_registered_2019_2025","cells":109651,"condition":"same age cohort, no registered harvest 2019-2025; not proven undisturbed","measured_in":"#239"},
    ]
    for before,after in zip(steps,steps[1:]):
        after["lost_cells_vs_previous"]=before["cells"]-after["cells"]
        after["retained_fraction_of_previous"]=round(after["cells"]/before["cells"],8)
    result={
      "status":"SOURCE_VERIFIED_ELIGIBILITY_FUNNEL_NOT_CELLWISE_JOIN_OR_GROWTH_MODEL",
      "analysis_crs":"EPSG:3006","analysis_cell_m":25,
      "source2010_age_expected_crs":"EPSG:3021",
      "source2010_age_is_observed_stand_age_verified":False,
      "source2010_age_same_cell_overlap_with_final_75423_verified":False,
      "source2010_age_metadata_and_pixel_lineage_need_new_audit":True,
      "2010_biomass_valid_count_116935_is_NOT_2010_age_valid_count":True,
      "joint_cohort_funnel":steps,
      "separate_M1_M3_2025_benchmark":{"cells":75423,"not_proven_nested_subset_of_all_earlier_age_filters_by_this_report":True,"note":"#248's exactly matched benchmark uses additional source and no-harvest filters; do not subtract from #239 without mask-level membership audit"},
      "feature_eligibility":{
         "SLU2015_biomass": "2015 product predictor, exact observation time unverified",
         "SLU2015_height_diameter_species": "2015-vintage modelled covariates, not independently observed age",
         "SGD2_biomass_structure": "2018 product predictor, source-to-scan date link unresolved",
         "SIS_pine_spruce": "candidate static site covariates only; unit, year and biological function unresolved",
         "SLU_2010_age": "potential pre-2018 feature requiring native EPSG:3021-to-3006 actual raster reproject and same-cell validation",
         "SLU_2025_age_pine_spruce":"retrospective diagnostics only; forbidden in prospective prediction",
         "SGD3_biomass":"outcome product only, never training input or independent field truth"
      },
      "2015_2018_growth_rate_calibrated":False,
      "independent_field_validation":False,
      "physical_v2_authorized":False,
      "next_executable_raster_test":"Read and fully reproject original SLU 2010 age EPSG:3021 25m to existing EPSG:3006 25m pilot grid; explicitly verify age units, NoData, observation period and source product; on the EXACT #237/#239/#248 masks publish age validity counts, distributions and leakage audit. Do not equate 2010 biomass validity to 2010 age validity.",
      "sources":["docs/data/biomass_historical_common_pixels_225.json","docs/data/biomass_fixed_joint_growth_sources_237.json","docs/data/biomass_age2025_fixed_cohort_238.json","docs/data/biomass_post2018_harvest_age_239.json","docs/data/biomass_model_decision_248.json","docs/data/biomass_physical_version_gate_249.json","docs/data/biomass_age_si_readiness_199.json","docs/data/biomass_sis_source_reconciliation_200.json"]
    }
    out=R/"docs/data/biomass_historical_age_eligibility_253.json"
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_HISTORICAL_AGE_COHORT_POLICY_253")
if __name__=="__main__":
    main()
