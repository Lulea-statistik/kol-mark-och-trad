#!/usr/bin/env python3
"""PR325: source-based G unit, scan date and Heureka register decision audit.

Inputs: genuine locked raster audit PR324 and separate, official scan-metadata
rasterization QA. This script never guesses a per-cell scan date or derives
stem density from Dgv. Product-documentation units are NOT a cross-version
numeric equality check of a downloaded ZIP against the ImageServer.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
from collections import Counter
from pathlib import Path

N = 1286044
PR324_RUN = 49290651920
PR324_STATUS = "REAL_FULL_LOCKED_BASAL_OMDREV2_SOURCE_OVERLAP_324_NOT_GROWTH"
SCAN_STATUS = "REAL_SKS_SGD2_OMDREV2_VECTOR_DATES_COVERAGE_NOT_MODEL_ANCHOR"
PRODUCT_SPEC = ("https://www.skogsstyrelsen.se/globalassets/sjalvservice/"
                "karttjanster/skogliga-grunddata/"
                "raster-skogliga-grunddata---produktbeskrivning.pdf")
TECH_SPEC = ("https://skogsstyrelsen.se/globalassets/sjalvservice/"
             "karttjanster/geodatatjanster/teknisk-beskrivning/"
             "skogliga-grunddata---teknisk-beskrivning.pdf")
HEUREKA_SPEC = "https://www.heurekaslu.se/wiki/StandRegisterFileSpecification"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(value, dict), "Non-object JSON source: " + str(path))
    return value


def run(basal, scan):
    require(basal["status"] == PR324_STATUS, "PR324 real data status mismatch")
    require(basal["analysis_crs"] == "EPSG:3006" and
            basal["analysis_cell_m"] == 25 and
            basal["full_raster_grid_reprojection_done_before_cell_join"],
            "PR324 original target-grid reprojection not proven")
    require(basal["locked_forest_cells"] == N and
            math.isclose(basal["locked_area_ha"], 80377.75, abs_tol=1e-8),
            "Wrong original locked forest population")
    c = basal["exact_same_cell_counts"]
    expected = {
        "locked": N, "age2010": 1144460,
        "sis_both": 1060581, "2015_m3": 934876,
        "2018_m3": 935200, "both_anchors_m3": 934876,
        "G_valid": 1259873, "G_positive": 1259534,
        "G_zero": 339, "G_negative": 0, "G_missing": 26171,
        "G_positive_2015_m3": 934864,
        "G_positive_2018_m3": 935188,
        "G_positive_both_anchors_m3": 934864,
    }
    for k, v in expected.items():
        require(c[k] == v, "Changed PR324 verified count: " + k)
    require(c["G_valid"] + c["G_missing"] == N and
            c["G_valid"] == c["G_positive"] + c["G_zero"] + c["G_negative"],
            "PR324 G closure failed")
    require(c["G_positive_both_anchors_m3"] <= c["both_anchors_m3"] <= c["2015_m3"],
            "PR324 both-anchor intersection invalid")
    blocks = basal["geographic_20km_blocks"]
    require(len(blocks) == 17 and
            len({(b["east_block"], b["north_block"]) for b in blocks}) == 17,
            "Expected 17 unique real 20km blocks")
    for k in ("locked", "G_valid", "G_positive", "both_anchors_m3",
              "G_positive_both_anchors_m3", "2015_m3", "2018_m3"):
        require(sum(b[k] for b in blocks) == c[k], "20km block sum differs: " + k)
    src = basal["G_omdrev2_source"]
    require(src["original_crs"] == "EPSG:3006" and
            src["original_pixel_m"] == [10.0, 10.0] and
            src["original_nodata"] == -1.0 and
            src["original_dtype"] == "int16" and
            src["original_scale"] == 1.0 and
            src["original_offset"] == 0.0 and
            src["original_band_unit_tag"] is None,
            "Original SKS ZIP header changed; re-audit physical units")
    require(src["official_archive_name"] == "sks_Grundyta_omdrev2_25.zip"
            and src["original_tif_member"] == "sksGrundyta25.tif"
            and not src["original_product_unit_m2ha_independently_certified"]
            and not src["local_pixel_scan_year_certified"],
            "G unit/time provenance must not be silently promoted")
    raw = basal["G_positive_raw_distribution_on_locked"]
    require(raw["cells"] == c["G_positive"] and
            0 < raw["median_raw"] < 100 and 0 < raw["max_raw"] < 200,
            "Implausible raw G data; inspect source scale")
    require(scan["status"] == SCAN_STATUS and
            scan["source_crs"] == "EPSG:3006" and
            scan["target_crs"] == "EPSG:3006" and
            scan["grid_cell_size_m"] == 25,
            "Prior official omdrev2 scan metadata source mismatch")
    require(scan["dated_omdrev2_tiles_intersecting_lulea"] >= 1 and
            scan["dated_25m_cells"] > 0 and
            scan["overlap_ambiguous_25m_cells"] == 0,
            "Published scan polygons not numerically qualified")
    require(scan["dated_25m_cells"] + scan["undated_or_uncovered_25m_cells"]
            == scan["inside_boundary_25m_cells"], "Scan-date grid coverage did not close")
    years = scan["omdrev2_scan_years_tile_count"]
    require(all(int(k) in range(2018, 2026) and int(v) >= 1
                for k, v in years.items()), "Unexpected omdrev2 source year")
    require(sum(int(v) for v in years.values()) ==
            scan["dated_omdrev2_tiles_intersecting_lulea"],
            "Scan-year tile count does not sum to original published metadata")
    require(basal["G_units_and_scale_fully_certified_as_m2_per_ha"] is False
            and basal["G_observation_date_known_per_pixel"] is False
            and not basal["Dgv_as_Dq_or_stem_count_N_inferred"]
            and not basal["physical_biomass_growth_model_V4_authorized"]
            and not basal["V2_V3_changed"], "PR324 stop rules altered")

    # Heureka's *official register schema* says that at least TWO of
    # DGV, DG (Dq), N and G are required for an established stand H>=7m.
    # This qualifies G + DGV; N is NOT individually mandatory.
    # But PR324's M3 only tests HGV>0, not H>=7m or true same-date values.
    # The 934864 cells are thus an upper bound for raw input intersection,
    # NEVER a count of complete importable or growth-calibrated forest stands.
    he = {
        "source": HEUREKA_SPEC,
        "requirement_for_established_stand_height_m_at_least": 7,
        "at_least_two_of": ["DGV", "DG", "N", "G"],
        "G_plus_DGV_is_structurally_permitted_without_direct_N": True,
        "stem_number_N_is_individually_mandatory": False,
        "DGV_equals_quadratic_DG": False,
        "stem_count_from_G_and_DGV_as_if_DG_prohibited": True,
        "stand_register_rows_are_not_same_as_25m_forest_grid_cells": True,
        "source_G_and_DGV_simultaneous_acquisition_year_verified": False,
        "height_7m_filter_exact_same_cells_verified": False,
        "full_Heureka_import_eligibility_count": None,
        "growth_model_verified": False,
        "still_needed": [
            "Reliable dated mean stand age, not backdated modelled AGE2010",
            "Actual SIS-indicating tree species, not guessed from 2010 dominance",
            "Basal-area proportions of pine/spruce/other species at source date",
            "Site moisture, vegetation and terrain for sensitive growth functions",
            "Silvicultural treatment history or explicit scenarios",
            "Independent measurements for validation and biomass component comparability",
        ],
    }
    result = {
        "status": "OFFICIAL_PRODUCT_UNIT_AND_HEUREKA_G_DGV_FEASIBILITY_325_NOT_PHYSICAL_GROWTH",
        "verified_original_run_324": PR324_RUN,
        "analysis_crs": "EPSG:3006",
        "analysis_cell_m": 25,
        "locked_forest_cells": N,
        "locked_area_ha": 80377.75,
        "source_count_20km_blocks": 17,
        "numeric_G_original_same_cell_counts": {
            k: int(c[k]) for k in expected
        },
        "G_valid_coverage_percent": 100 * c["G_valid"] / N,
        "G_positive_coverage_percent": 100 * c["G_positive"] / N,
        "G_positive_with_both_anchor_source_masks_upper_bound_cells": c["G_positive_both_anchors_m3"],
        "official_G_original_source": src,
        "official_product_unit_evidence": {
            "source": PRODUCT_SPEC, "published_date": "2025-12-09",
            "documented_variable": "Grundyta",
            "documented_unit": "m2/ha",
            "documented_G_is_modelled_10m_not_field_measurement": True,
            "official_technical_source": TECH_SPEC, "technical_date": "2026-05-07",
            "image_service_band3_unit": "m2/ha",
            "image_service_band8": "UnixDay, since 1970-01-01",
            "official_product_definition_m2ha": True,
            "original_downloaded_zip_unit_tag_available": False,
            "original_downloaded_zip_scale_offset":[1.0, 0.0],
            "same_pixel_zip_vs_image_service_numeric_equivalence_verified": False,
            "original_zip_bytes_proven_identical_to_current_image_service": False,
            "physical_units_of_original_zip_independently_certified": False,
        },
        "official_omdrev2_scan_metadata_prior_separate_grid": {
            "source": scan["source"],
            "date_precision": scan["date_precision"],
            "dated_tiles": scan["dated_omdrev2_tiles_intersecting_lulea"],
            "distinct_scan_dates": scan["distinct_omdrev2_scan_dates"],
            "scan_years_tile_count": years,
            "scan_date_min": scan["earliest_scan_date"],
            "scan_date_max": scan["latest_scan_date"],
            "scan_year_valid_25m_cells_on_working_boundary": scan["dated_25m_cells"],
            "working_boundary_25m_cells": scan["inside_boundary_25m_cells"],
            "same_1286044_locked_pixel_scan_date_intersection_measured": False,
            "not_a_proxy_for_complete_locked_cohort": True,
        },
        "heureka_register_actual_requirement": he,
        "no_N_inferred": True,
        "no_annual_growth_inferred": True,
        "no_tTS_per_m3sk_conversion": True,
        "no_V4_authorized": True,
        "V2_V3_changed": False,
        "next_decision": (
            "Join actual official 2018 scan-date vector to exact locked 25m grid; "
            "verify ZIP versus current ImageServer G on matched native pixels "
            "or obtain written scale/provenance confirmation; test H>=7m "
            "and actual stand-register species/site/year before any Heureka simulation."
        ),
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source324", required=True, type=Path)
    parser.add_argument("--scan-index", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    opt = parser.parse_args()
    o = run(load(opt.source324), load(opt.scan_index))
    opt.output.parent.mkdir(exist_ok=True, parents=True)
    opt.output.write_text(json.dumps(o, ensure_ascii=False, indent=2,
                                     allow_nan=False) + "\n", encoding="utf-8")
    print("PR325_REAL_COUNTS", json.dumps({
        "locked": N, "G_valid": o["numeric_G_original_same_cell_counts"]["G_valid"],
        "G_positive": o["numeric_G_original_same_cell_counts"]["G_positive"],
        "G_plus_both_anchors": o["G_positive_with_both_anchor_source_masks_upper_bound_cells"],
        "scan_years_on_other_grid":
            o["official_omdrev2_scan_metadata_prior_separate_grid"]["scan_years_tile_count"],
        "N_is_individually_mandatory": False,
        "full_importable_cohort_unknown": True,
        "physical_G_scale_confirmed": False
    }, ensure_ascii=False))
    print("PASS_REAL_SOURCE_DOCUMENTED_G_AND_HEUREKA_PAIR_GATE_325_NO_V4")


if __name__ == "__main__":
    main()
