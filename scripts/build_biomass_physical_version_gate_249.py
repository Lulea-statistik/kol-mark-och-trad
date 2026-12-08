#!/usr/bin/env python3
"""PR249: One auditable decision ledger, explicitly separating historical #185
absolute assumed scenarios, #235 anchor-normalized SAME-CELL backcasts, and
#248 out-of-block M1-M3 diagnostics. NEVER splice different cohorts/units.

No newly fitted annual physical biomass series is created.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
STATUS="AUDITED_MULTI_COHORT_BIOMASS_MODEL_DECISION_LEDGER_NOT_PHYSICAL_GROWTH"
YEARS=("2003","2015","2018","2025")
def finite(v,what):
    if not isinstance(v,(int,float)) or not math.isfinite(v):raise ValueError(f"{what} invalid")
    return float(v)
def build(v1,source235,source248):
    if v1.get("status")!="ILLUSTRATIVE_VERSIONED_BACKCAST_2003_2018_NOT_BIOLOGICALLY_CALIBRATED":
        raise ValueError("Historical v1 is not documented illustrative scenario")
    if len(v1.get("versions",[]))!=1 or v1["versions"][0]["id"]!="v1":
        raise ValueError("Historical v1 changed; review version lineage")
    m=v1["versions"][0]["model"]
    if m["start_year"]!=2003 or m["end_year"]!=2018:
        raise ValueError("Unexpected historical v1 coverage")
    source235=source235.get("result",source235)
    if source235["status"]!="REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY":
        raise ValueError("Invalid actual #235 published source")
    if source235["number_of_fixed_cells"]!=180126 or source235["new_physical_backcast_v2_released"] is not False:
        raise ValueError("Old fixed-cohort population or source gate changed")
    if source248["status"]!="REAL_FIXED_M1_M2_M3_SGD3_PRODUCT_LOBO_BENCHMARK_NOT_BIOLOGICAL_GROWTH":
        raise ValueError("Only verified source-product model decision #248 accepted")
    if source248["original_matched_cells"]!=75423 or source248["M3_not_eligible_for_true_forward_forecast"] is not True:
        raise ValueError("Original same-cell candidate cohort or temporal guard changed")
    rows=[]
    # Historical illustrative v1: only its actual named 20+ cohort and
    # documented central scenario, no invented 2025 extension.
    old=m["curves"]["age_ge20"]
    for anchor in (2015,2018):
        line=old["series"][f"central_from_{anchor}"]
        lookup=dict(zip(line["years"],line["ton_ts"]))
        if line["years"][-1]!=anchor or not line["ton_ts"]:
            raise ValueError("Incomplete v1 annual curve")
        row={"id":f"historical_v1_central_anchor_{anchor}",
             "family":"PR185_ILLUSTRATIVE_ABSOLUTE_BACKCAST",
             "description":f"Historisk v1; antaget konstant årligt netto; ankare {anchor}; ålder >=20",
             "cohort_cells":old["source_cell_count"],"cohort_area_ha":old["source_area_ha"],
             "unit":"illustrative_ton_TS_assumed_units_not_field_validated",
             "data_role":"assumed_historical_scenario_not_model_accuracy",
             "values_by_year":{year:lookup.get(int(year)) if int(year)<=anchor else None for year in YEARS},
             "missing_years_not_extrapolated":True,
             "comparable_to_M1_M2_M3_2025_mass":False,
             "notes":"2015 and SGD2 anchor branches are separate historical sources and must not be joined into one continuous physical series"}
        rows.append(row)
    # #235 fixed common forest population, two separately modeled
    # anchor-normalized (index 100) scenarios, not physical tonnage.
    common=source235["groups"]["all_fixed_cells"]
    for anchor in ("2015","2018"):
        curves=common["anchors"][anchor]["scenarios"]["central"]
        byyear=dict(zip(curves["years"],curves["anchor_normalized_index"]))
        if len(byyear)!=len(curves["years"]) or byyear[int(anchor)]!=100:
            raise ValueError("#235 real source annual index invalid")
        rows.append({"id":f"cellwise_235_central_anchor_{anchor}",
              "family":"PR235_SAME_CELL_RELATIVE_HYPOTHETICAL_BACKCAST",
              "description":f"Fast urval utan registrerad avverkning 2003–2018, relativ antagen central tillväxt från ankare {anchor}",
              "cohort_cells":source235["number_of_fixed_cells"],
              "cohort_area_ha":source235["fixed_area_ha"],
              "unit":"index_100_at_selected_source_anchor_NOT_ton_TS",
              "data_role":"assumed_relative_growth_sensitivity",
              "values_by_year":{year:byyear.get(int(year)) if int(year)<=int(anchor) else None for year in YEARS},
              "missing_years_not_extrapolated":True,
              "comparable_to_M1_M2_M3_2025_mass":False,
              "notes":"Index 100 is anchored separately at 2015/2018, not a physical 2015-2025 trajectory"})
    oof=source248["overall_oof"]
    for k in ("M1","M2","M3"):
        v=oof[k]
        source_values={
          "2015":finite(v["mean_source_anchor_2015"],"SLU2015 mean"),
          "2018":finite(v["mean_source_anchor_SGD2"],"SGD2 mean"),
          "2025":finite(v["source_mean_SGD3"],"SGD3 mean")}
        pred=finite(v["predicted_mean_2025"],"2025 prediction")
        if abs(source_values["2015"]-90.27594036328505)>1e-5 or abs(source_values["2018"]-97.97550393475373)>1e-5:
            raise ValueError("Actual matched #248 source anchors drifted")
        rows.append({"id":f"SGD3_benchmark_{k}",
              "family":"PR248_SOURCE_PRODUCT_CROSS_VALIDATION",
              "description":k+": 2025 target SGD3 product; 20km held-out block validation",
              "cohort_cells":75423,"cohort_area_ha":source248["sample_area_ha"],
              "unit":"model_product_ton_TS_per_ha_not_verified_biological_growth",
              "data_role":"2025_out_of_block_SGD3_product_prediction_only",
              "values_by_year":{"2003":None,"2015":None,"2018":None,"2025":pred},
              "source_anchor_values_by_year":source_values,
              "missing_years_not_extrapolated":True,
              "comparable_to_M1_M2_M3_2025_mass":True,
              "modelled_future_age_used":bool(source248["model_definitions"][k].get("future_information_used")),
              "physical_2003_2018_trajectory_exists":False,
              "rmse_SGD3_held_out":finite(v["rmse"],"RMSE"),
              "mae_SGD3_held_out":finite(v["mae"],"MAE"),
              "notes":"2015 and 2018 values are common source anchors, NOT candidate's own modeled reconstruction of those years"})
    baseline=oof["M1"]["rmse"]
    m2=oof["M2"]["rmse"]
    m3=oof["M3"]["rmse"]
    if not baseline>0:raise ValueError("Missing baseline")
    comp=source248["comparison"]
    gains=(baseline-m2)/baseline
    if abs(gains-comp["M2_RMSE_relative_improvement_over_M1"])>1e-10:
        raise ValueError("M2 improvement report inconsistent")
    wins=int(comp["block_wins_over_M1"]["M2"])
    cutoff=source248["decision_rules_fixed_before_validation"]
    m2eligible=gains>=cutoff["M2_selected_if_RMSE_gain_at_least"] and wins>=cutoff["M2_selected_if_block_wins_at_least"]
    ensemble=comp["M1_M2_equal_weight_ensemble"]
    # Previous #248 automatic recommendation is conditional on M1/M2 blend
    # improving against "best prospective" M1, despite M2 *failing* its
    # own admission gate. That is a governance ambiguity, not a new test.
    ensemble_direct_gain=(baseline-ensemble["rmse"])/baseline
    ensemble_admissible_only_if_both_individuals_pass=m2eligible and (
        (m2-ensemble["rmse"])/m2>=cutoff["ensemble_selected_if_extra_RMSE_gain_at_least"]) and (
        comp["ensemble_blocks_better_than_prospective"]>=cutoff["ensemble_selected_if_block_wins_at_least"])
    formal="M2" if m2eligible else "M1"
    if ensemble_admissible_only_if_both_individuals_pass:formal="M1_M2_50_50_ensemble"
    return {"status":STATUS,"source_files":{
             "historical_v1":"docs/data/backcast_model_versions.json",
             "fixed_backcast_235":"docs/data/biomass_cellwise_fixed_noharvest_backcast_235.json",
             "candidate_248":"docs/data/biomass_model_decision_248.json"},
            "numeric_anchor_years":[2003,2015,2018,2025],
            "models":rows,
            "model_governance":{
              "original_248_automatic_diagnostic_recommendation":source248["recommended_diagnostic_choice"],
              "M2_RMSE_improvement_vs_M1":gains,
              "M3_RMSE_improvement_vs_M2":(m2-m3)/m2,
              "M2_block_wins_vs_M1":wins,
              "M2_passes_predetermined_5pct_and_4of6_gate":m2eligible,
              "ensemble_RMSE_improvement_vs_M1":ensemble_direct_gain,
              "ensemble_requires_both_individual_models_eligible_for_formal_adoption":True,
              "ensemble_admissible_under_consistent_nesting":ensemble_admissible_only_if_both_individuals_pass,
              "formal_reference_choice_under_consistent_rules":formal,
              "M3_retrospective_2025_age_leakage_excludes_prospective_use":True,
              "physical_annual_biomass_2003_2025_accepted":False,
              "new_physical_v2_published":False,
              "new_M4_M5_authorized":False,
              "next_action":"Obtain temporally valid comparable biomass components and independently validated growth/age observations before promoting a new 2003-2025 physical model",
              "marginal_return_warning":"Lower RMSE gain from M2/M3 on same SGD3 modeled raster is not evidence that biological model has converged"},
            "cross_family_merging_prohibited":True,
            "2010_used_for_model_fit":False,
            "fixed_sample_crs":"EPSG:3006","fixed_sample_cell_m":25,
            "not_a_single_2003_2025_time_series":True,
            "notes":"Historical v1, #235 indices and #248 M1-M3 refer to different cohorts and units; do not connect their points across years."}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--v1",type=Path,default=Path("docs/data/backcast_model_versions.json"))
    p.add_argument("--backcast",type=Path,default=Path("docs/data/biomass_cellwise_fixed_noharvest_backcast_235.json"))
    p.add_argument("--candidates",type=Path,default=Path("docs/data/biomass_model_decision_248.json"))
    p.add_argument("--output",type=Path,default=Path("docs/data/biomass_physical_version_gate_249.json"))
    args=p.parse_args()
    o=build(*(json.loads(x.read_text(encoding="utf-8")) for x in (args.v1,args.backcast,args.candidates)))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_BIOMASS_249_NO_FAKE_CROSS_POPULATION_SERIES",len(o["models"]),
          "governance",o["model_governance"]["formal_reference_choice_under_consistent_rules"])
if __name__=="__main__":main()
