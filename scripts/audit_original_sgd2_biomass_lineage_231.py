#!/usr/bin/env python3
"""PR231: official original SLU SGD2_BIO raster provenance and SKS scan tile join readiness.

Reads actual remote original headers without using inaccessible SKS ImageServer.
Metadata polygon dates are NOT attributed to original biomass raster pixels.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,math,urllib.error,urllib.parse,urllib.request
from pathlib import Path
import rasterio
from fetch_and_compare_biomass_native import matches_expected_crs

BASE="https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/"
SOURCES={
 "original_sgd2_biomass":("SGD2_BIO.tif",10.0),
 "original_sgd2_volume":("SGD2_VOL.tif",10.0),
 "original_sgd2_height":("SGD2_HGV.tif",10.0),
}
EXPECTED_METADATA="https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0"

def original_header(name,filename,res):
    result={"source_url":BASE+filename,"native_crs_verified":False,
            "remote_status":"NOT_CHECKED","observation_date_per_pixel_verified":False,
            "is_same_version_as_live_3_1_imageserver_verified":False}
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
             CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
             GDAL_HTTP_MAX_RETRY="1",GDAL_HTTP_TIMEOUT="20"):
            with rasterio.open("/vsicurl/"+BASE+filename) as src:
                epsg=matches_expected_crs(src.crs,3006)
                resolution=all(math.isclose(float(v),res,abs_tol=0.1) for v in src.res)
                result["actual_header"]={
                    "crs_verified_EPSG3006":epsg,
                    "resolution_verified":resolution,
                    "native_resolution_m":list(map(float,src.res)),
                    "band_count":src.count,"nodata_present":src.nodata is not None,
                    "native_cell_bounds":list(map(float,src.bounds)),
                    "native_dimensions":[src.width,src.height],
                    "band_descriptions":list(src.descriptions),
                    "band_unit_tags":[str(v) for v in src.units],
                    "scale":list(map(float,src.scales)),
                    "offset":list(map(float,src.offsets)),
                    "tiff_main_tags":{k:str(v)[:200] for k,v in src.tags().items()},
                    "tiff_band1_tags":{k:str(v)[:200] for k,v in src.tags(1).items()}
                }
                result["native_crs_verified"]=bool(epsg)
                result["remote_status"]="VERIFIED_ONE_BAND_ORIGINAL_GRID" if (
                    epsg and resolution and src.count==1 and src.nodata is not None) else "HEADER_SEMANTICS_NOT_EXPECTED"
    except Exception as e:
        error=str(e).lower()
        if "403" in error:kind="HTTP_403"
        elif "404" in error:kind="HTTP_404"
        elif "401" in error:kind="HTTP_401"
        elif "timeout" in error:kind="TIMEOUT"
        else:kind=type(e).__name__
        result["remote_status"]="HEADER_UNAVAILABLE"
        result["access_error_category"]=kind
    return result

def analyze(metadata,harvest_time,originals):
    if metadata.get("source")!=EXPECTED_METADATA:raise ValueError("Wrong official SGD2 scan-vector source")
    if metadata.get("omdrev")!=2 or metadata.get("boundary_crs")!="EPSG:4326":
        raise ValueError("Source scan metadata CRS/survey not verified")
    records=metadata.get("records",[])
    if not records or len(records)!=metadata.get("record_count"):
        raise ValueError("Incomplete source scan-date feature record list")
    observed=collections.Counter()
    bad=0
    for row in records:
        try:
            d=dt.date.fromisoformat(str(row["date"])[:10])
        except (ValueError,TypeError):
            bad+=1;continue
        observed[str(d.year)]+=1
    if sum(observed.values())+bad!=len(records):
        raise ValueError("Scan date count partition failed")
    if {str(k):v for k,v in (metadata.get("year_counts") or {}).items()}!=dict(observed):
        raise ValueError("Source scan metadata dates do not reconcile")
    if "real_SKS_Avvdatum_versus_2_5km_scan_date" not in harvest_time:
        raise ValueError("Missing audited harvest-vs-scan metadata provenance")
    if not harvest_time["real_SKS_Avvdatum_versus_2_5km_scan_date"] or harvest_time[
            "true_SGD2_biomass_raster_acquisition_day_verified"]:
        raise ValueError("Cannot promote metadata tile to original biomass pixel date")
    scan_source=metadata["source"]
    is_original_accessible=originals["original_sgd2_biomass"]["remote_status"]=="VERIFIED_ONE_BAND_ORIGINAL_GRID"
    bio_header=originals["original_sgd2_biomass"].get("actual_header",{})
    original_band8_exists=is_original_accessible and bio_header.get("band_count",0)>=8
    return {
      "status":"REAL_ORIGINAL_SLU_SGD2_RASTER_HEADER_AND_SKS_VECTOR_DATES_NO_PIXEL_LINEAGE_PROOF",
      "analysis_crs":"EPSG:3006","original_raster_native_crs_expected":"EPSG:3006",
      "working_metadata_crs":"EPSG:4326",
      "SGD2_originals":originals,
      "official_metadata_source":scan_source,
      "official_2_5km_scanning_index_record_count":len(records),
      "scan_record_year_counts":dict(sorted(observed.items())),
      "invalid_scan_date_records":bad,
      "all_observed_scan_records_nominally_2018":bool(set(observed)=={"2018"} and bad==0),
      "date_tiles_are_source_coverage_not_per_pixel_biomass_observation":True,
      "original_SLU_SGD2_BIO_geotiff_single_band_verified":bool(is_original_accessible and bio_header.get("band_count")==1),
      "original_SLU_SGD2_BIO_contains_unixday_band":bool(original_band8_exists),
      "kssk_2_5km_scan_tiles_to_exact_SLU_BIO_pixel_provenance_verified":False,
      "the_live_SGD3_1_image_server_same_product_version_verified":False,
      "SGD2_BIO_biomass_product_2018_date_is_exact_for_each_pixel":False,
      "verified_postharvest_biomass_density_tTS_per_ha":False,
      "mean_biomass_on_harvest_sites_from_PR227_not_reinterpreted_as_postharvest":True,
      "new_backcast_model_2003_2018_created":False,
      "next_evidence":"Producer lineage documentation or original model-input tile identifiers matching official Omdrev2 scan metadata dates before adopting post-harvest density."
    }

def synthetic_test():
    sample={"source":EXPECTED_METADATA,"omdrev":2,"boundary_crs":"EPSG:4326",
            "record_count":2,"year_counts":{"2018":2},
            "records":[{"date":"2018-06-11"},{"date":"2018-07-12"}]}
    product={"original_sgd2_biomass":{"remote_status":"VERIFIED_ONE_BAND_ORIGINAL_GRID",
         "actual_header":{"band_count":1}}}
    o=analyze(sample,{"real_SKS_Avvdatum_versus_2_5km_scan_date":True,
         "true_SGD2_biomass_raster_acquisition_day_verified":False},product)
    assert o["scan_record_year_counts"]=={"2018":2}
    assert o["original_SLU_SGD2_BIO_contains_unixday_band"] is False
    assert o["kssk_2_5km_scan_tiles_to_exact_SLU_BIO_pixel_provenance_verified"] is False
    print("PASS_SYNTHETIC_231_SOURCE_TILE_VS_PIXEL_PROVENANCE_FENCE")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path)
    p.add_argument("--synthetic",action="store_true")
    p.add_argument("--metadata",type=Path,default=Path("docs/data/sgd2_lulea_scan_years.json"))
    p.add_argument("--harvest-timing",type=Path,default=Path("docs/data/biomass_harvest_scan_timing_198.json"))
    a=p.parse_args()
    if a.synthetic:
        synthetic_test();return
    if a.out is None:p.error("--out required")
    meta=json.loads(a.metadata.read_text(encoding="utf-8"))
    harvest=json.loads(a.harvest_timing.read_text(encoding="utf-8"))
    originals={k:original_header(k,*v) for k,v in SOURCES.items()}
    out=analyze(meta,harvest,originals)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_ORIGINAL_SGD2_PROVENANCE",{
        "scan_records":out["official_2_5km_scanning_index_record_count"],
        "years":out["scan_record_year_counts"],
        "header_status":{k:v["remote_status"] for k,v in originals.items()},
        "source_pixel_day_verified":False})
if __name__=="__main__":main()
