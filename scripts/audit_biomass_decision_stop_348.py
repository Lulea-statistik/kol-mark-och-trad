#!/usr/bin/env python3
"""PR348 decision memo from verified REAL PR339/341/344-347 and NFI gate #334.

A descriptive synthesis of previously published source-verified aggregates;
no new pixels, measurement, field validation, source weighting, or V4.
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

STATUS="SOURCE_VERIFIED_BIOMASS_MODEL_DECISION_AND_STOP_GATE_348_NOT_FIELD_VALIDATION"
EXPECTED={
 "a0a2":"REAL_LOCKED_PIXEL_A0_A1_A2_AGE_VOLUME_SIS_SPATIAL_DIAGNOSTIC_339_NOT_VALIDATED_BIOMASS_GROWTH",
 "robust":"REAL_SOURCE_PRODUCT_BIOMASS_ROBUSTNESS_2010_2015_SGD2_341_NO_FIELD_GROUND_TRUTH",
 "product":"REAL_PAIRED_SLU2015_SGD2_STRATIFIED_SOURCE_PRODUCT_DIAGNOSTICS_344_NO_FIELD_TRUTH",
 "species":"REAL_PAIRED_SPECIES_VOLUME_DOMINANCE_RAW_HEIGHT_PRODUCT_DIFFERENCES_345_NO_FIELD_TRUTH",
 "matched":"REAL_MATCHED_SPECIES_HEIGHT_AGE_BLOCK_PRODUCT_DIAGNOSTIC_346_NO_CAUSAL_OR_FIELD_TRUTH",
 "sensitivity":"VERIFIED_PR346_REAL_AGGREGATE_MATCH_THRESHOLD_LOBO_347_NOT_CAUSAL",
 "nfi":"VERIFIED_NFI_PLOT_SAMPLE_AND_TRAINING_INDEPENDENCE_DECISION_334_NO_CALIBRATION",
}
LOCKED=1286044
AREA=80377.75
MODEL_CODES=("A0_constant","A1_age_volume","A2_pine_SIS","A2_spruce_SIS")
THRESHOLDS=(10,30,50,100)

def require(cond,msg):
 if not cond: raise ValueError(msg)

def check(inputs):
 for name,status in EXPECTED.items():
  require(inputs[name].get("status")==status,"Unverified source status: "+name)
 a=inputs["a0a2"];r=inputs["robust"];p=inputs["product"]
 sp=inputs["species"];m=inputs["matched"];s=inputs["sensitivity"];n=inputs["nfi"]
 require(a["locked_same_cell_population"]==LOCKED
         and a["cell_size_m"]==25 and a["analysis_crs"]=="EPSG:3006"
         and not a["independent_field_validation_completed"]
         and not a["physical_historical_growth_V4_authorized"]
         and not a["V2_V3_changed"],"PR339 population/physical stop changed")
 require(r["source_validity_and_cross_product_disagreement"]["locked_same_cell_stand_without_registered_2003_2018_harvest"]==LOCKED
         and not r["numeric_product_accuracy_weights_empirically_validated"]
         and not r["independent_spatial_field_validation_accuracy_available"]
         and not r["new_physical_V4_authorized"],"PR341 model uncertainty gate changed")
 require(n["historical_pixel_vs_plot_surface_and_acquisition_date_not_harmonized"]
         and not n["Heureka_new_physical_biomass_V4_authorized"],
         "PR334 NFI validation gate unexpectedly changed")
 for name,x in (("product",p),("species",sp),("matched",m)):
  require(x["locked_population_cells"]==LOCKED
          and x["overall"]["n"]==LOCKED
          and math.isclose(x["overall"]["area_ha"],AREA,abs_tol=1e-10),
          "Original matched cell population changed: "+name)
  for measure in ("mean_SLU2015_tTS_ha","mean_SGD2_tTS_ha",
                  "mean_SGD2_minus_SLU2015_tTS_ha"):
   require(math.isclose(x["overall"][measure],p["overall"][measure],abs_tol=1e-8),
           "Original source pair mean changed: "+name+" "+measure)
 require(s["locked_population_cells"]==LOCKED
         and s["thresholds"]==list(THRESHOLDS)
         and s["input_is_verified_real_pixel_aggregate_not_new_raster_run"]
         and not s["V4_authorized"],"PR347 sensitivity lineage changed")
 old=m["matched_species"]
 level30=next(x for x in s["sensitivity"] if x["threshold"]==30)
 require(old["eligible_matched_strata"]==level30["matched_strata"]==32
         and old["eligible_source_cells"]==level30["matched_cells"]==541413,
         "Original PR346 match not reproduced by PR347")
 for src,out in zip(old["species_standardized"],level30["species"]):
  require(src["species_code"]==out["species_code"]
          and math.isclose(src["standardized_mean_product_delta_tTS_ha"],
                           out["standardized_common_support_tTS_ha"],abs_tol=1e-9),
          "PR346/347 standardized values disagree")
 return a,r,p,sp,m,s,n

def run(inputs):
 a,r,p,sp,m,s,n=check(inputs)
 rob=r["a0a2_reference_dependence_diagnostics"]["by_anchor_2010_cross_product_diagnostic"]
 models=[]
 for code,label in zip(MODEL_CODES,("A0 – antagen konstant nettotakt",
                                  "A1 – ålders- och volymprofil",
                                  "A2 – tall-SIS/H100-känslighet",
                                  "A2 – gran-SIS/H100-känslighet")):
  anchors=[]
  for year in ("2015","2018"):
   d=rob[year]["model_diagnostics"][code]
   require(not d["2010_MAE_screen_is_physical_accuracy_metric"],
           "Modeled reference incorrectly promoted to field")
   anchors.append({"source_anchor":year,
       "mae_against_other_2010_model_product_not_field_error":
          d["2010_cross_product_MAE_tTS_ha_not_true_error"],
       "relative_mae_change_vs_A0_percent":
          d["relative_MAE_change_against_A0_in_2010_reference_percent"],
       "not_a_selection_score":True})
  models.append({"code":code,"label":label,"role":"referens" if code=="A0_constant" else "kanslighetsalternativ",
                 "field_accuracy_rank":None,"cross_product_2010":anchors})
 sens=[]
 for level in s["sensitivity"]:
  row=level["species"]
  delta=row[3]["standardized_common_support_tTS_ha"]-row[0]["standardized_common_support_tTS_ha"]
  loo=level["leave_one_20km_block_out"]
  require(loo["range_is_statistical_confidence_interval"] is False
          and loo["blandad_minus_tall_min_tTS_ha"]<=delta<=loo["blandad_minus_tall_max_tTS_ha"],
          "Leave-block sensitivity range inconsistent")
  sens.append({"threshold":level["threshold"],"matched_cells":level["matched_cells"],
               "fraction_of_locked_population":level["matched_fraction_full"],
               "matched_20km_blocks":level["matched_20km_blocks"],
               "matched_species_strata":level["matched_strata"],
               "standardized_blandad_minus_tall_tTS_ha":delta,
               "leave_one_block_out_min":loo["blandad_minus_tall_min_tTS_ha"],
               "leave_one_block_out_max":loo["blandad_minus_tall_max_tTS_ha"],
               "CI_or_causal_effect":False})
 ident=r["source_validity_and_cross_product_disagreement"]
 return {
  "status":STATUS,
  "source_reports":{k:"docs/data/"+name for k,name in {
    "a0a2":"biomass_a0_a2_locked_experiment_339.json",
    "robust":"biomass_source_robustness_341.json",
    "product":"paired_biomass_product_strata_344.json",
    "species":"paired_biomass_species_height_345.json",
    "matched":"matched_biomass_species_height_346.json",
    "sensitivity":"biomass_matching_sensitivity_347.json",
    "nfi":"heureka_nfi_independent_validation_gate_334.json"}.items()},
  "analysis_crs":"EPSG:3006","cell_size_m":25,
  "locked_cells":LOCKED,"locked_area_ha":AREA,
  "input_is_verified_aggregate_not_new_raster_or_field_measurement":True,
  "two_anchor_diagnostic":{
   "SLU2015_mean_tTS_ha":p["overall"]["mean_SLU2015_tTS_ha"],
   "SGD2_mean_tTS_ha":p["overall"]["mean_SGD2_tTS_ha"],
   "SGD2_minus_SLU2015_tTS_ha":p["overall"]["mean_SGD2_minus_SLU2015_tTS_ha"],
   "relative_difference_of_means_pct":p["overall"]["relative_difference_of_means_pct"],
   "absolute_pairwise_difference_not_field_MAE":p["overall"]["mean_absolute_product_difference_tTS_ha_not_field_MAE"],
   "different_model_production_and_component_equivalence_not_confirmed":True,
   "this_is_not_observed_2015_2018_growth":True},
  "source_2010_reference":{
   "missing_on_locked_cells":ident["2010_model_product_reference_missing_on_locked_cells"],
   "missing_fraction_of_locked":ident["2010_model_product_reference_missing_fraction_of_locked"],
   "2010_kNN_model_product_is_not_independent_field_reference":True,
   "missingness_may_be_nonrandom":True},
  "model_options":models,
  "matched_species_sensitivity":sens,
  "independent_validation":{
   "plot_date_pixel_and_area_harmonized":False,
   "training_holdout_independence_verified":False,
   "stand_or_plot_representative_Lulea_biomass_error_available":False,
   "component_equivalence_verified_between_all_anchors":False,
   "physical_growth_model_ranking_possible":False,
   "blocked_by":"PR334 NFI field-inventory independence/position/date and PR341 original biomass component uncertainties"},
  "decision_gates":{
   "keep_A0_as_reference_without_claiming_true_accuracy":True,
   "keep_A1_and_both_A2_as_unvalidated_sensitivity":True,
   "permit_new_V4":False,
   "permit_source_ratio_8_73_as_growth_or_bias_correction":False,
   "permit_CI_from_17_block_deletions":False,
   "permit_field_accuracy_ranking":False,
   "V2_V3_changed":False,
   "pause_further_unvalidated_age_height_species_model_iterations":True,
   "resume_only_if":[
     "Independent dated plot/stand biomass measurements represent the Lulea target population",
     "2010/2015/SGD2 training overlap or a genuine spatial holdout is established",
     "Exact biomass component definitions and scan-date lineage are harmonized",
     "Method predefines 20km spatial validation and uncertainty/calibration criteria"
   ],
   "stopping_rationale":"PR341-347 add robust product-to-product structure but no independent physical validation; adding covariates cannot establish which product or backcast is closer to truth.",
   "marginal_information_gain_new_unvalidated_V4":"LOW_WITHOUT_NEW_INDEPENDENT_EVIDENCE",
   "next_priority":"Resolve source component equivalence and independent dated field/plot holdout, not new physical growth complexity."
  },
  "method_warnings":[
   "A0's lowest 2010 cross-generation model-to-model MAE is NOT validation of accurate historical growth.",
   "Modeled biomass, species, raw HGV and modeled age may share estimator inputs and unverified units.",
   "Matched 10-100-cell analysis changes common-support population substantially.",
   "No recorded logging does not exclude other disturbances or missing events."
  ],
  "decision":"STOP_NEW_PHYSICAL_V4_AND_NO_MODEL_RANKING_UNTIL_INDEPENDENT_VALIDATION"
 }

def main():
 p=argparse.ArgumentParser()
 for key in EXPECTED: p.add_argument("--"+key,required=True,type=Path)
 p.add_argument("--output",required=True,type=Path)
 opts=p.parse_args()
 result=run({key:json.loads(getattr(opts,key).read_text(encoding="utf-8")) for key in EXPECTED})
 opts.output.parent.mkdir(exist_ok=True,parents=True)
 opts.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
 print("PASS_BIOMASS_DECISION_STOP_348",json.dumps({
 "locked_cells":result["locked_cells"],"models":len(result["model_options"]),
 "matched_thresholds":[x["threshold"] for x in result["matched_species_sensitivity"]],
 "new_V4":result["decision_gates"]["permit_new_V4"]}))
if __name__=="__main__":main()
