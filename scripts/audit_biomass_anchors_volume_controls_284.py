#!/usr/bin/env python3
"""#284 Source-audited anchor decisions; 2000/2005 are volume controls, not biomass anchors."""
import argparse
import json
import math
from pathlib import Path

ROOT = Path("docs/data")
SOURCES = {
    "anchor_275": ROOT / "biomass_full_forest_locked_anchor_backcast_275.json",
    "structural_277": ROOT / "biomass_full_forest_structure_block_validation_277.json",
    "volume_279": ROOT / "biomass_full_forest_locked_historical_volume_279.json",
    "volume_blocks_280": ROOT / "biomass_historic_volume_block_break_280.json",
}

def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    d = {name: load(path) for name, path in SOURCES.items()}
    a, s, v, b = [d[n] for n in SOURCES]
    fixed = 1286044
    require(all(x.get("analysis_crs") == "EPSG:3006" for x in (a, s, v, b)),
            "Mismatched or unverified working CRS")
    require(all(x.get("cell_size_m") == 25 for x in (a,s,v,b)),
            "Mismatched working cell size")
    require(a["locked_2003_2018_no_registered_harvest_cells"] == fixed, "Anchor population mismatch")
    require(s["locked_2003_2018_same_cell_cohort"] == fixed, "Structural population mismatch")
    require(v["locked_dual_anchor_cells"] == fixed, "Volume parent population mismatch")
    require(v["historical_volume_triple_valid_cells"] == b["same_three_epoch_forest_cells"], "Volume valid cohort mismatch")
    require(v["historical_volume_triple_valid_cells"] < fixed, "Unexpected volume common cohort")
    require(v["original_volume_full_grid_warp_done"], "Original volume grid was not reprojected")
    require(not v["2015_2018_product_biomass_comparable_verified"], "Product harmonization unexpectedly changed")
    require(not b["source_vintage_and_algorithm_comparability_verified"], "Historical volume generations unexpectedly harmonized")
    require(not b["true_net_tree_growth_or_felled_biomass_observed"], "Volume ratios cannot become biomass growth")
    require(not b["physical_v2_approved"], "Physical model status changed")
    anchors = {int(x["anchor"]): x for x in s["anchors"]}
    require(set(anchors) == {2015,2018}, "Only 2015 and SGD2 nominal 2018 are permitted biomass anchors")
    require(len(a["annual"]) > 0 and {x["anchor"] for x in a["annual"]} == {2015,2018},
            "Backcast anchor set differs")
    for year in (2000,2005,2010):
        require(str(year) in v["historical_volume_product_all_three_raw_sums"], "Missing original historical volume")
        require(math.isfinite(v["historical_volume_product_all_three_raw_sums"][str(year)]), "Invalid volume")
    block_n = b["reliable_geographical_blocks"]
    require(block_n > 0 and block_n <= b["geographical_block_count"], "Bad block population")
    report = {
        "status": "DUAL_BIOMASS_ANCHORS_2015_SGD2_AND_HISTORIC_VOLUME_DIAGNOSTICS_ONLY_284",
        "analysis_crs": "EPSG:3006",
        "analysis_cell_m": 25,
        "biomass_anchor_years": [2015,2018],
        "sgd2_nominal_2018_not_verified_pixel_acquisition_year": True,
        "fixed_parent_population_cells": fixed,
        "fixed_parent_area_ha": a["locked_area_ha"],
        "historical_volume_control_years_only": [2000,2005,2010],
        "historical_volume_common_cells": v["historical_volume_triple_valid_cells"],
        "historical_volume_common_area_ha": b["same_three_epoch_area_ha"],
        "historical_volume_common_share_of_parent": v["historical_volume_triple_valid_cells"] / fixed,
        "historical_volume_source_product_raw_sums": v["historical_volume_product_all_three_raw_sums"],
        "historical_volume_source_relative_changes_not_growth": {
            "2000_2005": b["relative_raw_product_change_2000_2005"],
            "2005_2010": b["relative_raw_product_change_2005_2010"],
            "2000_2010": b["relative_raw_product_change_2000_2010"],
        },
        "reliable_geographic_20km_blocks": block_n,
        "reliable_blocks_with_2005_2010_volume_source_increase": b["reliable_blocks_with_positive_2005_2010_source_product_change"],
        "source_volume_algorithms_harmonized": False,
        "year_2000_2002_harvests_complete": False,
        "historical_volume_as_biomass_anchor": False,
        "historical_volume_converted_to_biomass": False,
        "direct_2005_biomass_required_for_anchor_model": False,
        "independent_field_validation": False,
        "anchor_product_values_are_biological_growth_rates": False,
        "physical_historical_biomass_2000_computed": False,
        "decision": "Keep 2015 and SGD2/2018 as biomass product anchors. Historical 2000/2005/2010 total wood volume is a separate sensitivity and method-break diagnostic, not biomass anchors or growth calibration. Do not select a physical 2000 biomass without independent growth/volume-to-biomass evidence.",
        "next_comparison": "Compare existing 2015-anchored and SGD2-anchored historical scenarios on the fixed 1,286,044-cell cohort; label assumptions explicitly, separate source-product levels and 20km spatial validation. Avoid extrapolating volume product ratios as biological growth.",
        "source_files": {name: str(path) for name,path in SOURCES.items()},
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PASS_DUAL_BIOMASS_ANCHORS_2015_SGD2_284")
    print("PASS_HISTORICAL_VOLUME_ONLY_AS_DIAGNOSTIC_284")
    print("PASS_NO_FABRICATED_2000_2005_BIOMASS_284")
    print("Parent cells:",fixed,"historical volume shared cells:",v["historical_volume_triple_valid_cells"])

if __name__ == "__main__":
    main()
