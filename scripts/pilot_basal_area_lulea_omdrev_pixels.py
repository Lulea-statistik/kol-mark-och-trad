#!/usr/bin/env python3
"""Read real Norrbotten basal-area pixels from both SKS omdrev GeoTIFFs.

The analysis samples identical 25-m EPSG:3006 cells in Lulea's *working*
boundary. Raw raster values are not interpreted as m2/ha or annual growth.
No harvest timeline or historical biomass estimate is used.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import zipfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window

from audit_basal_area_norrbotten_raster_headers import FEEDS, FILENAMES, official_url
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs


def summary(parts):
    if not parts:
        return {"count": 0}
    a = np.concatenate(parts).astype(np.float64, copy=False)
    return {
        "count": int(a.size),
        "min_raw": float(a.min()),
        "p10_raw": float(np.percentile(a, 10)),
        "median_raw": float(np.median(a)),
        "mean_raw": float(a.mean()),
        "p90_raw": float(np.percentile(a, 90)),
        "max_raw": float(a.max()),
        "zero_share": float(np.mean(a == 0)),
        "negative_share": float(np.mean(a < 0)),
    }


def read_real(mask_path, output_path, max_windows):
    if not 1 <= max_windows <= 24:
        raise ValueError("max-windows must be within 1..24")
    report = {
        "status": "REAL_BASAL_AREA_RAW_PIXEL_PILOT_NOT_HISTORICAL_GROWTH",
        "source_physical_units_verified": False,
        "lulea_scan_dates_verified": False,
        "source_methods_directly_comparable_verified": False,
        "direct_difference_is_growth": False,
        "historical_2003_2010_stock_estimated": False,
        "working_boundary_not_official": True,
        "sampling_not_representative": True,
        "harvest_service_used": False,
        "source_resampling": "average_to_25m_EPSG3006",
        "datasets": {},
    }
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
        GDAL_HTTP_MAX_RETRY="3",
        GDAL_HTTP_TIMEOUT="45",
        GDAL_CACHEMAX=128,
    ):
        with contextlib.ExitStack() as stack:
            mask = stack.enter_context(rasterio.open(mask_path))
            if (
                not matches_expected_crs(mask.crs, 3006)
                or mask.count != 1
                or mask.res != (25.0, 25.0)
                or mask.nodata != 0
            ):
                raise ValueError("Expected 1-band 25-m EPSG:3006 municipal mask, nodata=0")
            report["analysis_crs"] = "EPSG:3006"
            report["analysis_cell_m"] = 25
            views = {}
            for name in ("omdrev1", "omdrev2"):
                url = official_url(FEEDS[name], FILENAMES[name])
                with zipfile.ZipFile(HTTPRangeFile(url)) as arc:
                    names = [
                        i.filename
                        for i in arc.infolist()
                        if not i.is_dir()
                        and i.filename.lower().endswith((".tif", ".tiff"))
                    ]
                if len(names) != 1:
                    raise ValueError(f"{name}: expected exactly one GeoTIFF, found {len(names)}")
                member = names[0]
                if member.startswith("/") or ".." in member.split("/"):
                    raise ValueError(f"{name}: unsafe ZIP member name")
                src = stack.enter_context(rasterio.open("/vsizip//vsicurl/" + url + "/" + member))
                if not matches_expected_crs(src.crs, 3006) or src.count != 1:
                    raise ValueError(f"{name}: inconsistent raster header")
                report["datasets"][name] = {
                    "source_pixel_m": list(map(float, src.res)),
                    "source_dtype": src.dtypes[0],
                    "source_nodata": float(src.nodata) if src.nodata is not None else None,
                    "source_scale_metadata": float(src.scales[0]),
                    "source_offset_metadata": float(src.offsets[0]),
                    "source_unit_metadata": str(src.units[0]),
                }
                # The actual raster GRID is warped and resampled; bounds alone
                # are never substituted for a real raster transformation.
                views[name] = stack.enter_context(
                    WarpedVRT(
                        src,
                        crs=mask.crs,
                        transform=mask.transform,
                        width=mask.width,
                        height=mask.height,
                        src_nodata=src.nodata,
                        nodata=-9999.0,
                        dtype="float32",
                        resampling=Resampling.average,
                    )
                )

            candidates = []
            for row in range(0, mask.height, 512):
                for col in range(0, mask.width, 512):
                    w = Window(col, row, min(128, mask.width - col),
                               min(128, mask.height - row))
                    inside = mask.read(1, window=w) == 1
                    if int(inside.sum()) >= 100:
                        candidates.append((w, inside))
            if not candidates:
                raise ValueError("No municipal sampling windows")
            picked = np.unique(
                np.linspace(
                    0, len(candidates) - 1,
                    min(max_windows, len(candidates)), dtype=int
                )
            )
            report["eligible_windows"] = len(candidates)
            report["sampled_windows"] = len(picked)

            values = {name: [] for name in views}
            paired_a, paired_b = [], []
            sampled_inside = 0
            paired_count = 0
            blocks_with_pairs = 0
            valid_counts = {name: 0 for name in views}
            for idx in picked:
                window, inside = candidates[int(idx)]
                sampled_inside += int(inside.sum())
                observed = {}
                valid = {}
                for name, view in views.items():
                    arr = np.ma.asarray(
                        view.read(1, window=window, masked=True),
                        dtype=np.float64,
                    ).filled(np.nan)
                    observed[name] = arr
                    valid[name] = inside & np.isfinite(arr) & (arr != -9999.)
                    valid_counts[name] += int(valid[name].sum())
                    if np.any(valid[name]):
                        values[name].append(arr[valid[name]])
                shared = valid["omdrev1"] & valid["omdrev2"]
                n = int(shared.sum())
                paired_count += n
                if n:
                    blocks_with_pairs += 1
                    paired_a.append(observed["omdrev1"][shared])
                    paired_b.append(observed["omdrev2"][shared])

            report["working_mask_cells_sampled"] = sampled_inside
            report["paired_valid_cells"] = paired_count
            report["blocks_containing_pairs"] = blocks_with_pairs
            for name in views:
                report["datasets"][name]["valid_cells_sampled"] = valid_counts[name]
                report["datasets"][name]["valid_share_sampled"] = (
                    valid_counts[name] / sampled_inside if sampled_inside else None
                )
                report["datasets"][name]["raw_summary"] = summary(values[name])

            if paired_count < 1000 or blocks_with_pairs < 2:
                raise ValueError("Too few paired real pixels or geographically separate blocks")
            # Difference distributions are raw model-product differences, NOT
            # biological growth, because scan dates and methods are unverified.
            a = np.concatenate(paired_a)
            b = np.concatenate(paired_b)
            report["paired_omdrev1_raw"] = summary(paired_a)
            report["paired_omdrev2_raw"] = summary(paired_b)
            report["paired_raw_difference_omdrev2_minus_omdrev1"] = summary([b - a])

            # Classify transitions on precisely the same valid cell population.
            # Zero is a reported raster value, not evidence that an area was
            # biologically non-forest. Missing (NoData) remains excluded.
            both_positive = (a > 0) & (b > 0)
            first_only = (a > 0) & (b == 0)
            second_only = (a == 0) & (b > 0)
            both_zero = (a == 0) & (b == 0)
            negative = (a < 0) | (b < 0)
            counted = (both_positive | first_only | second_only | both_zero | negative)
            if not np.all(counted):
                raise ValueError("Unclassified paired pixels")
            report["paired_transition_groups"] = {
                "positive_both": int(both_positive.sum()),
                "positive_first_only": int(first_only.sum()),
                "positive_second_only": int(second_only.sum()),
                "zero_both": int(both_zero.sum()),
                "negative_in_either": int(negative.sum()),
            }
            report["paired_transition_group_shares"] = {
                name: count / paired_count
                for name, count in report["paired_transition_groups"].items()
            }
            report["strict_positive_pair_summary"] = {
                "omdrev1": summary([a[both_positive]] if both_positive.any() else []),
                "omdrev2": summary([b[both_positive]] if both_positive.any() else []),
                "omdrev2_minus_omdrev1": summary(
                    [b[both_positive] - a[both_positive]] if both_positive.any() else []
                ),
            }
            report["matched_zero_never_called_nodata_or_absence_of_forest"] = True
            report["positive_pair_difference_not_called_biological_growth"] = True


    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print("REAL_BASAL_AREA_PIXEL_QA", json.dumps({
        "paired": report["paired_valid_cells"],
        "blocks": report["blocks_containing_pairs"],
        "medians": {
            name: report["datasets"][name]["raw_summary"].get("median_raw")
            for name in views
        },
        "positive_both": report["paired_transition_groups"]["positive_both"],
        "zero_both": report["paired_transition_groups"]["zero_both"],
        "positive_pair_raw_difference_median": report["strict_positive_pair_summary"]["omdrev2_minus_omdrev1"].get("median_raw"),
        "raw_difference_median": report[
            "paired_raw_difference_omdrev2_minus_omdrev1"
        ].get("median_raw"),
    }))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mask", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-windows", type=int, default=8)
    args = parser.parse_args()
    read_real(args.mask, args.output, args.max_windows)


if __name__ == "__main__":
    main()
