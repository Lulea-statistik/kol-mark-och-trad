#!/usr/bin/env python3
"""Build a temporary Lulea municipal mask without any harvest-service dependency.

The input project's boundary is explicitly labeled an approximate working
geometry; not a legal municipal boundary or basis for official area estimates.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.windows import transform as window_transform
from shapely.geometry import shape
from shapely.ops import transform as shape_transform
from pyproj import CRS,Transformer

def build(boundary,grid,report):
    obj=json.loads(Path(boundary).read_text(encoding="utf-8"))
    if obj.get("type")!="FeatureCollection" or len(obj.get("features",[]))!=1:
        raise ValueError("Expected one municipal feature")
    crs_name=((obj.get("crs") or {}).get("properties") or {}).get("name")
    if CRS.from_user_input(crs_name).to_epsg()!=4326:
        raise ValueError("Working geometry must declare EPSG:4326")
    geom=shape(obj["features"][0]["geometry"])
    if geom.is_empty or not geom.is_valid or geom.geom_type not in ("Polygon","MultiPolygon"):
        raise ValueError("Missing or invalid municipal polygon")
    if not (10<geom.bounds[0]<35 and 60<geom.bounds[1]<72 and 10<geom.bounds[2]<35 and 60<geom.bounds[3]<72):
        raise ValueError("Unexpected Swedish geographic bounds")
    geo=shape_transform(Transformer.from_crs(4326,3006,always_xy=True).transform,geom)
    left,bottom,right,top=geo.bounds
    x0=math.floor(left/25)*25
    y0=math.ceil(top/25)*25
    width=math.ceil((right-x0)/25)
    height=math.ceil((y0-bottom)/25)
    if not (0<width*height<=40_000_000):
        raise ValueError("Invalid 25m grid size")
    Path(grid).parent.mkdir(parents=True,exist_ok=True)
    total=0
    with rasterio.open(grid,"w",driver="GTiff",height=height,width=width,
       count=1,dtype="uint8",crs="EPSG:3006",transform=from_origin(x0,y0,25,25),
       nodata=0,tiled=True,blockxsize=256,blockysize=256,compress="deflate") as out:
        for _,w in out.block_windows(1):
            values=rasterize([(geo,1)],out_shape=(int(w.height),int(w.width)),
                transform=window_transform(w,out.transform),fill=0,dtype="uint8")
            total+=int(np.count_nonzero(values))
            out.write(values,1,window=w)
    if total<1000:raise ValueError("Too few covered municipal cells")
    qa={"status":"TEMPORARY_WORKING_BOUNDARY_MASK_NOT_OFFICIAL_AREA",
        "source":str(boundary),"source_crs":"EPSG:4326","raster_crs":"EPSG:3006",
        "cell_m":25,"width":width,"height":height,
        "masked_inside_cells":total,
        "working_geometry_not_official_boundary":True,
        "harvest_service_used":False,"historical_biomass_computed":False}
    Path(report).parent.mkdir(parents=True,exist_ok=True)
    Path(report).write_text(json.dumps(qa,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("INDEPENDENT_LULEA_MASK_OK",json.dumps(qa,ensure_ascii=False))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--boundary",default="docs/data/lulea_boundary.geojson")
    p.add_argument("--grid",required=True)
    p.add_argument("--report",required=True)
    a=p.parse_args()
    build(a.boundary,a.grid,a.report)
if __name__=="__main__":main()
