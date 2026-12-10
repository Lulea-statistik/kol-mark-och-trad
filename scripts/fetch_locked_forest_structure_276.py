#!/usr/bin/env python3
"""Download exact locally cropped SLU/SGD2 height and diameter sources.
Use existing verified remote GeoTIFF crop workflow; no 2025 inputs.
"""
import argparse,json
from pathlib import Path
from shapely.geometry import shape
from fetch_and_compare_biomass_native import crop_source

SOURCES={
 "height2015":("https://gis.slu.se/data/slu_forest_map/2015/data/HGV_leaf.tif","2015"),
 "diameter2015":("https://gis.slu.se/data/slu_forest_map/2015/data/DGV_leaf.tif","2015"),
 "height2018":("https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_HGV.tif","2018"),
 "diameter2018":("https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_DGV.tif","2018")
}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--boundary",type=Path,required=True)
    p.add_argument("--workdir",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    source=json.loads(a.boundary.read_text(encoding="utf-8"))
    if source.get("type")!="FeatureCollection" or len(source.get("features",[]))!=1:
        raise ValueError("Expected single tagged EPSG4326 municipal polygon")
    geometry=shape(source["features"][0]["geometry"])
    if geometry.is_empty or not geometry.is_valid:raise ValueError("Invalid source geometry")
    a.workdir.mkdir(parents=True,exist_ok=True)
    r={"status":"IN_PROGRESS","boundary_crs":"EPSG:4326",
       "target_crs":"EPSG:3006","sources":{}}
    # crop_source checks actual raster CRS, scale, NODATA, and native
    # expected 12.5m or 10m based on published PR189 source contracts.
    for name,(url,year) in SOURCES.items():
        dest=a.workdir/(name+".tif")
        crop_source(url,year,geometry,dest,r)
        r["sources"][name]=r["sources"].pop(year)
        if r["sources"][name]["status"]!="cropped":
            raise ValueError("Official native structural GeoTIFF not cropped: "+name)
    r["status"]="REAL_CROPPED_ORIGINAL_STRUCTURE_SOURCE_276"
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_ORIGINAL_STRUCTURAL_SOURCE_CLIPS_276",list(r["sources"]))

if __name__=="__main__":main()
