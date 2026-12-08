#!/usr/bin/env python3
"""PR251: provenance evidence ledger, not proof of physical biomass change."""
from pathlib import Path
import json
import math

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    with (ROOT / path).open(encoding="utf-8") as f:
        return json.load(f)
def require(cond, msg):
    if not cond:
        raise AssertionError(msg)

def main():
    p231 = read("docs/data/biomass_original_sgd2_lineage_231.json")
    p243 = read("docs/data/sgd3_lulea_scan_index_dates_243.json")
    p247 = read("docs/data/biomass_sgd3_nonharvest_age_sis_blocks_247.json")
    p249 = read("docs/data/biomass_physical_version_gate_249.json")
    require(p231["original_SLU_SGD2_BIO_geotiff_single_band_verified"] is True, "SGD2 header")
    require(p231["SGD2_originals"]["original_sgd2_biomass"]["actual_header"]["native_resolution_m"] == [10.0,10.0], "SGD2 10m original")
    require(p231["SGD2_originals"]["original_sgd2_biomass"]["actual_header"]["crs_verified_EPSG3006"], "SGD2 CRS")
    require(p231["kssk_2_5km_scan_tiles_to_exact_SLU_BIO_pixel_provenance_verified"] is False, "SGD2 pixel lineage unresolved")
    require(p243["source_is_2_5km_tile_metadata_not_pixel_level_raster_date"] is True, "SGD3 index precision")
    require(p243["match_to_archived_SGD3_biomass_pixel_performed"] is False, "SGD3 pixel link unresolved")
    require(p243["source_boundary_crs"]=="EPSG:4326" and p243["raster_crs"]=="EPSG:3006", "SGD3 metadata CRS")
    require(p247["analysis_crs"]==p249["fixed_sample_crs"]=="EPSG:3006", "pilot CRS")
    require(p247["original_matched_no_registered_2003_2025_cells"]==75423, "pilot cohort")
    require(p247["source_products_biomass_component_equivalence_verified"] is False, "component status")
    require(p249["model_governance"]["physical_annual_biomass_2003_2025_accepted"] is False, "historical gate")
    require(math.isclose(p247["all"]["raw_mean_biomass"]["SGD3"],98.62646413196009,rel_tol=1e-10),"source anchor")
    sources = {
      "SLU2015_Biomass_leaf":{
         "exact_file":"https://gis.slu.se/data/slu_forest_map/2015/data/Biomass_leaf.tif",
         "nominal_year":2015,"declared_unit":"ton TS/ha",
         "documented_above_stump_wood_branches_tops":True,
         "foliage_inclusion_identical_to_SGD2_and_SGD3":None,
         "local_acquisition_date_link_to_exact_raster":False,
         "native_crs":"EPSG:3006","native_resolution_m":12.5,
         "evidence":"docs/biomassa-kallgranskning-komponenter-och-nollregler-2010-2018.md"
      },
      "SGD2_BIO":{
         "exact_file":p231["SGD2_originals"]["original_sgd2_biomass"]["source_url"],
         "nominal_year":2018,"declared_unit":"ton TS/ha",
         "documented_above_stump_wood_branches_tops":True,
         "foliage_inclusion_identical_to_SLU2015_and_SGD3":None,
         "local_acquisition_date_link_to_exact_raster":False,
         "native_crs":"EPSG:3006","native_resolution_m":10,
         "official_index_scanning_year":2018,
         "date_precision":"2.5km index only, not verified per biomass pixel",
         "evidence":"docs/data/biomass_original_sgd2_lineage_231.json"
      },
      "SGD3_archived":{
         "exact_file":"See archived source and release PR242; pixel-to-index linkage not verified",
         "nominal_year":2025,"declared_unit":"ton TS/ha (product-level; exact component equivalence unresolved)",
         "documented_above_stump_wood_branches_tops":None,
         "foliage_inclusion_identical_to_SLU2015_and_SGD2":None,
         "local_acquisition_date_link_to_exact_raster":False,
         "native_crs":None,"native_resolution_m":None,
         "official_index_scanning_year":2025,
         "date_precision":"2.5km official index in Lulea, not verified for each SGD3 biomass pixel",
         "evidence":"docs/data/sgd3_lulea_scan_index_dates_243.json"
      }
    }
    result={
      "status":"SOURCE_METADATA_GAP_REGISTER_NOT_PHYSICAL_GROWTH",
      "evidence":["docs/biomassa-kallgranskning-komponenter-och-nollregler-2010-2018.md","docs/data/biomass_original_sgd2_lineage_231.json","docs/data/sgd3_lulea_scan_index_dates_243.json","docs/data/biomass_sgd3_nonharvest_age_sis_blocks_247.json","docs/data/biomass_physical_version_gate_249.json"],
      "pilot_cells":75423,"pilot_crs":"EPSG:3006",
      "sources":sources,
      "hard_gates":{
          "all_three_identical_biomass_component_definition_confirmed":False,
          "all_three_exact_product_observation_dates_confirmed":False,
          "all_three_original_raster_product_lines_confirmed":False,
          "historic_age_2018_to_2025_not_leaking_future_data":False,
          "independent_field_biomass_validation_present":False,
          "authorize_physical_v2":False
      },
      "open_producer_questions":[
       {"recipient":"SLU","product":"2015 Biomass_leaf.tif","question":"Confirm needles and deciduous leaves, original biomass functions and height/zero rule for the exact archived raster."},
       {"recipient":"SLU and Skogsstyrelsen","product":"SGD2_BIO.tif, original 10m","question":"Confirm exact version, modeled components, needles/leaves, and tile-to-raster scan source/date lineage."},
       {"recipient":"Skogsstyrelsen","product":"archived SGD3 Omdrev3 Lulea biomass","question":"Confirm exact release pixel component definition and producer-documented link to scan dates or mosaic UnixDay; distinguish index dates from raster pixel dates."}
      ],
      "no_new_raster_operation":True,
      "not_a_growth_series":True,
      "decision":"STOP_NEW_PHYSICAL_MODEL_PENDING_PRODUCER_EVIDENCE"
    }
    out=ROOT/"docs/data/biomass_component_time_lineage_251.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_SOURCE_METADATA_GAP_251")

if __name__=="__main__":
    main()
