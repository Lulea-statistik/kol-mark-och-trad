#!/usr/bin/env python3
"""PR258: empirical NFI field-reference availability, not image-map validation.

Public result contains only aggregate YEAR and AGE-BIN counts (national).
No plot coordinates, IDs, model predictions, or municipal estimators exported.
"""
from __future__ import annotations
from collections import Counter
import argparse
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE="https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/swe_nfi_plotdata2.xlsx"
BINS=(("0-19",0,20),("20-39",20,40),("40-59",40,60),("60-79",60,80),("80-100",80,101))
REQUIRED=("Year","StandAge","Inventory_Date","Easting","Northing","SiteIndex","SISpecies","DwStem","DwBranch","DwRootStump")
MAX_BYTES=60*1024*1024

def group(age):
    if age==101:return "101+ top-coded"
    for label,lo,hi in BINS:
        if lo<=age<hi:return label
    return None

def analyze_rows(rows):
    counts=Counter()
    age=Counter()
    eligible=Counter()
    missing=Counter()
    for rec in rows:
        try:year=int(rec["Year"])
        except (ValueError,TypeError):
            missing["bad_year"]+=1
            continue
        if not 2007<=year<=2025:
            missing["out_of_range_year"]+=1
            continue
        counts[year]+=1
        raw=rec.get("StandAge")
        try:v=float(raw)
        except (TypeError,ValueError):
            missing["bad_age"]+=1
            continue
        if not (0<=v<=101):
            missing["age_outside_documented_bounds"]+=1
            continue
        label=group(v)
        if label is None:
            missing["invalid_age_group"]+=1
            continue
        age[(year,label)]+=1
        for anchor in (2010,2015,2018):
            if abs(year-anchor)<=2:eligible[anchor]+=1
    return {"by_year":[{"year":year,"plots":counts[year],
                         "valid_age_plots":sum(n for (yr,_),n in age.items() if yr==year)}
                        for year in range(2007,2026)],
            "by_age_class_national":[{"age_class":label,"plots":sum(v for (y,l),v in age.items() if l==label)}
                                      for label,_,_ in BINS]+
                                     [{"age_class":"101+ top-coded","plots":sum(v for (y,l),v in age.items() if l=="101+ top-coded")}],
            "anchor_window_valid_age_counts":[{"nominal_anchor":a,"field_year_min":a-2,"field_year_max":a+2,"valid_age_plots":eligible[a]} for a in (2010,2015,2018)],
            "missing_or_excluded":dict(missing),
            "total_plots_with_valid_age":sum(age.values()),
            "topcoded_101_count":sum(v for (y,l),v in age.items() if l=="101+ top-coded")}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,help="Local copy of exact SLU workbook; if omitted fetch from official HTTPS URL")
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    from openpyxl import load_workbook
    if args.source:
        if args.source.stat().st_size>MAX_BYTES:raise ValueError("Unexpected workbook size")
        wb=load_workbook(args.source,read_only=True,data_only=True)
    else:
        request=Request(SOURCE,headers={"User-Agent":"Lulea-statistik-nfi-audit/1.0"})
        with urlopen(request,timeout=90) as response:
            content=response.read(MAX_BYTES+1)
        if len(content)>MAX_BYTES:raise ValueError("Source XLSX too large")
        wb=load_workbook(io.BytesIO(content),read_only=True,data_only=True)
    try:
        if "2007-2025" not in wb.sheetnames:raise ValueError("SLU reference sheet missing")
        ws=wb["2007-2025"]
        iterator=ws.iter_rows(values_only=True)
        headers=tuple(str(v).strip() if v is not None else "" for v in next(iterator))
        if not set(REQUIRED).issubset(set(headers)):
            raise ValueError("Source schema changed: "+repr(set(REQUIRED)-set(headers)))
        lookup={name:headers.index(name) for name in REQUIRED}
        # Only required fields in memory. NO original coordinates/plot IDs in exported output.
        def rows():
            for record in iterator:
                yield {"Year":record[lookup["Year"]] if lookup["Year"]<len(record) else None,
                       "StandAge":record[lookup["StandAge"]] if lookup["StandAge"]<len(record) else None}
        result=analyze_rows(rows())
    finally:
        wb.close()
    result.update({
      "status":"REAL_SLU_NFI_TEMP_PLOTS_FIELD_AGE_AVAILABILITY_NOT_RASTER_VALIDATION",
      "source_url":SOURCE,
      "sheet":"2007-2025",
      "nominal_coverage":"2007-2025",
      "stand_age_101_is_top_coded":True,
      "plot_year_is_inventory_year_not_raster_acquisition_year":True,
      "age_over_100_cannot_be_validated_at_exact_age_with_this_workbook":True,
      "selection_excludes_boundary_plots":True,
      "plots_may_have_been_used_to_train_SLUs_mapping_products":True,
      "independent_of_GIS_training_proven":False,
      "valid_for_municipal_means_or_totals":False,
      "no_coordinates_plot_IDs_or_rows_published":True,
      "no_lulea_subset_or_raster_overlap_measured":True,
      "no_2000_2005_field_reference_in_this_workbook":True,
      "physical_biomass_growth_model_created":False
    })
    if result["total_plots_with_valid_age"]<=0:raise ValueError("No empirical ages found")
    if result["total_plots_with_valid_age"]+sum(result["missing_or_excluded"].values())<sum(x["plots"] for x in result["by_year"]):
        raise ValueError("Row count mismatch")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_SLU_NFI_AGE_ELIGIBILITY_258",result["total_plots_with_valid_age"])

def synthetic_test():
    sample=[{"Year":2010,"StandAge":25},{"Year":2018,"StandAge":101},{"Year":2018,"StandAge":110},{"Year":2005,"StandAge":35},{"Year":2025,"StandAge":0}]
    result=analyze_rows(sample)
    assert result["total_plots_with_valid_age"]==3
    assert result["topcoded_101_count"]==1
    assert result["missing_or_excluded"]["out_of_range_year"]==1
    assert result["missing_or_excluded"]["age_outside_documented_bounds"]==1
    assert sum(x["plots"] for x in result["by_year"])==4
    print("PASS_SYNTHETIC_258")

if __name__=="__main__":
    synthetic_test()
    main()
