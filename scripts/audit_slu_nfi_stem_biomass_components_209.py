#!/usr/bin/env python3
"""Real SLU NFI temporary plot readiness for above-stump Marklund functions.

Read public XLSX and publish only coarse annual counts and flags. No plot rows,
coordinates or identifiers. Do not equate selected RS validation plots with
NFI design-weighted population, or imply independent GIS-model validation.
"""
from __future__ import annotations
import argparse,collections,datetime,io,json,math,urllib.request
from pathlib import Path
import openpyxl
from audit_slu_nfi_plot_columns_206 import SOURCE,LIMIT

SPECIES=("Pine","Contorta","Spruce","Birch","OtherDec")
FIELDS=("Year","MeanDbhAll","MeanHeight","StandAge","SiteIndex","SISpecies",
        "DwStem","DwBranch","DwRootStump")+tuple(
            "NoStems"+s for s in SPECIES)+tuple("MeanDbh"+s for s in SPECIES)
MIN_COUNT=20

def positive(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0
def nonnegative(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0

def audit_rows(header,rows):
    if len(set(header))!=len(header):raise ValueError("Duplicate field names")
    if not set(FIELDS).issubset(header):
        raise ValueError("Official NFI source changed; missing "+str(sorted(set(FIELDS)-set(header))))
    col={key:header.index(key) for key in FIELDS}
    annual=collections.Counter()
    valid=collections.Counter()
    topage=collections.Counter()
    for row in rows:
        try:
            year=row[col["Year"]]
            if not isinstance(year,(float,int)) or isinstance(year,bool) or int(year)!=year or not 2007<=year<=2025:
                continue
            year=int(year)
            get=lambda k:row[col[k]] if len(row)>col[k] else None
            annual[year]+=1
            stems=[get("NoStems"+sp) for sp in SPECIES]
            diameters=[get("MeanDbh"+sp) for sp in SPECIES]
            # NoStems can be zero for absent species; all five numeric entries
            # required to form a meaningful observed species-stem profile.
            stem_complete=all(nonnegative(x) for x in stems)
            stem_positive=stem_complete and sum(stems)>0
            dbh_any=any(positive(x) for x in diameters)
            species_pairs=any(positive(dbh) and positive(n) for dbh,n in zip(diameters,stems))
            age=positive(get("StandAge")) and get("StandAge")<=101
            site=positive(get("SiteIndex")) and get("SISpecies") in (10,20)
            dry=nonnegative(get("DwStem")) and nonnegative(get("DwBranch"))
            total=positive(get("DwStem")) or positive(get("DwBranch"))
            # These are source variables in kg DM/ha; above-stump
            # includes stems + branches including needles, not belowground.
            biomass_ok=dry and total
            joint=stem_positive and species_pairs and age and site and biomass_ok and positive(get("MeanHeight"))
            flags={
                "five_stem_species_fields_nonnegative":stem_complete,
                "all_species_stems_sum_positive":stem_positive,
                "at_least_one_species_dbh_positive":dbh_any,
                "at_least_one_species_stems_dbh_pair":species_pairs,
                "stand_age_positive_including_topcoded_101":age,
                "stand_age_uncensored_less_than_101":age and get("StandAge")<101,
                "site_index_and_species_10_or_20":site,
                "dw_stem_and_branch_nonnegative":dry,
                "above_stump_marklund_components_at_least_one_positive":biomass_ok,
                "all_variables_jointly_eligible_for_diagnostic":joint,
            }
            for key,ok in flags.items():valid[(year,key)]+=int(ok)
            topage[year]+=int(age and get("StandAge")==101)
        except (ValueError,TypeError):
            # For source anomalies, count only the year, not a fictional valid record.
            continue
    if sum(annual.values())<100:raise ValueError("Unrecognized workbook or too few real source observations")
    keys=sorted({key for _,key in valid})
    result=[]
    for year in range(2007,2026):
        n=annual[year]
        if n<MIN_COUNT:continue
        row={"year":year,"plot_rows":n,
             "valid_by_requirement":{key:valid[(year,key)] for key in keys},
             "topcoded_age_101_count":topage[year]}
        assert all(0<=v<=n for v in row["valid_by_requirement"].values())
        assert row["valid_by_requirement"]["all_variables_jointly_eligible_for_diagnostic"]<=min(
            row["valid_by_requirement"]["all_species_stems_sum_positive"],
            row["valid_by_requirement"]["site_index_and_species_10_or_20"],
            row["valid_by_requirement"]["above_stump_marklund_components_at_least_one_positive"])
        result.append(row)
    return {
        "annual_rows":result,
        "valid_year_plot_rows_all_years":sum(annual.values()),
        "annual_rows_not_published_if_less_than_20":True,
        "same_plot_measures_exist_but_are_not_same_stand_time_series":True,
    }
def read_real(source):
    book=openpyxl.load_workbook(io.BytesIO(source),read_only=True,data_only=True)
    sheet=book["2007-2025"]
    sheet.reset_dimensions()
    it=sheet.iter_rows(values_only=True)
    header=[str(x).strip() if x is not None else "" for x in next(it)]
    result=audit_rows(header,it)
    book.close()
    return result
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    o={
      "status":"REAL_SLU_TEMPORARY_NFI_STEM_ALLOMETRIC_COMPONENT_AVAILABILITY_NOT_MODEL",
      "source_url":SOURCE,
      "retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "official_readme_source_units":{
         "NoStemsSpecies":"stems_per_hectare",
         "MeanDbhSpecies":"millimetres_basal_area_weighted",
         "SiteIndex":"metres",
         "StandAge":"years_topcoded_101_above_100",
         "DwStem":"kg_DM_per_ha_Marklund_stem_including_bark",
         "DwBranch":"kg_DM_per_ha_Marklund_branches_including_needles_excluding_leaves",
         "DwRootStump":"kg_DM_per_ha_Petersson_Stahl_belowground_excluded"},
      "data_file_download_verified":False,
      "joint_validated_source_field_definition_not_individual_tree_measurements":True,
      "tree_level_diameter_distribution_observed":False,
      "biomass_above_stump_definition":"DwStem + DwBranch; roots/stumps excluded",
      "marklund_components_are_modelled_from_field_tree_data_not_independent_biomass_truth":True,
      "plot_sample_design_unbiased_for_lulea":False,
      "plot_independence_from_SLU_map_training_verified":False,
      "repeated_measurement_panel_verified":False,
      "real_lulea_stem_density_predicted":False,
      "historical_biomass_2003_2018_computed":False,
      "no_coordinates_or_plot_records_in_output":True,
    }
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-NFI-allometry-readiness/1.0"})
        with urllib.request.urlopen(req,timeout=80) as resp:
            cl=resp.headers.get("Content-Length")
            if cl and int(cl)>LIMIT:raise ValueError("Official SLU workbook exceeded cap")
            data=resp.read(LIMIT+1)
        if len(data)>LIMIT or not data.startswith(b"PK"):
            raise ValueError("Not a verifiable XLSX under download limit")
        o.update(read_real(data))
        o["data_file_download_verified"]=True
    except Exception as exc:
        o["status"]="SLU_TEMPORARY_NFI_STEM_ALLOMETRY_SOURCE_NOT_VERIFIED"
        o["error"]=str(exc)[:350]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SLU_NFI_STEM_ALLOMETRY_SOURCE_QA",json.dumps({
       "status":o["status"],"year_groups":len(o.get("annual_rows",[])),
       "source_records":o.get("valid_year_plot_rows_all_years")}))
if __name__=="__main__":main()
