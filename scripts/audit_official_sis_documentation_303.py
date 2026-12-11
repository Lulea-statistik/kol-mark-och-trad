#!/usr/bin/env python3
"""PR303: correct SIS documentary gate after official 2026 product description.

Never assert county ZIP byte/product version equivalence merely because
an official description exists. Historical use is a conditional sensitivity.
"""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
previous=json.loads(Path("docs/data/biomass_sis_source_reconciliation_200.json").read_text(encoding="utf-8"))
assert previous["status"]=="REAL_NORRBOTTEN_SIS_COUNTY_HEADER_RECONCILIATION_NOT_GROWTH_MODEL"
assert previous["analysis_target_crs"]=="EPSG:3006"
assert previous["source_years_or_physical_SI_units_validated"] is False
for species,filename in (("pine","sks_SISTall25.zip"),("spruce","sks_SISGran25.zip")):
    source=previous["sources"][species]
    assert source["official_county_header_verified"] is True
    assert previous["official_county_archive_path_separate_from_unverified_direct_sgd2_path"]
    assert source["official_county_zip_archive"]==filename
    assert source["official_county_source_epsg"]==3006
    assert source["official_county_pixel_size"]==[10.,10.]
    assert source["physical_units_verified"] is False
    assert source["observation_year_verified"] is False
out={
  "status":"OFFICIAL_SIS_2026_DOCUMENTED_H100_AND_TEMPORAL_STABILITY_WITH_UNVERIFIED_COUNTY_VERSION_303",
  "source_document":{
    "publisher":"Skogsstyrelsen and SLU",
    "title":"Skogliga grunddata – Ståndortsindex SIS",
    "document_date":"2026-10-02",
    "url":"https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-skogligagrunddata-standortsindexsis---produktbeskrivning.pdf",
    "pages_for_claims":[3,5,6,7],
    "site_index_definition":"SIS from site conditions: predicted upper height in metres at 100-year basal-area-weighted mean age for pine and spruce (H100)",
    "H100_unit":"metre",
    "relative_site_stability":"SIS is a relatively stable site characteristic and ordinarily does not change appreciably after forestry operations",
    "standing_species_caveat":"site-indicating species may differ from dominant standing species",
    "native_raster_epsg":3006,
    "native_raster_cell_m":10,
    "missing_estimates_value":-1,
    "nominal_validation_relative_RMSE_pine_percent":10.9,
    "nominal_validation_relative_RMSE_spruce_percent":8.64,
    "accuracy_is_not_single_pixel_accuracy":True,
    "license":"CC BY 4.0",
    "source_raster_version_proven_identical_to_existing_2025_county_ZIP":False
  },
  "existing_official_county_source_qa":{
    "pine_archive":"sks_SISTall25.zip",
    "spruce_archive":"sks_SISGran25.zip",
    "same_epsg_as_document":True,
    "same_raster_resolution_as_document":True,
    "archive_tiff_byte_identity_to_documented_release_verified":False,
    "original_2010_observation_year":None,
    "existing_regression_causal_inference_allowed":False
  },
  "new_decision":{
    "documentary_definition_H100_m_verified":True,
    "SIS_site_characteristic_supports_historical_stratification_in_principle":True,
    "identity_and_raw_pixel_scaling_need_independent_QA":True,
    "tree_species_dominance_alone_defines_correct_SIS_map":False,
    "historical_felling_age_by_SIS_established":False,
    "historical_biomass_growth_estimated":False,
    "separate_spruce_V4_parameter_approved":False,
    "next_action":"Read genuine county SIS pine and spruce raster values on exact PR299/300 cut cells in EPSG3006/25m, confirm -1 missing, scale/offset, release identity, source coverage, and pre-harvest species mapping. Only then analyze SIS H100 bands with enough matched pine and spruce within geographical blocks."
  }
}
a.output.parent.mkdir(exist_ok=True,parents=True)
a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_OFFICIAL_SIS_H100_DOC_AND_EXPLICIT_COUNTY_IDENTITY_GATE_303")
