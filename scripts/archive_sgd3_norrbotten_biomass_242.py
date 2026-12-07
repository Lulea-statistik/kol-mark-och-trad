#!/usr/bin/env python3
"""Archive a municipality-clipped COPY of official Norrbotten SGD Omdrev 3 biomass
using the separate public Atom ZIP download feed, not the authorized ImageServer.

No silent older revolution fallback. Does not assert any particular scan year.
"""
from __future__ import annotations
import argparse,hashlib,json,math,urllib.parse,urllib.request,zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np,rasterio
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import Window,from_bounds,transform as window_transform
from shapely.geometry import shape,mapping
from shapely.ops import transform as transform_shape
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs

FEED="https://geodpags.skogsstyrelsen.se/geodataport/feeds/SGDBiomassa_omdrev3.xml"
ZIP_NAME="sks_Biomassa_omdrev3_25.zip"
STEM="lulea_biomass_sgd3_omdrev3"
ROOT=Path(__file__).resolve().parents[1]
LIMIT=1_900_000_000

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def resolve():
    req=urllib.request.Request(FEED,headers={"User-Agent":"Lulea-statistik-SGD3-archive/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response:
        root=ET.fromstring(response.read(5_000_000))
    matches=[]
    for item in root.iter():
        if item.tag.rsplit("}",1)[-1]!="link":continue
        u=urllib.parse.urljoin(FEED,item.attrib.get("href",""))
        parts=urllib.parse.urlsplit(u)
        if parts.scheme=="https" and parts.hostname and parts.hostname.endswith(".skogsstyrelsen.se") and parts.path.lower().endswith("/"+ZIP_NAME.lower()):
            matches.append(u)
    matches=list(dict.fromkeys(matches))
    if len(matches)!=1:raise ValueError(f"Expected exactly one official Norrbotten Omdrev 3 ZIP URL: found {len(matches)}")
    return matches[0]

def raster_source(url):
    with zipfile.ZipFile(HTTPRangeFile(url)) as arc:
        files=[x.filename for x in arc.infolist() if not x.is_dir() and x.filename.lower().endswith((".tif",".tiff"))]
    if len(files)!=1:raise ValueError("Expected exactly one official Norrbotten SGD3 biomass raster; no alternative sources accepted")
    member=files[0]
    if member.startswith("/") or ".." in member.split("/") or "\\" in member:
        raise ValueError("Unsafe ZIP member")
    return member

def archive(out,preflight_only=False):
    url=resolve()
    member=raster_source(url)
    boundary_file=ROOT/"docs/data/lulea_boundary.geojson"
    doc=json.loads(boundary_file.read_text(encoding="utf-8"))
    if doc.get("type")!="FeatureCollection" or len(doc.get("features",[]))!=1:
        raise ValueError("Unknown study area, expected single EPSG4326 geometry")
    boundary=shape(doc["features"][0]["geometry"])
    if boundary.is_empty or not boundary.is_valid or not (10<boundary.bounds[0]<35 and 60<boundary.bounds[1]<72):
        raise ValueError("Unexpected source boundary geometry or EPSG")
    gdal_url="/vsizip//vsicurl/"+url+"/"+member
    out.mkdir(parents=True,exist_ok=True)
    file=out/(STEM+"_source_crs_clip.tif")
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
        GDAL_HTTP_MAX_RETRY="2",GDAL_HTTP_TIMEOUT="45",GDAL_CACHEMAX=64):
        with rasterio.open(gdal_url) as source:
            if source.count!=1 or not matches_expected_crs(source.crs,3006):
                raise ValueError("Official Omdrev3 ZIP must contain a single-band EPSG3006 GeoTIFF")
            if source.nodata is None or any(abs(abs(r)-10)>1 for r in source.res):
                raise ValueError("Unexpected native resolution or NoData; review before archiving")
            if source.scales[0]!=1 or source.offsets[0]!=0:
                raise ValueError("Undocumented native scaling; no raw-value archive allowed")
            bb=transform_shape(Transformer.from_crs(4326,source.crs,always_xy=True).transform,boundary)
            if not bb.is_valid or bb.is_empty:raise ValueError("Transformed boundary invalid")
            window=from_bounds(*bb.bounds,transform=source.transform).round_offsets().round_lengths()
            try:window=window.intersection(Window(0,0,source.width,source.height))
            except rasterio.errors.WindowError:raise ValueError("No Lulea intersection in official SGD3 archive")
            w,h=int(window.width),int(window.height)
            if w*h>150_000_000:raise ValueError("Abnormal municipality clip size")
            sample={"source_atom":FEED,"archive_url":url,"archive_member":member,
                    "source_crs":str(source.crs),"source_native_resolution_m":list(map(float,source.res)),
                    "source_nodata":float(source.nodata),
                    "source_band_count":source.count,"source_tags":dict(source.tags()),
                    "source_band_tags":source.tags(1),"source_band_description":source.descriptions[0],
                    "source_units":source.units[0],
                    "study_boundary_crs":"EPSG:4326",
                    "study_boundary_sha256":sha(boundary_file),
                    "clip_is_from_official_omdrev3_zip_not_mixed_mosaic":True,
                    "pixel_acquisition_year_verified":False,
                    "source_is_modelled_not_independent_field_measurement":True,
                    "biomass_component_equivalence_with_2015_and_SGD2_verified":False,
                    "not_validated_as_2025_observation":True,
                    "backward_forward_growth_calibrated":False}
            if preflight_only:
                sample.update({"status":"ORIGINAL_SGD3_ZIP_AND_NATIVE_HEADER_VERIFIED_NO_PIXELS",
                               "valid_pixels":None,"clip_written":False})
                return sample
            tf=window_transform(window,source.transform)
            profile=source.profile.copy()
            profile.update(driver="GTiff",width=w,height=h,count=1,dtype="float32",
                           nodata=-9999.,compress="deflate",tiled=True,blockxsize=256,blockysize=256,
                           transform=tf)
            valid_cells=0
            positive=0
            zero=0
            with rasterio.open(file,"w",**profile) as dst:
                for r in range(0,h,256):
                    for c in range(0,w,256):
                        small=Window(c,r,min(256,w-c),min(256,h-r))
                        src_win=Window(int(window.col_off)+c,int(window.row_off)+r,small.width,small.height)
                        a=np.ma.asarray(source.read(1,window=src_win,masked=True),dtype="float32").filled(-9999.)
                        mask=geometry_mask([mapping(bb)],out_shape=a.shape,
                            transform=window_transform(small,tf),invert=True,all_touched=False)
                        a[~mask]=-9999.
                        good=(a!=-9999.)&np.isfinite(a)&(a>=0)
                        a[~good]=-9999.
                        valid_cells+=int(good.sum())
                        positive+=int((good&(a>0)).sum())
                        zero+=int((good&(a==0)).sum())
                        dst.write(a,1,window=small)
            if valid_cells==0:
                file.unlink(missing_ok=True)
                raise ValueError("No valid Omdrev3 biomass inside Lulea study boundary; never archive empty fallback")
            if file.stat().st_size>=LIMIT:
                file.unlink(missing_ok=True)
                raise ValueError("Release asset too large; cannot upload unverified giant raster")
            sample.update({"status":"REAL_OFFICIAL_SGD3_OMDREV3_LULEA_SOURCE_CRS_RASTER_ARCHIVED",
                "clip_written":True,"valid_pixels":valid_cells,"positive_pixels":positive,
                "zero_pixels":zero,"clip_dimensions":[w,h],"asset_filename":file.name,
                "asset_size_bytes":file.stat().st_size,"asset_sha256":sha(file)})
    provenance=out/(STEM+"_provenance.json")
    provenance.write_text(json.dumps(sample,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    (out/(STEM+"_SHA256SUMS.txt")).write_text(
        f"{sha(file)}  {file.name}\n{sha(provenance)}  {provenance.name}\n",encoding="utf-8")
    return sample

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("release-assets"))
    p.add_argument("--preflight-only",action="store_true")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    try:
        report=archive(args.out,preflight_only=args.preflight_only)
    except Exception as e:
        report={"status":"SGD3_OFFICIAL_ATOM_SOURCE_OR_RASTER_NOT_YET_ACCESSIBLE_OR_VALID",
                "source_atom":FEED,"error":str(e)[:800],"archive_completed":False,
                "release_uploaded":False,"actual_SGD3_Lulea_coverage_not_verified":True}
        (args.out/(STEM+"_source_failure.json")).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
        raise
    (args.out/(STEM+"_source_preflight.json")).write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SOURCE_ARCHIVE_STATUS",json.dumps({k:report.get(k) for k in ("status","valid_pixels","asset_filename")}),flush=True)
if __name__=="__main__":main()
