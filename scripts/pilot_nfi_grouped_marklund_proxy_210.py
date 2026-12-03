#!/usr/bin/env python3
"""Real SLU plot-level diagnostic prediction of Marklund-derived above-stump biomass.

This is MODEL-TO-MODEL approximation, not independently weighed biomass.
Never export plot records, coordinates, predictions or TractIDs.
GroupShuffleSplit by entire TractID; 2018 transfer test excludes all held-out
2018 tracts from training and 2018 entirely from training years.
No tree-level function is applied to raster mean diameters.
"""
from __future__ import annotations
import argparse,datetime,io,json,math,urllib.request
from pathlib import Path
import numpy as np
import openpyxl
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from audit_slu_nfi_plot_columns_206 import SOURCE,LIMIT

VOLUME=("VolPine","VolContorta","VolSpruce","VolBirch","VolOtherDec")
STEMS=("NoStemsPine","NoStemsContorta","NoStemsSpruce","NoStemsBirch","NoStemsOtherDec")
DBH=("MeanDbhPine","MeanDbhContorta","MeanDbhSpruce","MeanDbhBirch","MeanDbhOtherDec")
BASAL=("BaPine","BaContorta","BaSpruce","BaBirch","BaOtherDec")
BASE=VOLUME+("MeanHeight","MeanDbhAll")
EXTENDED=BASE+STEMS+DBH+BASAL+("StandAge","SiteIndex","SISpecies")
REQUIRED=set(EXTENDED)|{"TractID","Year","DwStem","DwBranch"}
MIN_N=500

def valid_num(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def read_arrays(data):
    wb=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=True)
    s=wb["2007-2025"];s.reset_dimensions()
    it=s.iter_rows(values_only=True)
    header=[str(x).strip() if x is not None else "" for x in next(it)]
    if not REQUIRED.issubset(header) or len(set(header))!=len(header):
        raise ValueError("NFI source schema differs from verified 208/209")
    ix={f:header.index(f) for f in REQUIRED}
    X=[]; y=[]; years=[]; groups=[]; topage=0; reject=0
    for row in it:
        get=lambda name:row[ix[name]] if ix[name]<len(row) else None
        year=get("Year");tract=get("TractID")
        if not valid_num(year) or int(year)!=year or not 2007<=year<=2025 or tract is None or str(tract).strip()=="":
            reject+=1;continue
        raw=[get(c) for c in EXTENDED]
        dry1=get("DwStem");dry2=get("DwBranch")
        if not all(valid_num(v) for v in raw) or not valid_num(dry1) or not valid_num(dry2):
            reject+=1;continue
        if any(v<0 for v in raw) or dry1<0 or dry2<0 or dry1+dry2<=0:
            reject+=1;continue
        mapping=dict(zip(EXTENDED,raw))
        if (mapping["MeanDbhAll"]<=0 or mapping["MeanHeight"]<=0 or
            mapping["StandAge"]<=0 or mapping["StandAge"]>101 or
            mapping["SiteIndex"]<=0 or mapping["SISpecies"] not in (10,20) or
            sum(mapping[c] for c in STEMS)<=0 or
            not any(mapping[a]>0 and mapping[b]>0 for a,b in zip(STEMS,DBH))):
            reject+=1;continue
        X.append(raw)
        y.append((dry1+dry2)/1000.) # kg DM/ha -> t dry matter/ha, not carbon
        years.append(int(year))
        groups.append(str(tract))
        topage+=int(mapping["StandAge"]==101)
    wb.close()
    if len(X)<5000 or len(set(groups))<100:
        raise ValueError("Too few independent SLU NFI tracts or complete source records")
    return (np.asarray(X,dtype=np.float64),np.asarray(y),
            np.asarray(years),np.asarray(groups),topage,reject)

def summary(y, pred):
    if len(y)<MIN_N:raise ValueError("Insufficient independent evaluation plots")
    return {"validation_plots":int(len(y)),
       "mae_tTS_per_ha":round(float(mean_absolute_error(y,pred)),4),
       "rmse_tTS_per_ha":round(float(math.sqrt(mean_squared_error(y,pred))),4),
       "r2_vs_marklund_target":round(float(r2_score(y,pred)),5),
       "mean_marklund_target_tTS_per_ha":round(float(np.mean(y)),4)}
def fit_predict(x,y,train,test,features):
    idx=[EXTENDED.index(c) for c in features]
    model=HistGradientBoostingRegressor(
       loss="squared_error",max_iter=100,learning_rate=.075,
       max_leaf_nodes=15,min_samples_leaf=40,l2_regularization=1.,
       random_state=210)
    model.fit(x[train][:,idx],np.log1p(y[train]))
    return np.maximum(0.,np.expm1(model.predict(x[test][:,idx])))
def compare(x,y,years,groups):
    a,b=next(GroupShuffleSplit(n_splits=1,test_size=.20,random_state=210).split(x,y,groups))
    if set(groups[a])&set(groups[b]):raise AssertionError("Tract leakage")
    plots={}
    for name,features in (("volume_height_Dgv_baseline",BASE),
                          ("stem_age_SI_species_structure_augmented",EXTENDED)):
        pred=fit_predict(x,y,a,b,features)
        plots[name]=summary(y[b],pred)
        plots[name]["year_specific_grouped_holdout"]={}
        for yr in (2010,2015,2018):
            selection=years[b]==yr
            if int(selection.sum())>=MIN_N:
                plots[name]["year_specific_grouped_holdout"][str(yr)]=summary(y[b][selection],pred[selection])
            else:
                plots[name]["year_specific_grouped_holdout"][str(yr)]={
                   "validation_plots":int(selection.sum()),"metrics_suppressed_below_500":True}
    # Independent calendar-year stress test: no 2018 rows in train and no
    # tract sharing between test 2018 and training any other year.
    test=np.where(years==2018)[0]
    train=np.where((years!=2018)&(~np.isin(groups,groups[test])))[0]
    if len(test)<MIN_N or len(train)<MIN_N or set(groups[train])&set(groups[test]):
        raise ValueError("Temporal holdout 2018 with tract exclusion unavailable")
    temporal={}
    for name,features in (("volume_height_Dgv_baseline",BASE),
                          ("stem_age_SI_species_structure_augmented",EXTENDED)):
        pred=fit_predict(x,y,train,test,features)
        temporal[name]=summary(y[test],pred)
    return {
       "group_holdout":{"test_fraction_requested":.20,
                        "train_plots":int(len(a)),"test_plots":int(len(b)),
                        "train_tracts":int(len(set(groups[a]))),
                        "test_tracts":int(len(set(groups[b]))),
                        "tract_overlap":0,
                        "models":plots},
       "year_2018_holdout":{"train_excludes_year_2018":True,
                            "training_tracts_shared_with_2018":False,
                            "train_plots":int(len(train)),"test_plots":int(len(test)),
                            "models":temporal}}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    o={"status":"REAL_SLU_TEMPORARY_NFI_MARKLUND_PROXY_GROUPED_CV_NOT_INDEPENDENT_BIOMASS",
       "source_url":SOURCE,
       "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "download_and_model_run_verified":False,
       "target":"(DwStem+DwBranch)/1000 in ton dry matter per hectare; roots and stumps excluded",
       "target_is_marklund_modelled_not_directly_weighed_field_biomass":True,
       "stem_diameter_predictors_are_plot_averages_not_individual_tree_lists":True,
       "meanDbh_is_basal_area_weighted_mm_not_Dq":True,
       "stand_age_101_is_topcoded_not_exact_year":True,
       "training_plots_independent_from_source_GIS_training_verified":False,
       "model_transfer_validated_for_lulea_25m_cells":False,
       "real_historical_growth_function_estimated":False,
       "tree_biomass_v2_generated":False,
       "plot_positions_ids_and_predictions_exported":False,
       "selected_NFI_validation_plots_not_design_weighted_Lulea_total":True,
       "features":{"baseline":list(BASE),"augmented":list(EXTENDED)}}
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-biomass-groupcv-210/1.0"})
        with urllib.request.urlopen(req,timeout=80) as r:
            clen=r.headers.get("Content-Length")
            if clen and int(clen)>LIMIT:raise ValueError("Source XLSX exceeds cap")
            raw=r.read(LIMIT+1)
        if len(raw)>LIMIT or not raw.startswith(b"PK"):
            raise ValueError("Source XLSX not verified")
        x,y,years,groups,topcode,rejected=read_arrays(raw)
        o["accepted_plot_rows"]=len(y)
        o["rejected_rows"]=rejected
        o["topcoded_age_101_accepted_rows"]=topcode
        o["validation"]=compare(x,y,years,groups)
        o["download_and_model_run_verified"]=True
    except Exception as e:
        o["status"]="SLU_NFI_MARKLUND_GROUPED_MODEL_NOT_VERIFIED"
        o["error"]=str(e)[:360]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SLU_NFI_MARKLUND_GROUPED_MODEL_QA",json.dumps({
       "status":o["status"],"plots":o.get("accepted_plot_rows"),
       "grouped":o.get("validation",{}).get("group_holdout",{}).get("test_plots")}))
if __name__=="__main__":main()
