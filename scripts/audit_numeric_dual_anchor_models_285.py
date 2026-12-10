#!/usr/bin/env python3
"""#285 Numeric dual-anchor sensitivity and blocked predictor decision.
Read only already published real-source diagnostics; do not fit biological growth.
"""
import argparse
import json
import math
from pathlib import Path

DATA = Path("docs/data")

def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))

def ensure(ok, text):
    if not ok:
        raise ValueError(text)

def scenario_summary(a, year, scenario):
    item = next((x for x in a["annual"] if x["anchor"] == year[0] and x["year"] == year[1]), None)
    if item is None:
        return None
    d = item["scenarios"][scenario]
    lo, hi = sorted((float(d["lower_raw_product_sum"]), float(d["upper_raw_product_sum"])))
    return {
        "anchor": year[0], "target_year": year[1],
        "assumed_rate_range": sorted((d["source_assumed_rate_min"], d["source_assumed_rate_max"])),
        "raw_product_sum_min": lo, "raw_product_sum_max": hi,
        "raw_product_sum_midpoint_not_estimate": (lo + hi) / 2,
        "anchor_relative_index_range": sorted((d["lower_index_anchor100"], d["upper_index_anchor100"]))
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    opt = parser.parse_args()
    a = read("biomass_full_forest_locked_anchor_backcast_275.json")
    s = read("biomass_full_forest_structure_block_validation_277.json")
    v = read("biomass_full_forest_locked_historical_volume_279.json")
    ensure(a["analysis_crs"] == s["analysis_crs"] == v["analysis_crs"] == "EPSG:3006", "Source CRS mismatch")
    ensure(a["cell_size_m"] == s["cell_size_m"] == v["cell_size_m"] == 25, "Grid mismatch")
    ensure(a["locked_2003_2018_no_registered_harvest_cells"] == s["locked_2003_2018_same_cell_cohort"] == v["locked_dual_anchor_cells"] == 1286044, "Cohort mismatch")
    ensure(a["2015_and_2018_biomass_product_components_harmonized"] is False, "Unexpected biomass component harmonization")
    ensure(a["model_input_net_growth_rates_are_assumptions_not_validated"], "Unexpected validated growth input")
    ensure(not a["physical_v2_approved"] and not s["physical_v2_approved"], "Physical model status changed")
    anchors = {int(x["anchor"]): x for x in s["anchors"]}
    ensure(set(anchors) == {2015, 2018}, "Wrong biomass anchors")
    blocks = s["geographic_held_out_blocks"]
    structural = []
    min_block_size = 1000
    for anchor in (2015, 2018):
        d = anchors[anchor]
        h = d["models"]["height"]
        hd = d["models"]["height_plus_diameter"]
        ensure(h["held_out_cells"] == hd["held_out_cells"] == d["same_cells_with_both_positive_height_diameter_and_anchor_biomass"], "Non-paired model population")
        by_model = {}
        for model in ("height", "height_plus_diameter"):
            by_model[model] = {(r["east_block"], r["north_block"]):r
                               for r in blocks if r["anchor"] == anchor and r["model"] == model}
        ensure(set(by_model["height"]) == set(by_model["height_plus_diameter"]), "Mismatched 20km blocks")
        paired = []
        for key in sorted(by_model["height"]):
            x, y = by_model["height"][key], by_model["height_plus_diameter"][key]
            ensure(x["held_out_cells"] == y["held_out_cells"], "Mismatched block cell counts")
            n = x["held_out_cells"]
            paired.append({
                "east_block": key[0], "north_block": key[1],
                "cells": n, "diagnostic_reliable_n1000": n >= min_block_size,
                "rmse_height": x["held_out_rmse_raw_product"],
                "rmse_height_diameter": y["held_out_rmse_raw_product"],
                "height_diameter_improves": y["held_out_rmse_raw_product"] < x["held_out_rmse_raw_product"]
            })
        robust = [x for x in paired if x["diagnostic_reliable_n1000"]]
        improvement = (h["spatial_holdout_rmse_raw_product"] - hd["spatial_holdout_rmse_raw_product"]) / h["spatial_holdout_rmse_raw_product"]
        recommended = "M2_height_plus_diameter" if improvement >= 0.02 and sum(z["height_diameter_improves"] for z in robust) > len(robust)/2 else "M1_height"
        structural.append({
            "biomass_product_anchor": anchor,
            "paired_model_cells_within_anchor": h["held_out_cells"],
            "rmse_M1_height": h["spatial_holdout_rmse_raw_product"],
            "rmse_M2_height_diameter": hd["spatial_holdout_rmse_raw_product"],
            "relative_M2_RMSE_improvement_vs_M1": improvement,
            "20km_reliable_blocks_n1000": len(robust),
            "20km_reliable_blocks_M2_better": sum(z["height_diameter_improves"] for z in robust),
            "predictor_screening_decision": recommended,
            "decision_rule": "M2 accepted for internal source-product prediction only if >=2% global heldout RMSE reduction and majority of blocks with >=1000 cells improve; otherwise M1",
            "block_details": paired,
        })
    scenarios = [scenario_summary(a, (anchor, yr), sc) for anchor in (2015, 2018)
                 for yr in (2003, 2010, 2015) for sc in ("low","central","high")]
    ensure(all(x is not None for x in scenarios), "Missing matched scenario years")
    paired_years = []
    for year in (2003,2010,2015):
        d15 = next(x for x in scenarios if x["anchor"]==2015 and x["target_year"]==year and x["assumed_rate_range"][0]==0.012)
        d18 = next(x for x in scenarios if x["anchor"]==2018 and x["target_year"]==year and x["assumed_rate_range"][0]==0.012)
        paired_years.append({"year":year, "2015_anchor_central_midpoint":d15["raw_product_sum_midpoint_not_estimate"],
                             "SGD2_anchor_central_midpoint":d18["raw_product_sum_midpoint_not_estimate"],
                             "difference_SGD2_minus_2015_product_not_growth":d18["raw_product_sum_midpoint_not_estimate"]-d15["raw_product_sum_midpoint_not_estimate"]})
    report = {
        "status": "NUMERIC_DUAL_ANCHOR_SCENARIO_AND_STRUCTURAL_SCREEN_285_NOT_PHYSICAL_GROWTH",
        "source_evidence": ["#275", "#277", "#279"],
        "analysis_crs": "EPSG:3006", "grid_m": 25,
        "fixed_parent_cells": 1286044, "area_ha": a["locked_area_ha"],
        "biomass_anchors": [2015,2018],
        "SGD2_2018_is_product_label_not_verified_pixel_scan_date": True,
        "anchor_source_raw_product_sums": {"2015":a["locked_2015_model_product_raw_sum"],"SGD2":a["locked_2018_model_product_raw_sum"]},
        "source_raw_product_level_difference_not_growth":a["same_cells_2018_minus_2015_raw_product_sum_not_growth"],
        "product_component_harmonized":False,
        "scenarios_on_fixed_population":scenarios,
        "matched_year_central_scenario_midpoints_not_estimates":paired_years,
        "spatial_predictor_screening":structural,
        "M3_site_index_age_not_tested":True,
        "historical_volume_is_only_independent_product_diagnostic":True,
        "volume_2000_2005_2010_as_biomass_anchor":False,
        "biomass_2000_or_2005_calculated":False,
        "2015_2018_difference_as_growth":False,
        "physical_historical_backcast_authorized":False,
        "interpretation": "M1/M2 scores measure within-anchor reproduction of separately modelled biomass source products, NOT biological growth prediction. Scenario rates are unvalidated inputs; 2015 vs SGD2 scenarios are not directly comparable physical biomass without common component and observation-year definitions.",
        "decision": "Keep 2015/SGD2 biomass anchors and screen M1 vs M2 separately. Do not select or average physical biomass scenarios or upgrade to M3 without date-safe covariates and external validation.",
    }
    opt.output.parent.mkdir(parents=True, exist_ok=True)
    opt.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_NUMERIC_DUAL_ANCHOR_SCENARIOS_285")
    for x in structural:
        print("ANCHOR",x["biomass_product_anchor"],"RMSE_M1",round(x["rmse_M1_height"],4),
              "RMSE_M2",round(x["rmse_M2_height_diameter"],4),
              "IMPROVEMENT_PERCENT",round(x["relative_M2_RMSE_improvement_vs_M1"]*100,4),
              "DECISION",x["predictor_screening_decision"])
    print("PASS_NO_FABRICATED_HISTORICAL_BIOMASS_285")

if __name__=="__main__":
    main()
