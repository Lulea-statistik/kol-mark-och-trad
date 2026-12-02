#!/usr/bin/env python3
"""Compare model PRODUCT discrepancies after species + 2015 volume matching.

Do not infer felled biomass, harvest intensity, true biological growth, or
observationally validated counterfactual. Same eligible event-cell population
must be used for the old species-only and new species+volume diagnostics.
"""
from __future__ import annotations
import argparse,collections,json,math
from pathlib import Path
from audit_harvest_model_product_discrepancy_196 import summarize_rows

YEARS=("2016","2017","2018")
def analyze(d,min_control=30):
    if d.get("analysis_crs")!="EPSG:3006" or d.get("cell_size_m")!=25:
        raise ValueError("Unverified EPSG3006 25m source")
    if d.get("new_versioned_biomass_v2_created") is not False:
        raise ValueError("Unexpected numeric model")
    raw=d["harvest_vs_control_two_factor_reference"]
    if raw["status"]!="REAL_SAME_CELL_SPECIES_AND_2015_VOLUME_BIN_REFERENCE_NOT_FELLED_MASS":
        raise ValueError("Wrong provenance")
    mandatory_true=("all_2015_and_2018_biomass_cells_are_identical_within_strata",
        "2015_volume_is_modelled_not_measured","only_species_and_start_volume_controlled",
        "stand_age_site_quality_spatial_context_not_controlled",
        "same_modelled_species_share_decile_as_previous_PR",
        "no_recorded_event_does_not_prove_undisturbed",
        "product_definition_and_scan_timing_still_unverified")
    mandatory_false=("actual_harvest_tonnes_estimated",
        "independent_biomass_ground_truth","source_2010_biomass_or_age_used",
        "same_population_as_backcast_v1")
    if any(raw.get(k) is not True for k in mandatory_true) or any(
        raw.get(k) is not False for k in mandatory_false):
        raise ValueError("Required scientific interpretation gates absent")
    edges=raw["2015_total_volume_raw_bin_edges"]
    if edges!=[0.,50.,100.,200.,300.,None]:
        raise ValueError("2015 volume bin edges changed")
    old=summarize_rows(d,min_control=min_control)
    joint=raw["rows_by_group_and_joint_bin"]
    ctrl=joint["control"]
    ncontrol=sum(v["cells"] for v in ctrl.values())
    if ncontrol!=old["sample_controls_without_recorded_2011_to_2018_harvest"]:
        raise ValueError("Control cell support population changed")
    comparisons={}
    for year in YEARS:
        observed=joint.get(year,{})
        expected=d["reference_stock_at_later_registered_harvest"][
            "events_2016_to_2018"][year]["cells_with_event"]
        if sum(v["cells"] for v in observed.values())!=expected:
            raise ValueError("Event cohort cells not conserved")
        eligible=0;unmatched=0
        sum15=sum18=expect18=0.
        comparable_old_expected=0.
        detail=[]
        for key,row in sorted(observed.items()):
            if not key.startswith("s") or "_v" not in key:
                raise ValueError("Bad joint species-volume bin")
            s,v=map(int,key[1:].split("_v"))
            if not 0<=s<10 or not 0<=v<5:
                raise ValueError("Invalid source bin")
            if row["spruce_fraction_decile_index"]!=s or row["volume2015_bin_index"]!=v:
                raise ValueError("Wrong source bin grouping")
            n=row["cells"]
            if n<=0:raise ValueError("Nonpositive event cells")
            control=ctrl.get(key)
            oldrow=d["harvest_vs_no_registered_event_product_reference"][
                "rows_by_group_and_2015_spruce_fraction_decile"]["control"].get(str(s))
            if not control or control["cells"]<min_control or control["modelled_mass2015_tTS"]<=0:
                unmatched+=n
                detail.append({"bin":key,"event_cells":n,"supported":False,
                               "reason":"NO_TWO_FACTOR_CONTROL_SUPPORT"})
                continue
            if oldrow is None or oldrow["cells"]<min_control or oldrow["modelled_mass2015_tTS"]<=0:
                raise ValueError("New control support without original species-only reference")
            ratio=control["modelled_mass2018_tTS"]/control["modelled_mass2015_tTS"]
            old_ratio=oldrow["modelled_mass2018_tTS"]/oldrow["modelled_mass2015_tTS"]
            if not all(math.isfinite(x) and x>=0 for x in (ratio,old_ratio)):
                raise ValueError("Unusable source model ratios")
            newref=row["modelled_mass2015_tTS"]*ratio
            oldref=row["modelled_mass2015_tTS"]*old_ratio
            if not all(math.isfinite(x) for x in (newref,oldref)):
                raise ValueError("Nonfinite simulated diagnostic")
            eligible+=n
            sum15+=row["modelled_mass2015_tTS"]
            sum18+=row["modelled_mass2018_tTS"]
            expect18+=newref;comparable_old_expected+=oldref
            detail.append({"bin":key,"event_cells":n,
                "control_cells":control["cells"],"supported":True,
                "control_product_ratio_2018_2015":ratio,
                "modelled_2018_tTS":row["modelled_mass2018_tTS"],
                "two_factor_control_reference_2018_tTS":newref,
                "species_only_control_reference_on_identical_event_cells_2018_tTS":oldref})
        if eligible+unmatched!=expected:
            raise ValueError("Common support partition failed")
        if eligible>0 and not math.isfinite(sum18-expect18):
            raise ValueError("Invalid final model difference")
        comparisons[year]={
            "registered_event_cells":expected,
            "two_factor_control_supported_event_cells":eligible,
            "unmatched_event_cells":unmatched,
            "eligible_area_ha":eligible*.0625,
            "2015_source_product_mass_eligible_tTS":sum15,
            "2018_source_product_mass_eligible_tTS":sum18,
            "two_factor_control_scaled_reference2018_tTS":expect18,
            "species_only_reference_on_same_supported_event_cells2018_tTS":
                comparable_old_expected,
            "two_factor_model_product_discrepancy_not_harvested_tTS":sum18-expect18,
            "species_only_model_product_discrepancy_on_same_event_cells_not_harvested_tTS":
                sum18-comparable_old_expected,
            "change_in_control_adjustment_not_harvested_tTS":
                comparable_old_expected-expect18,
            "details":detail,
        }
    return {
        "status":"REAL_SPECIES_AND_2015_TOTAL_VOLUME_CONTROL_DIAGNOSTIC_NOT_CAUSAL",
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "2015_species_and_volume_are_model_products":True,
        "2018_scan_relative_to_Avvdatum_verified":False,
        "stand_age_and_site_index_controlled":False,
        "model_product_methods_harmonized":False,
        "missing_harvest_registration_possible":True,
        "not_a_proven_causal_harvest_effect":True,
        "not_measured_felled_biomass_or_wood_removal":True,
        "not_representative_municipal_sample":True,
        "not_comparable_to_v1_population":True,
        "new_versioned_biomass_v2_created":False,
        "min_control_cells_per_joint_bin":min_control,
        "2015_volume_model_raw_bin_edges":edges,
        "control_population_cells":ncontrol,
        "groups":comparisons,
    }
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    o=analyze(json.loads(args.source.read_text()))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_TWO_FACTOR_MODEL_PRODUCT_CONTROL",json.dumps({
       y:{"matched":v["two_factor_control_supported_event_cells"],
          "unmatched":v["unmatched_event_cells"],
          "new_model_difference_not_harvest":v[
              "two_factor_model_product_discrepancy_not_harvested_tTS"]}
       for y,v in o["groups"].items()}))
