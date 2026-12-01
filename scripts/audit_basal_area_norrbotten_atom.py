#!/usr/bin/env python3
"""Verify Norrbotten basal-area links in two official Skogsstyrelsen Atom feeds.

Only public metadata and HEAD requests are used. No pixel values or
historical growth are inferred from existence of ZIP files.
"""
from __future__ import annotations
import argparse,datetime,json,urllib.parse,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path

BASE="https://geodpags.skogsstyrelsen.se/geodataport/feeds/"
FEEDS={"omdrev1":BASE+"SGDGrundyta_omdrev1.xml",
       "omdrev2":BASE+"SGDGrundyta_omdrev2.xml"}

def request(url,method="GET"):
    return urllib.request.urlopen(urllib.request.Request(url,method=method,
        headers={"User-Agent":"Forest-Research-MetadataAudit/1.0"}),timeout=40)

def parse_entries(data):
    root=ET.fromstring(data)
    entries=[]
    for entry in root.iter():
        if entry.tag.rsplit("}",1)[-1]!="entry":continue
        txt=" ".join(" ".join("".join(e.itertext()).split())
           for e in entry if e.tag.rsplit("}",1)[-1] in ("title","summary","content"))
        for e in entry:
            if e.tag.rsplit("}",1)[-1]=="link" and e.attrib.get("href"):
                entries.append({"text":txt,"href":e.attrib["href"],
                    "type":e.attrib.get("type","")})
    return entries

def county_link(entries):
    # Norrbotten is Swedish county code 25; require text AND filename match.
    options=[]
    for x in entries:
        name=urllib.parse.urlparse(x["href"]).path.split("/")[-1].lower()
        if ("norrbotten" in x["text"].lower() and name.endswith(("_25.zip","25.zip"))):
            options.append(x)
    return options

def audit():
    out={"status":"OFFICIAL_BASAL_AREA_ATOM_SOURCE_QA",
        "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "feed_source":"Skogsstyrelsen official download links",
        "actual_raster_crs_verified":False,
        "actual_raster_units_verified":False,
        "actual_acquisition_date_verified":False,
        "actual_raster_values_read":False,
        "historical_2003_2010_stock_estimated":False,
        "datasets":{}}
    for key,url in FEEDS.items():
        item={"atom_feed":url,"status":"UNVERIFIED"}
        try:
            with request(url) as r:data=r.read(3_000_000)
            entries=parse_entries(data);candidates=county_link(entries)
            item["entry_download_links"]=len(entries)
            item["norrbotten_candidates"]=len(candidates)
            if len(candidates)!=1:
                raise ValueError(f"Expected exactly one Norrbotten ZIP; found {len(candidates)}")
            item["zip_url"]=candidates[0]["href"]
            item["county_label"]=candidates[0]["text"][:300]
            item["status"]="IDENTIFIED_FROM_OFFICIAL_ATOM_NOT_RASTER_VERIFIED"
            try:
                with request(item["zip_url"],"HEAD") as r:
                    item["head_status"]="REACHABLE_ZIP_URL_UNVALIDATED"
                    item["http_code"]=r.status
                    item["content_length"]=r.headers.get("Content-Length")
            except Exception as e:
                item["head_status"]="HEAD_ACCESS_FAILURE"
                item["head_error"]=str(e)[:400]
        except Exception as e:
            item["status"]="ATOM_OR_MATCH_FAILURE"
            item["error"]=str(e)[:500]
        out["datasets"][key]=item
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    o=audit()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASAL_AREA_NORRBOTTEN_FEED_QA",json.dumps({
       k:{"status":v["status"],"file":v.get("zip_url","").split("/")[-1],
          "head":v.get("head_status")}
       for k,v in o["datasets"].items()}))
if __name__=="__main__":main()
