#!/usr/bin/env python3
"""Audit official SKS basal-area and site-index service metadata, not pixel values.

No historical growth, age, carbon or biomass estimates are produced.
All fetched URLs are fixed official public endpoints; network errors stay visible.
"""
from __future__ import annotations
import argparse,datetime,json,urllib.parse,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path

IMAGE="https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer"
FEEDS={
 "SIS_gran":"https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISGran.xml",
 "SIS_tall":"https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISTall.xml"}
def read(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Lulea-forest-research-metadata-audit/1.0"})
    with urllib.request.urlopen(req,timeout=35) as resp:
        return resp.read(4_000_000)
def fetch_json(url):
    return json.loads(read(url).decode("utf-8-sig"))
def audit():
    report={"status":"SKS_OFFICIAL_SOURCE_METADATA_AUDIT_NOT_HISTORICAL_GROWTH",
            "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "official_endpoint":IMAGE,"sources":{},
            "basal_area_units_verified":False,
            "basal_area_source_date_verified":False,
            "sis_physical_units_verified":False,
            "site_index_2010_observation_claimed":False,
            "historical_2003_2010_growth_computed":False,
            "old_biomass_2010_used":False,
            "age_2025_backdated":False}
    try:
        meta=fetch_json(IMAGE+"?f=pjson")
        if "error" in meta:raise ValueError(str(meta["error"]))
        bands=meta.get("bandCount",None)
        names=[str(x.get("name","")) for x in meta.get("rasterFunctionInfos",[]) if isinstance(x,dict)]
        report["sources"]["image_server"]={
          "status":"REACHABLE_METADATA_NOT_BAND_SEMANTICS_VERIFIED",
          "bandCount":bands,"raster_functions":names[:100],
          "spatialReference":meta.get("spatialReference"),
          "pixelSizeX":meta.get("pixelSizeX"),"pixelSizeY":meta.get("pixelSizeY")}
    except Exception as e:
        report["sources"]["image_server"]={"status":"ACCESS_OR_METADATA_FAILURE","error":str(e)[:400]}
    # Query item IDs for each acquisition; ObjectIDs can change with updates.
    for year in (1,2):
        query=IMAGE+"/query?"+urllib.parse.urlencode({
          "where":f"Omdrev={year}","returnGeometry":"false",
          "returnIdsOnly":"true","f":"json"})
        try:
            response=fetch_json(query)
            if "error" in response:raise ValueError(str(response["error"]))
            ids=response.get("objectIds")
            if not isinstance(ids,list) or not ids:raise ValueError("No omdrev item IDs")
            report["sources"][f"omdrev_{year}_ids"]={"status":"VERIFIED_IDS_ONLY",
                "ids":ids[:30],"count":len(ids)}
        except Exception as e:
            report["sources"][f"omdrev_{year}_ids"]={
                "status":"ACCESS_OR_METADATA_FAILURE","error":str(e)[:400]}
    for name,url in FEEDS.items():
        try:
            root=ET.fromstring(read(url))
            links=[]
            for e in root.iter():
                if e.tag.rsplit("}",1)[-1]=="link":
                    href=e.attrib.get("href","")
                    if href:links.append({"href":href,"type":e.attrib.get("type",""),
                                          "title":e.attrib.get("title","")})
            report["sources"][name]={"status":"ATOM_REACHABLE_LINKS_UNVALIDATED",
                                     "source_url":url,"link_count":len(links),
                                     "links":links[:80]}
        except Exception as e:
            report["sources"][name]={"status":"ACCESS_OR_METADATA_FAILURE",
                                    "source_url":url,"error":str(e)[:400]}
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=audit()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SOURCE_AUDIT_SUMMARY",json.dumps({k:v["status"] for k,v in result["sources"].items()}))
if __name__=="__main__":main()
