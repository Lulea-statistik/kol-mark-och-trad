#!/usr/bin/env python3
"""Publish real same-cell 2016-18 harvest vs SGD2 2.5km scan metadata screening.

These are laser metadata scan dates, NOT verified acquisition dates of the
SGD2 biomass raster nor SLU Forest Map. This cannot identify harvested tons.
"""
import argparse,json,math
from pathlib import Path
CATEGORIES=("missing_scan_metadata","scan_before_event_nominal",
 "scan_after_event_nominal","within_30d_or_mixed","no_matching_timing_flag")
def audit(source):
    if (source.get("status")!="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT"
       or source.get("analysis_crs")!="EPSG:3006" or source.get("cell_size_m")!=25
       or source.get("new_versioned_biomass_v2_created") is not False):
        raise ValueError("Invalid raster source or model version")
    r=source["scan_vs_harvest_metadata_same_cells"]
    if r is None or r.get("status")!="REAL_SAME_FOREST_BIOMASS_CELLS_SKS_AVVDATUM_VS_SGD2_SCAN_METADATA_NOT_MODEL_DATE":
        raise ValueError("Missing real source timing join")
    if r.get("source_type")!="SGD2_OMDREV2_2_5KM_VECTOR_SCAN_METADATA_NOT_BAND8":
        raise ValueError("Wrong official date source")
    for flag in ("same_paired_source_biomass_cells_as_PR195",
                 "not_verified_SGD2_model_raster_acquisition_date",
                 "metadata_scan_date_is_not_SLU_2015_product_date",
                 "pre_post_scan_class_is_not_causal_harvest_effect",
                 "nonprobability_pilot_sample"):
        if r.get(flag) is not True:raise ValueError("Scientific caveat missing: "+flag)
    for flag in ("source_2015_2018_biomass_product_methods_harmonized",
                 "biological_harvested_biomass_estimated",
                 "model_version_v2_created"):
        if r.get(flag) is not False:raise ValueError("Invalid real source claim: "+flag)
    if r.get("nominal_day_margin")!=30 or r.get("analysis_crs")!="EPSG:3006":
        raise ValueError("Margin or geometry mismatch")
    rows=r["groups"]
    if set(rows)!={"2016","2017","2018"}:raise ValueError("Missing harvest years")
    n=0
    for yr,row in rows.items():
        expected=source["reference_stock_at_later_registered_harvest"][
            "events_2016_to_2018"][yr]["cells_with_event"]
        if row["event_cells"]!=expected:raise ValueError("Different event cohort")
        classes=row["timing_classes"]
        if set(classes)!=set(CATEGORIES):raise ValueError("Timing categories not exhaustive")
        if sum(v["cells"] for v in classes.values())!=expected:
            raise ValueError("Timing classes do not add to real event cells")
        for value in classes.values():
            if abs(value["cells"]*.0625-value["area_ha"])>1e-8:
                raise ValueError("Areal mismatch")
            if not all(math.isfinite(value[field]) and value[field]>=0 for field in (
              "source_model2015_tTS","source_model2018_tTS")):
                raise ValueError("Modelled source product invalid")
        for yr_source,field in ((2015,"source_model2015_tTS"),
                                (2018,"source_model2018_tTS")):
            expected_stock=source["reference_stock_at_later_registered_harvest"][
             "events_2016_to_2018"][yr][
                f"modelled_standing_{yr_source}_tTS_at_"+(
                "later_event_locations" if yr_source==2015 else "same_locations")]
            if not math.isclose(sum(v[field] for v in classes.values()),
                expected_stock,rel_tol=1e-9,abs_tol=.05):
                raise ValueError("Same-cell 2015/2018 biomass did not reconcile by timing")
        n+=expected
    if n!=source["counts"]["sample_registered_2016_2018_only"]:
        raise ValueError("Historical event cells differ from verified source")
    return {
        "status":"VERIFIED_LASER_METADATA_TIMING_ON_SAME_BIOMASS_CELLS_NOT_RASTER_ACQUISITION",
        "source_is_2_5km_SGD2_omdrev2_scan_index":True,
        "true_SGD2_biomass_raster_acquisition_day_verified":False,
        "real_SKS_Avvdatum_versus_2_5km_scan_date":True,
        "time_sensitivity_margin_days":30,
        "same_biomass_cells_as_PR195_196_197":True,
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "raster_model_product_difference_is_harvested_mass":False,
        "modelled_biomass_growth_inferred":False,
        "2010_reference_used_as_truth":False,
        "not_a_new_backcast_v2":True,
        "event_cells":n,"groups":rows,
        "interpretation":"Registered harvest date relative to 2.5km SGD2 Omdrev2 laser metadata only. Date of the actual 2018 biomass raster's contributing source pixels is NOT independently confirmed. Timing does not imply removal, product comparability, growth or causation."
    }
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=audit(json.loads(a.source.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_SAME_CELL_SKS_HARVEST_VS_SGD2_VECTOR_METADATA_TIMING",
        json.dumps({k:{t:row["cells"] for t,row in v["timing_classes"].items()}
                     for k,v in o["groups"].items()},ensure_ascii=False))
