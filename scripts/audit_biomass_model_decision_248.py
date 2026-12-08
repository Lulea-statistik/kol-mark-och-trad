#!/usr/bin/env python3
"""PR248: Fixed three-model decision gate; spatial leave-one-20km-block-out
source-product prediction for identical 2015/SGD2/SGD3 cells. Models never
read 2025 SGD3 target from their validation fold during fitting.
M3 uses *2025 beta ages* and is retrospective/LEAKS post-2018 information:
not eligible to be named a prospective 2018->2025 forecasting model.

Do NOT overwrite the historical illustrative PR185 v1. New model IDs M1-M3.
"""
from collections import defaultdict
from datetime import date
import numpy as np
DATE0=(date(2025,1,1)-date(1970,1,1)).days
DATE1=(date(2026,1,1)-date(1970,1,1)).days
STATUS="REAL_FIXED_M1_M2_M3_SGD3_PRODUCT_LOBO_BENCHMARK_NOT_BIOLOGICAL_GROWTH"
MODEL_IDS=("M1","M2","M3")
ALPHA=10.0
BLOCK_M=20000
class Decision248:
    def __init__(self):
        self.byblock=defaultdict(list)
        self.n=0
    def add(self,base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,share,si_pine,si_spruce,transform,window):
        vals=(base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,share,si_pine,si_spruce)
        if len({v.shape for v in vals})!=1:raise ValueError("Source grids not identical")
        if transform.a!=25 or transform.e!=-25 or abs(transform.b)>1e-10 or abs(transform.d)>1e-10:
            raise ValueError("Expected north-up EPSG3006 25m anchor grid")
        if np.any(joint&~base):raise ValueError("Joint mask not subset of source population")
        if np.any((newbits.astype("uint16")&~np.uint16(127))!=0):raise ValueError("Unexpected event bits")
        goodage=np.isfinite(pine)&(pine>0)&(pine<300)&np.isfinite(spruce)&(spruce>0)&(spruce<300)
        index2025=(indexday>=DATE0)&(indexday<DATE1)
        if np.any((indexday>0)&~index2025):raise ValueError("Date index is not 2025")
        m=joint&(oldbits==0)&(newbits==0)&goodage&np.isfinite(b25)&(b25>=0)&index2025
        if not m.any():return
        for array in (b15,b18,b25,si_pine,si_spruce):
            if np.any(m&(~np.isfinite(array)|(array<0))):raise ValueError("Invalid source product")
        if np.any(m&(~np.isfinite(share)|(share<0)|(share>1))):raise ValueError("Invalid spruce share")
        rr,cc=np.nonzero(m)
        coords=np.column_stack((
            np.floor((transform.c+(window.col_off+cc+.5)*25)/BLOCK_M).astype("int64"),
            np.floor((transform.f-(window.row_off+rr+.5)*25)/BLOCK_M).astype("int64")))
        # Known at original 2015/2018 anchors: pair biomass and raw SIS.
        # 2025 modeled ages are knowingly retrospective-only.
        columns=[b15,b18,b25,si_pine,si_spruce,pine,spruce,share]
        data=np.column_stack([np.asarray(x[rr,cc],dtype="float64") for x in columns])
        unique,inv=np.unique(coords,axis=0,return_inverse=True)
        for i,k in enumerate(unique):
            self.byblock[tuple(map(int,k))].append(data[inv==i])
        self.n+=len(rr)
    @staticmethod
    def features(a,model):
        if model=="M2":
            return np.column_stack((np.ones(len(a)),a[:,0]/100,a[:,1]/100,
                                    a[:,3]/20,a[:,4]/20))
        if model=="M3":
            return np.column_stack((np.ones(len(a)),a[:,0]/100,a[:,1]/100,
                                    a[:,3]/20,a[:,4]/20,a[:,5]/100,a[:,6]/100,a[:,7]))
        raise ValueError("Only M2 and M3 trained; M1 is uncalibrated SGD2 persistence")
    @classmethod
    def predict(cls,train,test,model):
        if model=="M1":return np.asarray(test[:,1],dtype="float64").copy()
        X=cls.features(train,model);y=train[:,2]
        mat=X.T@X
        reg=ALPHA*np.eye(mat.shape[0]);reg[0,0]=0
        coef=np.linalg.solve(mat+reg,X.T@y)
        # Prevent unphysical negative predicted biomass, but never silently
        # rescale original observed source product values.
        return np.maximum(0,cls.features(test,model)@coef)
    @staticmethod
    def metrics(observed,predicted):
        if not (len(observed)==len(predicted) and len(observed)>0):
            raise ValueError("No matching validation pixels")
        error=predicted-observed
        return {"cells":int(len(observed)),
                "rmse":float(np.sqrt(np.mean(error**2))),
                "mae":float(np.mean(np.abs(error))),
                "signed_bias_pred_minus_SGD3":float(np.mean(error)),
                "source_mean_SGD3":float(np.mean(observed)),
                "predicted_mean_2025":float(np.mean(predicted))}
    def report(self,strict=True):
        if strict and self.n!=75423:raise ValueError(f"Original #239/#247 cohort not reproduced: {self.n}")
        data={k:np.concatenate(v) for k,v in self.byblock.items()}
        if len(data)<5:raise ValueError("Cannot cross-validate with fewer than five whole 20km blocks")
        if sum(len(x) for x in data.values())!=self.n:raise ValueError("Block counts differ")
        blocks=sorted(data)
        oof={k:[] for k in MODEL_IDS}
        folds=[]
        for hold in blocks:
            validation=data[hold]
            train=np.concatenate([data[b] for b in blocks if b!=hold],axis=0)
            target=validation[:,2]
            metrics={}
            for model in MODEL_IDS:
                pred=self.predict(train,validation,model)
                metrics[model]=self.metrics(target,pred)
                oof[model].append((target,pred))
            folds.append({"block_east_20km":hold[0],"block_north_20km":hold[1],
                          "test_cells":len(validation),"trained_on_other_whole_blocks":len(blocks)-1,
                          "metrics":metrics})
        totals={}
        for model in MODEL_IDS:
            obs=np.concatenate([a for a,_ in oof[model]])
            preds=np.concatenate([p for _,p in oof[model]])
            totals[model]=self.metrics(obs,preds)
            totals[model]["mean_source_anchor_2015"]=float(sum(np.sum(x[:,0]) for x in data.values())/self.n)
            totals[model]["mean_source_anchor_SGD2"]=float(sum(np.sum(x[:,1]) for x in data.values())/self.n)
            totals[model]["out_of_fold_predicted_mass_2025_tTS"]=float(np.sum(preds)*.0625)
            totals[model]["source_SGD3_mass_2025_tTS"]=float(np.sum(obs)*.0625)
            totals[model]["evaluation_target_is_SGD3_model_product"]=True
        baseline=totals["M1"]["rmse"]
        if baseline<=0:raise ValueError("Zero baseline RMSE; no informative model selection")
        gains={k:float((baseline-totals[k]["rmse"])/baseline) for k in ("M2","M3")}
        wins={k:sum(f["metrics"][k]["rmse"]<f["metrics"]["M1"]["rmse"] for f in folds)
              for k in ("M2","M3")}
        # Never choose M3 as forward forecast: its 2025 modeled age is unknown in 2018.
        eligible=(gains["M2"]>=.05 and wins["M2"]>=4)
        preferred="M2" if eligible else "M1"
        # Value of 50:50 ensemble M1+M2 must be proved *out of fold*;
        # M3 is excluded from prospective blend due to 2025 age leakage.
        ensemble_obs=np.concatenate([a for a,_ in oof["M1"]])
        ensemble_pred=np.concatenate([(p+q)/2 for (_,p),(_,q) in zip(oof["M1"],oof["M2"])])
        em=self.metrics(ensemble_obs,ensemble_pred)
        best_rmse=totals[preferred]["rmse"]
        ensemble_better=float((best_rmse-em["rmse"])/best_rmse)
        ensemble_wins=int(sum(
            bool(np.sqrt(np.mean(((oof["M1"][i][1]+oof["M2"][i][1])/2-oof["M1"][i][0])**2))<
            f["metrics"][preferred]["rmse"]) for i,f in enumerate(folds)))
        choose_ensemble=ensemble_better>=.02 and ensemble_wins>=4
        selected="M1_M2_50_50_ensemble" if choose_ensemble else preferred
        diminishing=(gains["M2"]<.02 and wins["M2"]<4)
        return {
            "status":STATUS,"population":"Exact same source pilot #239/#244/#247; no registered harvest 2003-2025",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_matched_cells":self.n,"sample_area_ha":self.n*.0625,
            "historical_illustrative_v1_PR185_is_not_replaced":True,
            "model_definitions":{
                "M1":{"inputs":["SGD2 model biomass"],"method":"persistence_SGD2_to_2025","future_information_used":False,"training_needed":False},
                "M2":{"inputs":["SLU2015 model biomass","SGD2 model biomass","raw SIS pine","raw SIS spruce"],
                      "method":"ridge_predict_SGD3_source_product_lobo_20km","future_information_used":False,"lambda_alpha":ALPHA},
                "M3":{"inputs":["SLU2015 model biomass","SGD2 model biomass","raw SIS pine","raw SIS spruce","SLU beta pine age 2025","SLU beta spruce age 2025","spruce share SLU2015"],
                      "method":"retrospective_ridge_diagnostic_only","future_information_used":True,"eligible_for_prospective_selection":False,"lambda_alpha":ALPHA}},
            "evaluation":"Leave-one-whole-20km-geographic-block-out (LOBO), all training except heldout block, source-product SGD3 target",
            "blocks":folds,"overall_oof":totals,
            "comparison":{"M2_RMSE_relative_improvement_over_M1":gains["M2"],
                          "M3_RMSE_relative_improvement_over_M1":gains["M3"],
                          "block_wins_over_M1":wins,
                          "M1_M2_equal_weight_ensemble":em,
                          "ensemble_RMSE_improvement_over_best_prospective":ensemble_better,
                          "ensemble_blocks_better_than_prospective":ensemble_wins},
            "decision_rules_fixed_before_validation":{
                "M2_selected_if_RMSE_gain_at_least":.05,
                "M2_selected_if_block_wins_at_least":4,
                "ensemble_selected_if_extra_RMSE_gain_at_least":.02,
                "ensemble_selected_if_block_wins_at_least":4,
                "low_incremental_gain_below":.02,
                "new_M4_requires_clear_extra_out_of_block_gain_and_temporally_available_inputs":True},
            "recommended_diagnostic_choice":selected,
            "incremental_gain_is_small_not_proof_of_accuracy":diminishing,
            "further_version_M4_automatically_justified":False,
            "M3_not_eligible_for_true_forward_forecast":True,
            "predictions_are_biological_growth_estimates":False,
            "source_products_biomass_component_equivalence_verified":False,
            "raster_acquisition_year_exact_per_pixel_verified":False,
            "field_validation_completed":False,
            "selected_model_is_validated_physical_backcast_v2":False,
            "2010_used_for_model_fit":False,
            "warning":"Version selection applies ONLY to predicting modelled SGD3 values on a nonprobability pilot; retrospective 2025 ages leak future information. No 2003-2025 physical historical series derived."}
def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    x=Decision248()
    t=from_origin(400000,7400000,25,25)
    for k in range(6):
        w=Window(k*800,0,10,10)
        z=(10,10);base=np.ones(z,bool)
        old=np.zeros(z,dtype="uint32");new=np.zeros(z,dtype="uint16")
        rng=np.random.default_rng(248+k)
        b15=rng.uniform(40,100,z);b18=b15+10;b25=b18+2
        si=np.full(z,17.+k/3);age=np.full(z,70.);share=np.full(z,.3)
        x.add(base,old,base,new,age,age,b15,b18,b25,
              np.full(z,DATE0+220,dtype="int32"),share,si,si,t,w)
    r=x.report(strict=False)
    assert r["original_matched_cells"]==600
    assert len(r["blocks"])==6
    assert set(r["overall_oof"])==set(MODEL_IDS)
    assert r["overall_oof"]["M1"]["rmse"]==2
    assert r["model_definitions"]["M3"]["eligible_for_prospective_selection"] is False
    import json
    json.dumps(r,allow_nan=False)
    print("PASS_SYNTHETIC_248_SOURCE_PRODUCT_M1_M2_M3_LOBO_DECISION")
if __name__=="__main__":synthetic_test()
