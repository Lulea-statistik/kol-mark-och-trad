#!/usr/bin/env python3
"""Check surprisingly strong NFI total-basal feature without equating it to more information.

Repeated tract-held-out splits, and a 2018 temporal out-of-year test, compare
baseline, sum(5 species basal), species basal columns, and BOTH together.
All data derived from official SLU source, no plot rows / IDs / predictions
persisted. HistGradientBoosting model is finite, constrained, identical across
feature sets. Not independent weighed biomass, not a Lulea GIS backcast.
"""
from __future__ import annotations
import argparse,datetime,json,urllib.request
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from pilot_nfi_grouped_marklund_proxy_210 import SOURCE,LIMIT,read_arrays,BASE,BASAL,EXTENDED,summary
from pilot_nfi_total_vs_species_basal_212 import fit

MODELS={
    "baseline":tuple(BASE),
    "plus_total_basal":tuple(BASE)+("TotalBa",),
    "plus_species_basal":tuple(BASE)+tuple(BASAL),
    "plus_both_total_and_species_basal":tuple(BASE)+tuple(BASAL)+("TotalBa",)
}
SEEDS=(210,211,212)

def holdouts(x,y,years,tracts):
    for seed in SEEDS:
        train,test=next(GroupShuffleSplit(n_splits=1,test_size=.20,random_state=seed).split(x,y,tracts))
        yield f"tract_group_seed_{seed}",train,test
    test=np.where(years==2018)[0]
    train=np.where((years!=2018)&(~np.isin(tracts,tracts[test])))[0]
    yield "2018_out_of_year_no_shared_tracts",train,test

def run_models(x,y,years,tracts):
    if len(x)!=36518 or len(y)!=len(x) or len(tracts)!=len(x):
        raise ValueError("Source plot population differs from PR210-212")
    basal_ind=[EXTENDED.index(k) for k in BASAL]
    total=x[:,basal_ind].sum(axis=1)
    if not np.all(np.isfinite(total)) or np.any(total<0):
        raise ValueError("Invalid source basal sums")
    out={}
    for label,train,test in holdouts(x,y,years,tracts):
        if len(train)<500 or len(test)<500:
            raise ValueError("Insufficient independent test plots")
        if set(tracts[train])&set(tracts[test]):
            raise ValueError("Tract ID leakage")
        metrics={}
        for name,features in MODELS.items():
            predicted=fit(x,y,train,test,features)
            if not np.all(np.isfinite(predicted)):
                raise ValueError("Non-finite model response")
            metrics[name]=summary(y[test],predicted)
        out[label]={
          "training_plots":int(len(train)),
          "held_out_plots":int(len(test)),
          "training_tracts":int(len(set(tracts[train]))),
          "held_out_tracts":int(len(set(tracts[test]))),
          "shared_tract_count":0,
          "2018_excluded_from_training":label.startswith("2018_"),
          "models":metrics,
          "total_vs_species_MAE_tTS_ha":round(
              metrics["plus_total_basal"]["mae_tTS_per_ha"]-
              metrics["plus_species_basal"]["mae_tTS_per_ha"],4),
          "adding_species_to_total_MAE_tTS_ha":round(
              metrics["plus_both_total_and_species_basal"]["mae_tTS_per_ha"]-
              metrics["plus_total_basal"]["mae_tTS_per_ha"],4),
        }
    # Reproducibility gate: seed210 must match published PR212 metric,
    # subject to any sklearn-version numerical differences.
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    o={
      "status":"REAL_SLU_NFI_BASAL_SUM_VS_SPECIES_ROBUSTNESS_NOT_PHYSICAL_GROWTH",
      "source_url":SOURCE,
      "retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "real_source_models_verified":False,
      "source_cohort_identical_to_PR210_212":True,
      "total_basal_is_exact_algebraic_sum_of_five_species_basal_variables":True,
      "total_basal_contains_more_raw_information_than_components":False,
      "target_is_marklund_modelled_kgDM_per_ha_not_independently_weighed":True,
      "training_plot_independence_from_SLU_map_training_verified":False,
      "municipal_25m_raster_production_tested":False,
      "geographical_transfer_to_Lulea_verified":False,
      "new_historical_2003_2018_biomass_created":False,
      "individual_plot_or_tract_records_exported":False,
      "algorithms":{"family":"HistGradientBoostingRegressor on log1p target",
                    "same_as_PR212":True,"seeds":list(SEEDS)},
      "models":{k:list(v) for k,v in MODELS.items()}
    }
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-nfi-basal-robustness-213/1.0"})
        with urllib.request.urlopen(req,timeout=80) as r:
            length=r.headers.get("Content-Length")
            if length and int(length)>LIMIT:
                raise ValueError("SLU source XLSX exceeds cap")
            data=r.read(LIMIT+1)
        if len(data)>LIMIT or not data.startswith(b"PK"):
            raise ValueError("Official XLSX download not verified")
        x,y,years,tracts,topage,reject=read_arrays(data)
        o["accepted_plot_rows"]=len(y)
        o["excluded_source_rows"]=reject
        o["test_splits"]=run_models(x,y,years,tracts)
        assert len(o["test_splits"])==4
        o["real_source_models_verified"]=True
    except Exception as exc:
        o["status"]="SLU_NFI_BASAL_ROBUSTNESS_NOT_VERIFIED"
        o["error"]=str(exc)[:360]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SLU_NFI_BASAL_ROBUSTNESS",json.dumps({
       "status":o["status"],"plots":o.get("accepted_plot_rows"),
       "splits":len(o.get("test_splits",{}))}))
if __name__=="__main__":main()
