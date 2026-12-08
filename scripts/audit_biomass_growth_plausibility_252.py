#!/usr/bin/env python3
"""PR252: transparent model-product change screening; NEVER estimated biological growth."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    with (ROOT / path).open(encoding="utf-8") as f:
        return json.load(f)
def close(a,b):
    return math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-8)

def main():
    source = read("docs/data/biomass_sgd3_nonharvest_age_sis_blocks_247.json")
    scenarios = read("docs/data/bonitet_bakatrakning_scenarier.json")
    gate = read("docs/data/biomass_physical_version_gate_249.json")
    lineage = read("docs/data/biomass_original_sgd2_lineage_231.json")
    require = lambda value,reason: value or (_ for _ in ()).throw(AssertionError(reason))
    require(source["analysis_crs"]=="EPSG:3006" and source["cell_size_m"]==25,"CRS/grid")
    require(source["original_matched_no_registered_2003_2025_cells"]==75423,"cohort")
    require(scenarios["crs"]=="EPSG:3006" and scenarios["status"]=="ILLUSTRATIVE_NOT_FIELD_CALIBRATED","scenario status")
    require(gate["not_a_single_2003_2025_time_series"] is True,"model gate")
    require(source["source_products_biomass_component_equivalence_verified"] is False,"component uncertainty")
    require(lineage["SGD2_BIO_biomass_product_2018_date_is_exact_for_each_pixel"] is False,"time uncertainty")
    pars=scenarios["scenario_parameters"]
    # Reuse EXISTING assumptions, not estimated site index for the fixed 75,423 cells.
    rates={}
    for name,p in pars.items():
        pine=p["pine_bonitet_m3sk_ha_year"]*p["realized_fraction_of_bonitet"]*p["tTS_per_m3sk"]
        spruce=p["spruce_bonitet_m3sk_ha_year"]*p["realized_fraction_of_bonitet"]*p["tTS_per_m3sk"]
        rates[name]={"pine_assumed_tTS_ha_year":pine,"spruce_assumed_tTS_ha_year":spruce,
                     "origin":"bonitet_bakatrakning_scenarier.json, unrelated wider cohort; non-age-dependent hypothetical"}
    require(rates["low"]["pine_assumed_tTS_ha_year"] < rates["central"]["pine_assumed_tTS_ha_year"] < rates["high"]["pine_assumed_tTS_ha_year"],"pine order")
    out={
      "status":"PRODUCT_DIFFERENCE_REQUIREMENT_SCREEN_NOT_BIOLOGICAL_GROWTH",
      "source_files":["docs/data/biomass_sgd3_nonharvest_age_sis_blocks_247.json",
                      "docs/data/bonitet_bakatrakning_scenarier.json",
                      "docs/data/biomass_physical_version_gate_249.json",
                      "docs/data/biomass_original_sgd2_lineage_231.json"],
      "fixed_cohort_cells":75423,"fixed_cohort_area_ha":4713.9375,"analysis_crs":"EPSG:3006","cell_size_m":25,
      "nominal_2018_to_2025_year_interval":7,
      "seven_year_interval_is_naming_convention_not_verified_elapsed_pixel_time":True,
      "product_2018_to_2025_difference_tTS_ha":source["all"]["paired_source_product_differences"]["SGD3_minus_SGD2"],
      "product_2018_to_2025_required_mean_per_nominal_year_tTS_ha":source["all"]["paired_source_product_differences"]["SGD3_minus_SGD2"]/7,
      "non_age_dependent_existing_hypothetical_reference_rates":rates,
      "age_groups":{},
      "warnings":{
         "not_independent_validation":True,
         "2025_age_is_retrospective_only":True,
         "missing_component_equivalence":True,
         "pixel_dates_unverified":True,
         "no_recorded_clearcut_does_not_exclude_thinning_mortality_or_disturbance":True,
         "scenario_parameters_are_not_local_growth_observations":True,
         "no_new_growth_model":True,
         "no_physical_v2":True
      },
      "decision":"RETAIN_STOP; SEEK TEMPORAL_COMPONENT_HARMONIZATION_AND_INDEPENDENT_AGE_GROWTH_EVIDENCE"
    }
    for key in ["pine_age_2025","spruce_age_2025"]:
        rows=source["strata"][key]
        require(sum(x["cells"] for x in rows)==75423,"strata counts "+key)
        formatted=[]
        for row in rows:
            n=row["cells"]
            value=row["paired_source_product_differences"]["SGD3_minus_SGD2"]
            if n:
                require(close(row["raw_mean_biomass"]["SGD3"]-row["raw_mean_biomass"]["SGD2"],value),"paired difference")
            else:
                require(value is None,"empty group")
            formatted.append({
              "age_min_modelled_2025":row["min_inclusive"],
              "age_max_exclusive_modelled_2025":row["max_exclusive"],
              "cells":n,
              "product_difference_tTS_ha":value,
              "difference_divided_by_nominal_seven_years_tTS_ha_year":None if value is None else value/7,
              "reference_rates_are_not_age_specific":True
            })
        out["age_groups"][key]=formatted
    assert close(out["product_2018_to_2025_required_mean_per_nominal_year_tTS_ha"],
                 (98.62646413196009-97.97550393475373)/7)
    out_path=ROOT/"docs/data/biomass_growth_plausibility_screen_252.json"
    out_path.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_PRODUCT_DIFFERENCE_SCREEN_252")

if __name__=="__main__":
    main()
