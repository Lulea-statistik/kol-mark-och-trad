#!/usr/bin/env python3
"""Audit independent, temporally labelled inputs for a historical stand-age model.

This tests actual remote GeoTIFF headers, never assumes that height=age, and
NEVER uses 2025 age as observed age in 2018 or the 2010 biomass raster.
No arbitrary age back-subtraction or forest biomass reconstruction.
"""
from __future__ import annotations
import argparse,datetime,json
from pathlib import Path
from audit_sgd2_2015_growth_inputs import audit_one

SOURCES={
 "2015_model_height":{
   "url":"https://gis.slu.se/data/slu_forest_map/2015/data/HGV_leaf.tif",
   "nominal_year":2015,"kind":"modelled_tree_height",
   "role":"HEIGHT_ONLY_NOT_STAND_AGE","expected_res_m":12.5},
 "2015_model_diameter":{
   "url":"https://gis.slu.se/data/slu_forest_map/2015/data/DGV_leaf.tif",
   "nominal_year":2015,"kind":"modelled_diameter",
   "role":"DIAMETER_ONLY_NOT_STAND_AGE","expected_res_m":12.5},
 "sgd2_height":{
   "url":"https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_HGV.tif",
   "nominal_year":None,"kind":"modelled_tree_height",
   "role":"OMDREV2_HEIGHT_NOT_STAND_AGE","expected_res_m":10.0},
 "sgd2_diameter":{
   "url":"https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_DGV.tif",
   "nominal_year":None,"kind":"modelled_diameter",
   "role":"OMDREV2_DIAMETER_NOT_STAND_AGE","expected_res_m":10.0},
 "sgd2_2025_age_tall":{
   "url":"https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/alder/SGD2_alder_2025_tall.tif",
   "nominal_year":2025,"kind":"modelled_age",
   "role":"2025_AGE_NOT_A_2018_OBSERVATION","expected_res_m":10.0},
 "sgd2_2025_age_gran":{
   "url":"https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/alder/SGD2_alder_2025_gran.tif",
   "nominal_year":2025,"kind":"modelled_age",
   "role":"2025_AGE_NOT_A_2018_OBSERVATION","expected_res_m":10.0},
 "independent_2025_age_pine":{
   "url":"https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/PINE_AGE_2025.tif",
   "nominal_year":2025,"kind":"independent_modelled_age",
   "role":"SEPARATE_2025_PRODUCT_NOT_2018","expected_res_m":10.0},
 "independent_2025_age_spruce":{
   "url":"https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/SPRUCE_AGE_2025.tif",
   "nominal_year":2025,"kind":"independent_modelled_age",
   "role":"SEPARATE_2025_PRODUCT_NOT_2018","expected_res_m":10.0}
}

def run(out):
    result={name:audit_one(name,meta) for name,meta in SOURCES.items()}
    for name,item in result.items():
        item["age_2018_observed"]=False
        item["age_2015_observed"]=False
        item["usable_for_historical_backcast"]=False
        item["reason"]="Date, product model identity and species/site-dependent height-age relation are not independently validated"
    q={"status":"REAL_REMOTE_AGE_PROXY_CANDIDATE_METADATA_AUDIT",
       "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "source_count":len(result),
       "metadata_verified_count":sum(x["remote_raster_metadata_status"]=="VERIFIED_GEOMETRY_AND_NODATA" for x in result.values()),
       "sources":result,
       "age_2025_is_age_2018":False,
       "height_is_age":False,
       "2010_model_used":False,
       "historical_volume_biomass_generated":False,
       "next_research":["Validate modelled 2025 age using independent dated harvest and a pre-2025 forest inventory",
          "Verify which image/laser collection year generated height and diameter layers",
          "Quantify height and diameter as independent covariates on same cells, not as tree age",
          "Find verified forest age in 2015-2018 or age-growth calibration with field plots",
          "Estimate uncertainty and exclude harvested/temporarily treeless locations in age comparisons"],
       "warning":"HTTP 404 from /vsicurl/ is transport/access information only, not proof the URL is absent. All actual raster headers are independently checked."}
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(q,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("AGE_PROXY_CANDIDATE_AUDIT",json.dumps({"verified":q["metadata_verified_count"],"total":q["source_count"],
       "statuses":{k:x["remote_raster_metadata_status"] for k,x in result.items()}},ensure_ascii=False))
    return q

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    run(p.parse_args().output)
if __name__=="__main__":main()
