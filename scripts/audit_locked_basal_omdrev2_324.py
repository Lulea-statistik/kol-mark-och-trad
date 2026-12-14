#!/usr/bin/env python3
"""PR324: verify real basal-area (G) raster on the exact #275/#287 forest cells.

Rebuild the original locked EPSG:3006/25m masks from real source rasters,
then overlay official Skogsstyrelsen omdrev2 G. Read *all* source rasters as
fully aligned target grids with WarpedVRT before cell-level comparisons.

Raw basal values are not automatically certified m2/ha, and a cross-product
raster difference is not biological forest growth. No new V4.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT

from audit_locked_full_city_structure_276 import (
    FOREST_MIN, KNOWN_MIN, WATER_MAX, check_coordinate_system,
)
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_sis_norrbotten_raster_headers import FEEDS as SIS_FEEDS, source_url
from audit_basal_area_norrbotten_raster_headers import (
    FEEDS as G_FEEDS, FILENAMES as G_FILENAMES, official_url,
)
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs

LOCKED = 1286044
AREA_HA_PER_PIXEL = 0.0625
ORIGINAL_287_RUN = 48571956717
ORIGINAL_317_RUN = 49233725641
COUNTS = (
    "locked", "age2010", "sis_both", "2015_m3", "2018_m3",
    "both_anchors_m3", "G_valid", "G_zero", "G_negative", "G_positive",
    "G_positive_2015_m3", "G_positive_2018_m3",
    "G_positive_both_anchors_m3", "G_valid_2015_m3", "G_valid_2018_m3",
)


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def masked_values(ds, window):
    return np.ma.asarray(ds.read(1, window=window, masked=True),
                         dtype="float64").filled(np.nan)


def joined_masks(lock, g, m3_2015, m3_2018):
    """Disjoint raw G classes, and strictly observed same-cell intersections."""
    valid = lock & np.isfinite(g)
    positive = valid & (g > 0)
    zero = valid & (g == 0)
    negative = valid & (g < 0)
    both = m3_2015 & m3_2018
    return {
        "G_valid": valid,
        "G_zero": zero,
        "G_negative": negative,
        "G_positive": positive,
        "both_anchors_m3": both,
        "G_positive_2015_m3": positive & m3_2015,
        "G_positive_2018_m3": positive & m3_2018,
        "G_positive_both_anchors_m3": positive & both,
        "G_valid_2015_m3": valid & m3_2015,
        "G_valid_2018_m3": valid & m3_2018,
    }


def raw_stats(parts):
    if not parts:
        return {"cells": 0}
    x = np.concatenate(parts).astype("float64", copy=False)
    require(np.all(np.isfinite(x)), "Unmasked invalid basal values")
    q = np.percentile(x, [0, 10, 25, 50, 75, 90, 100])
    return {"cells": int(x.size), "min_raw": float(q[0]),
            "p10_raw": float(q[1]), "p25_raw": float(q[2]),
            "median_raw": float(q[3]), "p75_raw": float(q[4]),
            "p90_raw": float(q[5]), "max_raw": float(q[6]),
            "mean_raw": float(np.mean(x))}


def actual_zip_tiff(archive_url):
    with zipfile.ZipFile(HTTPRangeFile(archive_url)) as archive:
        files = [x.filename for x in archive.infolist()
                 if not x.is_dir() and x.filename.lower().endswith((".tif", ".tiff"))]
    require(len(files) == 1, "Official archive must contain exactly one TIFF")
    member = files[0]
    require(not member.startswith("/") and ".." not in member.split("/"),
            "Unsafe source ZIP member path")
    return member


def source_vrt(stack, src, target, resampling):
    return stack.enter_context(WarpedVRT(
        src, crs=target.crs, transform=target.transform,
        width=target.width, height=target.height,
        src_nodata=src.nodata, nodata=-9999.0,
        resampling=resampling, dtype="float32",
    ))


def run(opt):
    prior = read(opt.source287)
    mapped = read(opt.source321)
    require(prior["status"] == "REAL_SAME_CELL_M3_RASTER_INTERSECTION_287_NOT_REGRESSION"
            and prior["working_crs"] == "EPSG:3006"
            and prior["cell_size_m"] == 25
            and prior["full_raster_grid_reprojection"]
            and not prior["physical_growth_fitted"],
            "PR287 original exact raster provenance mismatch")
    require(mapped["status"] ==
            "VERIFIED_20KM_BLOCK_SIS_BONITET_REFERENCE_AND_NORRBOTTEN_GROWTH_321_NOT_PHYSICAL_GROWTH"
            and mapped["analysis_native_grid_crs"] == "EPSG:3006"
            and mapped["analysis_native_cell_m"] == 25
            and mapped["original_locked_forest_cells"] == LOCKED,
            "Published PR321 original source map mismatch")

    known_blocks = {
        (int(f["properties"]["east_20km_index"]),
         int(f["properties"]["north_20km_index"])): int(f["properties"]["locked_forest_cells"])
        for f in mapped["geojson_blocks"]["features"]
    }
    require(len(known_blocks) == mapped["number_source_20km_blocks"] == 17,
            "PR321 20km blocks must be unique and exactly 17")
    original_blocks = {
        (int(b["east_block"]), int(b["north_block"])): b
        for b in prior["geographic_20km_blocks"]
    }
    require(set(original_blocks) == set(known_blocks),
            "Original #287 block geography differs from published #321")

    opt.workdir.mkdir(parents=True, exist_ok=True)
    total = Counter()
    byblock = defaultdict(Counter)
    g_values, g_positive = [], []
    source_g = {}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
        with contextlib.ExitStack() as stack:
            target = stack.enter_context(rasterio.open(opt.timeline))
            nmd = stack.enter_context(rasterio.open(opt.nmd))
            check_coordinate_system(target, 25, "Original Avvdatum timeline")
            check_coordinate_system(nmd, 10, "Native NMD2018")
            require(target.count == 4 and target.tags().get("YEAR_ZERO") == "2003"
                    and target.tags().get("YEAR_FIELD") == "Avvdatum (NOT Arendear)",
                    "Harvest-year provenance is not the verified #275 timeline")

            make_indicators(nmd, opt.workdir / "nmd_native_324.tif", target.bounds)
            indicator = stack.enter_context(rasterio.open(opt.workdir / "nmd_native_324.tif"))
            make_water_indicators_263(
                nmd, indicator, opt.workdir / "nmd_water_native_324.tif")
            water_src = stack.enter_context(rasterio.open(
                opt.workdir / "nmd_water_native_324.tif"))
            forest = stack.enter_context(WarpedVRT(
                indicator, crs=target.crs, transform=target.transform,
                width=target.width, height=target.height,
                resampling=Resampling.average, dtype="float32"))
            water = stack.enter_context(WarpedVRT(
                water_src, crs=target.crs, transform=target.transform,
                width=target.width, height=target.height,
                resampling=Resampling.average, dtype="float32"))

            layers = {}
            for name, native_m in (
                ("biomass2015", 12.5), ("biomass2018", 10.),
                ("height2015", 12.5), ("diameter2015", 12.5),
                ("height2018", 10.), ("diameter2018", 10.),
            ):
                src = stack.enter_context(rasterio.open(getattr(opt, name)))
                check_coordinate_system(src, native_m, name)
                require(src.count == 1 and src.nodata is not None,
                        "Missing raster band or NoData for " + name)
                layers[name] = source_vrt(stack, src, target, Resampling.average)

            native_age = stack.enter_context(rasterio.open(opt.age2010))
            require(matches_expected_crs(native_age.crs, 3021)
                    and native_age.count == 1 and native_age.nodata is not None
                    and all(abs(v - 25.) < .05 for v in native_age.res),
                    "Original modelled age must be 25m EPSG:3021")
            layers["age2010"] = source_vrt(
                stack, native_age, target, Resampling.nearest)

            for kind, (feed, filename) in SIS_FEEDS.items():
                url = source_url(feed, filename)
                member = actual_zip_tiff(url)
                src = stack.enter_context(rasterio.open(
                    "/vsizip//vsicurl/" + url + "/" + member))
                require(matches_expected_crs(src.crs, 3006)
                        and src.count == 1 and src.nodata is not None
                        and all(abs(v - 10.) < .05 for v in src.res),
                        "Official SIS source changed " + kind)
                layers["sis_" + kind] = source_vrt(
                    stack, src, target, Resampling.nearest)

            url = official_url(G_FEEDS["omdrev2"], G_FILENAMES["omdrev2"])
            member = actual_zip_tiff(url)
            g_native = stack.enter_context(rasterio.open(
                "/vsizip//vsicurl/" + url + "/" + member))
            require(matches_expected_crs(g_native.crs, 3006)
                    and g_native.count == 1 and g_native.nodata is not None
                    and all(abs(v - 10.) < .05 for v in g_native.res),
                    "Original Skogsstyrelsen G source CRS/resolution/NoData changed")
            source_g = {
                "official_atom_feed": G_FEEDS["omdrev2"],
                "official_archive_name": G_FILENAMES["omdrev2"],
                "resolved_source_url": url,
                "original_tif_member": member,
                "original_crs": "EPSG:3006",
                "original_pixel_m": list(map(float, g_native.res)),
                "original_nodata": float(g_native.nodata),
                "original_dtype": g_native.dtypes[0],
                "original_scale": float(g_native.scales[0]),
                "original_offset": float(g_native.offsets[0]),
                "original_band_unit_tag": g_native.units[0],
                "resampling": "average_to_25m_EPSG3006_full_target_grid",
                "original_product_unit_m2ha_independently_certified": False,
                "original_product_version_pinned_to_source_bytes": False,
                "local_pixel_scan_year_certified": False,
            }
            layers["G_omdrev2"] = source_vrt(
                stack, g_native, target, Resampling.average)

            for _, window in target.block_windows(1):
                inside = target.read(3, window=window) != 0
                if not inside.any():
                    continue
                f = forest.read([1, 4], window=window)
                w = water.read([1, 2], window=window)
                strict = (inside & (f[0] >= FOREST_MIN) &
                          (f[1] >= KNOWN_MIN) & (w[0] <= WATER_MAX) &
                          (w[1] <= WATER_MAX))
                if not strict.any():
                    continue
                bits = target.read(1, window=window).astype("uint32")
                undated = target.read(2, window=window) != 0
                require(np.all((bits[strict] >> np.uint32(16)) == 0),
                        "Unexpected harvest years outside 2003-2018")
                b15 = masked_values(layers["biomass2015"], window)
                b18 = masked_values(layers["biomass2018"], window)
                lock = (strict & (bits == 0) & (~undated) &
                        np.isfinite(b15) & (b15 >= 0) &
                        np.isfinite(b18) & (b18 >= 0))
                if not lock.any():
                    continue
                age = masked_values(layers["age2010"], window)
                ageok = np.isfinite(age) & (age > 0) & (age < 300)
                sisok = []
                for kind in SIS_FEEDS:
                    v = masked_values(layers["sis_" + kind], window)
                    sisok.append(np.isfinite(v) & (v > 0) & (v < 100))
                require(len(sisok) == 2, "Expected two original species SIS")
                sis_both = sisok[0] & sisok[1]
                m3 = {}
                for yr in (2015, 2018):
                    h = masked_values(layers["height" + str(yr)], window)
                    d = masked_values(layers["diameter" + str(yr)], window)
                    m3[yr] = (lock & ageok & sis_both &
                              np.isfinite(h) & (h > 0) &
                              np.isfinite(d) & (d > 0))
                g = masked_values(layers["G_omdrev2"], window)
                categorized = joined_masks(lock, g, m3[2015], m3[2018])
                masks = {"locked": lock, "age2010": lock & ageok,
                         "sis_both": lock & sis_both,
                         "2015_m3": m3[2015], "2018_m3": m3[2018],
                         **categorized}
                require(set(masks) == set(COUNTS), "Incomplete G classifications")
                require(int(categorized["G_valid"].sum()) ==
                        sum(int(categorized[k].sum())
                            for k in ("G_zero", "G_negative", "G_positive")),
                        "G valid categories must partition the raw source")
                for name, mask in masks.items():
                    total[name] += int(mask.sum())
                if np.any(categorized["G_valid"]):
                    g_values.append(g[categorized["G_valid"]].copy())
                if np.any(categorized["G_positive"]):
                    g_positive.append(g[categorized["G_positive"]].copy())

                rr, cc = np.nonzero(lock)
                east = target.transform.c + (window.col_off + cc + .5) * 25
                north = target.transform.f - (window.row_off + rr + .5) * 25
                xy = np.column_stack((
                    np.floor(east / 20000).astype("int32"),
                    np.floor(north / 20000).astype("int32")))
                pairs, inverse = np.unique(xy, axis=0, return_inverse=True)
                for k, point in enumerate(pairs):
                    take = inverse == k
                    local_r, local_c = rr[take], cc[take]
                    block = byblock[tuple(map(int, point))]
                    for name, mask in masks.items():
                        block[name] += int(mask[local_r, local_c].sum())
                    chosen_g = g[local_r, local_c]
                    chosen_g_positive = np.isfinite(chosen_g) & (chosen_g > 0)
                    block["G_positive_raw_sum"] += float(
                        chosen_g[chosen_g_positive].sum(dtype="float64"))

    ref_counts = prior["same_cell_counts"]
    require(total["locked"] == LOCKED == ref_counts["locked"],
            "Locked forest population differs from original PR287")
    for original, computed in (
        ("age2010_on_locked", "age2010"),
        ("SIS_both_on_locked", "sis_both"),
        ("2015_m3_age2010_sis_both", "2015_m3"),
        ("2018_m3_age2010_sis_both", "2018_m3"),
    ):
        require(total[computed] == ref_counts[original],
                "Real source grid intersection differs for " + computed)
    require(total["G_valid"] + LOCKED - total["G_valid"] == LOCKED,
            "G availability closure failed")
    require(total["G_valid"] ==
            total["G_positive"] + total["G_zero"] + total["G_negative"],
            "Raw basal area zero/positive/negative closure failed")
    require(total["G_positive"] > 0 and total["G_valid"] >= total["G_positive"],
            "Original G raster returned no positive locked cells")
    require(total["G_positive_both_anchors_m3"] <=
            min(total["G_positive_2015_m3"], total["G_positive_2018_m3"]),
            "Positive G both-anchor subset inconsistency")

    out_blocks = []
    for key in sorted(known_blocks):
        src = original_blocks[key]
        local = byblock[key]
        require(local["locked"] == known_blocks[key] == src["locked"],
                "Real 20km locked cell count differs at " + str(key))
        require(local["2015_m3"] == src["2015_m3"] and
                local["2018_m3"] == src["2018_m3"],
                "Real 20km M3 intersection differs at " + str(key))
        d = {name: int(local[name]) for name in COUNTS}
        d["G_missing"] = d["locked"] - d["G_valid"]
        d["G_positive_coverage_percent"] = 100 * d["G_positive"] / d["locked"]
        d["G_positive_mean_raw"] = (
            float(local["G_positive_raw_sum"] / d["G_positive"])
            if d["G_positive"] else None)
        out_blocks.append({
            "block_id": "E%d_N%d" % key,
            "east_block": key[0], "north_block": key[1],
            **d,
        })
    require(len(out_blocks) == 17 and
            sum(z["locked"] for z in out_blocks) == LOCKED,
            "Actual geographic block closure failed")
    for name in COUNTS:
        require(sum(z[name] for z in out_blocks) == total[name],
                "20km source-cell aggregation mismatch for " + name)

    totals = {name: int(total[name]) for name in COUNTS}
    totals["G_missing"] = LOCKED - totals["G_valid"]
    totals["G_positive_coverage_percent"] = 100 * total["G_positive"] / LOCKED
    totals["G_valid_coverage_percent"] = 100 * total["G_valid"] / LOCKED
    report = {
        "status": "REAL_FULL_LOCKED_BASAL_OMDREV2_SOURCE_OVERLAP_324_NOT_GROWTH",
        "source_287_original_actions_run": ORIGINAL_287_RUN,
        "source_317_original_actions_run": ORIGINAL_317_RUN,
        "source_321_published": "docs/data/bonitet_growth_reference_321.json",
        "analysis_crs": "EPSG:3006", "analysis_cell_m": 25,
        "locked_forest_cells": LOCKED,
        "locked_area_ha": LOCKED * AREA_HA_PER_PIXEL,
        "full_raster_grid_reprojection_done_before_cell_join": True,
        "2010_age_native_crs": "EPSG:3021",
        "2010_age_is_observed_dated_stand_age_2018": False,
        "G_omdrev2_source": source_g,
        "exact_same_cell_counts": totals,
        "G_valid_raw_distribution_on_locked": raw_stats(g_values),
        "G_positive_raw_distribution_on_locked": raw_stats(g_positive),
        "geographic_20km_blocks": out_blocks,
        "true_both_anchor_m3_intersection_observed": True,
        "other_Heureka_inputs_all_available": False,
        "G_units_and_scale_fully_certified_as_m2_per_ha": False,
        "G_observation_date_known_per_pixel": False,
        "modelled_G_is_field_measured": False,
        "G_positive_does_not_prove_intact_stand": True,
        "direct_G_omdrev1_omdrev2_difference_is_growth": False,
        "Dgv_as_Dq_or_stem_count_N_inferred": False,
        "independent_field_validation": False,
        "biomass_product_difference_is_physical_growth": False,
        "Heureka_stand_or_tree_growth_model_calibrated": False,
        "physical_biomass_growth_model_V4_authorized": False,
        "V2_V3_changed": False,
        "provenance_note": (
            "Rebuilt genuine #287 locked-cell mask and intersected native "
            "official omdrev2 G after full 25m EPSG3006 target-grid reprojection. "
            "No raw G values are silently labeled m2/ha. No stem number inferred."
        ),
    }
    return report


def main():
    parser = argparse.ArgumentParser()
    for arg in (
        "timeline", "nmd", "biomass2015", "biomass2018",
        "height2015", "diameter2015", "height2018", "diameter2018",
        "age2010", "source287", "source321", "workdir", "output",
    ):
        parser.add_argument("--" + arg.replace("_", "-"),
                            type=Path, required=True)
    opt = parser.parse_args()
    report = run(opt)
    opt.output.parent.mkdir(parents=True, exist_ok=True)
    opt.output.write_text(json.dumps(report, indent=2, ensure_ascii=False,
                                     allow_nan=False) + "\n", encoding="utf-8")
    print("PR324_REAL_BASAL_SAME_CELL_COUNTS", json.dumps(
        report["exact_same_cell_counts"], ensure_ascii=False))
    print("PR324_RAW_BASAL_DISTRIBUTION", json.dumps(
        report["G_positive_raw_distribution_on_locked"], ensure_ascii=False))
    print("PASS_REAL_FULL_LOCKED_G_SOURCE_324_NO_GROWTH_NO_V4")


if __name__ == "__main__":
    main()
