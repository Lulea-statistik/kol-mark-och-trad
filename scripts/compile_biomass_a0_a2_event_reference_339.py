#!/usr/bin/env python3
"""PR339 include separately sourced registered-event V0/V2 source proxy.

DO NOT add V2 harvest totals from the dynamically event-screened PR293
population to the strictly full-period event-free A0-A2 1,286,044 cell
population. They have different denominators, masks and original anchors.
A 2010/2015/2018 model product is not independent field validation.
"""
import argparse
import hashlib
import json
from pathlib import Path

MODEL_STATUS = "REAL_LOCKED_PIXEL_A0_A1_A2_AGE_VOLUME_SIS_SPATIAL_DIAGNOSTIC_339_NOT_VALIDATED_BIOMASS_GROWTH"
HARVEST_STATUS = "VERSIONED_HARVEST_SENSITIVITY_V0_V1_V2_293_NOT_VALIDATED_TOTAL_BIOMASS"
PINNED_293_SHA = "399b853bd8453a915cea2953af49bc8428da2623584189d14a9abcb32fa617bf"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",required=True,type=Path)
    p.add_argument("--harvest293",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    model=read(a.model)
    if model.get("status")!=MODEL_STATUS:
        raise ValueError("No verified original age-SIS biomass results from PR339")
    raw=a.harvest293.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINNED_293_SHA:
        raise ValueError("Original actual PR293 harvest model artifact fingerprint changed")
    old=json.loads(raw)
    if old["status"]!=HARVEST_STATUS or old["analysis_crs"]!="EPSG:3006" or old["cell_size_m"]!=25:
        raise ValueError("PR293 original dated-harvest model source schema changed")
    by={(r["anchor"],r["target_year"]):r for r in old["rows"]}
    if len(by)!=29:
        raise ValueError("Original 29 anchor-year registered-felling records changed")
    outrows=[]
    for anchor in (2015,2018):
        for year in range(2003,anchor+1):
            row=by[anchor,year]
            scenarios={}
            for sc in ("low","central","high"):
                s=row["scenarios"][sc]
                start=s["V0_no_later_harvest_cells_only_tTS_assumed"]
                total=s["V2_20km_mean_preharvest_proxy_tTS_assumed"]
                cutoff=s["V2_cut_proxy_component_tTS_assumed"]
                if start<0 or cutoff<0 or total<start or abs((total-start)-cutoff)>.1:
                    raise ValueError("Original harvest V2 numerical conservation no longer passes")
                scenarios[sc]={
                    "event_free_only_tTS_illustrative":start,
                    "with_later_registered_cut_cells_V2_preharvest_proxy_tTS_illustrative":total,
                    "imputed_cut_cells_component_tTS_not_observed":cutoff,
                    "imputed_fraction_of_proxy_total":cutoff/total if total else None,
                    "not_directly_comparable_to_fixed_A0_A2_population":True}
            outrows.append({
                "anchor":anchor,"year":year,
                "original_anchor_source_valid_cells":row["source_valid_cells_at_anchor"],
                "event_clear_for_target":row["event_clear_cells_for_target"],
                "later_registered_harvest_cells":row["later_registered_harvest_cells_for_target"],
                "later_registered_harvest_area_ha":row["later_registered_harvest_area_ha"],
                "undated_harvest_cell_count_not_imputed":row["undated_harvest_cells_unmodelled"],
                "source_missing_biomass_cell_count_not_imputed":row["source_missing_biomass_cells_unmodelled"],
                "scenarios":scenarios})
    model["registered_harvest_separate_reference"]={
        "status":HARVEST_STATUS,
        "original_pr":293,
        "original_real_workflow_run":48746293424,
        "source_artifact_sha256":PINNED_293_SHA,
        "source_analysis_crs":"EPSG:3006",
        "source_cell_size_m":25,
        "annual":outrows,
        "cohort_is_NOT_identical_to_fixed_1286044_A0_A2":True,
        "A0_A2_annual_and_V2_harvest_mass_CAN_BE_ADDED":False,
        "harvest_imputation_is_independently_field_validated":False,
        "not_a_model_selection_performance_test":True,
        "interpretation":"Registered Avvdatum and V2 20km preharvest spatial proxy, included as an independent display of cut-pixel sensitivity only. NOT summed into fixed 1,286,044-cell A0-A2 comparison; original event-screened cohort depends on target year."}
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(model,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                        encoding="utf-8")
    print("PR339_REAL_SOURCE293_SEPARATE_REGISTERED_HARVEST_29_YEARS_NOT_ADDED_TO_A0_A2")


if __name__=="__main__":
    main()
