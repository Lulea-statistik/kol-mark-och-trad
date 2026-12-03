#!/usr/bin/env python3
"""Ablate covariate groups for published SLU NFI Marklund-proxy benchmark.

All comparisons use IDENTICAL 2010/2015/2018 holdouts and all baseline plots,
split by TractID; outputs are aggregate metrics, no individual plot IDs,
positions, predictions or downloadable fitted model weights. Not independent
field-weighed biomass and not a Lulea GIS prediction.
"""
from __future__ import annotations
import argparse,datetime,io,json,urllib.request
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from pilot_nfi_grouped_marklund_proxy_210 import (
    SOURCE,LIMIT,BASE,EXTENDED,STEMS,DBH,BASAL,
    read_arrays,fit_predict,summary
)
BASELINE=tuple(BASE)
GROUPS={
  "volume_height_Dgv_baseline":BASELINE,
  "plus_stem_count":BASELINE+tuple(STEMS),
  "plus_species_Dgv":BASELINE+tuple(DBH),
  "plus_basal_area":BASELINE+tuple(BASAL),
  "plus_stand_age":BASELINE+("StandAge",),
  "plus_site_index_and_site_species":BASELINE+("SiteIndex","SISpecies"),
  "plus_all_structure_excluding_age_SI":BASELINE+tuple(STEMS)+tuple(DBH)+tuple(BASAL),
  "plus_all_structure_and_age":BASELINE+tuple(STEMS)+tuple(DBH)+tuple(BASAL)+("StandAge",),
  "plus_all_structure_and_SI":BASELINE+tuple(STEMS)+tuple(DBH)+tuple(BASAL)+("SiteIndex","SISpecies"),
  "full_model_PR210":tuple(EXTENDED),
}
def test_partitions(x,y,years,tracts):
    a,b=next(GroupShuffleSplit(n_splits=1,test_size=.20,random_state=210).split(x,y,tracts))
    if set(tracts[a])&set(tracts[b]):
        raise AssertionError("TractID sharing across baseline train/test")
    hold=np.where(years==2018)[0]
    train=np.where((years!=2018)&(~np.isin(tracts,tracts[hold])))[0]
    if set(tracts[train])&set(tracts[hold]):
        raise AssertionError("2018 temporal test tract was used in train")
    return {"grouped":(a,b),"year_2018":(train,hold)}
def experiment(x,y,years,tracts):
    parts=test_partitions(x,y,years,tracts)
    results={}
    for split,(train,test) in parts.items():
        if len(train)<500 or len(test)<500:
            raise ValueError("Insufficient independent plot groups")
        values={}
        for name,features in GROUPS.items():
            pred=fit_predict(x,y,train,test,features)
            row=summary(y[test],pred)
            row["predictors_used"]=list(features)
            values[name]=row
        base=values["volume_height_Dgv_baseline"]
        full=values["full_model_PR210"]
        results[split]={
            "train_plots":int(len(train)),"test_plots":int(len(test)),
            "train_tracts":int(len(set(tracts[train]))),
            "test_tracts":int(len(set(tracts[test]))),
            "shared_tracts":0,
            "train_excludes_year_2018":bool(split=="year_2018"),
            "model_results":values,
            "full_minus_baseline_MAE_tTS_ha":round(full["mae_tTS_per_ha"]-base["mae_tTS_per_ha"],4),
            "full_improvement_pct":round((base["mae_tTS_per_ha"]-full["mae_tTS_per_ha"])/base["mae_tTS_per_ha"]*100,2)
        }
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    o={
      "status":"REAL_SLU_NFI_MARKLUND_PROXY_TRACT_HOLDOUT_COVARIATE_ABLATION_NOT_HISTORICAL_GROWTH",
      "source_url":SOURCE,
      "retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "real_source_model_run_verified":False,
      "PR210_split_reproduced":True,
      "target":"(DwStem+DwBranch)/1000: modelled Marklund above-stump tTS/ha",
      "biomass_independently_weighed_in_field":False,
      "all_test_plots_identical_for_all_feature_groups":True,
      "diameter_is_basal_area_weighted_not_quadratic":True,
      "topcoded_age_101_not_exact_age":True,
      "fitted_model_transport_to_Lulea_verified":False,
      "training_plots_independent_from_SLU_raster_training_verified":False,
      "age_and_SI_predictors_per_25m_cell_temporally_verified":False,
      "stem_count_25m_raster_available":False,
      "species_specific_basal_area_25m_rasters_available":False,
      "historical_tree_growth_estimated":False,
      "no_plot_coordinates_or_predictions_exported":True,
      "new_biomass_v2_created":False,
      "ablation_groups":{key:list(v) for key,v in GROUPS.items()},
    }
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-biomass-allometry-ablation-211/1.0"})
        with urllib.request.urlopen(req,timeout=80) as r:
            length=r.headers.get("Content-Length")
            if length and int(length)>LIMIT:raise ValueError("Official XLSX exceeds approved limit")
            raw=r.read(LIMIT+1)
        if len(raw)>LIMIT or not raw.startswith(b"PK"):
            raise ValueError("Official XLSX inaccessible/format unsupported")
        x,y,years,tracts,topcoded,rejected=read_arrays(raw)
        o["accepted_plot_rows"]=len(y)
        o["rejected_plot_rows"]=rejected
        o["topcoded_age_101_accepted_rows"]=topcoded
        o["tests"]=experiment(x,y,years,tracts)
        for key in ("grouped","year_2018"):
            if not set(o["tests"][key]["model_results"])==set(GROUPS):
                raise ValueError("Incomplete feature-set comparison")
        o["real_source_model_run_verified"]=True
    except Exception as e:
        o["status"]="SLU_NFI_MARKLUND_ABLATION_SOURCE_OR_MODEL_NOT_VERIFIED"
        o["error"]=str(e)[:320]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("REAL_NFI_MARKLUND_ABLATION",json.dumps({
      "status":o["status"],"plots":o.get("accepted_plot_rows"),
      "grouped_delta":o.get("tests",{}).get("grouped",{}).get("full_improvement_pct"),
      "2018_delta":o.get("tests",{}).get("year_2018",{}).get("full_improvement_pct")}))
if __name__=="__main__":main()
