#!/usr/bin/env python3
"""Verify yearwise availability of plot-level mean DBH; not individual tree lists.

Read all rows of official SLU source XLSX. Export only aggregated counts by
year (minimum public cell size 20), never coordinates, plot IDs or observations.
Do NOT turn these remote sensing validation plots into municipality totals.
"""
from __future__ import annotations
import argparse,collections,datetime,io,json,math,urllib.request
from pathlib import Path
import openpyxl
from audit_slu_nfi_plot_columns_206 import SOURCE,LIMIT

FIELDS=("MeanDbhAll","MeanDbhPine","MeanDbhSpruce","MeanDbhBirch",
        "MeanDbhContorta","MeanDbhOtherDec","MeanHeight")
MIN_GROUP=20

def positive_numeric(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0

def summarize_table(headers, rows, min_group=MIN_GROUP):
    if len(set(headers))!=len(headers):raise ValueError("Duplicated column labels")
    expected=set(FIELDS)|{"Year"}
    if not expected.issubset(headers):
        raise ValueError("Official data missing expected named plot mean fields: "+str(sorted(expected-set(headers))))
    pos={name:headers.index(name) for name in expected}
    count=collections.Counter()
    valid=collections.Counter()
    valid_joint=collections.Counter()
    invalid_year=0
    for row in rows:
        year=row[pos["Year"]] if pos["Year"]<len(row) else None
        if not isinstance(year,(int,float)) or isinstance(year,bool) or int(year)!=year or not 2007<=year<=2025:
            invalid_year+=1
            continue
        year=int(year)
        count[year]+=1
        found={field:positive_numeric(row[pos[field]] if pos[field]<len(row) else None) for field in FIELDS}
        for field in FIELDS:
            valid[(year,field)]+=int(found[field])
        valid_joint[year]+=int(found["MeanDbhAll"] and found["MeanHeight"])
    if not count:raise ValueError("No verifiable 2007-2025 rows")
    years=[]
    suppressed=0
    for year in range(2007,2026):
        n=count[year]
        if n<min_group:
            suppressed+=int(n>0)
            continue
        years.append({
          "year":year,
          "plot_rows":n,
          "positive_numeric_by_mean_variable":{f:valid[(year,f)] for f in FIELDS},
          "positive_numeric_mean_dbh_and_height":valid_joint[year],
          "individual_trees_in_rows_verified":False,
          "diameter_distribution_observed":False,
          "stems_per_hectare_observed":False,
        })
    for obj in years:
        assert all(0<=v<=obj["plot_rows"] for v in obj["positive_numeric_by_mean_variable"].values())
        assert obj["positive_numeric_mean_dbh_and_height"]<=min(
             obj["positive_numeric_by_mean_variable"]["MeanDbhAll"],
             obj["positive_numeric_by_mean_variable"]["MeanHeight"])
    return {"years":years,"total_plot_rows_with_verifiable_year":sum(count.values()),
            "invalid_year_rows":invalid_year,"years_suppressed_below_20_rows":suppressed,
            "all_individual_tree_data_unverified":True}

def audit(data):
    wb=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=True)
    sheet=wb["2007-2025"]
    sheet.reset_dimensions()
    it=sheet.iter_rows(values_only=True)
    headers=next(it)
    if not headers:raise ValueError("No first-row headers")
    normalized=[str(x).strip() if x is not None else "" for x in headers]
    result=summarize_table(normalized,it)
    wb.close()
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o={
      "status":"REAL_SLU_TEMPORARY_NFI_PLOT_MEAN_DIAMETER_YEARWISE_COMPLETENESS",
      "source_url":SOURCE,
      "retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "access_or_format_verified":False,
      "source_variable_definition_from_readme_verified":False,
      "mean_dbh_unit_verified":False,
      "plot_rows_are_individual_trees":False,
      "stems_per_hectare_estimated":False,
      "diameter_class_distribution_estimated":False,
      "sample_is_design_weighted_for_Lulea":False,
      "raster_model_training_independence_verified":False,
      "lulea_tree_biomass_backcast_performed":False,
      "restricted_to_mean_dbh_and_height_completeness":True,
      "privacy_no_plot_rows_or_coordinates_published":True,
    }
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-nfi-diameter-completeness/1.0"})
        with urllib.request.urlopen(req,timeout=80) as resp:
            length=resp.headers.get("Content-Length")
            if length and int(length)>LIMIT:raise ValueError("Official XLSX exceeds download cap")
            data=resp.read(LIMIT+1)
        if len(data)>LIMIT or not data.startswith(b"PK"):
            raise ValueError("Official XLSX not verifiable within cap")
        o.update(audit(data))
        o["access_or_format_verified"]=True
    except Exception as e:
        o["status"]="SLU_NFI_YEARWISE_AVAILABILITY_NOT_VERIFIED"
        o["error"]=str(e)[:360]
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SLU_NFI_MEAN_DBH_COMPLETENESS",json.dumps({
      "status":o["status"],"year_groups":len(o.get("years",[])),
      "rows":o.get("total_plot_rows_with_verifiable_year")}))
if __name__=="__main__":main()
