#!/usr/bin/env python3
"""PR250: audit existing fixed-cohort evidence, NOT reconstruct physical growth."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"

def load(name):
    with (DATA / name).open(encoding="utf-8") as f:
        return json.load(f)

def near(a, b, tol=1e-8):
    return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)

def main():
    source = load("biomass_sgd3_nonharvest_age_sis_blocks_247.json")
    models = load("biomass_model_decision_248.json")
    gate = load("biomass_physical_version_gate_249.json")
    n = 75423
    ha = n * (25 * 25) / 10000
    assert source["status"] == "REAL_SGD3_THREE_ANCHOR_NO_REGISTERED_HARVEST_AGE_SPECIES_SIS_BLOCK_DIAGNOSTIC_NOT_GROWTH"
    assert source["analysis_crs"] == models["analysis_crs"] == gate["fixed_sample_crs"] == "EPSG:3006"
    assert source["cell_size_m"] == models["cell_size_m"] == gate["fixed_sample_cell_m"] == 25
    assert source["original_matched_no_registered_2003_2025_cells"] == models["original_matched_cells"] == n
    assert near(source["all"]["area_ha"], ha)
    assert models["sample_area_ha"] == ha
    assert gate["cross_family_merging_prohibited"] is True
    assert gate["model_governance"]["physical_annual_biomass_2003_2025_accepted"] is False
    assert source["source_products_biomass_component_equivalence_verified"] is False
    assert source["raw_biomass_differences_are_measured_net_growth"] is False
    assert source["SLU2025_ages_are_modeled_not_historical_observations"] is True
    assert source["independent_field_validation_completed"] is False
    means = source["all"]["raw_mean_biomass"]
    src = models["overall_oof"]["M1"]
    for a,b in (("SLU2015","mean_source_anchor_2015"),("SGD2","mean_source_anchor_SGD2"),("SGD3","source_mean_SGD3")):
        assert near(means[a],src[b])
    result = {
        "status": "SOURCE_COHORT_TEMPORAL_FEASIBILITY_AUDIT_NOT_GROWTH",
        "source_files": ["biomass_sgd3_nonharvest_age_sis_blocks_247.json","biomass_model_decision_248.json","biomass_physical_version_gate_249.json"],
        "crs": "EPSG:3006", "cell_size_m": 25, "matched_cells": n, "area_ha": ha,
        "cohort_is_full_municipality": False,
        "source_product_means_ton_TS_per_ha": means,
        "product_differences_ton_TS_per_ha": source["all"]["paired_source_product_differences"],
        "age_groups": {},
        "physical_growth_2015_2025_established": False,
        "physical_growth_model_authorized": False,
        "prospective_2025_age_permitted_as_historical_feature": False,
        "prerequisites": {
            "harmonized_biomass_components": False,
            "source_observation_dates_verified_at_relevant_resolution": False,
            "independently_validated_historical_age_or_growth": False,
            "external_field_validation": False
        },
        "interpretation": "Paired source-product contrasts on the fixed 75423-cell cohort; cannot isolate biological growth from product methodology.",
        "decision": "STOP_PHYSICAL_RECONSTRUCTION_PENDING_COMPONENT_DATE_AND_INDEPENDENT_AGE_VALIDATION"
    }
    for key in ("pine_age_2025","spruce_age_2025"):
        groups = []
        rows = source["strata"][key]
        assert sum(int(x["cells"]) for x in rows) == n
        for row in rows:
            count = int(row["cells"])
            assert near(row["area_ha"], count * 0.0625)
            if count:
                m = row["raw_mean_biomass"]
                d = row["paired_source_product_differences"]
                assert near(m["SGD2"]-m["SLU2015"], d["SGD2_minus_SLU2015"])
                assert near(m["SGD3"]-m["SGD2"], d["SGD3_minus_SGD2"])
                assert near(m["SGD3"]-m["SLU2015"], d["SGD3_minus_SLU2015"])
            groups.append({
                "age_min":row["min_inclusive"],"age_max":row["max_exclusive"],
                "cells":count,"area_ha":row["area_ha"],
                "source_difference_SGD3_minus_SGD2_ton_TS_per_ha":
                    row["paired_source_product_differences"]["SGD3_minus_SGD2"],
                "age_is_SLUs_modeled_2025_beta_not_time_valid_historical_age":True
            })
        result["age_groups"][key] = groups
    assert sum(x["cells"] for x in result["age_groups"]["pine_age_2025"]) == n
    assert sum(x["cells"] for x in result["age_groups"]["spruce_age_2025"]) == n
    out = DATA / "biomass_temporal_feasibility_250.json"
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_FIXED_COHORT_FEASIBILITY_GATE_250",n,ha)

if __name__ == "__main__":
    main()
