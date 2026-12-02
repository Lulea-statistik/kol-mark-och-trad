#!/usr/bin/env python3
"""Publish only the verified *aggregate* of real PR #190 raster analysis.

The input comes from GitHub Actions run 46876440500, real job successful.
Never use constructed numerical values, synthetic demonstration data, or
an unverified run. Historical species 2010 is a contextual model product,
NOT the true/field observed species distribution or biomass ground truth.
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

EXPECTED_RUN_ID=46876440500
EXPECTED_STATUS="REAL_SAME_CELL_2010_VS_2015_SPECIES_ASSUMPTION_SENSITIVITY_NOT_GROWTH"
HARVEST_CLASSES=("no_registered_2011_2018",
 "registered_2011_2015_only","registered_2016_2018_only",
 "registered_both_2011_2015_and_2016_2018")
SCENARIOS=("low","central","high")

def validate(result):
    if result.get("status")!=EXPECTED_STATUS:
        raise ValueError("Unexpected source artefact status")
    flags={
       "scenario_comparable_with_v1_original_population":False,
       "2010_biomass_used_as_calibration_or_target":False,
       "2010_age_used":False,
       "historical_2003_2010_biomass_published":False,
       "new_versioned_biomass_v2_created":False,
       "source_2010_species_2015_species_model_difference_is_biological_change":False,
       "scenario_physical_conversion_and_growth_are_assumed":True,
       "2010_species_model_used_for_historical_comparison_only":True,
       "nmd_binary_classes_before_reprojection":True,
       "source_2015_2018_biomass_component_equivalence_verified":False,
    }
    for key,expected in flags.items():
        if result.get(key) is not expected:
            raise ValueError(f"Unverified or unsafe interpretation flag: {key}")
    if result.get("analysis_crs")!="EPSG:3006" or result.get("cell_size_m")!=25:
        raise ValueError("Unexpected analysis CRS/grid resolution")
    if result.get("source_2010_species_native_crs")!="EPSG:3021":
        raise ValueError("Unexpected historical source coordinate system")
    counts=result.get("counts",{})
    n=counts.get("sample_paired_forest_biomass_and_species_cells",0)
    if not isinstance(n,int) or n<1000:
        raise ValueError("Insufficient true paired source cells")
    if counts.get("sample_paired_forest_biomass_and_species_cells_before_2010_share",0)<n:
        raise ValueError("Common-support population count inconsistent")
    if sum(counts.get("sample_"+key,0) for key in HARVEST_CLASSES)!=n:
        raise ValueError("Harvest groups do not reconcile to exact same cells")
    rows=result.get("species_weight_sensitivity_same_cells",{})
    if not isinstance(rows,dict) or not rows or "no_registered_2011_2018" not in rows:
        raise ValueError("Missing real source species sensitivity groups")
    if sum(row.get("cells",0) for row in rows.values())!=n:
        raise ValueError("Sensitivity groups are not the identical cohort")
    for group,row in rows.items():
        if group not in HARVEST_CLASSES or row.get("cells",0)<=0:
            raise ValueError("Unrecognized harvest class")
        for key in ("mean_old_2010_model_spruce_share",
                    "mean_new_2015_model_spruce_share"):
            value=row.get(key)
            if not isinstance(value,(int,float)) or not 0<=value<=1:
                raise ValueError("Missing or invalid real source species share")
        scenarios=row.get("illustrative_only",{})
        if set(scenarios)!=set(SCENARIOS):
            raise ValueError("Missing controlled sensitivity scenario")
        for scenario,entry in scenarios.items():
            rate_old=entry.get("assumed_annual_gain_old_2010_species_tTS")
            rate_new=entry.get("assumed_annual_gain_new_2015_species_tTS")
            delta=entry.get("annual_assumption_delta_new_minus_old_tTS")
            if not all(isinstance(v,(int,float)) and math.isfinite(v)
                       for v in (rate_old,rate_new,delta)):
                raise ValueError("Nonfinite annual hypothesis")
            if not math.isclose(rate_new-rate_old,delta,rel_tol=1e-10,abs_tol=.01):
                raise ValueError("Hypothetical growth delta arithmetic failed")
            anchors=entry.get("backcast_sensitivity_same_anchor_same_cells",{})
            if set(anchors)!={"2015","2018"}:
                raise ValueError("Missing real modelled source anchors")
            for anchor,values in anchors.items():
                year=int(anchor)
                for target in (2003,2010):
                    old=values.get(f"illustrative_backcast_{target}_old_share_tTS")
                    new=values.get(f"illustrative_backcast_{target}_new_share_tTS")
                    diff=values.get(f"difference_new_minus_old_{target}_tTS")
                    if not all(isinstance(v,(int,float)) and math.isfinite(v)
                               for v in (old,new,diff)):
                        raise ValueError("Nonfinite biomass scenario")
                    if not math.isclose(new-old,diff,rel_tol=1e-9,abs_tol=.02):
                        raise ValueError("Scenario differences do not reconcile")
                    if not math.isclose(diff,-(year-target)*delta,
                                        rel_tol=1e-9,abs_tol=.02):
                        raise ValueError("Time length/annual gain differ")
    return n

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",required=True,type=Path)
    parser.add_argument("--target",required=True,type=Path)
    parser.add_argument("--source-run-id",required=True,type=int)
    args=parser.parse_args()
    if args.source_run_id!=EXPECTED_RUN_ID:
        raise ValueError("Source must be audited successful real-data run #190")
    src=json.loads(args.source.read_text(encoding="utf-8"))
    cells=validate(src)
    # Restrict output to true aggregated diagnostic and record exact workflow
    # provenance, without claiming verified field/physical units or growth.
    src["website_publication_provenance"]={
      "source_workflow_run_id":EXPECTED_RUN_ID,
      "source_workflow_url":
        "https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46876440500",
      "source_artifact_name":"real-same-cell-historical-species-sensitivity-190",
      "source_was_real_not_synthetic":True,
      "is_same_population_as_versioned_v1":False,
      "is_field_calibrated_reconstruction":False,
    }
    args.target.parent.mkdir(parents=True,exist_ok=True)
    args.target.write_text(json.dumps(src,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                           encoding="utf-8")
    print("PASS_REAL_SPECIES_SENSITIVITY_PUBLICATION",json.dumps({
       "source_run":EXPECTED_RUN_ID,"matched_cells":cells,
       "target":str(args.target),"2010_used_as_biomass_truth":False}))

if __name__=="__main__":
    main()
