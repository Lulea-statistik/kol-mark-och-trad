#!/usr/bin/env python3
"""PR314: test actual SLU NFI temporary plot biomass availability near Lulea.

No public plot location, ID, row or small-cell metric. CRS interpretation for
source Excel is PROVISIONAL; training-set independence is NOT established.
"""
from __future__ import annotations
import argparse,json,math
from collections import Counter
from pathlib import Path
from shapely.geometry import Point,shape
from shapely.ops import transform
from pyproj import Transformer
from audit_nfi_lulea_spatial_feasibility_259 import read_workbook
ROOT=Path(__file__).resolve().parents[1]
MIN_PUBLIC=10
WINDOWS={2015:range(2013,2018),2018:range(2016,2021)}
YEARS=range(2007,2026)
REQUIRED=("Year","Easting","Northing","DwStem","DwBranch","DwRootStump","MeanHeight","Inventory_Date","LandUseClass","StandAge")

def safe_count(value):
    return int(value) if value>=MIN_PUBLIC else None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    geo=json.loads((ROOT/"docs/data/lulea_boundary.geojson").read_text(encoding="utf-8"))
    assert geo["crs"]["properties"]["name"]=="EPSG:4326"
    assert len(geo["features"])==1
    municipality=shape(geo["features"][0]["geometry"])
    assert municipality.is_valid and not municipality.is_empty
    boundary=transform(Transformer.from_crs("EPSG:4326","EPSG:3006",always_xy=True).transform,municipality)
    assert boundary.is_valid and not boundary.is_empty
    wb=read_workbook(opt.source)
    try:
        assert "2007-2025" in wb
        it=wb["2007-2025"].iter_rows(values_only=True)
        headers=[str(x) if x is not None else "" for x in next(it)]
        assert set(REQUIRED).issubset(headers),set(REQUIRED)-set(headers)
        col={x:headers.index(x) for x in REQUIRED}
        stats=Counter()
        by_year=Counter()
        by_window=Counter()
        yearly=Counter()
        for row in it:
            stats["workbook_rows"]+=1
            def val(name):
                i=col[name]
                return row[i] if i<len(row) else None
            try:
                year=int(val("Year"))
                east=float(val("Easting"))
                north=float(val("Northing"))
            except (TypeError,ValueError):
                stats["missing_or_invalid_point_year"]+=1
                continue
            if year not in YEARS or not math.isfinite(east) or not math.isfinite(north):
                stats["out_of_range_or_nonfinite"]+=1
                continue
            stats["valid_national_coordinates_and_year"]+=1
            if not boundary.covers(Point(east,north)):continue
            stats["inside_working_area_provisional"]+=1
            yearly[(year,"plot_count")]+=1
            for anchor,years in WINDOWS.items():
                if year in years:by_window[(anchor,"plot_count")]+=1
            try:
                stem=float(val("DwStem"));branch=float(val("DwBranch"))
            except (TypeError,ValueError):
                stats["missing_stem_or_branch"]+=1
                continue
            if not (math.isfinite(stem) and math.isfinite(branch) and stem>=0 and branch>=0):
                stats["invalid_stem_or_branch"]+=1
                continue
            stats["valid_marklund_above_stump_kgDM_ha"]+=1
            yearly[(year,"valid_marklund")]+=1
            eligible=stem+branch>0
            if eligible:
                stats["positive_marklund_above_stump_kgDM_ha"]+=1
                yearly[(year,"positive_marklund")]+=1
            for anchor,years in WINDOWS.items():
                if year not in years:continue
                by_window[(anchor,"valid_marklund")]+=1
                if eligible:by_window[(anchor,"positive_marklund")]+=1
        assert stats["valid_national_coordinates_and_year"]>40000
        assert stats["inside_working_area_provisional"]>=stats["valid_marklund_above_stump_kgDM_ha"]
        assert stats["valid_marklund_above_stump_kgDM_ha"]>=stats["positive_marklund_above_stump_kgDM_ha"]
    finally:
        wb.close()
    windows=[]
    for year in (2015,2018):
        n=by_window[year,"plot_count"]
        v=by_window[year,"valid_marklund"]
        pos=by_window[year,"positive_marklund"]
        assert pos<=v<=n
        windows.append({
          "nominal_map_year":year,
          "field_inventory_years":list(WINDOWS[year]),
          "potential_inside_plot_rows_public_if_at_least10":safe_count(n),
          "valid_DwStem_plus_DwBranch_rows_public_if_at_least10":safe_count(v),
          "positive_DwStem_plus_DwBranch_rows_public_if_at_least10":safe_count(pos),
          "small_count_suppression_applies_to_each_field":True,
          "provisional_geographic_count_not_independent_match":True,
        })
    annual=[]
    for year in YEARS:
        annual.append({
          "field_year":year,
          "plot_rows_if_at_least10":safe_count(yearly[year,"plot_count"]),
          "valid_above_stump_components_if_at_least10":safe_count(yearly[year,"valid_marklund"]),
          "positive_above_stump_components_if_at_least10":safe_count(yearly[year,"positive_marklund"]),
        })
    out={
      "status":"REAL_SLU_TEMPORARY_NFI_LULEA_BIOMASS_CANDIDATE_COVERAGE_314_NOT_INDEPENDENT_VALIDATION",
      "source_url":"https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/swe_nfi_plotdata2.xlsx",
      "source_workbook_sheet":"2007-2025",
      "study_area":"Lulea working boundary not a legal boundary",
      "boundary_source":"docs/data/lulea_boundary.geojson",
      "boundary_input_crs":"EPSG:4326",
      "boundary_full_geometry_reprojected_to":"EPSG:3006",
      "NFI_plot_coordinates_assumed_crs":"EPSG:3006",
      "NFI_plot_coordinates_crs_confirmed_for_exact_workbook":False,
      "NFI_plot_geolocation_accuracy_verified":False,
      "field_measured_tree_biomass_observed_directly":False,
      "field_biomass_components":"(DwStem + DwBranch)/1000 kg_DM_per_ha to tonnes_DM_per_ha, modeled Marklund above stump",
      "roots_stumps_excluded":True,
      "field_marklund_target_verified_independent_from_map_training":False,
      "repeated_measurement_panel_verified":False,
      "exact_2015_2018_map_observation_year_for_each_pixel_known":False,
      "exact_point_to_biomass_raster_spatial_join_performed":False,
      "sampling_design_valid_for_Lulea_municipal_total":False,
      "privately_processed_plot_count":stats["workbook_rows"],
      "valid_national_plot_coordinate_year_count":stats["valid_national_coordinates_and_year"],
      "provisional_Lulea_inside_rows_if_at_least10":safe_count(stats["inside_working_area_provisional"]),
      "provisional_Lulea_valid_above_stump_components_if_at_least10":safe_count(stats["valid_marklund_above_stump_kgDM_ha"]),
      "provisional_Lulea_positive_above_stump_components_if_at_least10":safe_count(stats["positive_marklund_above_stump_kgDM_ha"]),
      "windows":windows,
      "annual":annual,
      "minimum_public_count":MIN_PUBLIC,
      "no_coordinates_ids_or_individual_plot_rows_exported":True,
      "model_biomass_2015_2018_true_growth_accepted":False,
      "V4_authorized":False,
      "decision":"No biomass validation without exact CRS and positional accuracy confirmation for workbook, proof of no reuse as 2015/SGD2 training data, compatible plot-to-pixel dates and plot-level spatial sampling design; observed biomass is itself allometric Marklund product."
    }
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PR314_NFI_TEMPORARY_PLOT_AVAILABILITY",json.dumps({"rows_in_lulea":out["provisional_Lulea_inside_rows_if_at_least10"],"windows":windows},ensure_ascii=False))
    print("PASS_REAL_NFI_FIELD_BIOMASS_AVAILABILITY_NOT_MAP_VALIDATION_314")

if __name__=="__main__":
    main()
