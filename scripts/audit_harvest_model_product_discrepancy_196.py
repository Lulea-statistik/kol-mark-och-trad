#!/usr/bin/env python3
"""Compare model products on 2016-2018 recorded-harvest and control cells.

Stratify by 2015 modelled spruce volume share; no-control-event group is
observational, NOT randomized, and no stand-age/site or product calibration.
The adjusted product discrepancy is NEVER labelled felled biomass, removed
dry mass, true growth or a statistically valid harvest intensity.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

YEARS=("2016","2017","2018")
MIN_CONTROL=30

def summarize_rows(source,min_control=MIN_CONTROL):
    if min_control<1:raise ValueError("Invalid control threshold")
    b=source["harvest_vs_no_registered_event_product_reference"]
    if b["status"]!="REAL_2015_2018_MODEL_PRODUCT_CHANGE_BY_SPRUCE_BIN_NOT_CAUSAL_HARVEST":
        raise ValueError("Wrong source reference")
    for flag in ("comparison_2015_and_2018_on_identical_source_cells",
                 "no_recorded_event_not_equivalent_to_no_actual_harvest",
                 "same_species_bin_is_not_matched_age_or_site_quality",
                 "biomass_product_ratio_is_not_true_growth",
                 "2018_acquisition_vs_harvest_order_not_verified",
                 "selection_is_nonprobability_spatial_pilot"):
        if b.get(flag) is not True:raise ValueError("Source caveat missing: "+flag)
    for flag in ("2010_species_or_biomass_used","biomass_felled_tTS_calculated",
                 "biological_harvest_intensity_inferred","same_cell_population_as_v1"):
        if b.get(flag) is not False:raise ValueError("Source caveat missing: "+flag)
    allrows=b["rows_by_group_and_2015_spruce_fraction_decile"]
    controls=allrows["control"]
    ncontrol=sum(v["cells"] for v in controls.values())
    if ncontrol!=source["counts"]["sample_no_registered_2011_2018"]:
        raise ValueError("No-registered-event controls do not reconcile")
    output={}
    for year in YEARS:
        observed=allrows.get(year,{})
        expected_n=source["reference_stock_at_later_registered_harvest"][
          "events_2016_to_2018"][year]["cells_with_event"]
        if sum(v["cells"] for v in observed.values())!=expected_n:
            raise ValueError("Event cohort counts do not match previous PR")
        details=[]
        observed15=observed18=expected18=0.
        eligible_cells=0
        unavailable_cells=0
        for bin_id,row in sorted(observed.items(),key=lambda x:int(x[0])):
            if not 0<=int(bin_id)<=9:raise ValueError("Invalid species decile")
            n=row["cells"]
            c=controls.get(bin_id)
            if n<=0:raise ValueError("Nonpositive event row")
            if c is None or c["cells"]<min_control or c["modelled_mass2015_tTS"]<=0:
                unavailable_cells+=n
                details.append({"spruce_fraction_decile":int(bin_id),"cells":n,
                   "reference_available":False,"reason":"NO_VALID_CONTROL_SUPPORT"})
                continue
            ratio=c["modelled_mass2018_tTS"]/c["modelled_mass2015_tTS"]
            if not math.isfinite(ratio) or ratio<0:
                raise ValueError("Invalid relative modelled product ratio")
            est=row["modelled_mass2015_tTS"]*ratio
            vals=(est,row["modelled_mass2015_tTS"],row["modelled_mass2018_tTS"])
            if not all(math.isfinite(x) and x>=0 for x in vals):
                raise ValueError("Invalid model stock totals")
            eligible_cells+=n
            observed15+=row["modelled_mass2015_tTS"]
            observed18+=row["modelled_mass2018_tTS"]
            expected18+=est
            details.append({
                "spruce_fraction_decile":int(bin_id),
                "event_cells":n,"control_cells":c["cells"],
                "control_2018_2015_model_product_mass_ratio":ratio,
                "event_2015_modelled_tTS":row["modelled_mass2015_tTS"],
                "event_2018_modelled_tTS":row["modelled_mass2018_tTS"],
                "control_scaled_2018_reference_tTS":est,
                "difference_event_model2018_minus_control_scaled_reference_tTS":
                    row["modelled_mass2018_tTS"]-est,
                "reference_available":True,
            })
        if eligible_cells+unavailable_cells!=expected_n:
            raise ValueError("Eligibility partition incorrect")
        output[year]={
            "registered_event_cells":expected_n,
            "eligible_for_species_bin_control_cells":eligible_cells,
            "unmatched_event_cells":unavailable_cells,
            "eligible_area_ha":eligible_cells*.0625,
            "source_model2015_tTS_on_eligible_cells":observed15,
            "source_model2018_tTS_on_eligible_cells":observed18,
            "counterfactual_if_control_product_ratio_applied_tTS":expected18,
            "model_product_discrepancy_not_felled_mass_tTS":observed18-expected18,
            "species_decile_comparisons":details,
        }
    return {
        "status":"REAL_BIOMASS_PRODUCT_RATIO_DIAGNOSTIC_NOT_HARVEST_INTENSITY",
        "source":"same geographical raster pilot as PR195",
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "controls_minimum_cells_per_species_decile":min_control,
        "control_matching_only_by_modelled_2015_spruce_fraction_decile":True,
        "matched_for_age_volume_site_quality_location":False,
        "not_a_causal_control_group":True,
        "no_registered_harvest_does_not_prove_undisturbed":True,
        "2015_and_2018_product_component_equivalence_verified":False,
        "2018_scan_day_relative_to_harvest_verified":False,
        "no_actual_harvested_tTS_derived":True,
        "no_true_forest_growth_inferred":True,
        "not_representative_of_Lulea_municipality":True,
        "not_a_new_backcast_v2":True,
        "sample_controls_without_recorded_2011_to_2018_harvest":ncontrol,
        "groups":output,
        "interpretation":"Ratio of different modelled source products on control cells, multiplied by modeled 2015 standing stock in event cells. Difference is diagnostic, NOT felled or removed biomass, a calibrated age/site effect or an estimate of harvesting intensity."
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    d=json.loads(a.source.read_text(encoding="utf-8"))
    if d.get("analysis_crs")!="EPSG:3006" or d.get("cell_size_m")!=25:
        raise ValueError("Unverified source 25m EPSG3006 grid")
    if d.get("nmd_binary_classes_before_reprojection") is not True:
        raise ValueError("NMD source code was not classified before reprojection")
    if d.get("new_versioned_biomass_v2_created") is not False:
        raise ValueError("Changed original biomass modeling status")
    result=summarize_rows(d)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                        encoding="utf-8")
    print("PASS_REAL_SPECIES_CONTROLLED_MODEL_PRODUCT_DIFFERENCE",
          json.dumps({y:{"valid_cells":row["eligible_for_species_bin_control_cells"],
              "model_discrepancy_not_harvested_tTS":row[
                "model_product_discrepancy_not_felled_mass_tTS"]}
           for y,row in result["groups"].items()},ensure_ascii=False))
if __name__=="__main__":
    main()
