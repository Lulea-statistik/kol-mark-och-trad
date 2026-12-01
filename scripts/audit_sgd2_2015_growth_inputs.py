#!/usr/bin/env python3
"""Verify remote metadata for source-specific 2015 species/total volume,
SGD2 (omdrev2) volume, 2025 age rasters, and SIS tall/gran.

No full multi-GB TIFF download. /vsicurl/ reads only headers/ranges.
No biomass/volume reconstruction, no 2010 raster, no 2025 age backdating.
All source status is explicit (verified, failed, unverified). Do not
silently interpret 2025 age as observed in 2018.
"""
from __future__ import annotations
import argparse,datetime,json,math,os
from pathlib import Path
import rasterio
from fetch_and_compare_biomass_native import matches_expected_crs

F15="https://gis.slu.se/data/slu_forest_map/2015/data/"
SGD="https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/"
CATALOG={
 "2015_volume_total":{"url":F15+"VolTot_leaf.tif","nominal_year":2015,"kind":"total_volume","role":"historical_candidate","expected_res_m":12.5},
 "2015_volume_pine":{"url":F15+"TallVol_leaf.tif","nominal_year":2015,"kind":"pine_volume","role":"historical_candidate","expected_res_m":12.5},
 "2015_volume_spruce":{"url":F15+"GranVol_leaf.tif","nominal_year":2015,"kind":"spruce_volume","role":"historical_candidate","expected_res_m":12.5},
 "2015_volume_deciduous":{"url":F15+"LovVol_leaf.tif","nominal_year":2015,"kind":"deciduous_volume","role":"historical_candidate","expected_res_m":12.5},
 "sgd2_volume":{"url":SGD+"SGD2_VOL.tif","nominal_year":None,"kind":"total_volume","role":"omdrev2_candidate_scanning_dates_needed","expected_res_m":10.0},
 "age_2025_pine":{"url":SGD+"alder/SGD2_alder_2025_tall.tif","nominal_year":2025,"kind":"pine_age","role":"TEMPORALLY_INELIGIBLE_AS_2018_AGE","expected_res_m":10.0},
 "age_2025_spruce":{"url":SGD+"alder/SGD2_alder_2025_gran.tif","nominal_year":2025,"kind":"spruce_age","role":"TEMPORALLY_INELIGIBLE_AS_2018_AGE","expected_res_m":10.0},
 "sis_pine":{"url":SGD+"sis/SGD2_SIS_tall.tif","nominal_year":None,"kind":"pine_site_index","role":"CONTEXT_ONLY_UNTIL_VINTAGE_AND_DEFINITION_VERIFIED","expected_res_m":10.0},
 "sis_spruce":{"url":SGD+"sis/SGD2_SIS_gran.tif","nominal_year":None,"kind":"spruce_site_index","role":"CONTEXT_ONLY_UNTIL_VINTAGE_AND_DEFINITION_VERIFIED","expected_res_m":10.0}
}

def audit_one(name,meta):
    record={"source_url":meta["url"],"kind":meta["kind"],"nominal_year":meta["nominal_year"],
            "usage_policy":meta["role"],"expected_crs":"EPSG:3006",
            "expected_resolution_m":meta["expected_res_m"],
            "remote_raster_metadata_status":"UNVERIFIED","historical_observation_date_verified":False,
            "physical_units_verified":False}
    try:
        # Remote GeoTIFF range access; no complete download of multi-gigabyte source.
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
                          GDAL_HTTP_MAX_RETRY="1",GDAL_HTTP_TIMEOUT="20",
                          GDAL_HTTP_RETRY_DELAY="1"):
            with rasterio.open("/vsicurl/"+meta["url"]) as raster:
                crs_ok=matches_expected_crs(raster.crs,3006)
                res_ok=all(math.isclose(abs(v),meta["expected_res_m"],abs_tol=0.1)
                           for v in raster.res)
                info={
                  "crs_wkt":raster.crs.to_wkt() if raster.crs else None,
                  "crs_epsg_auto":raster.crs.to_epsg() if raster.crs else None,
                  "crs_epsg3006_checked":crs_ok,
                  "resolution_m":[float(x) for x in raster.res],
                  "resolution_checked":res_ok,
                  "band_count":raster.count,
                  "band_dtypes":list(raster.dtypes),
                  "band_nodata":[n if n is None else float(n) for n in raster.nodatavals],
                  "band_scale":[float(x) for x in raster.scales],
                  "band_offset":[float(x) for x in raster.offsets],
                  "band_descriptions":list(raster.descriptions),
                  "native_grid_bounds_m":list(map(float,raster.bounds)),
                  "native_grid_dimensions":[raster.width,raster.height],
                  "raster_units":[str(x) for x in raster.units],
                  "raster_tags":dict(raster.tags())
                }
                record["raster_metadata"]=info
                if not crs_ok or not res_ok or raster.count!=1:
                    raise ValueError(f"{name} mismatched georeferencing/count: crs={crs_ok},res={res_ok},count={raster.count}")
                if raster.nodata is None:
                    raise ValueError(f"{name} missing source NoData")
                record["remote_raster_metadata_status"]="VERIFIED_GEOMETRY_AND_NODATA"
                # Never auto-verify a physical unit from a filename or website label.
                # A unit tag, if present, is captured but requires semantic review.
    except Exception as e:
        if record["remote_raster_metadata_status"]=="UNVERIFIED":
            record["remote_raster_metadata_status"]="REMOTE_ACCESS_OR_METADATA_FAILURE"
        record["error"]=str(e)[:800]
    return record

def run(output):
    sources={name:audit_one(name,meta) for name,meta in CATALOG.items()}
    succeeded=sum(x["remote_raster_metadata_status"]=="VERIFIED_GEOMETRY_AND_NODATA"
                  for x in sources.values())
    result={
      "status":"REAL_REMOTE_GIS_SOURCE_METADATA_AUDIT_NO_HISTORICAL_GROWTH_MODEL",
      "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "sources":sources,
      "number_probed":len(sources),"number_geometry_verified":succeeded,
      "old_2010_biomass_model_used":False,"historical_2010_2003_volumes_computed":False,
      "age_2025_permitted_as_observed_age_2018":False,
      "sgd2_volume_has_species_split":False,
      "sis_raster_generation_year_confirmed":False,
      "source_years_represent_exact_observation_dates":False,
      "next_dependencies":[
        "Field- or plot-validated temporal bridge for age in 2015/2018, independent of obsolete 2010 raster",
        "Confirm acquisition date of 2015 leaf product and omdrev2 SGD2 product separately",
        "Confirm raw raster units, scale and semantic definition before any historical volume or mass calculation",
        "Match NMD2018 forest/temporarily treeless classes to real 25m EPSG3006 raster",
        "Quantify changes by actual species and age before age/site-index based 2003-2010 hindcast"],
      "caveats":[
        "Source filename '2025' is NOT modelled 2018 age; 2025 age must never be directly subtracted by seven years without independent validation",
        "SIS site index differs from realized growth (bonitet); product vintage and reference species must be verified",
        "SGD2_VOL contains total stock volume only; it is not separate pine/spruce volumes",
        "2015 pine/spruce/deciduous model and 2018 SGD2 volume have different model sources",
        "A GDAL /vsicurl read may fail if servers reject HTTP range requests; failure is not proof the raster is invalid",
        "This report proves source-level accessibility/metadata, not pixel comparability, species validity or measured tree growth"]
    }
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("SOURCE_METADATA_AUDIT",json.dumps({
       "verified":succeeded,"attempted":len(sources),
       "by_source":{k:v["remote_raster_metadata_status"] for k,v in sources.items()}},
       ensure_ascii=False))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    run(a.output)
if __name__=="__main__":main()
