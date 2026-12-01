#!/usr/bin/env python3
"""Check Norrbotten basal-area ZIP structure and GeoTIFF headers, not pixels.

Uses official Atom links; reads ZIP directory through bounded HTTP ranges,
then attempts GDAL remote GeoTIFF metadata. Never estimates historical stocks.
"""
from __future__ import annotations
import argparse,datetime,json,urllib.parse,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
import zipfile
import rasterio
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs

FEEDS={
    "omdrev1":"https://geodpags.skogsstyrelsen.se/geodataport/feeds/SGDGrundyta_omdrev1.xml",
    "omdrev2":"https://geodpags.skogsstyrelsen.se/geodataport/feeds/SGDGrundyta_omdrev2.xml"}
FILENAMES={
    "omdrev1":"sks_Grundyta_omdrev1_25.zip",
    "omdrev2":"sks_Grundyta_omdrev2_25.zip"}

def official_url(feed,filename):
    request=urllib.request.Request(feed,headers={"User-Agent":"Research-basal-area-source-QA/1.0"})
    with urllib.request.urlopen(request,timeout=40) as response:
        root=ET.fromstring(response.read(3_000_000))
    matches=[]
    for item in root.iter():
        if item.tag.rsplit("}",1)[-1]!="link":continue
        url=item.attrib.get("href","")
        if urllib.parse.urlsplit(url).path.lower().endswith("/"+filename.lower()):
            matches.append(url)
    matches=list(dict.fromkeys(matches))
    if len(matches)!=1:
        raise ValueError(f"Expected exactly one official URL for {filename}, got {len(matches)}")
    return matches[0]

def raster_headers(archive_url,member):
    uri="/vsizip//vsicurl/"+archive_url+"/"+member
    with rasterio.open(uri) as ds:
        crs_ok=matches_expected_crs(ds.crs,3006)
        result={"crs_wkt":ds.crs.to_wkt() if ds.crs else None,
            "reported_epsg":ds.crs.to_epsg() if ds.crs else None,
            "epsg3006_verified":crs_ok,
            "width":ds.width,"height":ds.height,
            "pixel_size_m":[float(x) for x in ds.res],
            "bands":ds.count,"dtypes":list(ds.dtypes),
            "nodatavals":[float(x) if x is not None else None for x in ds.nodatavals],
            "scales":[float(x) for x in ds.scales],
            "offsets":[float(x) for x in ds.offsets],
            "units":[str(x) for x in ds.units],
            "descriptions":list(ds.descriptions),
            "bounds":list(map(float,ds.bounds)),
            "tags":{str(k):str(v) for k,v in ds.tags().items()}}
        if not crs_ok:raise ValueError("Source raster CRS is not EPSG:3006")
        if ds.count<1:raise ValueError("Raster has no bands")
        return result

def audit():
    out={"status":"REAL_NORRBOTTEN_BASAL_AREA_ZIP_AND_GIS_HEADER_AUDIT",
        "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "basal_area_physical_units_verified":False,
        "lulea_acquisition_year_verified":False,
        "raster_pixels_read":False,"2010_historical_stock_estimated":False,
        "2003_historical_stock_estimated":False,
        "datasets":{}}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
        GDAL_HTTP_MAX_RETRY="2",GDAL_HTTP_TIMEOUT="35",GDAL_CACHEMAX=64):
        for key,feed in FEEDS.items():
            item={"status":"UNVERIFIED","filename":FILENAMES[key]}
            try:
                url=official_url(feed,FILENAMES[key])
                item["download_url"]=url
                ranged=HTTPRangeFile(url)
                with zipfile.ZipFile(ranged) as z:
                    candidates=[i.filename for i in z.infolist()
                                if not i.is_dir() and i.filename.lower().endswith((".tif",".tiff"))]
                    item["file_count"]=sum(not i.is_dir() for i in z.infolist())
                    item["all_members"]=[i.filename for i in z.infolist() if not i.is_dir()][:40]
                item["zip_structure_verified"]=True
                item["zip_remote_size_bytes"]=ranged.length
                item["zip_directory_bytes_downloaded"]=ranged.bytes_read
                item["geotiff_candidates"]=candidates
                if not candidates:raise ValueError("No GeoTIFF members in official archive")
                if len(candidates)>12:raise ValueError("Too many TIFFs for a bounded metadata audit")
                item["raster_headers"]=[]
                for name in candidates:
                    if name.startswith("/") or ".." in name.split("/"):
                        raise ValueError("Unsafe ZIP member path")
                    try:
                        header=raster_headers(url,name)
                        item["raster_headers"].append({"member":name,"status":"GIS_HEADER_VERIFIED",
                                                      "header":header})
                    except Exception as e:
                        item["raster_headers"].append({"member":name,"status":"GIS_HEADER_FAILED",
                                                      "error":str(e)[:500]})
                item["verified_rasters"]=sum(
                    x["status"]=="GIS_HEADER_VERIFIED" for x in item["raster_headers"])
                item["status"]=("GIS_HEADERS_VERIFIED_NOT_PHYSICAL_UNITS_OR_DATES"
                                if item["verified_rasters"]==len(candidates)
                                else "SOME_GIS_HEADERS_FAILED")
            except Exception as e:
                item["status"]="ZIP_OR_SOURCE_ACCESS_FAILURE"
                item["error"]=str(e)[:500]
            out["datasets"][key]=item
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    o=audit()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("BASAL_AREA_GIS_AUDIT",json.dumps({k:{"status":v["status"],
        "raster_count":v.get("verified_rasters",0),
        "file_count":v.get("file_count")}
        for k,v in o["datasets"].items()}))
if __name__=="__main__":main()
