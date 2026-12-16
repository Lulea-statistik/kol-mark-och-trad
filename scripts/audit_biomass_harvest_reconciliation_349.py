#!/usr/bin/env python3
"""PR349: 2003-2018 recorded-harvest reconciliation on verified prior source aggregates.

Separates registered harvest COUNTS, variable annual source availability and
the assumption-based V2 preharvest mass proxy. It NEVER adds fixed-cohort A0/A2
stocks to changing-population V2; nor claims observed removals or full-city
historical biomass. All rows derive from real prior PR270/293/339 audits.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path

STATUS="SOURCE_VERIFIED_ANNUAL_HARVEST_EVENT_AND_PROXY_RECONCILIATION_2003_2018_349_NOT_OBSERVED_STOCK"
PR270="REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS"
PR339="REAL_LOCKED_PIXEL_A0_A1_A2_AGE_VOLUME_SIS_SPATIAL_DIAGNOSTIC_339_NOT_VALIDATED_BIOMASS_GROWTH"
PR293="VERSIONED_HARVEST_SENSITIVITY_V0_V1_V2_293_NOT_VALIDATED_TOTAL_BIOMASS"
PR348="SOURCE_VERIFIED_BIOMASS_MODEL_DECISION_AND_STOP_GATE_348_NOT_FIELD_VALIDATION"
AREA_PER_CELL=0.0625
SCENARIOS=("low","central","high")
ANCHORS=(2015,2018)


def require(cond,msg):
    if not cond: raise ValueError(msg)


def run(a270,a339,a348):
    require(a270.get("status")==PR270 and a339.get("status")==PR339
            and a348.get("status")==PR348, "Missing source-verified PR270, PR339 or PR348 reports")
    require(a270["analysis_crs"]=="EPSG:3006" and a270["cell_size_m"]==25
            and a339["analysis_crs"]=="EPSG:3006" and a339["cell_size_m"]==25
            and a348["analysis_crs"]=="EPSG:3006" and a348["cell_size_m"]==25,
            "Source grid EPSG:3006/25m verification changed")
    require(a270["full_strict_NMD2018_forest_cells"]==1425058
            and a270["joint_valid_original_cells"]==1298054
            and a339["locked_same_cell_population"]==1286044
            and a348["locked_cells"]==1286044,
            "Strict-NMD2018/paired/locked source cell population drift")
    require(a270["2000_2002_harvest_history_unknown"] is True
            and a270["no_felled_mass_from_harvest_polygons"] is True
            and a270["no_historical_biomass_or_growth_estimated"] is True,
            "Prior audit incorrectly promoted historical biomass to measurement")
    prior=a339["registered_harvest_separate_reference"]
    require(prior["status"]==PR293
            and prior["cohort_is_NOT_identical_to_fixed_1286044_A0_A2"] is True
            and prior["A0_A2_annual_and_V2_harvest_mass_CAN_BE_ADDED"] is False
            and prior["harvest_imputation_is_independently_field_validated"] is False,
            "PR293 stopped being an illustrative separate-cohort proxy")
    require(a348["decision_gates"]["permit_new_V4"] is False
            and a348["decision_gates"]["V2_V3_changed"] is False,
            "PR348 physical model stop gate changed")
    rows270={(int(x["anchor"]),int(x["target_year"])):x for x in a270["annual"]}
    rows293={(int(x["anchor"]),int(x["year"])):x for x in prior["annual"]}
    assert len(rows270)==len(a270["annual"]) and len(rows293)==len(prior["annual"])
    require(set(rows270)==set(rows293),"Annual event coverage does not match model proxy coverage")
    expected={(anchor,year) for anchor in ANCHORS for year in range(2003,anchor+1)}
    require(set(rows270)==expected,"Annual series must be exactly 2003-2015/2018, separately by anchor")
    out=[]
    for anchor,year in sorted(expected):
        event=rows270[(anchor,year)]
        proxy=rows293[(anchor,year)]
        valid=int(event["anchor_valid"])
        missing=int(event["anchor_invalid"])
        undated=int(event["undated_unknown"])
        cut=int(event["registered_cut_between"])
        event_clear=int(event["no_registered_intervening_cut"])
        require(valid+missing==a270["full_strict_NMD2018_forest_cells"],
                f"Original strict forest closure wrong for {anchor}/{year}")
        require(event_clear+cut+undated==valid,
                f"Harvest dated/undated event source closure wrong {anchor}/{year}")
        for x,y in (
            (valid,int(proxy["original_anchor_source_valid_cells"])),
            (cut,int(proxy["later_registered_harvest_cells"])),
            (event_clear,int(proxy["event_clear_for_target"])),
            (undated,int(proxy["undated_harvest_cell_count_not_imputed"])),
            (missing,int(proxy["source_missing_biomass_cell_count_not_imputed"])),
        ):
            require(x==y,f"PR270 vs PR293 real registered-cut count drift {anchor}/{year}")
        require(math.isclose(float(proxy["later_registered_harvest_area_ha"]),
                             cut*AREA_PER_CELL,abs_tol=1e-8),
                "Recorded harvest area not 25m-cell consistent")
        sensitivity={}
        for scenario in SCENARIOS:
            s=proxy["scenarios"][scenario]
            free=float(s["event_free_only_tTS_illustrative"])
            plus=float(s["with_later_registered_cut_cells_V2_preharvest_proxy_tTS_illustrative"])
            added=float(s["imputed_cut_cells_component_tTS_not_observed"])
            require(math.isclose(plus-free,added,abs_tol=.001),
                    f"V2 proxy internal mass reconciliation failed {anchor}/{year}/{scenario}")
            require((cut>0 or abs(added)<1e-8) and added>=0,
                    "No registered cut area but nonzero invented cut biomass")
            require(s["not_directly_comparable_to_fixed_A0_A2_population"] is True,
                    "Changing-population proxy cannot be added to A0/A2")
            sensitivity[scenario]={
                "unchanged_event_clear_illustrative_tTS":free,
                "same_scenario_with_preharvest_cut_proxy_illustrative_tTS":plus,
                "increment_from_cut_cell_proxy_tTS_not_observed":added,
                "fraction_of_proxy_in_illustrative_total":float(s["imputed_fraction_of_proxy_total"]),
                "measured_harvest_biomass":False
            }
        out.append({
            "source_anchor":anchor,"target_year":year,
            "full_strict_2018_NMD_forest_cells":a270["full_strict_NMD2018_forest_cells"],
            "anchor_product_valid_cells":valid,
            "anchor_product_missing_cells":missing,
            "undated_harvest_cells_excluded":undated,
            "registered_later_cut_cells":cut,
            "registered_later_cut_area_ha":cut*AREA_PER_CELL,
            "no_registered_later_cut_cells_in_anchor_valid":event_clear,
            "recorded_cut_not_a_measured_stock_or_removed_mass":True,
            "source2018_NMD_mask_is_not_reconstructed_2003_forest_mask":True,
            "scenarios":sensitivity
        })
    return {
        "status":STATUS,
        "analysis_start_year":2003,"analysis_end_year":2018,
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "full_NMD2018_strict_forest_cells":1425058,
        "full_NMD2018_strict_forest_area_ha":1425058*AREA_PER_CELL,
        "joint_2015_2018_valid_cells":1298054,
        "fixed_unharvested_2003_2018_A0_A2_cells":1286044,
        "joint_valid_later_registered_harvest_cells":a339["joint_source_valid_cells_with_any_registered_2003_2018_harvest"],
        "joint_valid_undated_harvest_cells":a339["joint_source_valid_cells_with_undated_avvdatum"],
        "both_anchors_retained_separately":True,
        "2003_is_first_annual_reporting_year":True,
        "2000_2002_harvest_history_not_covered":True,
        "historical_2003_forest_mask_not_independently_verified":True,
        "data_are_real_event_raster_aggregates_not_new_raster_run":True,
        "source_harvest_events_measured_biomass_removed":False,
        "preharvest_mass_is_scenario_proxy_not_field_observation":True,
        "V2_proxy_can_be_added_to_fixed_A0_A2":False,
        "total_Lulea_historical_biomass_verified":False,
        "missing_source_cells_implicitly_zero_filled":False,
        "unregistered_harvest_automatically_detected":False,
        "physical_growth_V4_authorized":False,
        "V2_V3_changed":False,
        "source_references":{
          "harvest_strata":"docs/data/biomass_full_forest_historical_harvest_270.json",
          "A0_A2_and_separate_V2_PR293":"docs/data/biomass_a0_a2_locked_experiment_339.json",
          "stopping_decision":"docs/data/biomass_model_decision_stop_348.json"
        },
        "annual":out,
        "next_evidence":"Need 2003-period forest extent, complete event lineage, pre-event biomass observations or validated model and component harmonization for total historical stock.",
        "decision":"PUBLISH_EVENT_COVERAGE_AND_ASSUMPTION_BASED_V2_PROXY_ONLY_NOT_FULL_MUNICIPAL_STOCK"
    }


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--prior270",type=Path,required=True)
    parser.add_argument("--prior339",type=Path,required=True)
    parser.add_argument("--prior348",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=run(*[json.loads(path.read_text(encoding="utf-8"))
                 for path in (args.prior270,args.prior339,args.prior348)])
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_HARVEST_RECONCILIATION_FROM_2003_349",
          json.dumps({"annual_records":len(report["annual"]),
                      "locked_cells":report["fixed_unharvested_2003_2018_A0_A2_cells"],
                      "cut_cells":report["joint_valid_later_registered_harvest_cells"]}))

if __name__=="__main__":
    main()
