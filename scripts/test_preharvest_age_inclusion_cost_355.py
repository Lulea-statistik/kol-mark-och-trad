#!/usr/bin/env python3
"""PR355 regression: exclusion can be as harmful as including uncertain model products."""
import argparse,json,math
from pathlib import Path
import numpy as np
from audit_preharvest_age_inclusion_cost_355 import (
 calculate_scenarios,common_support,add_stats,summarise,empty,STATUS,SCENARIOS,MAX_DISAGREEMENT)

def synthetic():
 a=np.array([[80.,80.,np.nan,20.],
             [85.,200.,60.,np.nan],
             [90.,np.nan,62.,np.nan]])
 s,n,gap=calculate_scenarios(a)
 assert n.tolist()==[3,2,2,1]
 assert np.allclose(s["A_strict"][:1],[85.])
 assert np.isnan(s["A_strict"][1]) and s["A_strict"][2]==61.
 assert np.isnan(s["A_strict"][3])
 assert s["B_balanced"][1]==140. and s["C_inclusive"][1]==140.
 assert s["B_balanced"][3]==20.
 # Regression: two older sources agree but nearest-source D is absent.
 a=np.array([[80.,80.,np.nan],[85.,85.,np.nan],[np.nan,90.,np.nan]])
 s,_,_=calculate_scenarios(a)
 s["D_nearest_pre_event_354"]=a[2]
 common=common_support(s)
 assert common.tolist()==[False,True,False]
 assert np.isfinite(s["A_strict"]).sum()==2
 for v in s.values():
  acc=empty();add_stats(acc,v[common]);stats=summarise(acc)
  assert stats["cells"]==1 and sum(stats["age_class_counts"].values())==1
  json.dumps(stats,allow_nan=False)
 assert MAX_DISAGREEMENT==15
 print("PASS_SYNTHETIC_355_INCLUSION_VS_OMISSION")

def verify(report):
 j=json.loads(report.read_text(encoding="utf-8"))
 assert j["status"]==STATUS
 assert j["analysis_crs"]=="EPSG:3006" and j["original_age_crs"]=="EPSG:3021"
 assert j["cell_size_m"]==25
 assert j["all_original_age_raster_grids_fully_reprojected_to_harvest_grid"]
 assert j["source_original_years"]==[2000,2005,2010]
 assert j["registered_first_cut_cells"]==j["source_PR354_total_registered_cells"]>0
 assert [x["year"] for x in j["annual"]]==list(range(2003,2019))
 assert set(j["aggregate_on_each_strategy_support"])==set(SCENARIOS)
 assert j["aggregate_on_each_strategy_support"]["B_balanced"]["cells"]==j["aggregate_on_each_strategy_support"]["C_inclusive"]["cells"]
 assert 0<j["aggregate_on_each_strategy_support"]["D_nearest_pre_event_354"]["cells"]<=j["aggregate_on_each_strategy_support"]["B_balanced"]["cells"]
 assert 0<j["aggregate_on_each_strategy_support"]["A_strict"]["cells"]<=j["aggregate_on_each_strategy_support"]["B_balanced"]["cells"]
 assert all(x["by_strategy"]["A_strict"]["cells"]<=x["by_strategy"]["B_balanced"]["cells"] for x in j["annual"])
 assert j["identical_strict_support_definition"]=="intersection_of_all_four_finite_estimates_within_A_strict"
 for x in j["annual"]:
  n=x["on_identical_strict_support"]["A_strict"]["cells"]
  assert n==x["by_strategy"]["A_strict"]["cells"]-x["strict_cells_missing_nearest_reference"]
  assert all(x["on_identical_strict_support"][s]["cells"]==n<=x["by_strategy"][s]["cells"] for s in SCENARIOS)
 for s in SCENARIOS:
  assert sum(x["on_identical_strict_support"][s]["cells"] for x in j["annual"])==j["aggregate_on_identical_strict_support"][s]["cells"]
 for group in [j["aggregate_on_each_strategy_support"],j["aggregate_on_identical_strict_support"]]+[x[k] for x in j["annual"] for k in ("by_strategy","on_identical_strict_support")]+[x["by_strategy"] for x in j["20km_age_by_strategy"]]:
  for v in group.values():
   assert sum(v["age_class_counts"].values())==v["cells"]
   for k in ("mean_modelled_age_years","sd_modelled_age_years"):
    assert (v[k] is None if v["cells"]==0 else math.isfinite(v[k]))
 for s in SCENARIOS:
  assert sum(x["by_strategy"][s]["cells"] for x in j["annual"])==j["aggregate_on_each_strategy_support"][s]["cells"]
  assert sum(b["by_strategy"][s]["cells"] for b in j["20km_age_by_strategy"])==j["aggregate_on_each_strategy_support"][s]["cells"]
  assert math.isclose(j["aggregate_on_each_strategy_support"][s]["area_ha"],
                      j["aggregate_on_each_strategy_support"][s]["cells"]*.0625)
 assert sum(x["registered_first_cut_cells"] for x in j["annual"])==j["registered_first_cut_cells"]
 assert j["A_strict_threshold_is_empirically_validated"] is False
 for key in ("balanced_weights_derived_from_independent_field_accuracy",
             "actual_field_truth_used","empirical_accuracy_ranking_available",
             "2000_2002_harvest_events_complete","2000_model_imagery_date_verified",
             "blocks_are_independent_field_validation",
             "biomass_A0_A2_modified","V2_V3_changed","physical_V4_authorized"):
  assert j[key] is False,key
 assert j["no_source_scenario_is_selected_as_objectively_best"]
 assert j["exclusion_cost_measured_as_coverage_and_selection_difference_not_prediction_error"]
 print("PASS_REAL_INCLUSION_COST_355",
       {s:j["aggregate_on_each_strategy_support"][s]["cells"] for s in SCENARIOS})
if __name__=="__main__":
 p=argparse.ArgumentParser()
 p.add_argument("--report",type=Path)
 p.add_argument("--synthetic",action="store_true")
 a=p.parse_args()
 synthetic()
 if not a.synthetic:
  assert a.report is not None
  verify(a.report)
