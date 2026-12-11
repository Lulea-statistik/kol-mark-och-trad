#!/usr/bin/env python3
"""PR308: audit evidence for physically comparable 2015 and SGD2 biomass components.

An unknown needle/leaf inclusion or observation-time lineage must never be
silently converted into a numeric bias-correction factor. Reads actual
source-metadata audit files and same-cell product comparison, not invented data.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from audit_biomass_component_comparability import audit as component_audit
from audit_paired_2015_2018_biomass_anchors_307 import main as unused_main
from audit_historical_biomass_uncertainty_budget_306 import compute as compute306

ROOT=Path(__file__).resolve().parents[1]
def load(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    opt=parser.parse_args()
    comp=component_audit()
    source=load("docs/data/biomass_original_sgd2_lineage_231.json")
    locked=load("docs/data/biomass_full_forest_locked_anchor_backcast_275.json")
    dates=load("docs/data/sgd2_omdrev2_skanningsdatum_2018_qa.json")
    oldgate=load("docs/data/biomass_component_time_gate_289.json") if (ROOT/"docs/data/biomass_component_time_gate_289.json").is_file() else None
    assume=compute306()
    require=lambda condition,msg: condition or (_ for _ in ()).throw(ValueError(msg))
    c=comp["comparability"]
    require(c["tonnes_dry_matter_per_hectare_same_unit"],"No common biomass physical unit")
    require(c["above_stump_wood_branches_tops_common_to_product_descriptions"],"Shared above-stump components not documented")
    require(c["no_stumps_or_roots_common_to_product_descriptions"],"Root/stump exclusion not documented")
    for field in ("same_conifer_needles_inclusion_all_years","same_deciduous_leaves_inclusion_all_years","same_height_based_zero_rule_all_years"):
        require(c[field] is None,"Unverified physical component unexpectedly certified: "+field)
    require(source["original_SLU_SGD2_BIO_geotiff_single_band_verified"],"SGD2 actual header changed")
    require(source["SGD2_originals"]["original_sgd2_biomass"]["actual_header"]["crs_verified_EPSG3006"],"SGD2 native CRS changed")
    require(source["SGD2_originals"]["original_sgd2_biomass"]["actual_header"]["native_resolution_m"]==[10,10],"SGD2 native res changed")
    require(source["kssk_2_5km_scan_tiles_to_exact_SLU_BIO_pixel_provenance_verified"] is False,"Pixel scan lineage unexpectedly changed")
    require(locked["locked_2003_2018_no_registered_harvest_cells"]==1286044,"Same-cell cohort changed")
    require(locked["cell_size_m"]==25 and locked["analysis_crs"]=="EPSG:3006","Same-cell analysis CRS changed")
    require(not locked["2015_and_2018_biomass_product_components_harmonized"],"Products unexpectedly harmonized")
    a=locked["locked_2015_model_product_raw_sum"]
    b=locked["locked_2018_model_product_raw_sum"]
    observed_product_delta_fraction=(b-a)/a
    require(.07<observed_product_delta_fraction<.11,"Same-cell product delta changed")
    require(assume["cross_anchor_year_comparisons_are_same_pixels"] is False,"Cross-cohort scenario status changed")
    product={
      "SLU2015_Biomass_leaf":{
         "exact_file":comp["sources"]["2015"]["specific_layer_identity"],
         "native_crs":"EPSG:3006","native_resolution_m":12.5,
         "unit":"ton TS/ha",
         "documented_stem_branches_tops_above_stump":True,
         "roots_and_stumps_excluded":True,
         "conifer_needles_included":None,
         "deciduous_leaves_included":None,
         "ground_area_mean_height_below_3m_zero_rule_documented":True,
         "exact_same_zero_rule_as_SGD2_verified":False,
         "method_family":"SLU Skogskarta 2015 kNN using Sentinel2 and national 3D surface model",
         "exact_pixel_observation_date_verified":False,
         "source_doc_url":comp["sources"]["2015"]["url"]
      },
      "SGD2_BIO":{
         "exact_file":comp["sources"]["2018"]["specific_layer_identity"],
         "native_crs":"EPSG:3006","native_resolution_m":10,
         "unit":"ton TS/ha",
         "documented_stem_branches_tops_above_stump":True,
         "roots_and_stumps_excluded":True,
         "conifer_needles_included":None,
         "deciduous_leaves_included":None,
         "ground_area_mean_height_below_3m_zero_rule_documented":True,
         "exact_same_zero_rule_as_SLU2015_verified":False,
         "method_family":"Skogliga grunddata omdrev 2: laser/NFI-based model; not SLU Skogskarta 2018 species-share product",
         "official_2_5km_scan_year":2018,
         "exact_pixel_observation_date_verified":False,
         "original_geotiff_header_verified":True,
         "source_doc_url":comp["sources"]["2018"]["url"]
      }
    }
    unsolved=[
      {"topic":"needles","problem":"Does exact 2015 Biomass_leaf and exact SGD2_BIO include conifer needles?","source_producer":"SLU/Skogsstyrelsen","model_correction_factor_identified":False},
      {"topic":"deciduous leaves","problem":"Are broadleaved leaves included in either exact original model output and which sampling season?","source_producer":"SLU/Skogsstyrelsen","model_correction_factor_identified":False},
      {"topic":"3m height threshold","problem":"Does the documented <=3m masking use the same height statistic and stage in both models?","source_producer":"SLU/Skogsstyrelsen","model_correction_factor_identified":False},
      {"topic":"model version","problem":"Which reference plots, dates, allometry and algorithm versions produced each exact original GeoTIFF?","source_producer":"SLU/Skogsstyrelsen","model_correction_factor_identified":False},
      {"topic":"source acquisition dates","problem":"Can pixel/tile observation dates be linked to the exact source products? 2018 official tiles alone do not prove this.","source_producer":"SLU/Skogsstyrelsen","model_correction_factor_identified":False},
    ]
    report={
      "status":"SOURCE_EVIDENCE_2015_SGD2_COMPONENTS_UNKNOWN_AND_PRODUCT_DELTA_NOT_GROWTH_308",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "identical_locked_2015_2018_model_cells":1286044,
      "identical_locked_area_ha":80377.75,
      "same_cells_2015_source_mean_tTS_per_ha":locked["locked_2015_model_product_raw_mean"],
      "same_cells_2018_source_mean_tTS_per_ha":locked["locked_2018_model_product_raw_mean"],
      "same_cells_source_difference_fraction_not_growth":observed_product_delta_fraction,
      "same_cells_difference_is_biological_growth":False,
      "shared_unit_tTS_per_ha_source_documented":True,
      "shared_above_stump_stem_branch_tops_documented":True,
      "stumps_roots_excluded_in_both_source_descriptions":True,
      "same_foliage_inclusion_verified":False,
      "same_height_threshold_mask_implementation_verified":False,
      "same_model_family_and_training_data_verified":False,
      "same_exact_pixel_observation_date_verified":False,
      "SGD2_pixel_time_linked_to_official_2_5km_tile":False,
      "SLU_2018_species_proportions_are_SGD2_BIO":False,
      "known_producer_questions":unsolved,
      "products":product,
      "fitted_numeric_component_bias_correction":None,
      "component_bias_estimated_as_remainder_of_8_73pct":False,
      "possible_forest_growth_not_excluded":True,
      "possible_method_product_bias_not_excluded":True,
      "original_biomass_raster_clips_reestimated":False,
      "official_producer_reconfirmation_from_2026":False,
      "physical_historical_growth_model_authorized":False,
      "V4_authorized":False,
      "decision":"Component definition is partially documented but equivalence of foliage, height mask and source model lineage remains unverified. Keep +8.73pct as paired original MODEL PRODUCT difference, not net growth. Next verification should seek producer clarification or independent plot-level biomass for exact products. Do not invent a numeric foliage bias correction."
    }
    if oldgate is not None:
        report["existing_289_component_gate_reused"]=True
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_ORIGINAL_2015_SGD2_COMPONENT_EVIDENCE_308",
      json.dumps({"locked_cells":1286044,"source_delta_pct":observed_product_delta_fraction*100,
                  "open_producer_questions":len(unsolved),"product_definitions_unresolved":True},ensure_ascii=False))
if __name__=="__main__":
    main()
