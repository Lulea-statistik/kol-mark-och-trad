#!/usr/bin/env python3
"""PR259: provisional spatial count of SLU NFI plots near Lulea.

No coordinates, IDs or individual plot values leave the runner. This is not
independent validation, area-weighted inference or a verified raster join.
"""
import argparse
import io
import json
import math
from collections import Counter
from pathlib import Path
from urllib.request import Request,urlopen

from openpyxl import load_workbook
from shapely.geometry import Point,shape
from shapely.ops import transform
from pyproj import Transformer

URL="https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/swe_nfi_plotdata2.xlsx"
MAX=60*1024*1024
ROOT=Path(__file__).resolve().parents[1]
MIN_PUBLIC=10

def read_workbook(local):
    if local is not None:
        if local.stat().st_size>MAX:raise ValueError("Invalid source size")
        return load_workbook(local,read_only=True,data_only=True)
    with urlopen(Request(URL,headers={"User-Agent":"Lulea-statistik-NFI-audit/1.0"}),timeout=90) as r:
        raw=r.read(MAX+1)
    if len(raw)>MAX:raise ValueError("Excessive source download")
    return load_workbook(io.BytesIO(raw),read_only=True,data_only=True)

def age_bin(v):
    if v==101:return "101_topcode"
    if 0<=v<20:return "0_19"
    if 20<=v<40:return "20_39"
    if 40<=v<60:return "40_59"
    if 60<=v<80:return "60_79"
    if 80<=v<101:return "80_100"
    return None

def analyze(records,region):
    out=Counter()
    windows={2010:Counter(),2015:Counter(),2018:Counter()}
    age=Counter()
    for rec in records:
        try:
            year=int(rec["Year"]);x=float(rec["Easting"]);y=float(rec["Northing"])
        except (ValueError,TypeError):
            out["missing_coordinate_or_year"]+=1;continue
        if not (2007<=year<=2025 and math.isfinite(x) and math.isfinite(y)):
            out["outside_year_or_nonfinite"]+=1;continue
        out["valid_coordinate_rows"]+=1
        # Points are interpreted under explicit provisional EPSG:3006 claim.
        # Fail-stop if geometrically impossible (NOT a CRS certification).
        if not region.covers(Point(x,y)):continue
        out["inside_working_boundary"]+=1
        try:v=float(rec["StandAge"])
        except (ValueError,TypeError):
            out["inside_missing_age"]+=1;continue
        b=age_bin(v)
        if b is None:out["inside_invalid_age"]+=1;continue
        out["inside_valid_age"]+=1
        age[b]+=1
        for anchor in windows:
            if abs(year-anchor)<=2:
                windows[anchor]["inside_valid_age"]+=1
                if v<=100:windows[anchor]["non_topcoded"]+=1
    return out,age,windows

def publish_count(n):
    return int(n) if n>=MIN_PUBLIC else None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    parser.add_argument("--output",required=True,type=Path)
    a=parser.parse_args()
    geo=json.loads((ROOT/"docs/data/lulea_boundary.geojson").read_text(encoding="utf-8"))
    if geo.get("crs",{}).get("properties",{}).get("name")!="EPSG:4326":
        raise ValueError("Working geometry CRS MUST be verified EPSG:4326")
    if len(geo.get("features",[]))!=1:raise ValueError("Expected one boundary feature")
    p=shape(geo["features"][0]["geometry"])
    if p.is_empty or not p.is_valid:raise ValueError("Invalid source polygon")
    # Full geometry reprojection, never only its bounds.
    region=transform(Transformer.from_crs("EPSG:4326","EPSG:3006",always_xy=True).transform,p)
    if region.is_empty or not region.is_valid:raise ValueError("Invalid transformed geometry")
    wb=read_workbook(a.source)
    try:
        if "2007-2025" not in wb:raise ValueError("Source sheet missing")
        rows=wb["2007-2025"].iter_rows(values_only=True)
        headers=[str(x) if x is not None else "" for x in next(rows)]
        required=("Year","Easting","Northing","StandAge","Inventory_Date")
        if not set(required).issubset(headers):
            raise ValueError("Schema changed: "+str(set(required)-set(headers)))
        indices={k:headers.index(k) for k in required}
        def observations():
            for line in rows:
                yield {k:line[i] if i<len(line) else None for k,i in indices.items()}
        totals,age,windows=analyze(observations(),region)
    finally:wb.close()
    if totals["valid_coordinate_rows"]<40000:
        raise ValueError("Unexpectedly few nationwide coordinate rows: check field CRS/parse")
    # NO raw coordinates or plot values are emitted. Small group cells suppressed.
    result={
      "status":"PROVISIONAL_LULEA_NFI_POINT_COVERAGE_NOT_INDEPENDENT_AGE_VALIDATION",
      "source_url":URL,"field_coordinate_crs_assumed_EPSG":"EPSG:3006",
      "field_coordinate_crs_independently_verified_from_exact_workbook":False,
      "coordinate_interpretation_requires_producer_confirmation":True,
      "boundary_source":"docs/data/lulea_boundary.geojson",
      "boundary_source_crs":"EPSG:4326",
      "boundary_reprojected_full_geometry_to":"EPSG:3006",
      "boundary_is_nonlegal_working_geometry":True,
      "valid_national_coordinates":totals["valid_coordinate_rows"],
      "potential_points_inside_working_boundary":publish_count(totals["inside_working_boundary"]),
      "potential_valid_field_age_inside":publish_count(totals["inside_valid_age"]),
      "anchor_year_windows":[{"anchor":yr,"field_years":[yr-2,yr+2],
           "inside_valid_age_points":publish_count(windows[yr]["inside_valid_age"]),
           "inside_valid_age_0_to_100_points":publish_count(windows[yr]["non_topcoded"])}
          for yr in (2010,2015,2018)],
      "inside_age_class_counts":{k:publish_count(age[k]) for k in ("0_19","20_39","40_59","60_79","80_100","101_topcode")},
      "small_counts_suppressed_below":MIN_PUBLIC,
      "plot_training_overlap_verified":False,
      "plot_geolocation_accuracy_verified":False,
      "plot_vintage_matched_to_model_scan_year":False,
      "plot_to_age_raster_spatial_sample_performed":False,
      "plots_are_design_representative_for_Lulea":False,
      "no_coordinates_or_plot_ids_exported":True,
      "physical_biomass_v2_created":False,
      "decision":"REQUIRE_OFFICIAL_CRS_AND_TRAINING_INDEPENDENCE_BEFORE_FIELD_RASTER_VALIDATION"
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_PROVISIONAL_LULEA_NFI_FIELD_AGE_SPATIAL_FEASIBILITY_259")
    print("Counts available only in checked artifact; small groups suppressed.")

def test():
    from shapely.geometry import box
    r=box(0,0,100,100)
    rows=[{"Year":2010,"Easting":10,"Northing":10,"StandAge":45},
          {"Year":2015,"Easting":200,"Northing":200,"StandAge":65},
          {"Year":2018,"Easting":20,"Northing":20,"StandAge":101}]
    t,ages,w=analyze(rows,r)
    assert t["inside_working_boundary"]==2
    assert t["inside_valid_age"]==2
    assert w[2010]["inside_valid_age"]==1
    assert w[2018]["non_topcoded"]==0
    assert publish_count(2) is None
    print("PASS_SYNTHETIC_259")
if __name__=="__main__":
    test()
    main()
