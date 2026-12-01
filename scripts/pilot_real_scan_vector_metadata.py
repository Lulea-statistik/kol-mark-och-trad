#!/usr/bin/env python3
"""Probe official SKS laser-scan vector metadata WITHOUT assuming survey rotation.

This public MapServer may return both historical and modern scan dates. Only
attributes explicitly identifying Omdrev=2 may authenticate an SGD2 date.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,urllib.parse,urllib.request
from pathlib import Path
from shapely.geometry import Point,shape
from shapely.ops import transform
from pyproj import Transformer
URL="https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0"
def query(path,params):
    payload=urllib.parse.urlencode({**params,"f":"json"}).encode("utf-8")
    req=urllib.request.Request(URL+path,data=payload,headers={"User-Agent":"Lulea-statistik-LaserDateMetadataAudit/1.0"})
    with urllib.request.urlopen(req,timeout=40) as response:
        data=json.load(response)
    if "error" in data:raise RuntimeError(str(data["error"])[:350])
    return data
def run(a):
    source=query("",{})
    fields=[f["name"] for f in source.get("fields",[])]
    print("SOURCE_FIELDS",json.dumps(fields))
    b=json.loads(a.boundary.read_text(encoding="utf-8"))
    g=shape(b["features"][0]["geometry"])
    x=transform(Transformer.from_crs(4326,3006,always_xy=True).transform,g)
    xmin,ymin,xmax,ymax=x.bounds
    sampling=[(xmin+(i+.5)*(xmax-xmin)/a.n,ymin+(j+.5)*(ymax-ymin)/a.n)
      for j in range(a.n) for i in range(a.n)]
    pts=[p for p in sampling if x.covers(Point(*p))]
    counter=collections.Counter();dates=collections.Counter();omdrev=collections.Counter()
    sampled=0;examples=[]
    for xx,yy in pts:
      try:
        ret=query("/query",{
          "where":"1=1",
          "geometry":json.dumps({"x":xx,"y":yy,"spatialReference":{"wkid":3006}}),
          "geometryType":"esriGeometryPoint","inSR":"3006",
          "spatialRel":"esriSpatialRelIntersects",
          "outFields":"*","returnGeometry":"false"})
      except Exception as e:
        counter["api_errors"]+=1
        if len(examples)<3:examples.append({"error":str(e)[:150]})
        continue
      sampled+=1
      features=ret.get("features") or []
      counter["features"]+=len(features)
      if not features:counter["no_features"]+=1
      for f in features:
        props=f.get("attributes") or {}
        # Date is not enough to prove source omdrev! Keep both separately.
        date=str(props.get("Datum") or "").strip()[:10]
        if len(date)>=10 and date[:4].isdigit():dates[date]+=1
        rot=next((str(props[k]) for k in props if k.lower() in ("omdrev","surveyrotation","omgang","scanrotation")),None)
        if rot is None:omdrev["UNVERIFIED"]+=1
        else:omdrev[rot]+=1
        if len(examples)<2:examples.append({"sample_properties":props})
    if sampled==0:raise RuntimeError(f"No successful metadata point queries; {examples}")
    result={"status":"REAL_SKS_SCAN_METADATA_AUDIT_ROTATION_NOT_VERIFIED",
      "source":URL,"fields":fields,"source_crs":"EPSG:3006",
      "sampled_inside_boundary":len(pts),"successful_queries":sampled,
      "count":dict(counter),"distinct_scan_dates":len(dates),
      "dates":dict(sorted(dates.items())),"omdrev_classification":dict(omdrev),
      "source_samples":examples,
      "generated_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
      "limitation":"Dates cannot be attributed to SGD omdrev2 unless attribute, product-metadata linkage, or matching original scanner file verifies rotation. Multiple scanning dates can overlap one point."}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("REAL_SCAN_METADATA_AUDIT",json.dumps({k:result[k] for k in ("successful_queries","count","distinct_scan_dates","omdrev_classification")},ensure_ascii=False))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--n",type=int,default=5)
    p.add_argument("--output",type=Path,required=True)
    run(p.parse_args())
if __name__=="__main__":main()
