#!/usr/bin/env python3
"""PR346: descriptive *matched* source-product contrast, not physical causal attribution.

Matching strata use real EPSG:3006/25m cells from PR344: 20km block,
source2010 modeled age, and source2015 raw HGV height class. Species
from modeled SLU2015 wood volume (PR328/345), NOT independent field labels.
Only fully observed, common-support strata enter standardized comparisons.
No false height metres, cross-source chronology, or independent truth.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import ExitStack
import json
import math
from pathlib import Path

import numpy as np
import rasterio

from audit_biomass_species_height_345 import (
    STATUS as SOURCE345, LOCKED, species_class, height_class,
    load_raster_views,
)
from audit_biomass_stratified_products_344 import (
    PRIOR_STATUS, STATUS as SOURCE344_STATUS, build_required_layers, age_code,
    accumulate, empty_stats, summary, require,
)
from audit_biomass_age_sis_a0_a2_339 import (
    locked_in_window, read_valid, spatial_block_values,
)
from fetch_and_compare_biomass_native import matches_expected_crs

STATUS="REAL_MATCHED_SPECIES_HEIGHT_AGE_BLOCK_PRODUCT_DIAGNOSTIC_346_NO_CAUSAL_OR_FIELD_TRUTH"
MIN_CELL_PER_SPECIES_STRATUM=30
SPECIES=(0,1,2,3)  # Unknown 4 remains in raw mass-closure, not common support.
SPECIES_LABELS=("Tall", "Gran", "Lov", "Blandad")
NUM_AGE=5
NUM_H=6
NUM_S=5


def encode(block,age,height,species):
    return (((np.asarray(block,dtype=np.int64)*NUM_AGE+age)*NUM_H+height)*NUM_S+species)


def decode(key):
    key=int(key)
    species=key%NUM_S; key//=NUM_S
    height=key%NUM_H; key//=NUM_H
    age=key%NUM_AGE; block=key//NUM_AGE
    return block,age,height,species


def correlation_moments(xs,ys):
    return [int(xs.size),float(xs.sum(dtype=np.float64)),
            float(ys.sum(dtype=np.float64)),
            float(np.dot(xs,xs)),float(np.dot(ys,ys)),float(np.dot(xs,ys))]


def corr_result(m):
    n,sx,sy,sxx,syy,sxy=m
    if n<3:return None
    dx=n*sxx-sx*sx;dy=n*syy-sy*sy
    if dx<=0 or dy<=0:return None
    return max(-1.,min(1.,(n*sxy-sx*sy)/math.sqrt(dx*dy)))


def standardize(raw):
    """Pool species comparisons over identical matched geography/age/HGV strata.

    Nonmatching strata are excluded *symmetrically*, with a fixed pooled
    cell-weight within each retained stratum. Never interpret as adjustment
    for latent model error or a causal decomposition.
    """
    strata=defaultdict(dict)
    for code,stat in raw.items():
        block,age,h,sp=decode(code)
        if sp in SPECIES:
            strata[(block,age,h)][sp]=stat
    accepted=[]
    for group,by_species in sorted(strata.items()):
        if all(sp in by_species and by_species[sp][0]>=MIN_CELL_PER_SPECIES_STRATUM
               for sp in SPECIES):
            accepted.append((group,by_species))
    if not accepted:
        return {"eligible_matched_strata":0,"eligible_source_cells":0,
                "species_standardized":[],"status":"INSUFFICIENT_FOUR_SPECIES_COMMON_SUPPORT",
                "comparison_not_estimated":True}
    weight_total=sum(sum(by[sp][0] for sp in SPECIES) for _,by in accepted)
    result=[]
    for sp,label in zip(SPECIES,SPECIES_LABELS):
        matched_cells=sum(by[sp][0] for _,by in accepted)
        weighted_delta=sum(
            (sum(by[k][0] for k in SPECIES)/weight_total)*
            (by[sp][3]/by[sp][0])
            for _,by in accepted)
        result.append({"species_code":sp,"species_label":label,
                       "cells_of_species_within_common_support":matched_cells,
                       "identical_stratum_weights_for_all_species":True,
                       "standardized_mean_product_delta_tTS_ha":weighted_delta})
    return {"eligible_matched_strata":len(accepted),
            "eligible_source_cells":weight_total,
            "overall_locked_cohort_cells":LOCKED,
            "fraction_of_locked_cells_eligible":weight_total/LOCKED,
            "matching_dimensions":["20km_block","modelled_age2010_class","SLU2015_HGV_raw_class"],
            "each_species_min_cells_per_matched_stratum":MIN_CELL_PER_SPECIES_STRATUM,
            "species_standardized":result,
            "comparison_not_estimated":False,
            "status":"DESCRIPTIVE_COMMON_SUPPORT_ONLY_NOT_CAUSAL"}


def run(args):
    prior=json.loads(args.prior275.read_text(encoding="utf-8"))
    parent344=json.loads(args.prior344.read_text(encoding="utf-8"))
    parent345=json.loads(args.prior345.read_text(encoding="utf-8"))
    require(prior.get("status")==PRIOR_STATUS
            and prior["analysis_crs"]=="EPSG:3006"
            and prior["cell_size_m"]==25
            and prior["locked_2003_2018_no_registered_harvest_cells"]==LOCKED,
            "PR275 locked cohort changed")
    require(parent344.get("status")==SOURCE344_STATUS
            and parent345.get("status")==SOURCE345
            and parent344["locked_population_cells"]==LOCKED
            and parent345["locked_population_cells"]==LOCKED,
            "Prior actual source-stratified reports missing")
    full=empty_stats()
    joint=empty_stats()
    raw_groups=empty_stats()
    both_height_groups=empty_stats()
    moments=np.zeros(6,dtype=np.float64)
    moments_by_block=defaultdict(lambda:np.zeros(6,dtype=np.float64))
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff,.zip",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
      with ExitStack() as st:
        target,forest,water,bm,age=build_required_layers(st,args)
        require(matches_expected_crs(target.crs,3006)
                and all(abs(v-25)<.01 for v in target.res),
                "Actual target grid must be EPSG:3006/25m")
        species,heights=load_raster_views(st,target)
        for _,window in target.block_windows(1):
            _,_,locked,_,_,b15,b18,_,_=locked_in_window(
                target,forest,water,bm,window)
            if not np.any(locked):continue
            rr,cc=np.nonzero(locked)
            x=b15[rr,cc].astype(np.float64)
            y=b18[rr,cc].astype(np.float64)
            ages=age_code(read_valid(age,window)[rr,cc])
            v=[read_valid(layer,window)[rr,cc] for layer in species]
            sp=species_class(*v)
            rawh15=read_valid(heights["height2015"],window)[rr,cc]
            rawh18=read_valid(heights["height2018"],window)[rr,cc]
            h15=height_class(rawh15)
            h18=height_class(rawh18)
            eb,nb=spatial_block_values(target,window,rr,cc)
            blocks=eb.astype(np.int64)*1000+nb.astype(np.int64)
            accumulate(full,np.zeros(x.size,dtype=np.int16),x,y)
            accumulate(raw_groups,sp,x,y)
            accumulate(joint,encode(blocks,ages,h15,sp),x,y)
            accumulate(both_height_groups,h15*NUM_H+h18,x,y)
            # Merely exploratory covariance of TWO modeled raw height products.
            # Do not assume exact HGV scales or provenance match.
            valid=np.isfinite(rawh15)&np.isfinite(rawh18)&(rawh15>=0)&(rawh18>=0)
            if valid.any():
                dh=rawh18[valid]-rawh15[valid]
                db=(y-x)[valid]
                moments+=np.asarray(correlation_moments(dh,db))
                for block in np.unique(blocks[valid]):
                    bvalid=valid&(blocks==block)
                    moments_by_block[int(block)]+=np.asarray(correlation_moments(
                        (rawh18-rawh15)[bvalid],(y-x)[bvalid]))
    raw=full[0]
    require(int(raw[0])==LOCKED,"Locked forest cell total changed")
    require(math.isclose(raw[1],prior["locked_2015_model_product_raw_sum"],abs_tol=.2),
            "SLU2015 locked biomass no longer closes to PR275")
    require(math.isclose(raw[2],prior["locked_2018_model_product_raw_sum"],abs_tol=.2),
            "SGD2 locked biomass no longer closes to PR275")
    for fld in ("mean_absolute_product_difference_tTS_ha_not_field_MAE",
                "root_mean_square_product_difference_tTS_ha_not_field_RMSE"):
        require(math.isclose(summary(raw)[fld],parent344["overall"][fld],abs_tol=.000001),
                "Original product-pair distribution changed: "+fld)
    for name,stored in (("matching",joint),("species",raw_groups),
                        ("two_heights",both_height_groups)):
        values=np.asarray(list(stored.values()),dtype=np.float64)
        require(len(values)>0 and int(values[:,0].sum())==LOCKED
                and np.allclose(values.sum(axis=0),raw,rtol=1e-10,atol=.2),
                "Cross-strata not mass-closed: "+name)
    species345={int(g["code"]):g["metric"] for g in parent345["groups"]["species2015_volume"]}
    for code,values in raw_groups.items():
        require(math.isclose(values[1]/values[0],species345[code]["mean_SLU2015_tTS_ha"],abs_tol=.00001)
                and math.isclose(values[2]/values[0],species345[code]["mean_SGD2_tTS_ha"],abs_tol=.00001),
                "Species class population/sums changed against PR345")
    common=standardize(joint)
    report={
       "status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
       "locked_population_cells":LOCKED,
       "source_pairing_mass_conserved":True,
       "all_original_rasters_fully_reprojected_to_actual_working_grid":True,
       "species_model_not_field_ground_truth":True,
       "age2010_model_not_field_ground_truth":True,
       "height_raw_to_metres_not_independently_verified":True,
       "same_HGV_raw_scale_across_producers_verified":False,
       "no_independent_field_accuracy_estimated":True,
       "correlation_is_causal_attribution":False,
       "V4_authorized":False,"V2_V3_changed":False,
       "overall":summary(raw),
       "matched_species":common,
       "unadjusted_species":[{"code":str(code),"metric":summary(s)}
                             for code,s in sorted(raw_groups.items())],
       "height_pair_raw_classes":[{"height2015_class":int(k//NUM_H),
                                   "height2018_class":int(k%NUM_H),
                                   "metric":summary(s)}
                                  for k,s in sorted(both_height_groups.items())],
       "conditional_height_raw_difference_association":{
           "n_valid_both_raw_HGV":int(moments[0]),
           "pearson_r_between_raw_SGD2_minus_SLU_HGV_and_biomass_product_difference":corr_result(moments),
           "valid_raw_height_fraction_of_locked_cohort":moments[0]/LOCKED,
           "not_a_slope_in_physical_metres":True,
           "not_a_causal_fraction_explained":True,
           "by_20km_block":[{"block":str(block),"n":int(v[0]),
                            "r_exploratory":corr_result(v)}
                           for block,v in sorted(moments_by_block.items())],
       },
       "matching_source":{"joint_full_cells":
           [{"block":str(decode(code)[0]),"age2010_class":decode(code)[1],
             "height2015_raw_class":decode(code)[2],
             "species2015_volume_class":decode(code)[3],
             "metric":summary(stat)}
            for code,stat in sorted(joint.items())],
           "total_classes":len(joint),
           "all_unknown_labels_retained_in_full_source_totals":True},
       "decision":"NO_MATCHED_CAUSAL_EFFECT_NO_FIELD_RMSE_NO_QUALITY_WEIGHT_NO_V4"}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_MATCHED_SPECIES_HEIGHT_346",json.dumps({
       "locked":LOCKED,"common_strata":common["eligible_matched_strata"],
       "common_support_cells":common["eligible_source_cells"],
       "HGV_pair_valid":int(moments[0])}))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018",
                "age2010","prior275","prior344","prior345","workdir","output"):
        p.add_argument("--"+arg,required=True,type=Path)
    run(p.parse_args())
