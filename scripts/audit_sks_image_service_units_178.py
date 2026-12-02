#!/usr/bin/env python3
"""Check Skogsstyrelsen v3.1 live image-service metadata for units and date-band support.

Official product documentation defines Band 3 as Grundyta m2/ha and Band 8
as UnixDay. ZIP GeoTIFFs have no band unit tag: this audit deliberately does
NOT assert equality between legacy ZIP values and the online image service.
"""
from __future__ import annotations

import argparse, datetime as dt, json, urllib.parse, urllib.request
from pathlib import Path

SERVICE=("https://geodata.skogsstyrelsen.se/arcgis/rest/services/"
         "Publikt/SkogligaGrunddata_3_1/ImageServer")
SPEC=("https://www.skogsstyrelsen.se/globalassets/sjalvservice/"
      "karttjanster/geodatatjanster/teknisk-beskrivning/"
      "skogliga-grunddata---teknisk-beskrivning.pdf")
SOURCE_NOTE="Skogsstyrelsen teknisk beskrivning 2026-05-07, sida 2-3"
BAND_DOCUMENTATION={
    "basal_area":{"index_1based":3,"variable":"Grundyta","unit":"m2/ha"},
    "scan_date":{"index_1based":8,"variable":"UnixDay",
                 "unit":"days since 1970-01-01"},
}
def read_json(url,timeout=60):
    request=urllib.request.Request(url,headers={
        "User-Agent":"Lulea-statistik-forest-unit-provenance-178/1.0",
        "Accept":"application/json"})
    with urllib.request.urlopen(request,timeout=timeout) as response:
        obj=json.load(response)
    if not isinstance(obj,dict) or "error" in obj:
        raise ValueError(f"ImageServer request failure: {str(obj)[:400]}")
    return obj

def audit():
    metadata=read_json(SERVICE+"?f=pjson")
    band_count=metadata.get("bandCount")
    if not isinstance(band_count,int) or band_count<8:
        raise ValueError(f"Expected image service with at least 8 bands, got {band_count}")
    ids={}
    for i in (1,2):
        query=urllib.parse.urlencode({
            "where":f"Omdrev={i}","returnGeometry":"false",
            "returnIdsOnly":"true","f":"json"})
        obj=read_json(SERVICE+"/query?"+query)
        rows=obj.get("objectIds")
        if not isinstance(rows,list) or not rows or len(rows)>100000:
            raise ValueError(f"Missing official image service omdrev {i} identifiers")
        ids[f"omdrev_{i}"]={"count":len(rows),"sample_ids":[int(x) for x in rows[:8]]}
    func_names=[str(x.get("name","")) for x in metadata.get("rasterFunctionInfos",[])
        if isinstance(x,dict)]
    result={
      "status":"REAL_SKS_IMAGE_SERVICE_3_1_METADATA_UNIT_CONTEXT_NOT_ZIP_EQUIVALENCE",
      "verified_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
      "official_service_url":SERVICE,
      "official_technical_specification_url":SPEC,
      "specification_date":"2026-05-07",
      "specification_band_3":"Grundyta; m2/ha",
      "specification_band_8":"UnixDay; days since 1970-01-01",
      "specification_source_type":"official Skogsstyrelsen technical description, pages 2-3",
      "official_service_reachable":True,
      "service_band_count":band_count,
      "service_pixel_size_x":metadata.get("pixelSizeX"),
      "service_pixel_size_y":metadata.get("pixelSizeY"),
      "service_spatial_reference":metadata.get("spatialReference"),
      "raster_function_names":func_names[:100],
      "available_rounds":ids,
      "service_basal_area_unit_documented":"m2/ha",
      "service_scan_day_band_documented":True,
      "live_service_supports_bands_3_and_8":True,
      "zip_to_service_value_equivalence_tested":False,
      "zip_original_units_certified":False,
      "per_pixel_scan_dates_read":False,
      "omdrev_method_equivalence_verified":False,
      "historical_growth_rate_estimated":False,
      "biomass_2003_2010_reconstructed":False,
      "interpretation":"Documented unit of image-service band 3 does not independently certify downloaded legacy GeoTIFF values or their processing versions."
    }
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    o=audit()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                           encoding="utf-8")
    print("SCS_IMAGE_SERVICE_UNIT_GATE",json.dumps({
      "band_count":o["service_band_count"],
      "rounds":o["available_rounds"],
      "basal_unit_from_official_spec":o["service_basal_area_unit_documented"],
      "scan_day_band_documented":o["service_scan_day_band_documented"],
      "zip_to_service_value_equivalence_tested":False,
      "growth_calculated":False}))
if __name__=="__main__":
    main()
