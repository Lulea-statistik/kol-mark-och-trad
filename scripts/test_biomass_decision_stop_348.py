#!/usr/bin/env python3
"""PR348 locked-source checks: physical truth is never inferred from product comparisons."""
import argparse,json,math
from pathlib import Path
from audit_biomass_decision_stop_348 import STATUS,LOCKED,AREA,THRESHOLDS,MODEL_CODES,EXPECTED,run

def verify(doc,sources):
 assert doc==run(sources),"Current published evidence no longer reconstructs the decision"
 assert doc["status"]==STATUS
 assert doc["analysis_crs"]=="EPSG:3006" and doc["cell_size_m"]==25
 assert doc["locked_cells"]==LOCKED and doc["locked_area_ha"]==AREA
 assert doc["input_is_verified_aggregate_not_new_raster_or_field_measurement"]
 assert len(doc["model_options"])==4
 assert tuple(x["code"] for x in doc["model_options"])==MODEL_CODES
 assert all(x["field_accuracy_rank"] is None for x in doc["model_options"])
 assert all(len(x["cross_product_2010"])==2 for x in doc["model_options"])
 assert [x["threshold"] for x in doc["matched_species_sensitivity"]]==list(THRESHOLDS)
 assert all(x["CI_or_causal_effect"] is False for x in doc["matched_species_sensitivity"])
 assert doc["source_2010_reference"]["missing_on_locked_cells"]==81711
 assert not doc["independent_validation"]["physical_growth_model_ranking_possible"]
 gate=doc["decision_gates"]
 assert gate["keep_A0_as_reference_without_claiming_true_accuracy"]
 assert gate["keep_A1_and_both_A2_as_unvalidated_sensitivity"]
 assert gate["pause_further_unvalidated_age_height_species_model_iterations"]
 for k in ("permit_new_V4","permit_source_ratio_8_73_as_growth_or_bias_correction",
           "permit_CI_from_17_block_deletions","permit_field_accuracy_ranking","V2_V3_changed"):
  assert gate[k] is False,k
 a=doc["two_anchor_diagnostic"]
 assert math.isclose(a["relative_difference_of_means_pct"],8.725206017537587,abs_tol=1e-8)
 assert math.isclose(a["SGD2_minus_SLU2015_tTS_ha"],8.032408955363666,abs_tol=1e-8)
 assert a["this_is_not_observed_2015_2018_growth"]
 assert doc["decision"]=="STOP_NEW_PHYSICAL_V4_AND_NO_MODEL_RANKING_UNTIL_INDEPENDENT_VALIDATION"
 print("PASS_348_SOURCE_VERIFIED_DECISION_NO_FALSE_MODEL_SELECTION")

if __name__=="__main__":
 p=argparse.ArgumentParser()
 for key in EXPECTED:p.add_argument("--"+key,required=True,type=Path)
 p.add_argument("--report",required=True,type=Path)
 a=p.parse_args()
 src={key:json.loads(getattr(a,key).read_text(encoding="utf-8")) for key in EXPECTED}
 verify(json.loads(a.report.read_text(encoding="utf-8")),src)
