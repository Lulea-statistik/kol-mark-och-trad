#!/usr/bin/env python3
"""Compare plot total basal area versus species basal area for Marklund proxy.

Real SLU temporary NFI plots; identical held-out TractID and entire 2018
tests as PR210/211. This is NOT a GIS raster model nor independent field
biomass. Only aggregate metrics, never sample records, plot IDs or weights.
"""
from __future__ import annotations
import argparse,datetime,json,math,urllib.request
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from pilot_nfi_grouped_marklund_proxy_210 import (
    SOURCE,LIMIT,read_arrays,BASE,BASAL,EXTENDED,summary
)
from pilot_nfi_marklund_covariate_ablation_211 import test_partitions

EXPERIMENTS={
 "baseline_volume_height_Dgv":tuple(BASE),
 "baseline_plus_total_basal_area":tuple(BASE)+("TotalBa",),
 "baseline_plus_species_basal_area":tuple(BASE)+tuple(BASAL),
 "baseline_plus_total_basal_area_age_SI":tuple(BASE)+("TotalBa","StandAge","SiteIndex","SISpecies"),
}
def fit(x,y,train,test,fields):
    # append total basal as a DERIVED sum of existing per-species BA fields
    assert x.shape[1]==len(EXTENDED)
    assert np.isfinite(x).all()
    # all five basal fields use the same source physical unit per plot
    basal_indices=[EXTENDED.index(k) for k in BASAL]
    total=x[:,basal_indices].sum(axis=1)
    if np.any(total<0) or not np.isfinite(total).all():
        raise ValueError("Invalid source basal sums")
    indices=[EXTENDED.index(k) for k in fields if k!="TotalBa"]
    xx=x[:,indices]
    if "TotalBa" in fields:
        xx=np.column_stack((xx,total))
    model=HistGradientBoostingRegressor(
        loss="squared_error",max_iter=100,learning_rate=.075,
        max_leaf_nodes=15,min_samples_leaf=40,
        l2_regularization=1.,random_state=210)
    model.fit(xx[train],np.log1p(y[train]))
    return np.maximum(0.,np.expm1(model.predict(xx[test])))

def compare(x,y,years,tracts):
    parts=test_partitions(x,y,years,tracts)
    report={}
    for split,(train,test) in parts.items():
        if len(train)<500 or len(test)<500:
            raise ValueError("Too few independent sample units for evaluation")
        if set(tracts[train])&set(tracts[test]):
            raise ValueError("Tract leakage")
        metrics={}
        for name,fields in EXPERIMENTS.items():
            pred=fit(x,y,train,test,fields)
            metrics[name]=summary(y[test],pred)
        baseline=metrics["baseline_volume_height_Dgv"]["mae_tTS_per_ha"]
        total=metrics["baseline_plus_total_basal_area"]["mae_tTS_per_ha"]
        spec=metrics["baseline_plus_species_basal_area"]["mae_tTS_per_ha"]
        report[split]={
            "train_plots":len(train),"test_plots":len(test),
            "train_tracts":len(set(tracts[train])),
            "test_tracts":len(set(tracts[test])),
            "shared_tracts":0,
            "train_excludes_year_2018":bool(split=="year_2018"),
            "models":metrics,
            "total_basal_vs_base_MAE_reduction_percent":round(100*(baseline-total)/baseline,2),
            "species_basal_vs_base_MAE_reduction_percent":round(100*(baseline-spec)/baseline,2),
            "total_basal_minus_species_basal_MAE_tTS_ha":round(total-spec,4),
            "total_basal_retained_improvement_ratio":(
                round((baseline-total)/(baseline-spec),4) if not math.isclose(baseline,spec) else None)
        }
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    o={
      "status":"REAL_SLU_NFI_TOTAL_VERSUS_SPECIES_BASAL_MARKLUND_PROXY_TEST_NOT_RASTER_CALIBRATION",
      "source_url":SOURCE,
      "retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "real_model_run_verified":False,
      "source_population_identical_to_PR210_211":True,
      "baseline_same_algorithm_parameters_as_PR210":True,
      "total_basal_area_derived_from_sum_of_five_source_species_basal_areas":True,
      "basal_area_source_units_gis_zip_equivalence_verified":False,
      "year_2018_and_tract_holdouts_separate":True,
      "target_is_marklund_modelled_not_independently_weighed_biomass":True,
      "model_transfer_verified_for_lulea":False,
      "independent_of_GIS_training_plots_verified":False,
      "annual_2003_2018_biomass_backcast_generated":False,
      "new_v2_model_generated":False,
      "plot_identifiers_locations_predictions_exported":False,
      "models":{name:list(fields) for name,fields in EXPERIMENTS.items()}
    }
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-nfi-total-basal-212/1.0"})
        with urllib.request.urlopen(req,timeout=80) as r:
            size=r.headers.get("Content-Length")
            if size and int(size)>LIMIT:raise ValueError("Official source file too large")
            raw=r.read(LIMIT+1)
        if len(raw)>LIMIT or not raw.startswith(b"PK"):
            raise ValueError("Official XLSX not verified")
        x,y,years,tracts,topcoded,rejected=read_arrays(raw)
        o["accepted_plot_rows"]=len(y)
        o["rejected_plot_rows"]=rejected
        o["topcoded_stand_age_rows"]=topcoded
        o["tests"]=compare(x,y,years,tracts)
        assert o["accepted_plot_rows"]==36518
        o["real_model_run_verified"]=True
    except Exception as e:
        o["status"]="SLU_NFI_TOTAL_BASAL_MARKLUND_PROXY_NOT_VERIFIED"
        o["error"]=str(e)[:320]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("SLU_NFI_TOTAL_BASAL_PROXY_RESULT",json.dumps({
       "status":o["status"],"plots":o.get("accepted_plot_rows"),
       "grouped":o.get("tests",{}).get("grouped",{}).get("total_basal_vs_base_MAE_reduction_percent")}))
if __name__=="__main__":main()
