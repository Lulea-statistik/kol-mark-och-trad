#!/usr/bin/env python3
"""PR219: exploratory model selection from PR218 exact same-cell spatial moments.

No raster data rows, fitted model weights or independent field truth are exported.
"""
import numpy as np
from audit_basal_incremental_218 import K, FEATURES, Moments

CANDIDATES={
    "intercept_only":(0,),
    "volume_only":(0,1),
    "volume_species":(0,1,2),
    "volume_species_diameter":(0,1,2,3),
    "volume_species_SIS":(0,1,2,4,5),
    "volume_species_basal":(0,1,2,6),
    "basal_only":(0,6),
    "basal_species":(0,2,6),
    "basal_species_diameter":(0,2,3,6),
    "basal_species_SIS":(0,2,4,5,6),
    "all_except_basal":(0,1,2,3,4,5),
    "all_except_volume":(0,2,3,4,5,6),
    "all_except_species":(0,1,3,4,5,6),
    "all_except_diameter":(0,1,2,4,5,6),
    "all_except_SIS_pine":(0,1,2,3,5,6),
    "all_except_SIS_spruce":(0,1,2,3,4,6),
    "all_except_both_SIS":(0,1,2,3,6),
    "all_variables":(0,1,2,3,4,5,6),
}

def evaluate(m:Moments,j,columns):
    idx=np.array(columns,dtype=int)
    n=int(m.n.sum())
    if n<100 or np.count_nonzero(m.n)<K:
        return {"status":"INSUFFICIENT_FOLDS"}
    scores=[]
    total=0.
    for f in range(K):
        xx=np.take(np.take(m.xx.sum(axis=0)-m.xx[f],idx,axis=0),idx,axis=1)
        xy=np.take(m.xy[j].sum(axis=0)-m.xy[j,f],idx)
        eig=np.linalg.eigvalsh(xx)
        if eig[0]<=0 or eig[-1]/eig[0]>1e10:
            return {"status":"UNSTABLE_COLLINEARITY","fold":f}
        beta=np.linalg.solve(xx,xy)
        xx_test=np.take(np.take(m.xx[f],idx,axis=0),idx,axis=1)
        xy_test=np.take(m.xy[j,f],idx)
        sse=float(m.yy[j,f]-2*beta@xy_test+beta@xx_test@beta)
        if sse< -1e-5*max(1.,m.yy[j,f]):
            raise ValueError("Invalid negative CV squared error")
        sse=max(0.,sse)
        total+=sse
        scores.append({"fold":f,"test_cells":int(m.n[f]),"rmse":float(np.sqrt(sse/m.n[f]))})
    return {"status":"OK","cv_rmse":float(np.sqrt(total/n)),"folds":scores}

def screen(m, allow_unfit_full=False, block_m=5000):
    n=int(m.n.sum())
    models={}
    for outcome_id,outcome in enumerate(("biomass2015","biomass2018")):
        variants={}
        for name,cols in CANDIDATES.items():
            variants[name]={"variables":[FEATURES[k] for k in cols[1:]],**evaluate(m,outcome_id,cols)}
        reference=variants["all_variables"]
        if reference["status"]!="OK" and not allow_unfit_full:
            raise ValueError("Full model unfit for "+outcome)
        for k,r in variants.items():
            if r["status"]=="OK":
                r["relative_rmse_to_full_percent"]=(float(100*(r["cv_rmse"]/reference["cv_rmse"]-1))
                    if reference["status"]=="OK" and reference["cv_rmse"]>0 else None)
        models[outcome]=variants
    return {"status":"REAL_EXPLORATORY_MODEL_PRODUCT_VARIABLE_SCREEN_NOT_FIELD_CALIBRATION",
        "cells":n,"area_ha":n*.0625,"analysis_crs":"EPSG:3006","cell_size_m":25,
        "fold_counts":m.n.tolist(),"geographic_block_m":block_m,
        "all_folds_nonempty":bool(np.all(m.n>0)),
        "full_model_fit_status_by_outcome":{y:models[y]["all_variables"]["status"] for y in models},
        "fully_validated_full_model":all(models[y]["all_variables"]["status"]=="OK" for y in models),
        "exploratory_robustness_not_certified_when_incomplete":True,
        "same_geographic_blocks_for_all_models":True,"adjacent_blocks_not_buffered":True,
        "predictors_quality":{
          "volume2015":{"kind":"SLU_2015_model_product","physical_scale_verified_for_this_joint_comparison":False,"temporal_match_2015":True},
          "species_fraction2015":{"kind":"derived_from_SLU_2015_species_volume_products","compositional_proxy_not_independent_species_observation":True},
          "DGV2015":{"kind":"SLU_2015_model_product","not_verified_Dq":True},
          "SIS_pine_spruce":{"kind":"SIS_raw_source_products","physical_units_and_observation_date_verified":False},
          "basal_omdrev2":{"kind":"Skogsstyrelsen_modelled_raw_product","equivalence_to_official_m2_ha_service_verified":False,
                            "possible_model_input_sharing_with_SGD2":True},
          "stand_age":{"kind":"not_in_matched_2015_SGD2_data","available_and_verified":False},
          "registered_harvest":{"kind":"temporal_stratification_not_causal","absence_means_no_harvest":False}},
        "target_is_modelled_not_field_biomass":True,
        "variable_importance_is_noncausal_predictive_ablation":True,
        "multiple_model_comparisons_exploratory":True,
        "spatial_cv_not_independent_external_validation":True,
        "not_selected_for_2003_2018_backcast":True,
        "fitted_model_deployed":False,
        "model_version_v2_created":False,
        "outcomes":models}

def synthetic_test():
    from audit_basal_incremental_218 import synthetic_test as test
    test()
    rng=np.random.default_rng(219);m=Moments()
    for f in range(K):
        n=200
        x=np.column_stack([np.ones(n)]+[rng.normal(2,1,n) for _ in range(6)])
        y=7+4*x[:,6]+rng.normal(0,.01,n)
        m.add(np.full(n,f),x,np.stack([y,y+1]))
    q=screen(m)
    assert q["cells"]==1000
    assert q["outcomes"]["biomass2015"]["all_variables"]["status"]=="OK"
    assert q["outcomes"]["biomass2015"]["basal_only"]["cv_rmse"]<q["outcomes"]["biomass2015"]["volume_only"]["cv_rmse"]
    # Synthetic sparse spatial fold: permit explicit failure diagnostics, no fake RMSE.
    sparse=Moments();sparse.add(np.zeros(50,dtype=int),x[:50],np.stack((y[:50],y[:50]+1)))
    q2=screen(sparse,allow_unfit_full=True,block_m=20000)
    assert not q2["fully_validated_full_model"]
    assert q2["outcomes"]["biomass2015"]["all_variables"]["status"]=="INSUFFICIENT_FOLDS"
    assert "cv_rmse" not in q2["outcomes"]["biomass2015"]["all_variables"]
    print("PASS_SYNTHETIC_219_CANDIDATE_SELECTION_AND_UNFIT_FOLD_DISCLOSURE")
if __name__=="__main__":synthetic_test()
