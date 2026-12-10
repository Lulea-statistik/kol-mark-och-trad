#!/usr/bin/env python3
"""#289: evidence-based gate for SLU2015/SGD2 comparability and scan timing.
Never infer biological growth or harmonize unknown foliage with a numeric factor.
"""
import argparse,json,math
from pathlib import Path
from audit_biomass_component_comparability import audit

ROOT=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))
def require(ok,why):
    if not ok:raise ValueError(why)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    opt=p.parse_args()
    comp=audit()
    sg=read("docs/data/biomass_original_sgd2_lineage_231.json")
    tiles=read("docs/data/sgd2_omdrev2_skanningsdatum_2018_qa.json")
    anchors=read("docs/data/biomass_full_forest_locked_anchor_backcast_275.json")
    ready=read("docs/data/biomass_historical_regression_readiness_223.json")
    structure=read("docs/data/biomass_full_forest_structure_block_validation_277.json")
    require(comp["comparability"]["tonnes_dry_matter_per_hectare_same_unit"],"Unit comparability missing")
    require(comp["comparability"]["above_stump_wood_branches_tops_common_to_product_descriptions"],"Shared above-stump component evidence changed")
    for f in ("same_conifer_needles_inclusion_all_years","same_deciduous_leaves_inclusion_all_years","same_height_based_zero_rule_all_years"):
        require(comp["comparability"][f] is None,"Unknown component was silently resolved: "+f)
    require(not comp["comparability"]["verified_method_harmonized_time_change"],"Method change not harmonized")
    require(sg["original_SLU_SGD2_BIO_geotiff_single_band_verified"],"Original SGD2 header missing")
    require(sg["SGD2_originals"]["original_sgd2_biomass"]["actual_header"]["crs_verified_EPSG3006"],"Native CRS mismatch")
    require(sg["SGD2_originals"]["original_sgd2_biomass"]["actual_header"]["native_resolution_m"]==[10,10],"Original SGD2 resolution mismatch")
    require(not sg["kssk_2_5km_scan_tiles_to_exact_SLU_BIO_pixel_provenance_verified"],"SGD2 scan lineage unexpectedly changed")
    require(tiles["source_crs"]=="EPSG:3006" and tiles["target_crs"]=="EPSG:3006" and tiles["grid_cell_size_m"]==25,"Scan index CRS/working grid mismatch")
    require(tiles["omdrev2_scan_years_tile_count"]=={"2018":614},"Scan index counts changed")
    require(tiles["date_precision"].startswith("source 2.5km index polygon"),"Misleading pixel date")
    require(anchors["analysis_crs"]=="EPSG:3006" and anchors["cell_size_m"]==25,"Anchor analysis grid mismatch")
    require(anchors["locked_2003_2018_no_registered_harvest_cells"]==1286044,"Locked forest changed")
    require(not anchors["2015_and_2018_biomass_product_components_harmonized"],"Products unexpectedly harmonized")
    require(not ready["GIS_target_independent_biomass_reference"],"Independent calibration not verified")
    require(not ready["physical_units_validation_sufficient"],"Physical validation gate changed")
    require(not structure["physical_v2_approved"],"Physical V2 not approved")
    require({x["anchor"] for x in structure["anchors"]}=={2015,2018},"Anchor set changed")
    report={
      "status":"2015_SGD2_SOURCE_COMPONENT_AND_TIME_GATES_289_NO_PHYSICAL_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "biomass_anchors":[2015,2018],"locked_cells":1286044,
      "common_documented_unit":"ton TS/ha",
      "product_components":{
        "above_stump_wood_branches_tops_documented":True,
        "stumps_roots_excluded_in_product_descriptions":True,
        "needles_same_in_exact_originals_verified":False,
        "deciduous_leaves_same_in_exact_originals_verified":False,
        "zero_height_rule_equivalent_verified":False,
        "same_estimation_method_verified":False,
        "physically_harmonized_product_series":False},
      "observation_time":{
        "SLU2015_exact_biomass_pixel_date_verified":False,
        "SGD2_official_2_5km_tiles_intersecting_lulea":tiles["dated_omdrev2_tiles_intersecting_lulea"],
        "SGD2_official_index_earliest_date":tiles["earliest_scan_date"],
        "SGD2_official_index_latest_date":tiles["latest_scan_date"],
        "SGD2_index_dated_2018_tile_count":tiles["omdrev2_scan_years_tile_count"]["2018"],
        "SGD2_BIO_pixel_to_official_tile_lineage_verified":False,
        "SGD2_BIO_per_pixel_observation_date_verified":False},
      "limitations":{
        "cross_product_raw_difference_is_biological_growth":False,
        "biomass_2015_2018_product_mean_physically_interchangeable":False,
        "growth_coefficient_calibrated":False,
        "independent_field_biomass_validation":False,
        "physical_historical_backcast_authorized":False,
        "2025_used_as_anchor":False,
        "2000_2005_volume_used_as_biomass_anchor":False},
      "decisions":{
        "retain_2015_M1_height_internal_product_screen":True,
        "retain_SGD2_M2_height_diameter_internal_product_screen":True,
        "do_not_build_M4_or_use_M3_as_growth":True,
        "allow_descriptive_per_product_raw_comparisons_with_warning":True,
        "allow_physical_historical_totals_or_growth":False},
      "needed_producer_evidence":[
        "SLU: exact 2015 Biomass_leaf needles/leaves, zero rule and biomass functions",
        "SLU/Skogsstyrelsen: exact SGD2_BIO foliage, components and algorithm version",
        "Skogsstyrelsen/SLU: original SGD2_BIO pixel/tile-to-Omdrev2 scan date lineage",
        "Independent field reference and matched biomass-component definitions before growth calibration"],
      "sources":[
        "scripts/audit_biomass_component_comparability.py",
        "docs/data/biomass_original_sgd2_lineage_231.json",
        "docs/data/sgd2_omdrev2_skanningsdatum_2018_qa.json",
        "docs/data/biomass_full_forest_locked_anchor_backcast_275.json",
        "docs/data/biomass_historical_regression_readiness_223.json",
        "docs/data/biomass_full_forest_structure_block_validation_277.json"],
      "decision":"STOP_PHYSICAL_HISTORICAL_GROWTH_289_PENDING_COMPONENT_TIME_AND_FIELD_EVIDENCE"
    }
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("PASS_2015_SGD2_DOCUMENTED_UNITS_289")
    print("PASS_SCAN_INDEX_NOT_PIXEL_DATE_289")
    print("PASS_NO_UNSUPPORTED_BIOMASS_GROWTH_289")
if __name__=="__main__":main()
