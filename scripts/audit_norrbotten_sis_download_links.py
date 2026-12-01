#!/usr/bin/env python3
"""Identify Norrbotten SIS ZIP download links from official ATOM feeds.

This does not download licensed raster content, infer a historical site index,
or calculate carbon. Exact remote ZIP URLs are reported, not redistributed.
"""
from __future__ import annotations
import argparse,datetime,json,urllib.request,urllib.error,xml.etree.ElementTree as ET
from pathlib import Path
FEEDS={
 "pine":"https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISTall.xml",
 "spruce":"https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISGran.xml"}
EXPECTED={"pine":"sks_SISTall25.zip","spruce":"sks_SISGran25.zip"}

def get_feed(url):
    req=urllib.request.Request(url,headers={"User-Agent":"ResearchMetadataQA/1.0"})
    with urllib.request.urlopen(req,timeout=35) as response:
        return response.read(4000000)

def extract_links(xml):
    root=ET.fromstring(xml)
    out=[]
    for elem in root.iter():
        if elem.tag.rsplit("}",1)[-1]=="link":
            href=elem.attrib.get("href","")
            if href:out.append({"href":href,"type":elem.attrib.get("type",""),
                                "title":elem.attrib.get("title","")})
    return out

def probe(url):
    try:
        # HEAD does not transfer full raster data. Some download servers may not support it.
        req=urllib.request.Request(url,method="HEAD",headers={"User-Agent":"ResearchMetadataQA/1.0"})
        with urllib.request.urlopen(req,timeout=35) as response:
            return {"status":"HEAD_REACHABLE_NOT_ZIP_RASTER_VERIFIED",
                    "http_code":response.status,
                    "content_type":response.headers.get("Content-Type"),
                    "content_length":response.headers.get("Content-Length")}
    except Exception as e:
        return {"status":"HEAD_UNSUPPORTED_OR_DOWNLOAD_ACCESS_FAILURE","error":str(e)[:500]}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    result={"status":"OFFICIAL_SIS_NORRBOTTEN_LINK_QA_NOT_RASTER_VALIDATION",
            "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "official_catalog_crs_advertised":"EPSG:3006",
            "raster_crs_verified":False,"raster_unit_verified":False,
            "source_observation_year_verified":False,
            "site_index_used_for_historical_model":False,
            "redistribution_permitted_assumed":False,
            "old_2010_biomass_used":False,"historical_stock_estimated":False,
            "datasets":{}}
    for species,feed in FEEDS.items():
        rec={"feed":feed,"expected_zip":EXPECTED[species],"status":"UNVERIFIED"}
        try:
            links=extract_links(get_feed(feed))
            matches=[x for x in links if x["href"].split("?")[0].rstrip("/").lower().endswith(EXPECTED[species].lower())]
            rec["feed_links"]=len(links)
            rec["matching_norrbotten_links"]=len(matches)
            if len(matches)==1:
                rec["status"]="NORRBOTTEN_DOWNLOAD_LINK_IDENTIFIED_NOT_RASTER_VERIFIED"
                rec["download_url"]=matches[0]["href"]
                rec["head_probe"]=probe(matches[0]["href"])
            else:
                rec["status"]="MISSING_OR_AMBIGUOUS_NORRBOTTEN_LINK"
        except Exception as e:
            rec["status"]="ATOM_ACCESS_OR_PARSE_FAILURE"
            rec["error"]=str(e)[:500]
        result["datasets"][species]=rec
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SIS_NORRBOTTEN_LINK_QA",json.dumps({k:{"status":v["status"],
           "head_status":v.get("head_probe",{}).get("status")}
           for k,v in result["datasets"].items()}))
if __name__=="__main__":main()
