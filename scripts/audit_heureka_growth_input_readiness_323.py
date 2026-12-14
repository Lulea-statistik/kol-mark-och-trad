#!/usr/bin/env python3
"""PR323. Actual matched-source coverage for Swedish Heureka growth-readiness.

Read the VERIFIED original #287 exact pixel intersections, #317 actual 2010
species/age distribution, and the published #321 map aggregates. Do NOT infer
joint coverage for a variable never joined to the original 1.286m locked
population, or treat a forest biomass-product difference as physical growth.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
from collections import Counter
from pathlib import Path

N = 1286044
HECTARES_PER_PIXEL = 0.0625
ORIGINAL_287_RUN = 48571956717
ORIGINAL_317_RUN = 49233725641
ORIGINAL_321_POSTMERGE_RUN = 49276643332

SOURCE_287_STATUS = "REAL_SAME_CELL_M3_RASTER_INTERSECTION_287_NOT_REGRESSION"
SOURCE_317_STATUS = (
    "REAL_LOCKED_2015_SGD2_SIS_H100_AGE2010_SPECIES2010_BONITET_REFERENCE_317_NOT_GROWTH"
)
SOURCE_321_STATUS = (
    "VERIFIED_20KM_BLOCK_SIS_BONITET_REFERENCE_AND_NORRBOTTEN_GROWTH_321_NOT_PHYSICAL_GROWTH"
)
AGES = (
    "unknown_model_age2010",
    "age2010_0_39",
    "age2010_40_79",
    "age2010_80_119",
    "age2010_120plus",
)
SPECIES = (
    "pine_dominant_model2010",
    "spruce_dominant_model2010",
    "other_mixed_model2010",
    "unresolved_model2010",
)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def read_json(path: Path):
    result = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(result, dict), f"Invalid source report {path}")
    return result

def rowsum(rows, field):
    return sum(int(row[field]) for row in rows)

def share(count):
    require(isinstance(count, int) and 0 <= count <= N, "Invalid source count")
    return count / N

def data_row(variable, year, n, description, unit=None, verified_year=False):
    return {
        "source_variable": variable,
        "product_nominal_year": year,
        "positive_valid_same_cell_count": n,
        "positive_valid_share_of_locked_population": share(n) if n is not None else None,
        "units": unit,
        "source_observation_year_verified_pixelwise": verified_year,
        "methodological_description": description,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source287", type=Path, required=True)
    parser.add_argument("--source317", type=Path, required=True)
    parser.add_argument("--source321", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    opt = parser.parse_args()
    source287 = read_json(opt.source287)
    source317 = read_json(opt.source317)
    source321 = read_json(opt.source321)

    require(source287["status"] == SOURCE_287_STATUS
            and source287["working_crs"] == "EPSG:3006"
            and source287["cell_size_m"] == 25
            and source287["full_raster_grid_reprojection"]
            and not source287["physical_growth_fitted"],
            "PR287 original pixel/source-grid provenance mismatch")
    require(source317["status"] == SOURCE_317_STATUS
            and source317["analysis_crs"] == "EPSG:3006"
            and source317["analysis_pixel_m"] == 25
            and source317["locked_paired_cells"] == N
            and source317["strict_nmd2018_forest_cells"] == 1425058
            and source317["all_source_rasters_fully_resampled_or_reprojected_to_actual_grid_before_join"]
            and source317["source_2010_species_and_age_are_modeled_not_field_truth"]
            and not source317["numeric_growth_model_or_V4_created"],
            "PR317 original raster and cell-basis provenance mismatch")
    require(source321["status"] == SOURCE_321_STATUS
            and source321["analysis_native_grid_crs"] == "EPSG:3006"
            and source321["analysis_native_cell_m"] == 25
            and source321["map_vector_crs"] == "EPSG:4326"
            and source321["original_locked_forest_cells"] == N
            and not source321["new_V4_authorized"],
            "Published PR321 original geographic and raster provenance mismatch")

    counts = source287["same_cell_counts"]
    require(counts["locked"] == N
            and counts["age2010_on_locked"] == 1144460
            and counts["SIS_both_on_locked"] == 1060581,
            "PR287 locked forest or exact common predictor masks changed")

    rows = []
    for anchor in (2015, 2018):
        prefix = str(anchor)
        height = int(counts[prefix + "_m1_height"])
        both = int(counts[prefix + "_m2_height_diameter"])
        m3 = int(counts[prefix + "_m3_age2010_sis_both"])
        require(0 < m3 <= both <= height <= N,
                f"Invalid exact same source cell intersection {anchor}")
        require(m3 < counts["age2010_on_locked"]
                and m3 < counts["SIS_both_on_locked"],
                "Unexpected eligible common-source intersection")
        rows.extend((
            data_row("HGV_positive", anchor, height,
                     "Original source HGV positive on locked paired biomass cells; "
                     "structural PRODUCT height (not a measured growth event)",
                     "raw product height; original HGV product described in decimetres"),
            data_row("HGV_and_DGV_positive", anchor, both,
                     "HGV and DGV from same anchor are both positive on locked forest cells; "
                     "DGV is basal-area-weighted mean diameter, NOT quadratic mean DBH",
                     "original product units; HGV decimetres, DGV cm"),
            data_row("age2010_and_both_SIS_and_HGV_DGV", anchor, m3,
                     "Exact original #287 cell overlap. This is a POSSIBLE "
                     "age/SIS/structure covariate intersection, not an actual "
                     "Heureka model input or retrospective observation", "mixed"),
        ))
    rows.extend((
        data_row("modelled_age2010_positive", 2010, int(counts["age2010_on_locked"]),
                 "Native SLU 2010 AGE product originally EPSG:3021/25m, "
                 "reprojected as complete raster to EPSG:3006/25m; "
                 "not a verified field stand age for 2015 or SGD2", "years (modelled)"),
        data_row("SIS_pine_and_spruce_valid", None, int(counts["SIS_both_on_locked"]),
                 "Both official 10m pine/spruce H100 SIS surfaces valid on same "
                 "locked cells. SIS vintage and site-indicating species are not "
                 "identified from dominant modelled species", "H100 raw source"),
    ))

    # PR317's age and species classes cover exactly the same population,
    # for EITHER SIS map. DO NOT sum pine and spruce SIS groups together.
    detailed = source317["by_H100_2010_age_species_geographic_20km_block"]
    pine = [r for r in detailed if r["SIS_map"] == "pine"]
    spruce = [r for r in detailed if r["SIS_map"] == "spruce"]
    require(rowsum(pine, "cells") == rowsum(spruce, "cells") == N,
            "PR317 SIS maps must each cover the same identical population")
    age_counts = Counter()
    species_counts = Counter()
    for r in pine:
        n = int(r["cells"])
        age = r["age2010_model_class"]
        species = r["standing_species_2010_model_class"]
        require(age in AGES and species in SPECIES and n > 0,
                "Invalid original modelled age/species classes")
        age_counts[age] += n
        species_counts[species] += n
    require(set(age_counts) == set(AGES)
            and sum(age_counts.values()) == N
            and sum(species_counts.values()) == N
            and sum(age_counts[a] for a in AGES if a != "unknown_model_age2010")
                == counts["age2010_on_locked"],
            "Independent PR317 age-class totals do not close to PR287 mask")
    require(source317["H100_map_coverage_summary"]["pine"]["locked_cells"] == N
            and source317["H100_map_coverage_summary"]["spruce"]["locked_cells"] == N,
            "PR317 original raster populations differ between SIS maps")

    # Check that PR287's M3 coverage block keys coincide with the published
    # PR321 real 20km blocks. PR287 values are actual SAME PIXEL masks;
    # neither a proportional estimate nor block-derived inferred intersection.
    blocks = source287["geographic_20km_blocks"]
    features = source321["geojson_blocks"]["features"]
    require(source321["number_source_20km_blocks"] == len(features) == 17,
            "Unexpected number of published original GIS blocks")
    block_lookup = {}
    for f in features:
        p = f["properties"]
        e, n = int(p["east_20km_index"]), int(p["north_20km_index"])
        key = (e, n)
        require(key not in block_lookup and p["locked_forest_cells"] > 0,
                "Duplicate/invalid geographic source block")
        block_lookup[key] = int(p["locked_forest_cells"])
        require(int(p["pine"]["locked_cells"]) == int(p["spruce"]["locked_cells"]) ==
                    block_lookup[key],
                "Published SIS-map block population differs")
    output_blocks = []
    for b in blocks:
        e, north = int(b["east_block"]), int(b["north_block"])
        key = (e, north)
        require(key in block_lookup, f"Original PR287 block outside PR321: {key}")
        n = int(b["locked"])
        require(block_lookup[key] == n, "Independent real-source block counts differ")
        n15 = int(b["2015_m3"])
        n18 = int(b["2018_m3"])
        require(0 <= n15 <= n and 0 <= n18 <= n,
                "Impossible PR287 same-source block intersections")
        output_blocks.append({
            "block_id": f"E{e}_N{north}",
            "east_20km_index": e,
            "north_20km_index": north,
            "locked_cells": n,
            "locked_area_ha": n * HECTARES_PER_PIXEL,
            "at_least_1000_locked_cells": n >= 1000,
            "source2015_age_both_SIS_HGV_DGV_joint_cells": n15,
            "source2015_joint_share": n15/n,
            "SGD2_age_both_SIS_HGV_DGV_joint_cells": n18,
            "SGD2_joint_share": n18/n,
            "other_required_Heureka_inputs_all_present_verified": False
        })
    require(len(output_blocks) == len(block_lookup) == 17
            and rowsum(output_blocks, "locked_cells") == N
            and rowsum(output_blocks, "source2015_age_both_SIS_HGV_DGV_joint_cells")
                 == counts["2015_m3_age2010_sis_both"]
            and rowsum(output_blocks, "SGD2_age_both_SIS_HGV_DGV_joint_cells")
                 == counts["2018_m3_age2010_sis_both"],
            "Exact source block intersction counts did not close")

    # Mathematically valid *bounds* only for cells eligible for BOTH anchor
    # intersections; the true intersection count was NOT observed in PR287.
    n15 = int(counts["2015_m3_age2010_sis_both"])
    n18 = int(counts["2018_m3_age2010_sis_both"])
    both_bounds = [max(0, n15+n18-N), min(n15,n18)]

    # Heureka input requirements from the peer-reviewed system review:
    # full stand-register initialization requires (at least) G, N, stand-age,
    # tree species distribution and SI. Other site characteristics feed
    # subsequent models. On the existing locked Lulea cohort there is no
    # directly matched official G+N+management history dataset. A separate
    # *small basal raw-source pilot* (#168) is NOT an exact population join.
    variables = {
        "mean_stand_age": {
            "source": "SLU AGE2010 (modelled)",
            "exact_locked_positive_cells": counts["age2010_on_locked"],
            "actual_2015_or_SGD2_observation_year_verified": False,
            "field_measured": False, "model_ready": False},
        "site_index_H100": {
            "source": "SIS pine and spruce original public Norrbotten 10m source",
            "exact_locked_both_surface_positive_cells": counts["SIS_both_on_locked"],
            "site_indicating_species_known_from_dominant_species": False,
            "source_year_verified": False, "model_ready": False},
        "basal_area_G_m2_ha": {
            "source": "SKS official omdrev 1/2 basal raster available separately",
            "exact_locked_positive_cells": None,
            "original_omdrev_zip_units_and_scan_time_matched_verified": False,
            "source_raw_pilot_not_full_locked_overlap": True,
            "model_ready": False},
        "stem_number_N_per_ha": {
            "source": "No verified stem count joined to locked forest cohort",
            "exact_locked_positive_cells": None,
            "stem_count_from_Dgv_and_G_permitted": False,
            "requires_Dq_or_direct_stem_counts": True,
            "model_ready": False},
        "tree_species_distribution": {
            "source": "2010 modelled pine/spruce/total volume proxies",
            "source_year": 2010,
            "can_identify_stand_dominance_as_proxy": True,
            "species_distribution_2015_or_SGD2_verified": False,
            "model_ready": False},
        "stand_height_and_Dgv": {
            "source": "original SLU2015 and SGD2/omdrev2 products",
            "positive_2015_height_diameter_cells": counts["2015_m2_height_diameter"],
            "positive_SGD2_height_diameter_cells": counts["2018_m2_height_diameter"],
            "individual_tree_height_DBH_list_available": False,
            "Dgv_is_Dq": False,
            "true_timing_of_SGD2_pixel_known": False,
            "model_ready": False},
        "site_latitude_altitude_moisture_vegetation_peat": {
            "source": "Location derivable from geographic grid; other site-level variables not verified as joined",
            "full_same_cell_joint_source_available_verified": False,
            "model_ready": False},
        "thinning_history": {
            "source": "Felling polygons 2003-2018 show recorded fellings; thinning regime not verified",
            "same_cell_thinning_history_observed": False,
            "no_registered_felling_is_proof_of_no_thinning": False,
            "model_ready": False},
        "tree_lists_for_full_Heureka": {
            "source": "Raster is stand-like model proxies, not actual per-tree NFI inventory",
            "diameter_of_every_tree_ge4cm_available": False,
            "model_ready": False},
    }

    output = {
        "status": "REAL_LOCKED_SLU287_SLU317_HEUREKA_GROWTH_INPUT_COVERAGE_323_NOT_PHYSICAL_GROWTH",
        "source_287_actual_raster_run": ORIGINAL_287_RUN,
        "source_317_actual_raster_run": ORIGINAL_317_RUN,
        "source_321_published_GIS_run": ORIGINAL_321_POSTMERGE_RUN,
        "source_web_heureka_stand_register": "https://www.heurekaslu.se/help/en/importera_bestandsregister.htm",
        "source_peer_reviewed_heureka_model_review": (
            "https://www.frontiersin.org/journals/forests-and-global-change/"
            "articles/10.3389/ffgc.2023.1163105/full"),
        "source_heureka_growth_evaluation": "https://doi.org/10.14214/sf.1013",
        "source_Dgv_versus_Dq": "scripts/test_dgv_vs_dq_stem_count_204.py",
        "analysis_native_crs": "EPSG:3006",
        "analysis_cell_m": 25,
        "original_forest_mask_NMD2018_is_strict": True,
        "original_locked_forest_cells": N,
        "original_locked_forest_area_ha": N * HECTARES_PER_PIXEL,
        "biomass_anchors": [2015,2018],
        "SGD2_is_uniformly_observed_2018": False,
        "original_AGE2010_native_crs": "EPSG:3021",
        "original_AGE2010_reprojected_as_whole_grid_to_EPSG3006": True,
        "all_source_rasters_reprojected_to_actual_analysis_grid_not_just_bounds": True,
        "only_actually_matched_source_masks_reported_as_joint_counts": True,
        "exact_same_cell_positive_covariate_counts": rows,
        "source2010_modelled_age_distribution_on_locked_cells": [
            {"class": k, "cells": int(age_counts[k]), "share": share(int(age_counts[k]))}
            for k in AGES
        ],
        "source2010_modelled_species_distribution_on_locked_cells": [
            {"class": k, "cells": int(species_counts[k]), "share": share(int(species_counts[k]))}
            for k in SPECIES
        ],
        "overlap_by_actual_original_20km_blocks": output_blocks,
        "joint_2015_and_SGD2_M3_eligibility_intersection_observed": False,
        "joint_both_anchors_eligibility_count_mathematical_lower_upper_bounds_only": both_bounds,
        "separate_raw_basal_area_pilot_is_same_locked_cohort": False,
        "source_variable_operational_readiness": variables,
        "minimal_stand_register_input_join_is_complete": False,
        "stand_or_tree_growth_model_input_complete": False,
        "independent_field_validation": False,
        "forest_management_thinning_timing_proven": False,
        "source_biomass_product_difference_is_observed_growth": False,
        "external_county_increment_in_m3sk_can_be_used_as_cellwise_biomass_rate": False,
        "physical_growth_function_evaluated_or_fitted": False,
        "calibrated_volume_to_dry_biomass_conversion_performed": False,
        "new_V4_authorized": False,
        "V2_V3_changed": False,
        "prioritised_next_source_tests": [
            "Join genuine basal area G omdrev 2 source to EXACT 1286044-cell locked population with source physical units and scan-time flags",
            "Locate direct stems N/ha or quadratic diameter Dq, NEVER infer N from Dgv and G",
            "Identify and quantify genuinely observed thinning/forest-management history independently of absence of registered final felling polygons",
            "Test possible contemporary age, species fractions, moisture and site variables without retroactive 2025 ages",
            "Only then select applicable stand level Heureka-like 5-year equations, document coefficients/eligibility and evaluate independent blocks"
        ],
        "decision": (
            "Heureka-style stand growth calibration cannot begin with current "
            "complete input data. Exact-source pixel overlap for AGE2010, "
            "pine+spruce SIS and anchor HGV/DGV exists for ~935000 cells, "
            "but G, stems per ha, field age, contemporaneous species "
            "distribution, silvicultural treatment and site conditions "
            "are not all verified on that same population. No model V4.")
    }
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,
                                     allow_nan=False)+"\n",encoding="utf-8")
    print("PR323_ACTUAL_SOURCE_COVERAGE", json.dumps({
        "locked":N,
        "age2010":counts["age2010_on_locked"],
        "both_SIS":counts["SIS_both_on_locked"],
        "2015_H_D":counts["2015_m2_height_diameter"],
        "SGD2_H_D":counts["2018_m2_height_diameter"],
        "2015_age_both_SIS_H_D":n15,
        "SGD2_age_both_SIS_H_D":n18,
        "only_bounds_for_common_anchor_subset":both_bounds,
        "blocks":len(output_blocks)
    },ensure_ascii=False))
    print("PR323_AGE_DISTRIBUTION",json.dumps(output["source2010_modelled_age_distribution_on_locked_cells"],ensure_ascii=False))
    print("PR323_MODELED_SPECIES",json.dumps(output["source2010_modelled_species_distribution_on_locked_cells"],ensure_ascii=False))
    print("PASS_REAL_HEUREKA_INPUT_READINESS_ON_LOCKED_SOURCE_CELLS_323_NO_V4")

if __name__ == "__main__":
    main()
