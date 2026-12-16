#!/usr/bin/env python3
"""PR351 verify original online directory, no unsupported 2003 forest mask."""
import argparse,json
from pathlib import Path
from audit_slu_forest_map_2000_351 import STATUS,REQUIRED,URL,audit

def preflight():
 html="<html><body>"+"".join('<a href="'+name+'">'+name+"</a>" for d in REQUIRED.values() for name in d.values())+"</body></html>"
 j=audit(html)
 assert j["required_tifs_found"]==20
 assert j["original_tif_count"]==20
 assert not j["biomass_tif_present_in_given_directory"]
 assert not j["independent_land_cover_tif_present_in_given_directory"]
 assert j["original_source_CRS_EPSG_verified_from_actual_tif_header"] is None
 assert not j["forest_area_2003_verified"]
 assert not j["year_2003_landcover_estimated"]
 print("PASS_351_SYNTHETIC_HTML_PARSER_ONLY")

def verify(j):
 assert j["status"]==STATUS
 assert j["source_directory"]==URL
 assert j["source_reference_year"]==2000
 assert j["original_source_listing_checked_live"] is True
 assert j["source_catalogue_expected_nominal_year_is_local_acquisition_date"] is False
 assert j["source_file_last_modified_is_acquisition_year"] is False
 assert j["required_tifs_found"]==20
 assert len(j["required_products"])==20
 assert set(x["filename"] for x in j["required_products"])==set(name for pair in REQUIRED.values() for name in pair.values())
 assert j["original_tif_count"]>=20
 assert all(x["native_raster_header_inspected"] is False for x in j["required_products"])
 assert all(x["native_CRS_EPSG_verified"] is None for x in j["required_products"])
 assert j["original_source_CRS_EPSG_verified_from_actual_tif_header"] is None
 assert j["expected_native_coordinate_family_from_directory"]=="Rt90"
 assert j["working_grid_target_crs"]=="EPSG:3006" and j["working_grid_cell_m"]==25
 for k in ("full_original_rastergrid_warp_to_working_crs_done",
           "original_2018_NMD_is_2003_forest_mask",
           "forest_area_2003_verified","plot_independent_validation_performed",
           "biomass_for_year_2000_observed_or_computed",
           "biomass_conversion_from_stem_volume_authorized",
           "year_2003_landcover_estimated",
           "catalogue_variant_G_P_semantics_verified"):
  assert j[k] is False,k
 assert j["biomass_tif_present_in_given_directory"] is False
 assert j["independent_land_cover_tif_present_in_given_directory"] is False
 assert j["decision"]=="CAN_TEST_2000_MODELLED_STRUCTURE_AND_COHORT_ELIGIBILITY_NOT_YET_2003_FOREST_AREA_OR_BIOMASS"
 print("PASS_351_LIVE_SLU_2000_CATALOGUE_GATE")
if __name__=="__main__":
 parser=argparse.ArgumentParser()
 parser.add_argument("--preflight",action="store_true")
 parser.add_argument("--report",type=Path)
 opt=parser.parse_args()
 preflight()
 if not opt.preflight:
  assert opt.report is not None
  verify(json.loads(opt.report.read_text(encoding="utf-8")))
