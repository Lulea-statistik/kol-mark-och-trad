#!/usr/bin/env python3
"""PR307: distinguish same-cell 2015/SGD2 product difference from 306 scenarios.

Not a harmonized temporal growth estimate. Both sources are modeled products.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from audit_historical_biomass_uncertainty_budget_306 import compute as compute306
ROOT=Path(__file__).resolve().parents[1]
def main():
  ap=argparse.ArgumentParser()
  ap.add_argument("--output",type=Path,required=True)
  a=ap.parse_args()
  anchor=json.loads((ROOT/"docs/data/biomass_full_forest_locked_anchor_backcast_275.json").read_text(encoding="utf-8"))
  model=compute306()
  assert anchor["status"]=="REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH"
  assert anchor["analysis_crs"]=="EPSG:3006" and anchor["cell_size_m"]==25
  assert model["analysis_crs"]=="EPSG:3006" and model["cell_size_m"]==25
  assert anchor["locked_2003_2018_no_registered_harvest_cells"]==1286044
  assert anchor["cohort_is_fixed_across_all_target_years"]
  assert not anchor["2015_and_2018_biomass_product_components_harmonized"]
  assert model["cross_anchor_year_comparisons_are_same_pixels"] is False
  a15=anchor["locked_2015_model_product_raw_sum"]
  a18=anchor["locked_2018_model_product_raw_sum"]
  assert math.isclose(a18-a15,anchor["same_cells_2018_minus_2015_raw_product_sum_not_growth"],abs_tol=.01)
  locked_fraction=(a18-a15)/a15
  groups=[]
  for b in anchor["geographic_20km_blocks"]:
    n=b["cells"]
    val15=b["sum2015"];val18=b["sum2018"]
    if n<=0:continue
    assert math.isclose(val18-val15,b["paired_delta"],abs_tol=.01)
    groups.append({
      "east_block":b["east_block"],"north_block":b["north_block"],
      "paired_cells":n,"paired_area_ha":n*.0625,
      "2015_original_model_density_mean":val15/n,
      "2018_original_model_density_mean":val18/n,
      "mean_difference_2018_minus_2015_not_growth":(val18-val15)/n,
      "source_product_ratio_2018_vs_2015":val18/val15 if val15>0 else None,
      "relative_difference_2018_minus_2015_of_2015":(val18-val15)/val15 if val15>0 else None,
      "difference_is_biological_growth":False
    })
  assert sum(x["paired_cells"] for x in groups)==1286044
  assert math.isclose(sum(b["sum2015"] for b in anchor["geographic_20km_blocks"]),a15,rel_tol=1e-10)
  assert math.isclose(sum(b["sum2018"] for b in anchor["geographic_20km_blocks"]),a18,rel_tol=1e-10)
  reliable=[x for x in groups if x["paired_cells"]>=1000]
  contrast=model["overlapping_year_anchor_contrast"]
  overlap=[]
  for year in range(2003,2016):
    v=contrast[str(year)]
    assert not v["same_pixel_cohort_cross_anchor_proven"] and not v["source_product_harmonized"]
    overlap.append({"year":year,
      "different_cohort_model_scenario_2018_vs_2015_absolute_fraction":v["absolute_fraction_of_2015_value"],
      "same_locked_cohort_original_product_relative_difference":locked_fraction,
      "difference_of_relative_percentages_is_attributable_to_cell_population":False,
      "same_locked_cohort_forecast_2003_to_2015_true_growth_verified":False})
  cross2015=contrast["2015"]["absolute_fraction_of_2015_value"]
  report={
    "status":"VERIFIED_PAIR_SAME_CELLS_2015_SGD2_PRODUCT_VS_CROSS_COHORT_306_SCENARIOS_307",
    "analysis_crs":"EPSG:3006","cell_size_m":25,
    "common_locked_population_cells":1286044,
    "common_locked_population_area_ha":anchor["locked_area_ha"],
    "source_anchor_2015_raw_density_mean_tTS_per_ha":anchor["locked_2015_model_product_raw_mean"],
    "source_anchor_2018_raw_density_mean_tTS_per_ha":anchor["locked_2018_model_product_raw_mean"],
    "same_locked_cohort_raw_mean_delta_tTS_per_ha_not_growth":anchor["same_cells_2018_minus_2015_raw_product_mean_not_growth"],
    "same_locked_cohort_relative_original_product_difference":locked_fraction,
    "different_cohort_2015_target_scenario_relative_difference":cross2015,
    "these_two_differences_decomposed_as_exact_population_effect":False,
    "same_pixel_locked_comparison_has_no_geographic_sampling_composition_difference":True,
    "source_product_components_physically_harmonized":False,
    "source_observation_dates_verified_pixelwise":False,
    "same_grid_comparison_is_true_biomass_growth":False,
    "source_product_and_method_shift_may_explain_difference":True,
    "block_count":len(groups),
    "blocks_with_at_least_1000_paired_cells":len(reliable),
    "blocks_with_positive_model_difference_at_least_1000":sum(x["mean_difference_2018_minus_2015_not_growth"]>0 for x in reliable),
    "block_results":groups,
    "scenario_comparisons_for_overlapping_nominal_targets":overlap,
    "causal_growth_calibration_approved":False,
    "physical_V4_approved":False,
    "decision":"Use same 1286044 grid cells for original product level comparisons: distinguish ~8.7pct 2015/2018 source difference from ~12.1pct different-cohort modeled historical scenario comparison. Do not equate either to observed growth, nor subtract them as a measured population effect. Next: verify product component equivalence, observation-date lineage, or independent field plot to identify a growth parameter."
  }
  a.output.parent.mkdir(exist_ok=True,parents=True)
  a.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
  print("PASS_PAIRED_ORIGINAL_BIOMASS_ANCHORS_307",json.dumps({
     "same_cells":1286044,
     "same_cell_raw_product_percent":locked_fraction*100,
     "different_cohort_2015_target_scenario_percent":cross2015*100,
     "blocks":len(groups),
     "reliable_blocks":len(reliable),
     "reliable_positive":report["blocks_with_positive_model_difference_at_least_1000"]},ensure_ascii=False))
if __name__=="__main__":
  main()
