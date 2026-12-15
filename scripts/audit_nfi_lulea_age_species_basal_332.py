#!/usr/bin/env python3
"""PR332: genuinely available NFI 2007–2025 age and tree-species basal area.

Official NFI temporary plot workbook is a *sample for remote sensing
calibration*, NOT a design-weighted municipal inventory. SWEREF99 TM is
documented in that workbook's own ReadMe; study boundary is verified
EPSG4326 and ALL its vertices reprojected to EPSG3006.

Only aggregate count/coverage, never plot ID, coordinates, dates or data
rows are serialized. No plot-to-pixel match, model growth or Heureka
register rows. Training independence and precise spatial accuracy unknown.
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import re
from shapely.geometry import Point,shape
from shapely.ops import transform as geom_transform
from pyproj import Transformer
from audit_nfi_lulea_spatial_feasibility_259 import read_workbook

ROOT=Path(__file__).resolve().parents[1]
FIELDS=("BaPine","BaContorta","BaSpruce","BaBirch","BaOtherDec")
VOL=("VolPine","VolContorta","VolSpruce","VolBirch","VolOtherDec")
REQUIRED=set(FIELDS+VOL+(
 "Year","TractID","PlotID","Inventory_Date","Easting","Northing",
 "MeanHeight","StandAge","SiteIndex","SISpecies","PlotArea",
 "MeanDbhAll","LandUseClass"))
YEARS=range(2007,2026)
WINDOWS={2015:range(2013,2018),2018:range(2016,2021)}
MIN_PUBLIC=10
DOC_URL=(
"https://www.slu.se/globalassets/slu.se/om-slu/organisation/"
"institutioner/skoglig-resurshushallning/riksskogstaxeringen/"
"dokument/dokument/info-data-for-calibration.pdf"
)


def require(ok,msg):
    if not ok:raise ValueError(msg)


def safe_count(n):
    return int(n) if n>=MIN_PUBLIC else None


def number(v):
    if isinstance(v,bool):return None
    if isinstance(v,(int,float)) and math.isfinite(float(v)):
        return float(v)
    return None


def inventory_year(v):
    if isinstance(v,(dt.datetime,dt.date)):return v.year
    if isinstance(v,str):
        try:return dt.date.fromisoformat(v[:10]).year
        except ValueError:return None
    return None


def readme_claims(wb):
    require("ReadMe" in wb.sheetnames,"SLU workbook ReadMe missing")
    descriptions={}
    ws=wb["ReadMe"]
    for row in ws.iter_rows(values_only=True):
        field=row[0].strip() if row and isinstance(row[0],str) else None
        if field not in ("Easting","Northing","StandAge","MeanHeight",
                         *FIELDS,"SiteIndex","SISpecies","MeanDbhAll","PlotArea"):
            continue
        description=" ".join(
            str(v).strip() for v in row[1:4] if v is not None
        )
        descriptions[field]=description
    require(all(k in descriptions for k in ("Easting","Northing","StandAge",
                                           "MeanHeight",*FIELDS)),
            "Not all exact NFI source metadata fields documented")
    for field in ("Easting","Northing"):
        require(re.search(r"sweref\s*99\s*tm",descriptions[field],re.I)
                and "meter" in descriptions[field].lower(),
                "Exact workbook ReadMe does not certify SWEREF99 TM for "+field)
    require("weighted by basal area" in descriptions["StandAge"].lower()
            and re.search(r"meanheight\s*>=\s*7",descriptions["StandAge"],re.I),
            "Age-weighting switch at 7m not documented by NFI ReadMe")
    require("101" in descriptions["StandAge"] and
            ">100" in descriptions["StandAge"].replace(" ",""),
            "NFI StandAge >100 top-code not verified")
    for field in FIELDS:
        require("m2/ha" in descriptions[field].lower().replace(" ","")
                or re.search(r"m[²2]\s*/\s*ha",descriptions[field],re.I),
                "NFI measured basal area unit m2/ha not certified for "+field)
    return {
        "native_field_coordinate_crs":"EPSG:3006",
        "source_ReadMe_explicit_Sweref99TM_for_both_coordinates":True,
        "StandAge_basal_weighted_if_MeanHeight_ge7m":True,
        "StandAge_arithmetic_if_MeanHeight_lt7m":True,
        "StandAge_value_101_means_over100_not_exact_years":True,
        "species_basal_field_unit":"m2/ha",
        "species_basal_fields":list(FIELDS),
        "species_volume_fields":list(VOL),
        "observed_NFI_mean_DBH_all_unit":"mm",
        "plot_radius_m":7,
        "plot_area_m2_nominal":153.94,
    }


def summarize_records(wb,region):
    require("2007-2025" in wb.sheetnames,"NFI 2007-2025 sheet missing")
    sheet=wb["2007-2025"]
    # Previous audits found an occasionally stale declared worksheet dimension.
    sheet.reset_dimensions()
    it=sheet.iter_rows(values_only=True)
    names=[str(v).strip() if v is not None else "" for v in next(it)]
    require(len(names)==47 and len(set(names))==len(names)
            and REQUIRED.issubset(names),
            "NFI exact original 47-column sheet schema changed: "
            +repr(REQUIRED-set(names)))
    col={k:names.index(k) for k in REQUIRED}
    agg=Counter()
    periods={yr:Counter() for yr in WINDOWS}
    uniq={yr:set() for yr in WINDOWS}
    # These are descriptive sample counts, NOT unbiased Lulea forest areas.
    for row in it:
        agg["original_rows"]+=1
        val=lambda k:row[col[k]] if col[k]<len(row) else None
        year=number(val("Year"))
        x=number(val("Easting"))
        y=number(val("Northing"))
        if year is None or year!=int(year) or int(year) not in YEARS or x is None or y is None:
            agg["invalid_source_year_or_coordinate"]+=1
            continue
        agg["valid_sweref99_year_coordinates_national"]+=1
        if not region.covers(Point(x,y)):continue
        agg["working_Lulea_inside_plot_rows"]+=1
        invyear=inventory_year(val("Inventory_Date"))
        valid_date=invyear==int(year)
        if valid_date:agg["inventory_date_year_agrees_with_Year"]+=1
        else:agg["inventory_date_missing_or_mismatch"]+=1
        mh=number(val("MeanHeight"))
        standage=number(val("StandAge"))
        siteindex=number(val("SiteIndex"))
        sispecies=number(val("SISpecies"))
        dbh=number(val("MeanDbhAll"))
        basal=[number(val(field)) for field in FIELDS]
        valid_ba=(all(z is not None and z>=0 for z in basal) and
                  sum(basal)>0)
        valid_age=standage is not None and 0<=standage<=101
        old_topcoded=valid_age and standage==101
        weight_compatible=(mh is not None and mh>=7 and valid_age)
        valid_SIS=(siteindex is not None and siteindex>0 and
                   sispecies in (10,20))
        valid_dbh=dbh is not None and dbh>0
        if valid_ba:agg["positive_five_species_basal_sum"]+=1
        if valid_age:agg["valid_age_plot"]+=1
        if old_topcoded:agg["topcoded_gt100_age"]+=1
        if weight_compatible:agg["age_basal_weighted_height_ge7m"]+=1
        if valid_SIS:agg["positive_SIS_and_site_species_code"]+=1
        if valid_ba and weight_compatible and valid_SIS and valid_date and valid_dbh:
            agg["joint_field_reference_available_any_year"]+=1
        for anchor,years in WINDOWS.items():
            if int(year) not in years:continue
            cnt=periods[anchor]
            cnt["working_area_plot_rows"]+=1
            if valid_date:cnt["same_Year_and_Inventory_Date"]+=1
            if valid_ba:cnt["positive_five_species_basal_sum"]+=1
            if valid_age:cnt["valid_StandAge_0_to101"]+=1
            if old_topcoded:cnt["StandAge_101_topcoded"]+=1
            if weight_compatible:cnt["basal_weighted_StandAge_with_MeanHeight_ge7"]+=1
            if valid_dbh:cnt["positive_basal_weighted_MeanDbhAll_mm"]+=1
            if valid_SIS:cnt["SIS_positive_and_species_code_10_or20"]+=1
            if valid_ba and weight_compatible and valid_SIS and valid_date and valid_dbh:
                cnt["same_plot_all_key_reference_variables_including_topcoded_age"]+=1
                if not old_topcoded:
                    cnt["same_plot_non_topcoded_MeanAge_G_DGV_SIS_date"]+=1
            # Window uniqueness is descriptive, not repeated permanent plots.
            tract=val("TractID");plot=val("PlotID")
            if tract is not None and plot is not None:
                uniq[anchor].add((str(tract),str(plot),int(year)))
    require(agg["valid_sweref99_year_coordinates_national"]>40000,
            "Too few original nationwide source rows")
    require(agg["working_Lulea_inside_plot_rows"]>=200,
            "Too few original plots within working Lulea geometry")
    require(all(periods[yr]["working_area_plot_rows"]>0 for yr in WINDOWS),
            "No real NFI plots in one model-date window")
    require(agg["inventory_date_year_agrees_with_Year"]+
            agg["inventory_date_missing_or_mismatch"]==
            agg["working_Lulea_inside_plot_rows"],
            "Real inventory date source row partition unclosed")
    assert agg["joint_field_reference_available_any_year"]<=agg["positive_five_species_basal_sum"]
    result_windows=[]
    for yr,cnt in periods.items():
        n=cnt["working_area_plot_rows"]
        require(cnt["same_plot_all_key_reference_variables_including_topcoded_age"]<=n
                and cnt["same_plot_non_topcoded_MeanAge_G_DGV_SIS_date"]<=
                    cnt["same_plot_all_key_reference_variables_including_topcoded_age"],
                "Invalid NFI source window partition")
        result_windows.append({
            "nominal_map_year":yr,
            "source_inventory_years":list(WINDOWS[yr]),
            "plot_rows_if_at_least10":safe_count(n),
            "known_date_year_matches_if_at_least10":safe_count(cnt["same_Year_and_Inventory_Date"]),
            "positive_species_basal_area_if_at_least10":
                safe_count(cnt["positive_five_species_basal_sum"]),
            "age_valid_if_at_least10":safe_count(cnt["valid_StandAge_0_to101"]),
            "age_topcoded_gt100_if_at_least10":safe_count(cnt["StandAge_101_topcoded"]),
            "basal_weighted_age_for_MeanHeight_ge7_if_at_least10":
                safe_count(cnt["basal_weighted_StandAge_with_MeanHeight_ge7"]),
            "valid_SIS_with_site_species_if_at_least10":
                safe_count(cnt["SIS_positive_and_species_code_10_or20"]),
            "field_age_basal_G_and_SIS_same_plot_if_at_least10":
                safe_count(cnt["same_plot_all_key_reference_variables_including_topcoded_age"]),
            "field_non_topcoded_age_basal_G_SIS_same_plot_if_at_least10":
                safe_count(cnt["same_plot_non_topcoded_MeanAge_G_DGV_SIS_date"]),
            "unique_tract_plot_inventory_year_triplets_if_at_least10":
                safe_count(len(uniq[yr])),
            "min_count_published":MIN_PUBLIC,
            "window_counts_not_independent_of_other_window":True,
        })
    return {
        "original_rows":agg["original_rows"],
        "valid_national_sweref99_coordinate_year_rows":
            agg["valid_sweref99_year_coordinates_national"],
        "Lulea_working_area_plot_rows_if_at_least10":
            safe_count(agg["working_Lulea_inside_plot_rows"]),
        "all_years_joint_age_species_G_SIS_reference_if_at_least10":
            safe_count(agg["joint_field_reference_available_any_year"]),
        "inventory_windows":result_windows,
    }


def run(output,source=None):
    geo=json.loads((ROOT/"docs/data/lulea_boundary.geojson").read_text(
        encoding="utf-8"))
    require(geo.get("crs",{}).get("properties",{}).get("name")=="EPSG:4326",
            "Source boundary CRS not explicitly EPSG4326")
    require(len(geo.get("features",[]))==1,"Expected Lulea working boundary polygon")
    geom=shape(geo["features"][0]["geometry"])
    require(not geom.is_empty and geom.is_valid,
            "Working boundary source geometry invalid")
    lulea3006=geom_transform(
        Transformer.from_crs("EPSG:4326","EPSG:3006",always_xy=True).transform,
        geom)
    require(not lulea3006.is_empty and lulea3006.is_valid,
            "Full working boundary vertex reprojection invalid")

    wb=read_workbook(source)
    try:
        evidence=readme_claims(wb)
        counts=summarize_records(wb,lulea3006)
    finally:
        wb.close()
    report={
        "status":"REAL_SLU_TEMP_NFI_LULEA_AGE_AND_SPECIES_BASAL_OBSERVATION_AVAILABILITY_332_NOT_HEUREKA_GROWTH",
        "source_dataset":"SLU Swedish National Forest Inventory temporary plots 2007-2025",
        "source_documentation_url":DOC_URL,
        "workbook_source_url":"https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/swe_nfi_plotdata2.xlsx",
        "source_readme_claims":evidence,
        "working_boundary_source_crs":"EPSG:4326",
        "working_boundary_fully_reprojected_to":"EPSG:3006",
        "NFI_source_fields_directly_documented_epsg":3006,
        "original_Lulea_working_boundary_not_legal_boundary":True,
        "field_age_above_100_is_topcoded_and_not_exact":True,
        "field_standage_basal_weighted_only_if_meanheight_at_least7m":True,
        "Heureka_site_species_codes_differ_from_NFI_10_20":True,
        "observed_species_G_is_not_modelled_2015_species_volume_share":True,
        "source_2007_2025_windows_overlap_in_2016_2017":True,
        "source_NFI_temporary_plot_radius_m":7,
        "source_plot_area_m2":153.94,
        "raster_reference_grid_25m_cell_area_m2":625,
        "plot_circles_not_identical_to_single_25m_forest_cell":True,
        "field_source_plot_positions_not_exported":True,
        "source_training_overlap_with_SLU2010_and_SLU2015_models_verified_absent":False,
        "source_plot_coordinate_accuracy_for_2015_2018_verified":False,
        "source_inventory_date_aligned_to_model_scan_year_per_plot_verified":False,
        "sample_design_unbiased_for_Lulea_municipal_total":False,
        "raster_to_plot_spatial_sampling_completed":False,
        "exact_932539_Heureka_candidate_overlap_measured":False,
        "sampling_or_training_independent_validation_completed":False,
        "Heureka_importable_stand_register_rows_generated":False,
        "physical_annual_growth_or_biomass_V4_authorized":False,
        "V2_V3_changed":False,
        "minimum_public_group_count":MIN_PUBLIC,
        "private_coordinate_and_tract_id_row_data_never_serialized":True,
        **counts,
        "decision":(
            "Official Lulea NFI temporary plots supply real dated basal-weighted "
            "stand age for >=7m and per-species field basal areas. They are "
            "validation candidates, NOT fully evidenced stand registers or "
            "a 932539-cell same-mask match. Next use producer-confirmed exact "
            "plot geometry/training independence and actual matched raster "
            "sampling before any age/G correction or growth model."
        ),
    }
    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_text(json.dumps(report,indent=2,ensure_ascii=False,
                                 allow_nan=False)+"\n",encoding="utf-8")
    print("PR332_REAL_NFI_FIELD_DATA_AVAILABILITY",json.dumps({
        "working_area_plot_rows":counts["Lulea_working_area_plot_rows_if_at_least10"],
        "windows":counts["inventory_windows"],
        "source_EPSG":3006,"training_independence":False,"V4":False
    },ensure_ascii=False))
    print("PASS_REAL_NFI_SOURCE_332_NOT_VALIDATION_OR_PHYSICAL_GROWTH")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path)
    p.add_argument("--output",type=Path,required=True)
    opt=p.parse_args()
    run(opt.output,opt.source)
