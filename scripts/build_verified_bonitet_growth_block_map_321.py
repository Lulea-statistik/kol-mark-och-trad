#!/usr/bin/env python3
"""PR321: publish checked geographical 20km SIS bonitet reference map, NOT growth.

Inputs are ONLY verified original aggregate PR317 and official SLU PR320
source artifacts. PR317 already performed the native source raster reprojection
to 25m EPSG:3006 before cell joins; this creates vector polygons of its
pre-existing 20km geographic buckets, explicitly not a 20km raster mask.

Do not pick SIS species using the modelled dominant stand species. Report
pine and spruce sources separately on the same population. No model V4.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
from collections import defaultdict
from pathlib import Path

from pyproj import Transformer

PR317_RUN = 49233725641
PR320_RUN = 49269527779
LOCKED_CELLS = 1286044
CELL_AREA_HA = 25 * 25 / 10000
BLOCK_M = 20000
KINDS = ("pine", "spruce")

# References are editorially fixed to the primary publications (not derived
# from product-pair differences and never used to fit a growth correction).
REFERENCES = {
    "Skogskunskap": {
        "title": "Hur snabbt växer skogen?",
        "url": ("https://www.skogskunskap.se/aga-skog/fakta-om-skogen/"
                "fakta-om-skogen/hur-snabbt-vaxer-skogen/"),
        "last_corrected": "2026-06-02",
        "northern_norrland_approx_mean_bonitet_m3sk_ha_year": 3.0,
        "type": "regional visual illustration, not 10m/25m raster"
    },
    "SLU_Skogsdata_2025": {
        "title": "Skogsdata 2025, tabell 3.11b, medelbonitet 2020-2024",
        "url": ("https://www.slu.se/globalassets/slu.se/om-slu/"
                "organisation/institutioner/skoglig-resurshushallning/"
                "riksskogstaxeringen/dokument/skogsdata/skogsdata_2025_web.pdf"
                "#page=113"),
        "forest_land": "productive forest land",
        "n_norrland_outside_formal_protection_m3sk_ha_year": 3.2,
        "n_norrland_inside_formal_protection_m3sk_ha_year": 2.4,
        "n_norrland_all_m3sk_ha_year": 3.1,
        "inventory_years": [2020, 2024],
        "type": "Riksskogstaxeringen design-based regional mean bonitet"
    },
    "SLU_report_558_2025": {
        "title": ("Fridman och Nilsson 2025, Skogstillstandets utveckling "
                  "sedan 1993, tabell 10, s.80"),
        "url": "https://pub.epsilon.slu.se/36526/1/fridman-j-et-al-20250314.pdf#page=83",
        "region": "Norra Norrland",
        "growth_reference_year": 2018,
        "northern_norrland_all_owners_bonitet_m3sk_ha_year": 3.2,
        "northern_norrland_all_owners_volume_growth_m3sk_ha_year": 3.2,
        "published_growth_divided_by_bonitet_percent": 101,
        "type": "regional volume increment / site productivity, not tree dry-mass change",
        "same_population_as_Lulea_NMD_mask": False
    }
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def source_number(v, name):
    if v is None:
        raise ValueError(f"Missing numeric source aggregate: {name}")
    n = float(v)
    if not math.isfinite(n):
        raise ValueError(f"Nonfinite source aggregate: {name}")
    return n


def square_as_geojson_4326(east_block: int, north_block: int, transformer):
    """Densify square edge before transforming all 20km EPSG3006 vertices."""
    x0 = east_block * BLOCK_M
    y0 = north_block * BLOCK_M
    step = BLOCK_M / 8
    ring = []
    for j in range(8):
        ring.append((x0 + j * step, y0))
    for j in range(8):
        ring.append((x0 + BLOCK_M, y0 + j * step))
    for j in range(8):
        ring.append((x0 + BLOCK_M - j * step, y0 + BLOCK_M))
    for j in range(8):
        ring.append((x0, y0 + BLOCK_M - j * step))
    ring.append(ring[0])
    coords = []
    for east, north in ring:
        lon, lat = transformer.transform(east, north)
        check(18.0 < lon < 28.0 and 63.0 < lat < 69.0,
              f"Geographic block outside plausible Lulea range {lon},{lat}")
        coords.append([round(lon, 7), round(lat, 7)])
    check(coords[0] == coords[-1] and len(coords) == 33,
          "EPSG:3006 polygon transform did not preserve vertices")
    return {"type": "Polygon", "coordinates": [coords]}


def source_reference_for_growth(rse):
    check(
        rse["status"] ==
        "VERIFIED_OFFICIAL_SLU_PXWEB_WEB_EXPORT_NORRBOTTEN_AGE_RELATIVE_SE_320_NOT_SIGNIFICANCE_TEST",
        "PR320 official RSE provenance missing")
    check(rse["original_locked_biomass_grid_cells"] == LOCKED_CELLS
          and rse["original_locked_analysis_crs"] == "EPSG:3006"
          and rse["original_locked_analysis_cell_size_m"] == 25,
          "PR320 source cohort mismatch")
    check(rse["source_relative_standard_error"]["source_unit"] == "percent_of_estimate",
          "SLU uncertainty is relative percentage")
    check(rse["quality_counts"]["paired_mean_and_rse"] == 864,
          "Original county-growth/uncertainty pairing changed")

    rows = rse["matching_mean_and_rse_by_exact_year_county_protection_age"]
    def pick(year, geo, protection="excl", age="all"):
        matches = [z for z in rows if z["mean_year"] == year
                   and z["geography"] == geo
                   and z["protection"] == protection
                   and z["age_class"] == age]
        check(len(matches) == 1 and matches[0]["data_status"] == "paired",
              f"SLU year/region/scope reference is missing: {year}, {geo}, {age}")
        return matches[0]

    nb = pick(2020, "norrbotten")
    nn = pick(2020, "n_norrland")
    check(math.isclose(nb["mean_volume_increment_m3sk_ha_year"], 3.0, abs_tol=0.005),
          "Official Norrbotten 2020 number changed")
    check(math.isclose(nn["mean_volume_increment_m3sk_ha_year"], 3.5, abs_tol=0.005),
          "Official northern Norrland 2020 number changed")
    check(math.isclose(nb["published_relative_standard_error_percent"], 1.2, abs_tol=0.005),
          "Official 2020 Norrbotten RSE changed")
    check(math.isclose(nn["published_relative_standard_error_percent"], 0.9, abs_tol=0.005),
          "Official 2020 Northern Norrland RSE changed")
    return {
        "source": "SLU PxWeb 3.31c and separately published relative medelfel",
        "source_table_url": (
            "https://skogsstatistik.slu.se/pxweb/sv/OffStat/"
            "OffStat__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tab.px/"),
        "source_RSE_table_url": rse["source_relative_standard_error"]["source_table_url"],
        "nominal_average_growth_year": 2020,
        "growth_years": [2016, 2024],
        "population": "productive forest land outside formally protected areas",
        "norrbotten": {
            "mean_increment_m3sk_ha_year": nb["mean_volume_increment_m3sk_ha_year"],
            "relative_standard_error_percent": nb["published_relative_standard_error_percent"]
        },
        "n_norrland": {
            "mean_increment_m3sk_ha_year": nn["mean_volume_increment_m3sk_ha_year"],
            "relative_standard_error_percent": nn["published_relative_standard_error_percent"]
        },
        "county_region_samples_independent": False,
        "measured_local_Lulea_growth": False,
        "annual_one_year_measurement": False
    }


def aggregate(pr317, rse):
    check(pr317["status"] ==
          "REAL_LOCKED_2015_SGD2_SIS_H100_AGE2010_SPECIES2010_BONITET_REFERENCE_317_NOT_GROWTH",
          "Required genuine PR317 raster-drive source artifact")
    check(pr317["analysis_crs"] == "EPSG:3006"
          and pr317["analysis_pixel_m"] == 25
          and pr317["locked_paired_cells"] == LOCKED_CELLS
          and pr317["strict_nmd2018_forest_cells"] == 1425058,
          "Unexpected PR317 original pixel/forest grid")
    check(pr317["all_source_rasters_fully_resampled_or_reprojected_to_actual_grid_before_join"]
          and not pr317["numeric_growth_model_or_V4_created"],
          "Source reprojection/physical growth gate missing")
    check(pr317["site_production_benchmark"]["does_not_turn_volume_into_biomass"]
          and pr317["site_production_benchmark"]["SIS_pine_and_spruce_maps_independently_reported"],
          "Original bonitet computation does not report both independently")
    source_rows = pr317["by_H100_2010_age_species_geographic_20km_block"]
    check(isinstance(source_rows, list) and len(source_rows) > 100,
          "Real source block strata absent")

    totals = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    def add(kind, east, north, row):
        t = totals[(east, north)][kind]
        n = int(row["cells"])
        valid = int(row["source_H100_valid_cells"])
        eligible = int(row["bonitet_lookup_eligible_cells"])
        check(n > 0 and 0 <= eligible <= valid <= n,
              "Impossible original SIS H100 coverage in source group")
        low = row["conditional_H100_hundred_year_production_min_m3sk_ha_year"]
        high = row["conditional_H100_hundred_year_production_max_m3sk_ha_year"]
        if eligible > 0:
            lo = source_number(low, "original H100 lower reference")
            hi = source_number(high, "original H100 upper reference")
            check(0 <= lo <= hi < 30, "Impossible conditional tabulated bonitet")
            t["conditional_lower_weighted"] += eligible * lo
            t["conditional_upper_weighted"] += eligible * hi
        else:
            check(low is None and high is None,
                  "Nonempty bonitet for zero table-eligible H100 cells")
        t["cells"] += n
        t["valid_H100_cells"] += valid
        t["table_eligible_cells"] += eligible
        t["model_product_biomass_delta_weighted"] += (
            n * source_number(
                row["paired_product_difference_mean_tTS_ha_not_growth"],
                "source product biomass difference"))
        t["biomass2015_weighted"] += (
            n * source_number(row["original_biomass2015_model_mean_tTS_ha"],
                              "source SLU2015 density"))
        t["biomass2018_weighted"] += (
            n * source_number(row["original_SGD2_model_mean_tTS_ha"],
                              "source SGD2 density"))
    for item in source_rows:
        kind = item["SIS_map"]
        check(kind in KINDS, "Expected two original species-indicating SIS rasters")
        east, north = int(item["east_20km_block"]), int(item["north_20km_block"])
        add(kind, east, north, item)

    # Real block IDs arise from PR317's raster grid, not a bounding box guess.
    blocks = sorted(totals)
    check(12 <= len(blocks) <= 35, f"Unexpected 20km geographical block count {len(blocks)}")
    for e, n in blocks:
        check(set(totals[(e, n)]) == set(KINDS),
              "A source H100 map is missing one of the source blocks")

    conversion = Transformer.from_crs("EPSG:3006", "EPSG:4326",
                                      always_xy=True)
    features = []
    for e, n in blocks:
        per = {}
        for kind in KINDS:
            x = totals[(e, n)][kind]
            cells = int(round(x["cells"]))
            elig = int(round(x["table_eligible_cells"]))
            valid = int(round(x["valid_H100_cells"]))
            check(0 <= elig <= valid <= cells,
                  "Block source cells and SIS coverage invalid")
            lo = x["conditional_lower_weighted"] / elig if elig else None
            hi = x["conditional_upper_weighted"] / elig if elig else None
            per[kind] = {
                "locked_cells": cells,
                "H100_valid_cells": valid,
                "H100_table_eligible_cells": elig,
                "H100_table_coverage_percent": 100 * elig / cells,
                "conditional_modelled_SIS_min_bonitet_m3sk_ha_year": lo,
                "conditional_modelled_SIS_max_bonitet_m3sk_ha_year": hi,
                "mean_original_SLU2015_biomass_tTS_ha": x["biomass2015_weighted"] / cells,
                "mean_original_SGD2_biomass_tTS_ha": x["biomass2018_weighted"] / cells,
                "original_product_difference_tTS_ha_NOT_GROWTH":
                    x["model_product_biomass_delta_weighted"] / cells,
                "is_observed_actual_biological_growth": False
            }
        check(per["pine"]["locked_cells"] == per["spruce"]["locked_cells"],
              "Same locked cells not preserved across pine and spruce H100")
        check(math.isclose(
            per["pine"]["original_product_difference_tTS_ha_NOT_GROWTH"],
            per["spruce"]["original_product_difference_tTS_ha_NOT_GROWTH"],
            abs_tol=0.001),
            "Biomass product difference changed with the SIS map")
        count = per["pine"]["locked_cells"]
        features.append({
            "type": "Feature",
            "id": f"E{e}_N{n}",
            "geometry": square_as_geojson_4326(e, n, conversion),
            "properties": {
                "id": f"E{e}_N{n}",
                "east_20km_index": e,
                "north_20km_index": n,
                "locked_forest_cells": count,
                "locked_forest_area_ha": count * CELL_AREA_HA,
                "edge_block_fewer_than_1000_forest_cells": count < 1000,
                "source_crs": "EPSG:3006",
                "source_block_size_m": BLOCK_M,
                "not_clipped_to_forest_or_municipality": True,
                "pine": per["pine"],
                "spruce": per["spruce"],
            }
        })

    overview = {}
    for kind in KINDS:
        same_cells = sum(z["properties"][kind]["locked_cells"] for z in features)
        valid = sum(z["properties"][kind]["H100_valid_cells"] for z in features)
        eligible = sum(z["properties"][kind]["H100_table_eligible_cells"]
                       for z in features)
        lower = sum(z["properties"][kind]["H100_table_eligible_cells"] *
                    (z["properties"][kind]["conditional_modelled_SIS_min_bonitet_m3sk_ha_year"] or 0)
                    for z in features) / eligible
        upper = sum(z["properties"][kind]["H100_table_eligible_cells"] *
                    (z["properties"][kind]["conditional_modelled_SIS_max_bonitet_m3sk_ha_year"] or 0)
                    for z in features) / eligible
        original = pr317["H100_map_coverage_summary"][kind]
        check(same_cells == LOCKED_CELLS
              and eligible == original["within_published_bonitet_table_range_cells"]
              and valid == original["H100_valid_in_0_60_cells"],
              f"Full H100 coverage closure against source PR317 failed for {kind}")
        delta = sum(z["properties"][kind]["original_product_difference_tTS_ha_NOT_GROWTH"] *
                    z["properties"][kind]["locked_forest_cells"]
                    for z in features) / same_cells
        check(math.isclose(
            delta, pr317["same_cell_raw_product_difference_tTS_ha_not_growth"],
            abs_tol=0.001), "Published 20km source biomass delta does not close")
        overview[kind] = {
            "locked_cells": same_cells,
            "H100_valid_cells": valid,
            "H100_table_eligible_cells": eligible,
            "H100_table_coverage_percent": 100 * eligible / same_cells,
            "conditional_site_bonitet_min_m3sk_ha_year":
                lower,
            "conditional_site_bonitet_max_m3sk_ha_year":
                upper,
            "actual_Lulea_mean_bonitet": False,
            "exact_national_regional_population_match": False,
            "original_product_delta_tTS_ha_NOT_GROWTH": delta,
        }
    check(overview["pine"]["locked_cells"] == overview["spruce"]["locked_cells"]
          and math.isclose(
              overview["pine"]["original_product_delta_tTS_ha_NOT_GROWTH"],
              overview["spruce"]["original_product_delta_tTS_ha_NOT_GROWTH"],
              abs_tol=0.001),
          "Source population must never be double-counted")
    growth = source_reference_for_growth(rse)
    return {
        "status": "VERIFIED_20KM_BLOCK_SIS_BONITET_REFERENCE_AND_NORRBOTTEN_GROWTH_321_NOT_PHYSICAL_GROWTH",
        "original_source_pr317_run": PR317_RUN,
        "original_source_pr320_run": PR320_RUN,
        "analysis_native_grid_crs": "EPSG:3006",
        "analysis_native_cell_m": 25,
        "map_vector_crs": "EPSG:4326",
        "leaflet_display_crs": "EPSG:3857",
        "original_locked_forest_cells": LOCKED_CELLS,
        "original_locked_forest_area_ha": LOCKED_CELLS * CELL_AREA_HA,
        "number_source_20km_blocks": len(blocks),
        "number_blocks_with_under1000_locked_cells": sum(
            z["properties"]["locked_forest_cells"] < 1000 for z in features),
        "SIS_maps_are_two_descriptions_of_same_1286044_cells_not_distinct_forests": True,
        "pr317_fully_reprojected_all_original_raster_grids_before_cell_join": True,
        "grid_20km_squares_are_not_forest_cover_or_exact_municipal_outline": True,
        "municipality_boundary_is_separate_EPSG4326_working_geometry": True,
        "site_indicating_species_cannot_be_chosen_by_dominant_modelled_species": True,
        "all_reference_values_in_m3sk_per_ha_year_not_tTS": True,
        "original_source_biomass_tTS_deltas_are_not_empirical_growth": True,
        "no_local_2003_2018_growth_rate_inferred": True,
        "original_SIS_county_zip_product_version_matches_2026_documentation_proven": False,
        "source_species_specific_bonitet_function_is_conditional_not_actual": True,
        "bonitet_lookup_only_on_H100_supported_range_no_extrapolation": True,
        "caution_regional_means_different_populations_and_periods": True,
        "no_volume_to_dry_biomass_conversion": True,
        "new_V4_authorized": False,
        "V2_V3_changed": False,
        "overview_each_SIS_map_separately": overview,
        "official_growth_reference": growth,
        "external_bonitet_and_comparison_references": REFERENCES,
        "geojson_blocks": {
            "type": "FeatureCollection",
            "features": features
        },
        "data_generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "decision": (
            "Regional map illustrates orders of magnitude, not local raster. "
            "For actual Lulea spatial analysis use separate verified 20km "
            "blocks of SIS-modelled conditional rotation yield, with coverage "
            "of only ~82% on the locked biomass cell cohort. County volume "
            "growth and its sampling RSE are not dry-mass change. No V4.")
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source317", required=True, type=Path)
    parser.add_argument("--source320", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    opt = parser.parse_args()
    source317 = json.loads(opt.source317.read_text(encoding="utf-8"))
    source320 = json.loads(opt.source320.read_text(encoding="utf-8"))
    output = aggregate(source317, source320)
    opt.output.parent.mkdir(exist_ok=True, parents=True)
    opt.output.write_text(json.dumps(output, indent=2, ensure_ascii=False,
                                     allow_nan=False) + "\n", encoding="utf-8")
    print("PR321_LOCKED_BLOCK_MAP_COUNTS",
          json.dumps({
              "blocks": output["number_source_20km_blocks"],
              "edge_blocks": output["number_blocks_with_under1000_locked_cells"],
              "overview": output["overview_each_SIS_map_separately"],
              "county": output["official_growth_reference"]["norrbotten"],
              "region": output["official_growth_reference"]["n_norrland"]
          }, ensure_ascii=False))
    print("PASS_REAL_LOCKED_20KM_SIS_MAP_NORRBOTTEN_GROWTH_NO_V4_321")


if __name__ == "__main__":
    main()
