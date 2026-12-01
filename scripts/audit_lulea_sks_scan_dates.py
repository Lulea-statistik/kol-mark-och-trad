#!/usr/bin/env python3
"""Audit real SKS 2.5-km scanning dates intersecting Lulea's working extent.

Official ArcGIS feature attributes only. Date is per scanning grid polygon,
not exact pixel acquisition timestamp. No reconstructed biomass.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,math,urllib.parse,urllib.request
from pathlib import Path
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import CRS,Transformer

URL="https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0"
FIELDS=("ObjectId","Indexruta","Las_Namn","Datum","Lov_Avlov","Skannermodell",
        "Block","CenterLanNamn","CenterKommunNamn","Omdrev")
def request(params):
    data=urllib.parse.urlencode({**params,"f":"json"}).encode("ascii")
    req=urllib.request.Request(URL+"/query",data=data,headers={
        "User-Agent":"Lulea-scan-date-research-audit/1.0"})
    with urllib.request.urlopen(req,timeout=60) as r:
        obj=json.load(r)
    if "error" in obj:raise RuntimeError("ArcGIS API error: "+str(obj["error"])[:400])
    return obj

def extent(boundary):
    fc=json.loads(boundary.read_text(encoding="utf-8"))
    src=((fc.get("crs") or {}).get("properties") or {}).get("name")
    if CRS.from_user_input(src).to_epsg()!=4326:
        raise ValueError("Source boundary must explicitly declare EPSG:4326")
    f=fc.get("features",[])
    if fc.get("type")!="FeatureCollection" or len(f)!=1:raise ValueError("Unexpected boundary")
    geom=shape(f[0]["geometry"])
    if geom.is_empty or not geom.is_valid:raise ValueError("Invalid working boundary")
    g=transform(Transformer.from_crs(4326,3006,always_xy=True).transform,geom)
    return g.bounds

def date_year(value):
    s=str(value or "").strip()
    if not s:return None
    try:
        # Metadata Datum has official type STRING(10), validate ISO date explicitly.
        return dt.date.fromisoformat(s[:10]).year
    except ValueError:return None

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    bounds=extent(args.boundary)
    envelope=json.dumps({"xmin":bounds[0],"ymin":bounds[1],
        "xmax":bounds[2],"ymax":bounds[3],"spatialReference":{"wkid":3006}})
    common={"geometry":envelope,"geometryType":"esriGeometryEnvelope",
       "inSR":"3006","spatialRel":"esriSpatialRelIntersects",
       "where":"Omdrev IN ('Omdrev 1','Omdrev 2')"}
    raw=request({**common,"returnIdsOnly":"true"})
    ids=raw.get("objectIds")
    if not isinstance(ids,list) or not ids or len(ids)>20000:
        raise RuntimeError("Missing or implausible official metadata ObjectIDs")
    records=[];errors=[]
    for start in range(0,len(ids),100):
        batch=ids[start:start+100]
        resp=request({"objectIds":",".join(map(str,batch)),
            "outFields":",".join(FIELDS),"returnGeometry":"false"})
        features=resp.get("features")
        if not isinstance(features,list) or len(features)!=len(batch):
            raise RuntimeError(f"Incomplete official metadata page at {start}")
        records.extend(f.get("attributes",{}) for f in features)
    by_round={}
    for rd in ("Omdrev 1","Omdrev 2"):
        rows=[x for x in records if x.get("Omdrev")==rd]
        years=collections.Counter()
        missing=0
        for row in rows:
            yr=date_year(row.get("Datum"))
            if yr is None:missing+=1
            else:years[str(yr)]+=1
        by_round[rd]={
          "grid_polygons_intersecting_working_bbox":len(rows),
          "scan_year_grid_counts":dict(sorted(years.items())),
          "missing_or_invalid_dates":missing,
          "scan_dates_validated":sum(years.values()),
          "earliest_scan_year":min(map(int,years)) if years else None,
          "latest_scan_year":max(map(int,years)) if years else None}
    result={"status":"REAL_SKS_SCAN_DATES_GRID_METADATA_NOT_PIXEL_SCAN_YEAR",
        "official_arcgis_source":URL,"source_crs":"EPSG:3006",
        "working_extent_epsg3006":list(map(float,bounds)),
        "boundary_status":"WORKING_GEOMETRY_NOT_OFFICIAL_BOUNDARY",
        "query_scope":"2.5km polygons intersecting working-boundary BBOX; not polygon clipped",
        "total_objects":len(ids),"rounds":by_round,
        "true_pixel_date_verified":False,
        "basal_area_units_verified":False,
        "basal_area_growth_estimated":False,
        "historical_2003_2010_stock_estimated":False}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("REAL_SCAN_DATES_QA",json.dumps({
       k:{"grid_count":x["grid_polygons_intersecting_working_bbox"],
          "scan_years":x["scan_year_grid_counts"],"bad_dates":x["missing_or_invalid_dates"]}
       for k,x in by_round.items()}))
if __name__=="__main__":main()
