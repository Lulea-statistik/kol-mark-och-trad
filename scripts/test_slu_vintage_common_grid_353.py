#!/usr/bin/env python3
"""PR353 exact source and aggregate QA: model products not field measurement."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from audit_slu_vintage_common_grid_353 import ALL,STATUS,SPECIES

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--report",required=True,type=Path)
 opt=ap.parse_args()
 j=json.loads(opt.report.read_text(encoding="utf-8"))
 assert j["status"]==STATUS
 assert j["analysis_crs"]=="EPSG:3006" and j["cell_size_m"]==25
 assert j["original_source_crs_2000_2010"]=="EPSG:3021"
 assert j["original_source_crs_2015_SGD2"]=="EPSG:3006"
 assert j["full_source_raster_grids_reprojected_to_actual_working_grid"] is True
 assert j["source_product_count"]==15 and len(j["native_source_product_crs_resolution_sha256"])==15
 n=j["all_15_products_same_cell_support"]
 assert n>0 and math.isclose(j["same_cell_area_ha"],n*.0625)
 assert 0<j["strict_positive_volume_2000_2005_2010_subset_count"]<=n
 assert sum(j["species2000_class_on_same_cells_counts"].values())==n
 assert set(j["species2000_class_on_same_cells_counts"])=={
  "pine","spruce","deciduous","mixed","no_matching_species_volume"}
 assert sum(x["n"] for x in j["20km_common_support_blocks"])==n
 assert len(j["20km_common_support_blocks"])>=2
 assert len(j["source_pair_diagnostics"])==8
 assert all(v["n_same_cells"]==n for v in j["source_pair_diagnostics"].values())
 for source,v in j["all_product_on_15_product_common_cells"].items():
  assert v["count"]==n,source
 for src,v in j["all_product_valid_on_target_area"].items():
  assert v["count"]>=n,src
 assert [x["year"] for x in j["registered_annual_harvest_ha_whole_city_from_PR350"]]==list(range(2003,2019))
 for label in (
  "positive_volume_subset_is_validated_2003_forest_mask",
  "tree_species_2005_2010_2015_SGD2_same_source_products_archived",
  "raw_height_or_age_values_physical_units_independently_validated",
  "volume_units_and_components_equivalence_independently_verified",
  "observed_stand_growth_from_model_differences",
  "registered_harvest_overlaid_per_pixel",
  "20km_blocks_leave_one_out_gives_calibrated_CI",
  "SLU2000_P_G_semantics_verified",
  "SLU2000_exact_local_imagery_date_verified",
  "2015_SGD2_exact_same_year_acquisition_verified",
  "independent_NFI_field_plot_accuracy_test",
  "can_rank_generation_accuracy_or_assign_weights",
  "historic_2003_forest_mask_verified",
  "physical_V4_authorized","V2_V3_changed",
 ):
  assert j[label] is False,label
 assert j["species2000_class_not_field_truth"] is True
 assert j["height_2000_to_2015_mean_raw_ratio"]>5
 assert j["height_2000_2015_SGD2_source_unit_scale_mismatch_suspected"] is True
 assert j["height_cross_generation_physical_difference_authorized"] is False
 assert j["age_2000_2010_model_difference_is_verified_10_year_ageing"] is False
 assert j["age_comparison_needs_rejuvenation_harvest_and_generation_method_audit"] is True
 assert j["decision"]=="REPRODUCIBLE_DIAGNOSTIC_ONLY_NEED_FIELD_PLOTS_SOURCE_EPOCH_AND_HARVEST_PIXEL_OVERLAY_BEFORE_WEIGHTING"
 print("PASS_REAL_GEOREFERENCE_AND_UNWEIGHTED_2000_TO_SGD2_DIAGNOSTICS_353",n)
if __name__=="__main__":main()
