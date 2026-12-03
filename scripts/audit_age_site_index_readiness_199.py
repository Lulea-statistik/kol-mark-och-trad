#!/usr/bin/env python3
"""Gate stand-age and site-index inputs before historical biomass modeling.

Reads actually probed remote source headers, never treats access as a
dated, calibrated forest age or bonitet measurement. No raster imputation.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
KEYS={
 "age2025_sgd2_pine":("age","sgd2_2025_age_tall","age_2025_pine"),
 "age2025_sgd2_spruce":("age","sgd2_2025_age_gran","age_2025_spruce"),
 "age2025_independent_pine":("age","independent_2025_age_pine",None),
 "age2025_independent_spruce":("age","independent_2025_age_spruce",None),
 "site_index_sgd2_pine":("site",None,"sis_pine"),
 "site_index_sgd2_spruce":("site",None,"sis_spruce"),
 "historical_2015_height":("proxy","2015_model_height",None),
 "historical_2015_diameter":("proxy","2015_model_diameter",None),
 "omdrev2_height":("proxy","sgd2_height",None),
 "omdrev2_diameter":("proxy","sgd2_diameter",None),
}
def compile_eligibility(age,site):
    if age.get("status")!="REAL_REMOTE_AGE_PROXY_CANDIDATE_METADATA_AUDIT":
        raise ValueError("Age source header scan not verified")
    if site.get("status")!="REAL_REMOTE_GIS_SOURCE_METADATA_AUDIT_NO_HISTORICAL_GROWTH_MODEL":
        raise ValueError("Site-index source header scan not verified")
    if age.get("age_2025_is_age_2018") is not False or age.get("height_is_age") is not False:
        raise ValueError("Date policy wrong")
    if site.get("age_2025_permitted_as_observed_age_2018") is not False or site.get(
         "sis_raster_generation_year_confirmed") is not False:
        raise ValueError("Source vintage policy wrong")
    if age.get("source_count")!=8 or site.get("number_probed")!=9:
        raise ValueError("Unexpected audited source catalog")
    out={}
    for key,(kind,agekey,sitekey) in KEYS.items():
        a=age["sources"].get(agekey) if agekey else None
        b=site["sources"].get(sitekey) if sitekey else None
        if agekey and not a:raise ValueError("Missing real source metadata: "+agekey)
        if sitekey and not b:raise ValueError("Missing site source metadata: "+sitekey)
        if a and a.get("remote_raster_metadata_status") not in (
             "VERIFIED_GEOMETRY_AND_NODATA","REMOTE_ACCESS_OR_METADATA_FAILURE"):
            raise ValueError("Unrecognized age probe status")
        if b and b.get("remote_raster_metadata_status") not in (
             "VERIFIED_GEOMETRY_AND_NODATA","REMOTE_ACCESS_OR_METADATA_FAILURE"):
            raise ValueError("Unrecognized site probe status")
        if a and b and a["source_url"]!=b["source_url"]:
            raise ValueError("Age sources point at distinct physical raster URLs")
        v=a or b
        if v.get("historical_observation_date_verified") is not False or (
             v.get("physical_units_verified") is not False):
            raise ValueError("Unexpected validated physical/temporal source")
        year=v.get("nominal_year")
        if kind=="age" and year!=2025:
            raise ValueError("2025 stand age source vintage has changed")
        if kind=="site" and year is not None:
            raise ValueError("Unexpected site-index dating")
        status=v["remote_raster_metadata_status"]
        if status=="REMOTE_ACCESS_OR_METADATA_FAILURE" and not v.get("error"):
            raise ValueError("Unexplained inaccessible source")
        out[key]={
          "category":kind,
          "source_url":v["source_url"],
          "source_nominal_year":year,
          "expected_source_crs":v["expected_crs"],
          "expected_native_resolution_m":v["expected_resolution_m"],
          "geometry_and_nodata_probe":status,
          "metadata_header_accessible":status=="VERIFIED_GEOMETRY_AND_NODATA",
          "uncertainty_reason":v.get("error") if status!="VERIFIED_GEOMETRY_AND_NODATA" else None,
          "historical_age_observation_verified":False,
          "source_year_verified_for_2015_or_2018_model":False,
          "cellwise_bonitet_as_realized_net_growth_verified":False,
          "admissible_as_historical_biomass_growth_coefficient":False,
          "eligible_as_future_covariate_candidate":status=="VERIFIED_GEOMETRY_AND_NODATA",
          "decision":"RESEARCH_ONLY_NOT_CALIBRATED_FOR_2003_2018",
        }
    return {
     "status":"REAL_AGE_SI_SOURCE_READINESS_NOT_HISTORICAL_STAND_GROWTH",
     "evidence":"Live original raster metadata headers; two independent source audits",
     "sources":out,
     "metadata_probed_sources":len(out),
     "native_crs_verified_for_accessible_sources":True,
     "analysis_grid_target":"EPSG:3006 25m",
     "full_grid_reprojection_performed_for_age_and_SI":False,
     "source_pixel_values_matched_to_biomass_cohort":False,
     "2025_modelled_age_is_observed_age_2018":False,
     "height_or_diameter_is_observed_age":False,
     "SI_is_measured_net_biomass_growth":False,
     "SI_product_vintage_and_unit_independently_validated":False,
     "historic_forest_age_model_calibrated_with_field_plots":False,
     "yearwise_harvest_tonnes_estimated":False,
     "new_biomass_backcast_v2_created":False,
     "next_required_test":"Independently verify SI vintage/unit; obtain dated stand age or establish site/species/age model calibrated to observations; only then pair on exactly the common EPSG3006 raster cohort."
    }
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--age-source",type=Path,required=True)
    p.add_argument("--growth-source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    res=compile_eligibility(json.loads(a.age_source.read_text()),
                            json.loads(a.growth_source.read_text()))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(res,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_AGE_SI_SOURCE_READINESS",json.dumps({
       k:v["geometry_and_nodata_probe"] for k,v in res["sources"].items()}))
if __name__=="__main__":main()
