#!/usr/bin/env python3
"""PR326: exact 25m locked-cohort overlay of official omdrev2 scan-index and HGV>=7m.

Use the same original forest cell masks as #287/#324, real original official
ScanIndex polygons rasterized to the *actual* EPSG:3006/25m target grid.
All non-matching grids are rejected. This is footprint-to-cell assignment,
NOT proof that SKS G and SLU H/DGV are from the same raw scan or acquisition
day. Decimeter HGV>=70 is conditional on the published product unit.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT

from audit_locked_basal_omdrev2_324 import (
    actual_zip_tiff, joined_masks, masked_values, require, source_vrt,
    LOCKED, AREA_HA_PER_PIXEL, ORIGINAL_287_RUN,
)
from audit_locked_full_city_structure_276 import (
    FOREST_MIN, KNOWN_MIN, WATER_MAX, check_coordinate_system,
)
from audit_sis_norrbotten_raster_headers import FEEDS as SIS_FEEDS, source_url
from audit_basal_area_norrbotten_raster_headers import (
    FEEDS as G_FEEDS, FILENAMES as G_FILENAMES, official_url,
)
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from fetch_and_compare_biomass_native import matches_expected_crs

EPOCH = dt.date(1970, 1, 1)
PR324_RUN = 49290651920
PR325_PR = 325
SCAN_STATUS = "REAL_SKS_SGD2_OMDREV2_VECTOR_DATES_COVERAGE_NOT_MODEL_ANCHOR"
REQUIRED_COUNTERS = (
    "locked", "age2010", "sis_both",
    "2015_m3", "2018_m3", "both_anchors_m3",
    "G_valid", "G_positive", "G_zero", "G_negative",
    "G_positive_both_anchors_m3",
    "scan_index_date", "scan_index_undated",
    "G_positive_scan_index_date",
    "G_positive_without_scan_index_date",
    "both_anchors_m3_scan_index_date",
    "G_positive_both_anchors_m3_scan_index_date",
    "height2015_ge7m_conditional",
    "heightSGD2_ge7m_conditional",
    "both_anchors_height_ge7m_conditional",
    "G_positive_heightSGD2_ge7m_conditional",
    "G_positive_both_anchors_m3_heightSGD2_ge7m_conditional",
    "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date",
    "G_positive_both_anchors_m3_both_heights_ge7m_scan_index_date",
    "G_positive_2018_m3_heightSGD2_ge7m_scan_index_date",
)


def jsonfile(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def source_masks(lock, g, ageok, sis_both, m15, m18, h15, h18, scan_day):
    """Exact boolean masks, including distinct unknown scan-index footprints."""
    original = joined_masks(lock, g, m15, m18)
    date = lock & (scan_day > 0)
    h15_7 = lock & np.isfinite(h15) & (h15 >= 70.)
    h18_7 = lock & np.isfinite(h18) & (h18 >= 70.)
    both7 = h15_7 & h18_7
    ggood = original["G_positive"]
    both = original["both_anchors_m3"]
    d = {
        "locked": lock,
        "age2010": lock & ageok,
        "sis_both": lock & sis_both,
        "2015_m3": m15,
        "2018_m3": m18,
        "both_anchors_m3": both,
        "G_valid": original["G_valid"],
        "G_positive": ggood,
        "G_zero": original["G_zero"],
        "G_negative": original["G_negative"],
        "G_positive_both_anchors_m3": original["G_positive_both_anchors_m3"],
        "scan_index_date": date,
        "scan_index_undated": lock & ~date,
        "G_positive_scan_index_date": ggood & date,
        "G_positive_without_scan_index_date": ggood & ~date,
        "both_anchors_m3_scan_index_date": both & date,
        "G_positive_both_anchors_m3_scan_index_date": ggood & both & date,
        "height2015_ge7m_conditional": h15_7,
        "heightSGD2_ge7m_conditional": h18_7,
        "both_anchors_height_ge7m_conditional": both7,
        "G_positive_heightSGD2_ge7m_conditional": ggood & h18_7,
        "G_positive_both_anchors_m3_heightSGD2_ge7m_conditional":
            ggood & both & h18_7,
        "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date":
            ggood & both & h18_7 & date,
        "G_positive_both_anchors_m3_both_heights_ge7m_scan_index_date":
            ggood & both & both7 & date,
        "G_positive_2018_m3_heightSGD2_ge7m_scan_index_date":
            ggood & m18 & h18_7 & date,
    }
    require(set(d) == set(REQUIRED_COUNTERS), "Wrong PR326 mask set")
    return d


def run(args):
    older = jsonfile(args.source287)
    prev324 = jsonfile(args.source324)
    prev325 = jsonfile(args.source325)
    scan_prior = jsonfile(args.scan_prior)
    scan_actual = jsonfile(args.scan_report)
    require(older["status"] == "REAL_SAME_CELL_M3_RASTER_INTERSECTION_287_NOT_REGRESSION"
            and older["working_crs"] == "EPSG:3006"
            and older["cell_size_m"] == 25
            and older["full_raster_grid_reprojection"],
            "PR287 original pixel grid not verified")
    require(prev324["status"] == "REAL_FULL_LOCKED_BASAL_OMDREV2_SOURCE_OVERLAP_324_NOT_GROWTH"
            and prev324["locked_forest_cells"] == LOCKED,
            "PR324 real original basal file required")
    require(prev325["status"] ==
            "OFFICIAL_PRODUCT_UNIT_AND_HEUREKA_G_DGV_FEASIBILITY_325_NOT_PHYSICAL_GROWTH"
            and prev325["locked_forest_cells"] == LOCKED
            and prev325["no_V4_authorized"],
            "PR325 official source gate not verified")
    require(scan_prior["status"] == SCAN_STATUS and scan_actual["status"] == SCAN_STATUS,
            "Original SKS scan vector metadata not recognized")
    for field in ("source_crs", "target_crs", "grid_cell_size_m",
                  "dated_omdrev2_tiles_intersecting_lulea",
                  "distinct_omdrev2_scan_dates", "inside_boundary_25m_cells",
                  "dated_25m_cells", "undated_or_uncovered_25m_cells",
                  "overlap_ambiguous_25m_cells",
                  "dated_25m_cells_by_scan_year", "omdrev2_scan_years_tile_count",
                  "earliest_scan_date", "latest_scan_date"):
        require(scan_prior[field] == scan_actual[field],
                "Live SKS scan-index source has drifted: " + field)
    require(scan_actual["source_crs"] == "EPSG:3006"
            and scan_actual["target_crs"] == "EPSG:3006"
            and scan_actual["grid_cell_size_m"] == 25
            and scan_actual["overlap_ambiguous_25m_cells"] == 0,
            "Actual scan index CRS or overlap failed")
    require(scan_actual["dated_omdrev2_tiles_intersecting_lulea"] == 614
            and scan_actual["distinct_omdrev2_scan_dates"] == 13,
            "Scan index records unexpectedly replaced")
    require(scan_actual["omdrev2_scan_years_tile_count"] == {"2018": 614},
            "Date-index source is not confirmed 2018 omdrev2")
    earlier_blocks = {
        (int(b["east_block"]), int(b["north_block"])): b
        for b in prev324["geographic_20km_blocks"]
    }
    original_blocks = {
        (int(b["east_block"]), int(b["north_block"])): b
        for b in older["geographic_20km_blocks"]
    }
    require(len(earlier_blocks) == 17 and set(earlier_blocks) == set(original_blocks),
            "Original PR287/PR324 17km geographic blocks not identical")

    args.workdir.mkdir(exist_ok=True, parents=True)
    total = Counter()
    byblock = defaultdict(Counter)
    daily = defaultdict(Counter)
    blocks_daily = defaultdict(lambda: defaultdict(Counter))
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
        with contextlib.ExitStack() as st:
            target = st.enter_context(rasterio.open(args.timeline))
            nmd = st.enter_context(rasterio.open(args.nmd))
            scan = st.enter_context(rasterio.open(args.scan_raster))
            check_coordinate_system(target, 25, "Original harvest timeline")
            check_coordinate_system(nmd, 10, "Official native NMD2018")
            require(target.count == 4 and
                    target.tags().get("YEAR_ZERO") == "2003" and
                    target.tags().get("YEAR_FIELD") == "Avvdatum (NOT Arendear)",
                    "Dated SKS harvest timeline invalid")
            require(matches_expected_crs(scan.crs, 3006)
                    and scan.count == 2 and
                    scan.width == target.width
                    and scan.height == target.height
                    and scan.transform == target.transform
                    and scan.nodata == 0
                    and scan.tags().get("omdrev_filter") == "Omdrev 2"
                    and "NOT_SGD2_band8" in scan.tags().get("source_type", ""),
                    "Scan index not already rasterized on ACTUAL locked 25m target grid")

            make_indicators(nmd, args.workdir/"nmd_native_326.tif", target.bounds)
            indicator = st.enter_context(rasterio.open(args.workdir/"nmd_native_326.tif"))
            make_water_indicators_263(nmd, indicator,
                                      args.workdir/"water_native_326.tif")
            watersrc = st.enter_context(rasterio.open(args.workdir/"water_native_326.tif"))
            forest = st.enter_context(WarpedVRT(
                indicator, crs=target.crs, transform=target.transform,
                width=target.width, height=target.height,
                resampling=Resampling.average, dtype="float32"))
            water = st.enter_context(WarpedVRT(
                watersrc, crs=target.crs, transform=target.transform,
                width=target.width, height=target.height,
                resampling=Resampling.average, dtype="float32"))

            layers = {}
            for name, native_m in (
                    ("biomass2015", 12.5), ("biomass2018", 10.),
                    ("height2015", 12.5), ("diameter2015", 12.5),
                    ("height2018", 10.), ("diameter2018", 10.)):
                src = st.enter_context(rasterio.open(getattr(args,name)))
                check_coordinate_system(src, native_m, name)
                require(src.count == 1 and src.nodata is not None,
                        "Invalid structural source header: " + name)
                layers[name] = source_vrt(st, src, target, Resampling.average)

            native_age = st.enter_context(rasterio.open(args.age2010))
            require(matches_expected_crs(native_age.crs, 3021) and
                    native_age.count == 1 and native_age.nodata is not None
                    and all(abs(v-25) < 0.05 for v in native_age.res),
                    "2010 modelled age should originate in EPSG:3021 25m")
            layers["age2010"] = source_vrt(st, native_age, target, Resampling.nearest)

            for kind,(feed,filename) in SIS_FEEDS.items():
                url = source_url(feed,filename)
                member = actual_zip_tiff(url)
                src = st.enter_context(rasterio.open(
                    "/vsizip//vsicurl/" + url + "/" + member))
                require(matches_expected_crs(src.crs, 3006) and
                        src.count == 1 and src.nodata is not None
                        and all(abs(v-10) < 0.05 for v in src.res),
                        "Official SIS source changed: "+kind)
                layers["sis_"+kind] = source_vrt(st, src, target, Resampling.nearest)

            url = official_url(G_FEEDS["omdrev2"], G_FILENAMES["omdrev2"])
            member = actual_zip_tiff(url)
            native_g = st.enter_context(rasterio.open(
                "/vsizip//vsicurl/" + url + "/" + member))
            old_g = prev324["G_omdrev2_source"]
            require(matches_expected_crs(native_g.crs, 3006) and
                    native_g.count == 1 and native_g.nodata is not None
                    and all(abs(v-10) < 0.05 for v in native_g.res)
                    and member == old_g["original_tif_member"]
                    and native_g.dtypes[0] == old_g["original_dtype"]
                    and float(native_g.nodata) == old_g["original_nodata"]
                    and float(native_g.scales[0]) == old_g["original_scale"]
                    and float(native_g.offsets[0]) == old_g["original_offset"],
                    "Source ZIP G differs from previously verified PR324")
            layers["G_omdrev2"] = source_vrt(st, native_g, target, Resampling.average)

            for _, window in target.block_windows(1):
                inside = target.read(3, window=window) != 0
                if not inside.any():
                    continue
                f = forest.read([1,4], window=window)
                w = water.read([1,2], window=window)
                strict = (inside & (f[0]>=FOREST_MIN) &
                          (f[1]>=KNOWN_MIN) & (w[0]<=WATER_MAX) &
                          (w[1]<=WATER_MAX))
                if not strict.any():
                    continue
                bits = target.read(1,window=window).astype("uint32")
                undated = target.read(2,window=window)!=0
                require(np.all((bits[strict] >> np.uint32(16))==0),
                        "Unexpected harvest years outside 2003-2018")
                b15 = masked_values(layers["biomass2015"], window)
                b18 = masked_values(layers["biomass2018"], window)
                lock = (strict & (bits==0) & (~undated) &
                        np.isfinite(b15) & (b15>=0) &
                        np.isfinite(b18) & (b18>=0))
                if not lock.any():
                    continue
                source_date = scan.read(1,window=window)
                scan_inside = scan.read(2,window=window)!=0
                require(np.all(scan_inside[lock]),
                        "Original locked forest cells lie outside original Lulea scan-index working mask")
                age = masked_values(layers["age2010"], window)
                ageok = np.isfinite(age) & (age>0) & (age<300)
                sisok = []
                for kind in SIS_FEEDS:
                    z = masked_values(layers["sis_"+kind],window)
                    sisok.append(np.isfinite(z) & (z>0) & (z<100))
                require(len(sisok)==2,"Two original SIS products needed")
                both_sis = sisok[0] & sisok[1]

                h15 = masked_values(layers["height2015"],window)
                h18 = masked_values(layers["height2018"],window)
                d15 = masked_values(layers["diameter2015"],window)
                d18 = masked_values(layers["diameter2018"],window)
                m15 = (lock & ageok & both_sis & np.isfinite(h15) & (h15>0)
                       & np.isfinite(d15) & (d15>0))
                m18 = (lock & ageok & both_sis & np.isfinite(h18) & (h18>0)
                       & np.isfinite(d18) & (d18>0))
                g = masked_values(layers["G_omdrev2"],window)
                masks = source_masks(lock,g,ageok,both_sis,m15,m18,h15,h18,source_date)
                for key,m in masks.items():
                    total[key]+=int(np.count_nonzero(m))
                require(np.count_nonzero(masks["scan_index_date"])+
                        np.count_nonzero(masks["scan_index_undated"]) ==
                        np.count_nonzero(lock),
                        "Scan-date valid/missing not complementary")

                rr,cc=np.nonzero(lock)
                east=target.transform.c + (window.col_off+cc+.5)*25
                north=target.transform.f - (window.row_off+rr+.5)*25
                xy=np.column_stack((
                    np.floor(east/20000).astype("int32"),
                    np.floor(north/20000).astype("int32")))
                pairs,inverse=np.unique(xy,axis=0,return_inverse=True)
                for k, point in enumerate(pairs):
                    idx=inverse==k
                    r,c=rr[idx],cc[idx]
                    key=tuple(map(int,point))
                    local=byblock[key]
                    for name,m in masks.items():
                        local[name]+=int(np.count_nonzero(m[r,c]))
                    local_days=source_date[r,c]
                    for day in np.unique(local_days):
                        if day<=0:continue
                        if not ((dt.date(2018,1,1)-EPOCH).days<=day<
                                (dt.date(2019,1,1)-EPOCH).days):
                            raise ValueError("Unexpected actual scan-index year in locked cells")
                        choose=(local_days==day)
                        day=int(day)
                        daily[day]["locked"]+=int(choose.sum())
                        blocks_daily[key][day]["locked"]+=int(choose.sum())
                        for name in (
                            "G_positive_scan_index_date",
                            "G_positive_both_anchors_m3_scan_index_date",
                            "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date",
                            "G_positive_both_anchors_m3_both_heights_ge7m_scan_index_date"
                        ):
                            count=int(np.count_nonzero(masks[name][r[choose],c[choose]]))
                            daily[day][name]+=count
                            blocks_daily[key][day][name]+=count

    require(total["locked"] == LOCKED == older["same_cell_counts"]["locked"],
            "Actual locked cohort no longer matches #287")
    for new,old in (
        ("age2010","age2010_on_locked"),
        ("sis_both","SIS_both_on_locked"),
        ("2015_m3","2015_m3_age2010_sis_both"),
        ("2018_m3","2018_m3_age2010_sis_both")
    ):
        require(total[new] == older["same_cell_counts"][old],
                "PR287 original exact mask differs: "+new)
    actual324=prev324["exact_same_cell_counts"]
    for k in (
        "locked","2015_m3","2018_m3","both_anchors_m3",
        "G_valid","G_positive","G_zero","G_negative",
        "G_positive_both_anchors_m3"
    ):
        require(total[k] == actual324[k],
                "PR324 original actual real G changed: "+k)
    require(total["G_valid"]+int(actual324["G_missing"])==LOCKED,
            "G positive/NoData coverage changed")
    require(total["scan_index_date"]+total["scan_index_undated"]==LOCKED,
            "Dates do not partition entire locked forest")
    require(total["G_positive_scan_index_date"]+
            total["G_positive_without_scan_index_date"] ==
            total["G_positive"],"Positive G source date closure failed")
    require(total["G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"] <=
            total["G_positive_both_anchors_m3_scan_index_date"] <=
            total["G_positive_both_anchors_m3"] <=
            total["both_anchors_m3"],"True same-cell Heureka structural gate invalid")

    counts = dict(total)
    outblocks=[]
    for block in sorted(earlier_blocks):
        val=byblock[block]
        old=earlier_blocks[block]
        require(val["locked"]==old["locked"]==
                original_blocks[block]["locked"],
                "PR324/PR287 20km source block population mismatch: "+str(block))
        for key in ("2015_m3","2018_m3","both_anchors_m3","G_valid",
                    "G_positive","G_zero","G_negative","G_positive_both_anchors_m3"):
            require(val[key]==old[key],"PR324 per-block source discrepancy: "+key)
        outblocks.append({
            "east_block":block[0],"north_block":block[1],
            **{name:int(val[name]) for name in REQUIRED_COUNTERS},
            "index_date_coverage_percent":100*val["scan_index_date"]/val["locked"],
            "scan_dates":[
                {"date":(EPOCH+dt.timedelta(days=day)).isoformat(),
                 **dict(sorted(subcounts.items()))}
                for day,subcounts in sorted(blocks_daily[block].items())
            ],
        })
    require(len(outblocks)==17,"Wrong number of 20km blocks")
    for name in REQUIRED_COUNTERS:
        require(sum(b[name] for b in outblocks)==total[name],
                "Source dates by-block closure failed: "+name)
    require(sum(c["locked"] for c in daily.values())==total["scan_index_date"],
            "Date records do not close to real scan-index matched cells")
    for name in ("G_positive_scan_index_date",
                 "G_positive_both_anchors_m3_scan_index_date",
                 "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date",
                 "G_positive_both_anchors_m3_both_heights_ge7m_scan_index_date"):
        require(sum(c[name] for c in daily.values())==total[name],
                "Per-date real source mask count does not close: "+name)
    require(len(daily)>=1 and len(daily)<=scan_actual["distinct_omdrev2_scan_dates"],
            "Unexpected unique source scan dates in locked forest")
    for day in daily:
        require(str((EPOCH+dt.timedelta(days=int(day))).year) == "2018",
                "Scan-index source day outside verified omdrev2 2018 year")

    res={
        "status":"REAL_20KM_LOCKED_G_SCANINDEX_HGV7M_SAME_CELL_OVERLAP_326_NOT_GROWTH",
        "original_real_raster_run_324":PR324_RUN,
        "original_real_raster_run_287":ORIGINAL_287_RUN,
        "earlier_source_gate_pr":PR325_PR,
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "lock_definition":"original PR275/287 no registered 2003-2018 fellings and both biomass products valid under strict NMD2018 forest",
        "locked_forest_cells":LOCKED,
        "locked_area_ha":LOCKED*AREA_HA_PER_PIXEL,
        "full_native_raster_reprojection_before_same_cell_join":True,
        "original_2010_age_crs":"EPSG:3021",
        "scan_date_vector_native_crs":"EPSG:3006",
        "scan_date_raster_crs":"EPSG:3006",
        "scan_index_same_exact_raster_transform_and_shape_as_locked_grid":True,
        "scan_date_source_type":"SKS Omdrev 2 vector 2.5km scan metadata, last scan date per tile",
        "scan_date_source":scan_actual["source"],
        "scan_metadata_vector_not_G_raster_band8":True,
        "dated_G_model_pixel_proven_same_original_scan_tile_identity":False,
        "current_zip_equals_authorized_image_server_verified":False,
        "G_raw_zip_physical_scale_independently_certified":False,
        "HGV_unit_assumed_per_official_product_definition":"decimetre",
        "HGV_threshold_raw":70,
        "HGV_threshold_interpreted_m":7,
        "HGV2015_exact_source_unit_independently_certified":False,
        "HGV_SGD2_exact_source_unit_independently_certified":False,
        "raw_height_threshold_is_a_conditional_unit_interpretation":True,
        "stand_level_mean_height_verified_from_25m_source_cell":False,
        "G_and_DGV_source_date_alignment_individually_proven":False,
        "no_N_inferred":True,
        "full_Heureka_register_importability_claimed":False,
        "measured_forest_increment_or_biomass_growth_calculated":False,
        "physical_growth_V4_authorized":False,
        "V2_V3_changed":False,
        "same_cell_counts":counts,
        "date_coverage_percent_of_locked":100*total["scan_index_date"]/LOCKED,
        "date_coverage_percent_of_original_G_positive":
            100*total["G_positive_scan_index_date"]/total["G_positive"],
        "dates": [
            {"date":(EPOCH+dt.timedelta(days=int(day))).isoformat(),
             **dict(sorted(x.items()))}
            for day,x in sorted(daily.items())
        ],
        "20km_blocks":outblocks,
        "earlier_index_broad_Lulea_cells":scan_actual["inside_boundary_25m_cells"],
        "earlier_index_broad_Lulea_dated_cells":scan_actual["dated_25m_cells"],
        "earlier_index_omdrev2_tiles":scan_actual["dated_omdrev2_tiles_intersecting_lulea"],
        "earlier_index_date_count":scan_actual["distinct_omdrev2_scan_dates"],
        "next_decision":(
            "Audit current/ZIP basal and HGV unit equivalence on native pixels "
            "or obtain written product-source confirmation; verify actual "
            "same-date G/DGV, stand-age, SiteIndexSpecies, species basal area "
            "fractions, soil moisture and vegetation before any Heureka register import."
        )
    }
    return res


def main():
    parser=argparse.ArgumentParser()
    for arg in (
        "timeline","nmd","biomass2015","biomass2018",
        "height2015","diameter2015","height2018","diameter2018",
        "age2010","scan_raster","scan_report","scan_prior",
        "source287","source324","source325","workdir","output",
    ):
        parser.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    args=parser.parse_args()
    res=run(args)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(res,indent=2,ensure_ascii=False,
                                     allow_nan=False)+"\n",encoding="utf-8")
    print("PR326_REAL_SOURCE_SAME_CELL_COUNTS",json.dumps(res["same_cell_counts"]))
    print("PR326_REAL_SCAN_DAY_COUNTS",json.dumps(res["dates"],ensure_ascii=False))
    print("PASS_REAL_LOCKED_SKS_SCAN_HGV7_G_AND_M3_SOURCE_JOIN_326_NO_V4")


if __name__=="__main__":
    main()
