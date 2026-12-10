#!/usr/bin/env python3
"""PR278: robust model-complexity decision from REAL 20km held-out #277 results.

This is source-product surrogate prediction, NOT physical biomass growth.
A stable across-block gain and a minimum relative global RMSE gain are
required before a second structural covariate is retained.
"""
import argparse,json,math
from pathlib import Path

SOURCE_STATUS="REAL_CITY_SPATIAL_BLOCK_VALIDATED_SOURCE_HEIGHT_DIAMETER_BIOMASS_SURROGATE_277_NOT_GROWTH"
MIN_GAIN_FRACTION=.01
MIN_BLOCK_GAIN_FRACTION=.75
MIN_RELIABLE_BLOCK_CELLS=1000

def decide(data):
    if data["status"]!=SOURCE_STATUS or data["analysis_crs"]!="EPSG:3006" or data["cell_size_m"]!=25:
        raise ValueError("Verified exact 277 source or CRS missing")
    if data["locked_2003_2018_same_cell_cohort"]!=1286044:
        raise ValueError("Full locked population does not match PR275")
    if data["physical_v2_approved"] or data["independent_field_validation"] or data["2025_data_used"]:
        raise ValueError("Unexpected source reclassification")
    decisions=[]
    for parent in sorted(data["anchors"],key=lambda x:x["anchor"]):
        anchor=parent["anchor"]
        models=parent["models"]
        h=models["height"]
        hd=models["height_plus_diameter"]
        nh=int(parent["same_cells_with_both_positive_height_diameter_and_anchor_biomass"])
        if h["held_out_cells"]!=nh or hd["held_out_cells"]!=nh:
            raise ValueError("Held-out height and multivariate cohorts differ")
        bh={(r["east_block"],r["north_block"]):r
            for r in data["geographic_held_out_blocks"]
            if r["anchor"]==anchor and r["model"]=="height"}
        bd={(r["east_block"],r["north_block"]):r
            for r in data["geographic_held_out_blocks"]
            if r["anchor"]==anchor and r["model"]=="height_plus_diameter"}
        if set(bh)!=set(bd):raise ValueError("Different held-out 20km block sets")
        blocks=[]
        total=0
        for k in sorted(bh):
            only=bh[k];both=bd[k]
            n=only["held_out_cells"]
            if n!=both["held_out_cells"] or n<=0:raise ValueError("Mismatched paired held-out cells")
            rmse_h=only["held_out_rmse_raw_product"]
            rmse_hd=both["held_out_rmse_raw_product"]
            if not all(math.isfinite(z) and z>=0 for z in (rmse_h,rmse_hd)):
                raise ValueError("Nonfinite block RMSE")
            gain=(1-rmse_hd/rmse_h) if rmse_h>0 else None
            blocks.append({
                "east_block":k[0],"north_block":k[1],
                "cells":n,
                "enough_cells_for_robustness":n>=MIN_RELIABLE_BLOCK_CELLS,
                "height_rmse":rmse_h,"height_diameter_rmse":rmse_hd,
                "relative_rmse_gain":gain,
                "dual_model_better":gain is not None and gain>0})
            total+=n
        if total!=nh:raise ValueError("20km block count not closed")
        reliable=[z for z in blocks if z["enough_cells_for_robustness"]]
        if len(reliable)<5:raise ValueError("Too few reliable geographic blocks")
        winning=sum(b["dual_model_better"] for b in reliable)
        share=winning/len(reliable)
        gain=1-hd["spatial_holdout_rmse_raw_product"]/h["spatial_holdout_rmse_raw_product"]
        passed=(gain>=MIN_GAIN_FRACTION and share>=MIN_BLOCK_GAIN_FRACTION)
        decisions.append({
            "anchor":anchor,"identical_valid_cells":nh,
            "height_holdout_rmse":h["spatial_holdout_rmse_raw_product"],
            "height_diameter_holdout_rmse":hd["spatial_holdout_rmse_raw_product"],
            "pooled_relative_rmse_improvement":gain,
            "all_held_out_20km_blocks":len(blocks),
            "reliable_geographical_blocks_min1000cells":len(reliable),
            "reliable_blocks_height_diameter_wins":winning,
            "reliable_win_fraction":share,
            "relative_rmse_gain_screen_pass":gain>=MIN_GAIN_FRACTION,
            "block_consistency_screen_pass":share>=MIN_BLOCK_GAIN_FRACTION,
            "retain_second_structural_variable_for_product_surrogate":passed,
            "chosen_source_product_predictors":["height","diameter"] if passed else ["height"],
            "block_diagnostics":blocks
        })
    if len(decisions)!=2 or [z["anchor"] for z in decisions]!=[2015,2018]:
        raise ValueError("Need both separately evaluated source anchors")
    if decisions[0]["retain_second_structural_variable_for_product_surrogate"]:
        raise ValueError("2015 second predictor unexpectedly passed; review scientific decision")
    if not decisions[1]["retain_second_structural_variable_for_product_surrogate"]:
        raise ValueError("SGD2 second predictor unexpectedly failed; review source data")
    return {
        "status":"REAL_20KM_BLOCK_STRUCTURE_MODEL_CHOICE_278_SOURCE_PRODUCT_SURROGATE_NOT_GROWTH",
        "source":"docs/data/biomass_full_forest_structure_block_validation_277.json",
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "minimum_relative_rmse_gain_for_second_predictor":MIN_GAIN_FRACTION,
        "minimum_reliable_block_win_fraction":MIN_BLOCK_GAIN_FRACTION,
        "minimum_reliable_block_cells":MIN_RELIABLE_BLOCK_CELLS,
        "criteria_are_explicit_decision_thresholds_not_confidence_intervals":True,
        "source_products_harmonized_to_same_biomass_definition":False,
        "SGD2_exact_scan_date_known_per_cell":False,
        "reconstructed_2003_or_2000_physical_biomass":False,
        "fitted_biological_growth_function":False,
        "independent_field_validation":False,
        "2025_data_used":False,
        "physical_v2_approved":False,
        "results":decisions,
        "next_step":"Apply source-specific predictor choice in a genuinely dated stand-growth hypothesis with historical site/stand structure and independent field validation; never convert cross-sectional internal product prediction into measured biomass increment."
    }

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--source277",type=Path,required=True)
    a.add_argument("--output",type=Path,required=True)
    args=a.parse_args()
    o=decide(json.loads(args.source277.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    reread=json.loads(args.output.read_text(encoding="utf-8"))
    if reread["status"]!=o["status"]:raise ValueError("Serialized model decision not round-trippable")
    print("PASS_REAL_SPATIAL_MODEL_DECISION_278",[
        (x["anchor"],x["chosen_source_product_predictors"],x["reliable_win_fraction"])
        for x in o["results"]])
if __name__=="__main__":main()
