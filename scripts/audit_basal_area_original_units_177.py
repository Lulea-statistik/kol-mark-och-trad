#!/usr/bin/env python3
"""Audit original SKS basal-area product headers/sidecars for physical units.

An unlabelled raw raster value is never silently treated as m2/ha. Even
explicit unit tags are evidence requiring review, not proof of methods'
inter-round comparability. No biological growth is estimated.
"""
from __future__ import annotations

import argparse,json,re,zipfile
from pathlib import Path
import rasterio
from audit_basal_area_norrbotten_raster_headers import FEEDS,FILENAMES,official_url
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs

TEXT_SUFFIXES=(".xml",".txt",".json",".md",".csv",".aux",".prj",".tfw")
TEXT_LIMIT=128*1024
MATCH=re.compile(r"(m(?:²|2|\^2)\s*/\s*ha|m(?:²|2|\^2)\s+per\s+ha|grundyta|basal.area|scale|offset|enhet|unit)",re.I)

def audit():
    out={
      "status":"REAL_SKS_BASAL_AREA_UNIT_PROVENANCE_AUDIT",
      "omdrev_directly_comparable_verified":False,
      "historical_growth_rate_estimated":False,
      "stock_2003_2010_reconstructed":False,
      "sources":{}}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
       CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
       GDAL_HTTP_MAX_RETRY="2",GDAL_HTTP_TIMEOUT="45"):
      for key in ("omdrev1","omdrev2"):
        url=official_url(FEEDS[key],FILENAMES[key])
        remote=HTTPRangeFile(url)
        with zipfile.ZipFile(remote) as archive:
          members=[z for z in archive.infolist() if not z.is_dir()]
          tif=[m for m in members if m.filename.lower().endswith((".tif",".tiff"))]
          if len(tif)!=1:raise ValueError(f"{key}: expected one actual GeoTIFF")
          sidecars=[]
          for member in members:
            if member==tif[0]:continue
            base=member.filename
            info={"name":base,"size_bytes":member.file_size,"kind":"uninspected"}
            if base.lower().endswith(TEXT_SUFFIXES) and member.file_size<=TEXT_LIMIT:
              raw=archive.read(member)
              decoded=raw.decode("utf-8-sig",errors="replace")
              matches=[line.strip()[:300] for line in decoded.splitlines()
                       if MATCH.search(line)]
              info["kind"]="source_text_sidecar"
              info["relevant_source_lines"]=matches[:30]
              info["readable_bytes"]=len(raw)
            sidecars.append(info)
        path="/vsizip//vsicurl/"+url+"/"+tif[0].filename
        with rasterio.open(path) as src:
          if not matches_expected_crs(src.crs,3006) or src.count!=1:
            raise ValueError(f"{key}: wrong source CRS or bands")
          bandunit=src.units[0] if src.units else None
          bandtags={k:str(v) for k,v in src.tags(1).items()}
          ds_tags={k:str(v) for k,v in src.tags().items()}
          meaningful=bool(bandunit and bandunit.strip())
          tagwords=[f"{k}={v}" for k,v in {**ds_tags,**bandtags}.items()
                    if MATCH.search(str(k)+" "+v)]
          raw_scale=float(src.scales[0])
          raw_offset=float(src.offsets[0])
          out["sources"][key]={
            "official_zip_filename":FILENAMES[key],
            "archive_member_names":[m.filename for m in members],
            "epsg3006_verified":True,
            "pixel_size_m":list(map(float,src.res)),
            "raster_dtype":src.dtypes[0],
            "raster_nodata":float(src.nodata) if src.nodata is not None else None,
            "numeric_scale_metadata":raw_scale,
            "numeric_offset_metadata":raw_offset,
            "band_unit_tag":bandunit,
            "raster_unit_metadata_present":meaningful or bool(tagwords),
            "raster_matching_unit_and_scale_tags":tagwords[:30],
            "sidecars":sidecars,
            "physical_units_certified_from_product_definition":False,
            "metadata_does_not_establish_temporal_model_comparability":True,
            "no_silent_m2ha_inference":True,
          }
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    o=audit()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("BASAL_AREA_ORIGINAL_UNITS_QA",json.dumps({
      name:{"source_pixel_m":v["pixel_size_m"],
            "scale":v["numeric_scale_metadata"],
            "offset":v["numeric_offset_metadata"],
            "unit_tag":v["band_unit_tag"],
            "matching_tags":v["raster_matching_unit_and_scale_tags"],
            "sidecars":v["sidecars"],
            "unit_documentation_not_certified":not v["physical_units_certified_from_product_definition"]}
      for name,v in o["sources"].items()},ensure_ascii=False))
if __name__=="__main__":main()
