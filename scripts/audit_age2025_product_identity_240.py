#!/usr/bin/env python3
"""PR240: source-aware gate before treating SLU age 2025 beta as retrospective stand age.

Reuses #199, #238, #239 original verified JSON. Do NOT infer that the
Oct-2026 national age product's validation holds for the beta 2025 rasters.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

STATUS="SOURCE_DISTINCTION_SLU_AGE_2025_BETA_VS_2026_NATIONAL_UNVERIFIED_EQUIVALENCE_NOT_BACKCAST"
BETA_URL="https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/betaversioner-av-data-och-kartor-fran-nationellt-skogsdatalabb-vid-slu/"
DOC_URL="https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/dokument/SLU_skogsalder_2025_produktbeskrivning.docx"
NEWS_URL="https://www.slu.se/nyheter/2026/10/nya-kartor-ger-besked-om-skogens-alder-och-produktionsformaga/"

def build(age199,age238,event239):
    source=age199["sources"]
    for k in ("age2025_independent_pine","age2025_independent_spruce"):
        if (source[k]["geometry_and_nodata_probe"]!="VERIFIED_GEOMETRY_AND_NODATA" or
            source[k]["source_nominal_year"]!=2025 or source[k]["historical_age_observation_verified"]):
            raise ValueError("2025 beta age product metadata/source semantics changed")
    x=age238["result"]
    p=event239["result"]
    if x["matched_fixed_joint_237_cells"]!=130623 or x["pine_and_spruce_valid_cells"]!=120344:
        raise ValueError("Not published original matched cohort")
    if p["both2025_age_on_fixed"]!=x["pine_and_spruce_valid_cells"]:
        raise ValueError("Post2018 event mask differs from age population")
    if p["both2025_age_without_registered_2019_2025"]!=109651:
        raise ValueError("Original post2018 eligible age cohort unexpectedly changed")
    ages={}
    for name in ("pine2025","spruce2025"):
        a=x["sources"][name]
        edges=a["hist_edges_2025_age_product_raw"]
        hist=a["hist_cells"]
        if len(edges)!=len(hist)+1 or len(hist)!=10:
            raise ValueError("Age2025 histogram schema changed")
        if edges[:6]!=[0.0,10.0,20.0,40.0,60.0,80.0]:
            raise ValueError("Age threshold cannot be derived from published bins")
        if sum(hist)!=a["valid_cells"]:
            raise ValueError("Published 2025 source histogram does not reconcile")
        at_least_80=sum(hist[5:])
        at_least_160=sum(hist[8:])
        ages[name]={
         "valid_cells":a["valid_cells"],
         "raw_modelled_values_below_80_cells":sum(hist[:5]),
         "raw_modelled_values_at_least_80_cells":at_least_80,
         "raw_modelled_values_at_least_80_fraction_of_valid":round(at_least_80/a["valid_cells"],7),
         "raw_modelled_values_at_least_160_cells":at_least_160,
         "raw_modelled_values_at_least_160_fraction_of_valid":round(at_least_160/a["valid_cells"],7),
         "high_value_status":"descriptive_beta_2025_raw_values_not_independently_validated_age"
        }
    # The published cohort-after-2018 overlap only reports *number of valid* age
    # cells, not 2025-age histograms stratified by post-2018 harvest.
    return {
     "status":STATUS,
     "source_data_derived_from_published_reality_not_synthetic":True,
     "source": {
       "project_beta_2025_age_products":{
          "family":"SLU Skogsdatalabbet SLU_skogsalder_2025",
          "rasters":["PINE_AGE_2025.tif","SPRUCE_AGE_2025.tif"],
          "beta_caveat_supported_by_SLU_webpage":True,
          "slu_catalog_url":BETA_URL,
          "product_specific_doc_exists":True,
          "product_specific_doc_url":DOC_URL,
          "product_specific_doc_contents_accessible_verified":False,
          "exact_age_definition_independently_verified":False,
          "reference_year_as_observation_date_verified":False,
          "product_specific_old_age_error_quantified":False
       },
       "different_national_age_product_2026":{
          "publisher":"SLU",
          "national_map_news_url":NEWS_URL,
          "publication_date":"2026-10-05",
          "slu_reports_old_stand_age_underestimation":True,
          "can_apply_2026_warning_as_beta2025_numeric_calibration":False,
          "2026_national_map_proven_identical_to_beta2025_rasters":False
       }
     },
     "previous_verified_cohorts":{
       "matched_fixed_joint_source_cells":130623,
       "both_beta2025_age_values_valid_cells":120344,
       "post2018_registered_harvest_overlaps_both_age_valid_cells":p["both2025_age_with_registered_2019_2025"],
       "both_age_valid_no_registered_2019_2025_cells":109651,
       "age_distribution_on_no_registered_2019_2025_subset_measured":False
     },
     "original_2025_raw_age_histograms":ages,
     "data_gate":{
       "native_beta_source_grid_header_verified":True,
       "same_cell_mask_verified":True,
       "post2018_recorded_harvest_mask_verified":True,
       "no_registered_harvest_proves_actual_continuity":False,
       "historical_2015_age_observed_or_validated":False,
       "historical_SGD2_anchor_age_observed_or_validated":False,
       "biological_growth_2003_2018_calibrated":False,
       "unconditional_age_backdating_allowed":False,
       "independent_field_validation_completed":False,
       "physical_backcast_v2_released":False,
       "slu2010_biomass_reference_used":False,
       "required_next_evidence":[
        "Read product-specific SLU_skogsalder_2025_produktbeskrivning.docx and quote exact documented age definition, observations and accuracy",
        "Prove or disprove 2025 Skogsdatalabbet beta product identity versus 2026 national bestandsmedelalder product",
        "Only then assess uncertainty for >80-year modelled beta cells with correct product-specific validation",
        "Investigate 2019-2025 unknown harvests and non-registered disturbances before retrospective continuity assumptions",
        "Find independently dated 2015/SGD2-age observations or defensible field calibrated model before biomass growth"
       ]
     }
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",type=Path,default=Path("docs/data"))
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    def read(name):
        return json.loads((args.data_dir/name).read_text(encoding="utf-8"))
    report=build(read("biomass_age_si_readiness_199.json"),
                 read("biomass_age2025_fixed_cohort_238.json"),
                 read("biomass_post2018_harvest_age_239.json"))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_ORIGINAL_2025_BETA_PRODUCT_IDENTITY_BLOCK_240",json.dumps(report["original_2025_raw_age_histograms"]))

if __name__=="__main__":main()
