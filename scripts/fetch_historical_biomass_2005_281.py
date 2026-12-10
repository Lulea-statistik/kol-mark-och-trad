#!/usr/bin/env python3
"""PR281: retrieve the actual archived kNN 2005 biomass raster in native CRS.

Fail closed on unavailable source, invalid CRS, scale, NoData or missing pixels.
Do not confuse 2005 total (above+below) product with 2015 aboveground.
"""
import argparse,json
from pathlib import Path
from shapely.geometry import shape
from fetch_and_compare_biomass_native import EXPECTED,crop_source

SOURCE="https://gis.slu.se/data/slu_forest_map/2005/Data/Raster/Rt90/BIOMASS_XX_P_05.tif"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--boundary",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--report",required=True,type=Path)
    a=parser.parse_args()
    geo=json.loads(a.boundary.read_text(encoding="utf-8"))
    if geo.get("type")!="FeatureCollection" or len(geo.get("features",[]))!=1:
        raise ValueError("Expected project EPSG:4326 boundary with exactly one feature")
    geom=shape(geo["features"][0]["geometry"])
    if geom.is_empty or not geom.is_valid:raise ValueError("Invalid project boundary")
    EXPECTED["2005"]=(3021,25.)
    meta={"source_vintage":2005,"source_url":SOURCE,"source_is_original_kNN_biomass_not_volume":True,
          "biomass_definition_cross_year_verified":False,"sources":{}}
    crop_source(SOURCE,"2005",geom,a.output,meta)
    meta["real_source_pixel_crop_succeeded"]=True
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PASS_REAL_SLUSKOGSKARTA_2005_BIOMASS_CROP",meta["sources"]["2005"]["valid_inside_polygon_pixels"])
if __name__=="__main__":main()
