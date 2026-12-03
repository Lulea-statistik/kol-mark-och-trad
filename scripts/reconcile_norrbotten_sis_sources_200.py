#!/usr/bin/env python3
"""Reconcile unavailable direct SGD2 SIS paths with official county SIS ZIPs.

Header readability is NOT physical-unit validation, observation-year
verification, cellwise eligibility, or a historical biomass growth model.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
KEYS={"pine":"site_index_sgd2_pine","spruce":"site_index_sgd2_spruce"}
def reconcile(readiness,county):
    if readiness.get("status")!="REAL_AGE_SI_SOURCE_READINESS_NOT_HISTORICAL_STAND_GROWTH":
        raise ValueError("Wrong #199 historical source readiness data")
    if county.get("status")!="REAL_SIS_NORRBOTTEN_GIS_HEADER_AUDIT":
        raise ValueError("Wrong official Norrbotten county SIS header audit")
    if county.get("raster_pixels_read") is not False or county.get("gis_headers_verified")!=sum(
          bool(x.get("raster_header_verified")) for x in county.get("sources",{}).values()):
        raise ValueError("Source read coverage/provenance inconsistency")
    results={}
    for species,key in KEYS.items():
        direct=readiness["sources"][key]
        item=county["sources"][species]
        if direct.get("category")!="site" or direct.get("admissible_as_historical_biomass_growth_coefficient") is not False:
            raise ValueError("Direct source was incorrectly promoted to historical growth")
        if item.get("physical_units_verified") is not False or item.get("source_observation_year_verified") is not False:
            raise ValueError("Unexpected real historical source validation")
        if item.get("historical_2003_2010_valid") is not False:
            raise ValueError("Unwarranted historical validity")
        accepted=item.get("raster_header_verified") is True
        if accepted:
            meta=item.get("raster_metadata",{})
            if not meta.get("verified_epsg3006") or meta.get("band_count")!=1 or meta.get("band_nodata")==[None]:
                raise ValueError("County SIS raster georeferencing/NoData invalid")
        results[species]={
            "direct_sgd2_path_access_status":direct["geometry_and_nodata_probe"],
            "direct_url":direct["source_url"],
            "official_county_zip_archive":item["archive"],
            "official_county_zip_member":item.get("member"),
            "official_county_header_status":item["status"],
            "official_county_header_verified":accepted,
            "official_county_source_epsg":item.get("raster_metadata",{}).get("reported_epsg"),
            "official_county_pixel_size":item.get("raster_metadata",{}).get("pixel_size"),
            "observation_year_verified":False,
            "physical_units_verified":False,
            "candidate_for_future_cellwise_read":accepted,
            "valid_as_historical_growth_function":False,
            "direct_and_county_product_identity_proven":False
        }
    return {
      "status":"REAL_NORRBOTTEN_SIS_COUNTY_HEADER_RECONCILIATION_NOT_GROWTH_MODEL",
      "analysis_target_crs":"EPSG:3006","target_cell_size_m":25,
      "official_county_archive_path_separate_from_unverified_direct_sgd2_path":True,
      "missing_direct_path_does_not_imply_absent_county_data":True,
      "source_years_or_physical_SI_units_validated":False,
      "same_183407_biomass_cells_sampled_for_SI":False,
      "no_2025_age_backdating":True,
      "no_felled_mass_or_biomass_growth_computed":True,
      "no_biomass_v2_created":True,
      "sources":results
    }
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--readiness-199",type=Path,required=True)
    p.add_argument("--county-header-qa",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=reconcile(json.loads(a.readiness_199.read_text()),json.loads(a.county_header_qa.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_NORRBOTTEN_SIS_COUNTY_VS_DIRECT_SOURCE_RECONCILIATION",
          {k:v["official_county_header_status"] for k,v in o["sources"].items()})
