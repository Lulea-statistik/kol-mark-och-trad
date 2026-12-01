#!/usr/bin/env python3
"""Interpret matched basal-area samples by NMD2018 classes, without area inference.

Reads aggregate QA produced from actual native-class 10m NMD indicators on
identical dated 25m EPSG:3006 basal-area pairs. Not a forest growth model.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

CLASSES=("forest_tree_cover_2018","temporarily_nonforest_2018",
         "other_landcover_2018","mixed_landcover_2018",
         "nmd_missing_or_partial_2018")

def analyse(src):
    if src.get("status")!="REAL_SAME_CELL_BASAL_AREA_AND_SCAN_YEAR_QA_NOT_GROWTH":
        raise ValueError("Unexpected upstream source status")
    if src.get("nmd2018_forest_mask_used") is not True:
        raise ValueError("This report requires real NMD2018 data")
    if src.get("analysis_crs")!="EPSG:3006" or src.get("analysis_pixel_m")!=25:
        raise ValueError("Expected 25m EPSG3006 shared grid")
    n=src["counts"]["same_cell_valid_basals_and_both_dates"]
    categories=src["nmd2018_landcover_class_counts"]
    positives=src["nmd2018_positive_both_by_class"]
    differences=src["nmd2018_raw_positive_differences_by_class"]
    if set(categories)!=set(positives) or set(categories)!=set(differences) or set(categories)!=set(CLASSES):
        raise ValueError("Incomplete NMD2018 stratum reports")
    if sum(categories.values())!=n or sum(positives.values())!=src["transition_groups"]["positive_both"]:
        raise ValueError("Invalid same-cell population accounting")
    strata={}
    for label in CLASSES:
        total=categories[label]
        positive=positives[label]
        stat=differences[label]
        if total<0 or positive<0 or positive>total:
            raise ValueError(f"{label} has impossible counts")
        if stat["count"]!=positive:
            raise ValueError(f"{label} raw difference does not describe the same cells")
        median=stat.get("median_raw")
        if positive:
            if not isinstance(median,(int,float)) or not math.isfinite(median):
                raise ValueError(f"{label} lacks valid positive-pair median")
        elif median is not None:
            raise ValueError(f"{label}: no positive cells but a median was reported")
        strata[label]={
            "dated_paired_cells":total,
            "share_of_total_sample":total/n,
            "positive_in_both_omdrev":positive,
            "positive_in_both_share_within_class":positive/total if total else None,
            "raw_positive_pair_difference_median":median,
            "raw_positive_pair_difference_p10":stat.get("p10_raw"),
            "raw_positive_pair_difference_p90":stat.get("p90_raw"),
        }
    focus=strata["forest_tree_cover_2018"]
    return {
        "status":"NMD2018_FOREST_FOCUSED_BASAL_AREA_QA_NOT_GROWTH",
        "source":"same_cell_date_paired_basal_and_real_NMD2018_native_classes",
        "sample_total":n,
        "nmd2018_class_results":strata,
        "forest_tree_cover_sample_cells":focus["dated_paired_cells"],
        "forest_tree_cover_positive_in_both":focus["positive_in_both_omdrev"],
        "temporarily_treeless_reported_separately":True,
        "nonforest_cells_not_used_to_infer_forest_trend":True,
        "nmd2018_does_not_identify_2009_landcover":True,
        "true_growth_rate_estimated":False,
        "basal_area_physical_units_verified":False,
        "registered_intervening_harvests_matched":False,
        "sample_is_area_representative":False,
        "historical_2003_2010_stock_estimated":False,
        "caveat":"NMD2018 class and basal-area raw differences are not evidence of 2009 forest cover or biological growth."
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    o=analyse(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                           encoding="utf-8")
    print("NMD2018_FOREST_FOCUSED_QA",json.dumps({
        "sample_total":o["sample_total"],
        "forest_cells":o["forest_tree_cover_sample_cells"],
        "forest_positive_both":o["forest_tree_cover_positive_in_both"],
        "class_medians":{name:r["raw_positive_pair_difference_median"]
             for name,r in o["nmd2018_class_results"].items()},
        "class_positive_counts":{name:r["positive_in_both_omdrev"]
             for name,r in o["nmd2018_class_results"].items()}
    },ensure_ascii=False))
if __name__=="__main__":
    main()
