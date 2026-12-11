#!/usr/bin/env python3
"""PR315 actual SLU NFI workbook ReadMe coordinate CRS, dates and window overlap.

This verifies metadata for this exact public workbook, not geolocation
precision, satellite-map pixel provenance or training-plot independence.
No coordinates, plot IDs, individual dates or raw plot records are exported.
"""
from __future__ import annotations
import argparse,datetime,json,math,re
from collections import Counter
from pathlib import Path
from shapely.geometry import Point,shape
from shapely.ops import transform
from pyproj import Transformer
from audit_nfi_lulea_spatial_feasibility_259 import read_workbook

ROOT=Path(__file__).resolve().parents[1]
PERIODS={2015:range(2013,2018),2018:range(2016,2021)}
MIN_PUBLIC=10
def public(v):
    return int(v) if v>=MIN_PUBLIC else None
def simplify(v):
    return " ".join(str(v or "").split()).strip()
def date_year(value):
    if isinstance(value,datetime.datetime):return value.year
    if isinstance(value,datetime.date):return value.year
    if isinstance(value,(int,float)):return None
    if isinstance(value,str):
        try:return datetime.date.fromisoformat(value[:10]).year
        except ValueError:return None
    return None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    geo=json.loads((ROOT/"docs/data/lulea_boundary.geojson").read_text(encoding="utf-8"))
    assert geo["crs"]["properties"]["name"]=="EPSG:4326"
    assert len(geo["features"])==1
    geom=shape(geo["features"][0]["geometry"])
    assert geom.is_valid and not geom.is_empty
    target=transform(Transformer.from_crs("EPSG:4326","EPSG:3006",always_xy=True).transform,geom)
    assert target.is_valid and not target.is_empty
    wb=read_workbook(opt.source)
    try:
        assert "ReadMe" in wb and "2007-2025" in wb
        readme=wb["ReadMe"]
        # The producer's text for the exact field, not a generic catalogue
        # or projection inferred from coordinate magnitudes.
        coordinate_docs={}
        for i,row in enumerate(readme.iter_rows(values_only=True),1):
            values=[simplify(v) for v in row[:12]]
            for field in ("Easting","Northing"):
                if not any(v==field for v in values):continue
                texts=[v for v in values if v]
                excerpts=[v for v in texts if ("Sweref99TM" in v or "SWEREF99" in v or "SWEREF 99" in v or "Meters" in v)]
                if field in coordinate_docs:
                    continue
                coordinate_docs[field]={"readme_row":i,
                    "exact_field_mentioned":True,
                    "source_readme_claims_sweref99_tm":any(re.search(r"sweref\s*99\s*tm",v,re.I) for v in texts),
                    "source_readme_mentions_meters":any("meter" in v.lower() for v in texts),
                    "source_definition_text":" | ".join(excerpts)[:180]}
        for field in ("Easting","Northing"):
            if field not in coordinate_docs:
                coordinate_docs[field]={"exact_field_mentioned":False,
                    "source_readme_claims_sweref99_tm":False,
                    "source_readme_mentions_meters":False,"source_definition_text":None}
        both_explicit=all(coordinate_docs[f]["source_readme_claims_sweref99_tm"] for f in ("Easting","Northing"))
        sheet=wb["2007-2025"]
        iterator=sheet.iter_rows(values_only=True)
        header=[str(c) if c is not None else "" for c in next(iterator)]
        required=("Year","Inventory_Date","Easting","Northing","TractID","PlotID","DwStem","DwBranch")
        assert set(required).issubset(header),set(required)-set(header)
        col={x:header.index(x) for x in required}
        peryear=Counter()
        windows=Counter()
        window_keys={2015:set(),2018:set()}
        window_with_positive={2015:set(),2018:set()}
        seen_keys=set()
        records=Counter()
        for row in iterator:
            records["source_rows"]+=1
            def value(k):
                j=col[k];return row[j] if j<len(row) else None
            try:
                year=int(value("Year"));x=float(value("Easting"));y=float(value("Northing"))
            except (TypeError,ValueError):
                records["non_numeric_coordinates_or_year"]+=1
                continue
            if year<2007 or year>2025 or not math.isfinite(x) or not math.isfinite(y):continue
            records["valid_year_and_coordinate_rows"]+=1
            # This remains a PROVISIONAL spatial study whenever readme is
            # missing either unambiguous original coordinate declaration.
            if not target.covers(Point(x,y)):continue
            records["within_working_boundary"]+=1
            peryear[(year,"plot_rows")]+=1
            inv_year=date_year(value("Inventory_Date"))
            if inv_year is None:
                records["date_missing_unparseable_inside"]+=1
            elif inv_year!=year:
                records["date_year_not_equal_year_inside"]+=1
            else:
                records["date_year_matches_year_inside"]+=1
                peryear[(year,"date_year_matches")]+=1
            try:
                stem=float(value("DwStem"));branch=float(value("DwBranch"))
                good=math.isfinite(stem) and math.isfinite(branch) and stem>=0 and branch>=0
            except (TypeError,ValueError):
                good=False
            if good:peryear[(year,"valid_marklund")]+=1
            if good and stem+branch>0:peryear[(year,"positive_marklund")]+=1
            tract=value("TractID");plot=value("PlotID")
            # No ID or coordinates are ever serialized or logged.
            key=(simplify(tract),simplify(plot))
            keyvalid=bool(key[0] and key[1])
            if not keyvalid:records["missing_identity_pair_inside"]+=1
            elif key in seen_keys:records["repeated_identity_pair_across_years_or_rows"]+=1
            if keyvalid:seen_keys.add(key)
            for anchor,years in PERIODS.items():
                if year not in years:continue
                windows[(anchor,"rows")]+=1
                if good:windows[(anchor,"valid_marklund")]+=1
                if good and stem+branch>0:windows[(anchor,"positive_marklund")]+=1
                if inv_year==year:windows[(anchor,"date_matches")]+=1
                if keyvalid:
                    window_keys[anchor].add(key)
                    if good and stem+branch>0:window_with_positive[anchor].add(key)
        assert records["valid_year_and_coordinate_rows"]>40000
        assert records["within_working_boundary"]>=200
        assert records["within_working_boundary"]==sum(peryear[y,"plot_rows"] for y in range(2007,2026))
        assert records["within_working_boundary"]==windows[2015,"rows"]+sum(peryear[y,"plot_rows"] for y in list(range(2007,2013))+list(range(2018,2026)))
        # The previous identity guarantees non-overlap with 2015 but excludes
        # 2018-2020 from 2015, which it should: counts use all years.
    finally:
        wb.close()
    common=window_keys[2015]&window_keys[2018]
    common_positive=window_with_positive[2015]&window_with_positive[2018]
    output={
      "status":"SOURCE_README_NFI_CRS_DATE_AND_ID_OVERLAP_AUDIT_315_NOT_INDEPENDENT_BIOMASS_VALIDATION",
      "source":"SLU swe_nfi_plotdata2.xlsx, exact ReadMe and 2007-2025 sheets",
      "boundary_source_crs":"EPSG:4326",
      "boundary_full_geometry_target_crs":"EPSG:3006",
      "readme_coordinate_evidence":coordinate_docs,
      "both_coordinate_fields_explicitly_documented_as_sweref99_tm":both_explicit,
      "source_coordinate_crs_confirmed_for_workbook_from_readme":both_explicit,
      "source_coordinate_precision_or_displacement_verified":False,
      "candidate_map_years":[2015,2018],
      "source_workbook_rows":records["source_rows"],
      "valid_year_and_coordinate_rows":records["valid_year_and_coordinate_rows"],
      "within_Lulea_working_boundary_rows_public_if_at_least10":public(records["within_working_boundary"]),
      "inventory_date_year_matches_year_rows_public_if_at_least10":public(records["date_year_matches_year_inside"]),
      "inventory_date_year_differs_from_year_rows_public_if_at_least10":public(records["date_year_not_equal_year_inside"]),
      "inventory_date_missing_rows_public_if_at_least10":public(records["date_missing_unparseable_inside"]),
      "repeated_tract_plot_identity_records_if_at_least10":public(records["repeated_identity_pair_across_years_or_rows"]),
      "window_summaries":[
        {
          "nominal_map_year":anchor,
          "field_years":list(years),
          "rows_public_if_at_least10":public(windows[anchor,"rows"]),
          "marklund_valid_public_if_at_least10":public(windows[anchor,"valid_marklund"]),
          "marklund_positive_public_if_at_least10":public(windows[anchor,"positive_marklund"]),
          "source_date_year_matches_public_if_at_least10":public(windows[anchor,"date_matches"]),
          "distinct_tract_plot_pairs_public_if_at_least10":public(len(window_keys[anchor])),
          "distinct_positive_tract_plot_pairs_public_if_at_least10":public(len(window_with_positive[anchor])),
        } for anchor,years in PERIODS.items()],
      "distinct_tract_plot_pairs_in_both_time_windows_public_if_at_least10":public(len(common)),
      "distinct_positive_marklund_pairs_in_both_windows_public_if_at_least10":public(len(common_positive)),
      "periods_overlap_calendar_years":[2016,2017],
      "plot_training_overlap_with_2015_map_ruled_out":False,
      "plot_training_overlap_with_SGD2_map_ruled_out":False,
      "field_allometric_marklund_biomass_is_directly_weighed":False,
      "pixelwise_remote_sensing_acquisition_dates_verified":False,
      "plot_to_raster_join_or_actual_map_accuracy_validation":False,
      "sample_is_design_representative_Lulea_total":False,
      "no_coordinates_plot_IDs_individual_dates_or_biomass_values_exported":True,
      "public_small_cells_suppressed_below":10,
      "physical_historical_growth_V4_authorized":False,
      "decision":"Use workbook ReadMe as evidence for coordinate reference system only if BOTH native coordinate fields explicitly say SWEREF99 TM. Exact plot locations may be anonymized or displaced; positional accuracy and plot independence from training remain unverified. Inventory dates and repeat plot identities are descriptive only. No raster validation or municipal totals."
    }
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PR315_SOURCE_CRS_METADATA",json.dumps(coordinate_docs,ensure_ascii=False))
    print("PR315_ANONYMOUS_WINDOW_COUNTS",json.dumps(output["window_summaries"],ensure_ascii=False))
    print("PR315_PERIOD_IDENTITY_OVERLAP",output["distinct_tract_plot_pairs_in_both_time_windows_public_if_at_least10"])
    print("PASS_NFI_EXACT_WORKBOOK_README_CRS_DATES_AND_PRIVACY_315")
if __name__=="__main__":
    main()
