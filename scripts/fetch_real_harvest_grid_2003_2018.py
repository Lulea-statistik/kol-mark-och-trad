#!/usr/bin/env python3
"""Download Skogsstyrelsen detected harvest polygons in Lulea to ephemeral GPKG.

Source: SKS REST MapServer/6, geometric IDs paging, outSR 4326.
Create an exactly 25m EPSG:3006 Lulea-aligned reference grid locally.
No source polygon is committed or exposed on the public website.
"""
from __future__ import annotations
import argparse,datetime as dt,json,math,time,urllib.parse,urllib.request,urllib.error,http.client
from pathlib import Path
import numpy as np
import fiona,rasterio
from rasterio.transform import from_origin
from shapely.geometry import shape
from shapely.ops import transform as geom_transform
from pyproj import Transformer
from biomass_harvest_overlay import BASE,FIELDS

def source_request(params,timeout=65):
    """Retry identical official REST query with GET fallback, fail closed.

    Never replace empty or incomplete responses with old data. POST and GET
    address the same MapServer layer and pass the same filter parameters.
    """
    payload=urllib.parse.urlencode(params).encode("utf-8")
    headers={"User-Agent":"Lulea-statistik-historical-harvest-audit/1.0",
             "Accept":"application/json"}
    last=None
    for attempt in range(8):
        method="POST" if attempt%2==0 else "GET"
        try:
            if method=="POST":
                req=urllib.request.Request(BASE,data=payload,headers=headers)
            else:
                req=urllib.request.Request(BASE+"?"+payload.decode("ascii"),headers=headers)
            with urllib.request.urlopen(req,timeout=timeout) as response:
                reply=json.load(response)
            if not isinstance(reply,dict):
                raise ValueError("Non-object REST response from harvest source")
            if "error" in reply:
                error=reply["error"]
                # Authorization/request errors cannot be solved by retry.
                code=error.get("code") if isinstance(error,dict) else None
                if code in (400,401,403,404):
                    raise ValueError("Nonretryable Skogsstyrelsen REST error: "+str(error)[:350])
                raise RuntimeError("Source REST error: "+str(error)[:350])
            return reply
        except ValueError as ex:
            if str(ex).startswith("Nonretryable"):
                raise
            last=ex
        except (OSError,RuntimeError,TimeoutError,http.client.HTTPException) as ex:
            last=ex
        if attempt<7:
            delay=min(8*(attempt+1),45)
            print(f"HARVEST_SERVICE_RETRY {attempt+1}/8 method={method} delay={delay}s error={str(last)[:180]}",flush=True)
            time.sleep(delay)
    raise RuntimeError(f"Harvest source unavailable after 8 POST/GET retries against same official REST endpoint: {last}")

def date_iso(v):
    if v is None or v=="":return ""
    if isinstance(v,(int,float)):
        # ArcGIS date fields are UNIX milliseconds, not a calendar year.
        return dt.datetime.fromtimestamp(v/1000,dt.timezone.utc).date().isoformat()
    s=str(v).strip()
    if s[:4].isdigit() and len(s)>=10 and s[4] in ("-","/"):
        return s[:10].replace("/","-")
    if len(s)>=8 and s[:8].isdigit():
        try:return dt.datetime.strptime(s[:8],"%Y%m%d").date().isoformat()
        except ValueError:return ""
    return ""

def run(a):
    boundary=json.loads(a.boundary.read_text(encoding="utf-8"))
    if boundary.get("type")!="FeatureCollection" or len(boundary.get("features",[]))!=1:
        raise ValueError("Expected known Lulea GeoJSON single feature")
    b=shape(boundary["features"][0]["geometry"])
    if b.is_empty or not b.is_valid or b.bounds[0]<10 or b.bounds[2]>35 or b.bounds[1]<60 or b.bounds[3]>72:
        raise ValueError("Invalid source boundary or unexpected source CRS")
    bound3006=geom_transform(Transformer.from_crs(4326,3006,always_xy=True).transform,b)
    xmin,ymin,xmax,ymax=bound3006.bounds
    # Match the existing biomass workflow's anchored 25 m EPSG:3006 grid.
    x0=math.floor(xmin/25)*25;y1=math.ceil(ymax/25)*25
    width=math.ceil((xmax-x0)/25);height=math.ceil((y1-ymin)/25)
    if not (0<width*height<=40000000):raise ValueError("Abnormal Lulea grid")
    a.grid.parent.mkdir(parents=True,exist_ok=True)
    with rasterio.open(a.grid,"w",driver="GTiff",height=height,width=width,
       count=1,dtype="uint8",crs="EPSG:3006",transform=from_origin(x0,y1,25,25),
       nodata=0,tiled=True,compress="deflate") as dst:
       # Reference grid only; rasterized inside municipality supplied separately.
       for _,win in dst.block_windows(1):
           dst.write(np.ones((int(win.height),int(win.width)),dtype="uint8"),1,window=win)
    env=json.dumps({"xmin":xmin,"ymin":ymin,"xmax":xmax,"ymax":ymax,
        "spatialReference":{"wkid":3006}})
    response=source_request({"where":"1=1","geometry":env,"geometryType":"esriGeometryEnvelope",
       "inSR":"3006","spatialRel":"esriSpatialRelIntersects",
       "returnIdsOnly":"true","f":"json"})
    ids=response.get("objectIds")
    if not isinstance(ids,list) or not ids or len(ids)>200000:
        raise RuntimeError("Failed source-ID pagination; no verified harvest input")
    ids=sorted(set(ids))
    a.gpkg.parent.mkdir(parents=True,exist_ok=True)
    schema={"geometry":"Unknown","properties":{
        "Avvdatum":"str:32","Arendear":"int","Kalladatum":"str:120","OBJECTID":"int"}}
    examined=0
    valid=0
    missing_dates=0
    outside=0
    to3006=Transformer.from_crs(4326,3006,always_xy=True).transform
    with fiona.open(a.gpkg,"w",driver="GPKG",layer="Harvest",
          crs="EPSG:3006",schema=schema) as dest:
      for start in range(0,len(ids),150):
        group=ids[start:start+150]
        resp=source_request({"objectIds":",".join(map(str,group)),"outFields":FIELDS,
          "returnGeometry":"true","outSR":"4326","f":"geoJSON"},timeout=65)
        features=resp.get("features")
        if not isinstance(features,list) or len(features)!=len(group):
            raise RuntimeError("Incomplete source page")
        for feature in features:
            examined+=1
            graw=feature.get("geometry")
            if not graw:continue
            geometry=geom_transform(to3006,shape(graw))
            if geometry.is_empty or not geometry.is_valid:continue
            if not geometry.intersects(bound3006):outside+=1;continue
            date=date_iso((feature.get("properties") or {}).get("Avvdatum"))
            if not date:missing_dates+=1
            props=feature.get("properties") or {}
            dest.write({"geometry":geometry.__geo_interface__,"properties":{
               "Avvdatum":date,"Arendear":int(props["Arendear"]) if props.get("Arendear") is not None else None,
               "Kalladatum":str(props.get("Kalladatum") or "")[:120],
               "OBJECTID":int(props["OBJECTID"]) if props.get("OBJECTID") is not None else None}})
            valid+=1
    if examined!=len(ids) or valid==0:
        raise RuntimeError("Source incomplete or no valid geometries")
    result={"status":"REAL_SKS_SOURCE_GPKG_EPHEMERAL",
       "api":BASE,"id_count":len(ids),"examined":examined,
       "local_spatial_features":valid,"outside_boundary":outside,
       "local_missing_harvest_dates":missing_dates,
       "geometry_output_crs":"EPSG:3006","grid_crs":"EPSG:3006",
       "grid_cell_m":25,"width":width,"height":height,
       "note":"Temporary licensed geodata only, do not publish GPKG; Arendear never treated as Avvdatum. Grid is anchored to same floor25/ceil25 coordinates as biomass comparison."}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SOURCE_GPKG_QA",json.dumps(result,ensure_ascii=False))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--gpkg",type=Path,required=True)
    p.add_argument("--grid",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    run(p.parse_args())
if __name__=="__main__":main()
