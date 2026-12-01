#!/usr/bin/env python3
"""Verify actual SIS GeoTIFF headers inside official Norrbotten ZIP via GDAL VSI.

This metadata-only audit does not read pixel arrays or calculate historical
biomass. The HTTP ZIP central directory is read with bounded ranges first.
"""
from __future__ import annotations
import argparse,datetime,json
from pathlib import Path
import rasterio
from fetch_and_compare_biomass_native import matches_expected_crs
from audit_sis_norrbotten_zip_structure import FEEDS,source_url,HTTPRangeFile
import zipfile

def audit_source(species,feed,filename):
    item={"species":species,"archive":filename,"status":"UNVERIFIED",
          "raster_header_verified":False,"physical_units_verified":False,
          "source_observation_year_verified":False,"historical_2003_2010_valid":False}
    try:
        url=source_url(feed,filename)
        with zipfile.ZipFile(HTTPRangeFile(url)) as archive:
            members=[i.filename for i in archive.infolist()
                     if not i.is_dir() and i.filename.lower().endswith((".tif",".tiff"))]
        item["tiff_members"]=members
        if len(members)!=1:
            raise ValueError(f"Expected exactly one GeoTIFF member, found {len(members)}")
        member=members[0]
        if member.startswith("/") or ".." in member.split("/"):
            raise ValueError("Unsafe member path")
        item["member"]=member
        # The source raster stays remote; GDAL requests ZIP ranges as necessary.
        vsi="/vsizip//vsicurl/"+url+"/"+member
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                          GDAL_HTTP_MAX_RETRY="2",GDAL_HTTP_TIMEOUT="35",
                          GDAL_CACHEMAX=64):
            with rasterio.open(vsi) as ds:
                crs_ok=matches_expected_crs(ds.crs,3006)
                item["raster_metadata"]={
                  "crs_wkt":ds.crs.to_wkt() if ds.crs else None,
                  "reported_epsg":ds.crs.to_epsg() if ds.crs else None,
                  "verified_epsg3006":crs_ok,
                  "pixel_size":[float(v) for v in ds.res],
                  "dimensions":[ds.width,ds.height],
                  "band_count":ds.count,
                  "band_dtypes":list(ds.dtypes),
                  "band_nodata":[float(v) if v is not None else None for v in ds.nodatavals],
                  "band_scales":[float(v) for v in ds.scales],
                  "band_offsets":[float(v) for v in ds.offsets],
                  "band_units":[str(v) for v in ds.units],
                  "band_descriptions":list(ds.descriptions),
                  "bounds":list(map(float,ds.bounds)),
                  "dataset_tags":{str(k):str(v) for k,v in ds.tags().items()}
                }
                if not crs_ok or ds.count!=1 or ds.nodata is None:
                    raise ValueError("Header failed required CRS, band count or NoData checks")
                item["status"]="GIS_HEADER_VERIFIED_NOT_PHYSICAL_UNITS_OR_OBSERVATION_YEAR"
                item["raster_header_verified"]=True
    except Exception as exc:
        item["status"]="GIS_HEADER_ACCESS_OR_VALIDATION_FAILURE"
        item["error"]=str(exc)[:700]
    return item

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    outputs={sp:audit_source(sp,*args_tuple) for sp,args_tuple in FEEDS.items()}
    report={
        "status":"REAL_SIS_NORRBOTTEN_GIS_HEADER_AUDIT",
        "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sources":outputs,
        "raster_pixels_read":False,"2025_age_used":False,
        "old_2010_biomass_used":False,"historical_2003_2010_stock_estimated":False,
        "gis_headers_verified":sum(v["raster_header_verified"] for v in outputs.values()),
        "limitations":["Header checks do not prove historical applicability or physical SI units",
          "No raster values, representativeness, or tree growth are calculated"]}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("SIS_GIS_HEADER_AUDIT",json.dumps({k:{"status":v["status"],
        "epsg":v.get("raster_metadata",{}).get("reported_epsg"),
        "pixel_size":v.get("raster_metadata",{}).get("pixel_size")}
        for k,v in outputs.items()}))
if __name__=="__main__":main()
