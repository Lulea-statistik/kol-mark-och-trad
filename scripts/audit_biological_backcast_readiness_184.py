#!/usr/bin/env python3
"""Check already published site-productivity backward scenarios for model readiness.

The archived 2010 product is allowed as a CONTEXTUAL reference only.
Scenario parameters are assumed rather than field-estimated; passing arithmetic
checks cannot certify a 2003-2010 biological biomass reconstruction.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

def audit(source,scenario):
    if source.get("status")!="VERIFIED_ORIGINAL_RASTER_COMPARISON":
        raise ValueError("Unexpected original raster comparison provenance")
    if source.get("analysis_crs")!="EPSG:3006" or source.get("cell_m")!=25:
        raise ValueError("Original species grid must have declared EPSG:3006 25m")
    if scenario.get("status")!="ILLUSTRATIVE_NOT_FIELD_CALIBRATED":
        raise ValueError("Scenarios must explicitly remain illustrative")
    if scenario.get("crs")!="EPSG:3006" or scenario.get("cell_m")!=25:
        raise ValueError("Scenario and raster analysis grid mismatch")
    if "2010 SPRUCEVOL" not in scenario.get("species_weight_definition",""):
        raise ValueError("Species weighting is not the documented 2010 balance-class")
    if "assumed" not in scenario.get("biomass_conversion_caveat","").lower():
        raise ValueError("Unverified conversion assumptions not disclosed")
    params=scenario.get("scenario_parameters",{})
    if set(params)!={"low","central","high"}:
        raise ValueError("Missing or unexpected scenario parameter sets")
    for p in params.values():
        for key in ("pine_bonitet_m3sk_ha_year","spruce_bonitet_m3sk_ha_year",
                    "realized_fraction_of_bonitet","tTS_per_m3sk"):
            if not isinstance(p.get(key),(int,float)) or not math.isfinite(p[key]) or p[key]<=0:
                raise ValueError("Missing or nonpositive assumed growth coefficient")
        if p["realized_fraction_of_bonitet"]>1:
            raise ValueError("Realized fraction outside its scenario parameter range")
    if set(source["cohorts"])!=set(scenario["cohorts"]):
        raise ValueError("Original and derived cohorts are different")
    records={}
    for cohort,item in scenario["cohorts"].items():
        orig=source["cohorts"][cohort]
        if item["cell_count"]!=orig["cells"] or not math.isclose(
                item["area_ha"],orig["area_ha"],rel_tol=0,abs_tol=1e-6):
            raise ValueError("Scenario cohort cell/area mismatch")
        if set(item["scenario_backcast"])!=set(params):
            raise ValueError("Missing scenario cohort rows")
        results={}
        for name,calc in item["scenario_backcast"].items():
            for anchor,years in ((2015,5),(2018,8)):
                modeled=item["modeled_mass_tTS"][str(anchor)]
                recomputed=modeled-years*calc["assumed_annual_net_gain_tTS"]
                value=calc[f"2010_backcast_from_{anchor}_tTS"]
                if not math.isclose(recomputed,value,rel_tol=1e-12,abs_tol=0.01):
                    raise ValueError("Scenario result does not reproduce arithmetic")
                if not math.isfinite(value):
                    raise ValueError("Nonfinite scenario")
            results[name]={
                "2010_scenario_from_2015_tTS":calc["2010_backcast_from_2015_tTS"],
                "2010_scenario_from_2018_tTS":calc["2010_backcast_from_2018_tTS"],
                "nonphysical_negative_2010_scenario_from_2015":
                    calc["2010_backcast_from_2015_tTS"]<0,
                "nonphysical_negative_2010_scenario_from_2018":
                    calc["2010_backcast_from_2018_tTS"]<0,
                "discrepancy_between_two_scenario_anchors_tTS":
                    calc["2010_backcast_from_2018_tTS"]-calc["2010_backcast_from_2015_tTS"],
                "2010_archived_reference_minus_scenario_from_2015_tTS":
                    calc["2010_model_minus_2015_backcast_tTS"],
                "2010_archived_reference_minus_scenario_from_2018_tTS":
                    calc["2010_model_minus_2018_backcast_tTS"],
            }
        records[cohort]={
            "area_ha_from_existing_source":item["area_ha"],
            "cells_from_existing_source":item["cell_count"],
            "scenarios":results,
        }
    return {
        "status":"REAL_EXISTING_BONITET_SCENARIO_READINESS_AUDIT_NOT_BACKCAST",
        "source_cohort_count":len(records),
        "source_original_crs_verified":["EPSG:3021","EPSG:3006"],
        "analysis_crs":"EPSG:3006",
        "reference_2010_context_allowed":True,
        "reference_2010_is_truth":False,
        "reference_2010_is_required_model_target":False,
        "reference_2010_used_as_scenario_growth_calibration":False,
        "site_index_tall_gran_verified_as_physical_growth_rate":False,
        "bonitet_is_realized_annual_stand_increment":False,
        "stand_age_temporally_validated_for_historical_years":False,
        "species_fraction_is_2010_modelled_volume_ratio":True,
        "dry_biomass_conversion_tTS_per_m3sk_field_calibrated":False,
        "intervening_unregistered_harvests_ruled_out":False,
        "candidate_is_publishable_historical_biomass":False,
        "historical_2003_2010_biomass_newly_computed":False,
        "cohorts":records,
        "critical_next_input":"Independent stand-age/source-date and growth calibration, species-specific physical volume-to-dry-mass factors, then harvest-aware backward model; 2010 only uncertain contextual comparison",
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--scenario",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    o=audit(json.loads(a.source.read_text(encoding="utf-8")),
            json.loads(a.scenario.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                        encoding="utf-8")
    print("BONITET_BIOLOGICAL_READINESS_QA",json.dumps({
       "cohorts":o["source_cohort_count"],
       "reference_2010_context_only":o["reference_2010_context_allowed"],
       "biologically_validated":o["candidate_is_publishable_historical_biomass"],
       "scenarios_by_cohort":{
          cohort:{name:{
              "negative_2015":v["nonphysical_negative_2010_scenario_from_2015"],
              "negative_2018":v["nonphysical_negative_2010_scenario_from_2018"],
              "anchor_disagreement":v["discrepancy_between_two_scenario_anchors_tTS"]}
             for name,v in record["scenarios"].items()}
          for cohort,record in o["cohorts"].items()},
    },ensure_ascii=False))
if __name__=="__main__":
    main()
