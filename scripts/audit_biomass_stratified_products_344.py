#!/usr/bin/env python3
"""PR344: genuine paired-source diagnostics, NOT growth or field accuracy.

Uses exactly the locked cells and WarpedVRT reprojection from the audited PR339.
Classifies age by source-2010 modeled age (not actual stand age) and biomass
by SLU2015 product value. The latter is a conditioning covariate and cannot
be interpreted as independent evidence of a biomass-dependent source error.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
import json
import math
import numpy as np
import rasterio

from audit_biomass_age_sis_a0_a2_339 import (
    locked_in_window, read_valid, spatial_block_values, original_json,
    exact_source_vrt,
)
from audit_locked_full_forest_backcast_275 import check_coordinate_system
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from rasterio.enums import Resampling

STATUS = "REAL_PAIRED_SLU2015_SGD2_STRATIFIED_SOURCE_PRODUCT_DIAGNOSTICS_344_NO_FIELD_TRUTH"
PRIOR_STATUS = "REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH"
BIOMASS_EDGES = [0,25,50,100,150,200,float("inf")]
AGE_EDGES = [0,40,80,120,float("inf")]
CELL_HA = 0.0625


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def age_code(a):
    # 2010 satellite-modeled age, not physical age in either 2015 or 2018.
    code=np.full(a.shape,4,dtype=np.int32)
    good=np.isfinite(a)&(a>0)&(a<300)
    code[good] = np.digitize(a[good],[40,80,120],right=False)
    return code


def biomass_code(a):
    code=np.digitize(a,BIOMASS_EDGES[1:-1],right=False).astype(np.int32)
    return code


def accumulate(store, group, x, y):
    """Fixed source-product pairs. Sufficient stats only, no source positions."""
    delta=y-x
    for cat in np.unique(group):
        mask=(group==cat)
        vv=store[int(cat)]
        vv[0] += int(mask.sum())
        vv[1] += float(np.sum(x[mask],dtype=np.float64))
        vv[2] += float(np.sum(y[mask],dtype=np.float64))
        vv[3] += float(np.sum(delta[mask],dtype=np.float64))
        vv[4] += float(np.sum(np.abs(delta[mask]),dtype=np.float64))
        vv[5] += float(np.sum(delta[mask]*delta[mask],dtype=np.float64))
        vv[6] += int(np.count_nonzero(delta[mask]>0))
        vv[7] += int(np.count_nonzero(delta[mask]<0))


def empty_stats():
    return defaultdict(lambda:[0,0.,0.,0.,0.,0.,0,0])


def summary(st):
    n,sa,sb,sd,sabs,sq,pos,neg=st
    require(n>0,"Empty group")
    return {
        "n":int(n),
        "area_ha":n*CELL_HA,
        "mean_SLU2015_tTS_ha":sa/n,
        "mean_SGD2_tTS_ha":sb/n,
        "mean_SGD2_minus_SLU2015_tTS_ha":sd/n,
        "relative_difference_of_means_pct":100*sd/sa if sa>0 else None,
        "mean_absolute_product_difference_tTS_ha_not_field_MAE":sabs/n,
        "root_mean_square_product_difference_tTS_ha_not_field_RMSE":math.sqrt(sq/n),
        "SGD2_higher_cell_count":pos,
        "SLU2015_higher_cell_count":neg,
        "equal_cell_count":n-pos-neg,
    }


def build_required_layers(stack, opts):
    """Reuse exact #339 mask, product and age logic without unrelated SIS/vol downloads."""
    target=stack.enter_context(rasterio.open(opts.timeline))
    native=stack.enter_context(rasterio.open(opts.nmd))
    check_coordinate_system(target,25,"Original Avvdatum timeline")
    check_coordinate_system(native,10,"Original NMD2018")
    require(target.count==4 and target.tags().get("YEAR_ZERO")=="2003"
            and target.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)",
            "Avvdatum metadata changed")
    opts.workdir.mkdir(parents=True,exist_ok=True)
    maskpath=opts.workdir/"native_nmd_344.tif"
    make_indicators(native,maskpath,target.bounds)
    masksrc=stack.enter_context(rasterio.open(maskpath))
    waterpath=opts.workdir/"native_water_344.tif"
    make_water_indicators_263(native,masksrc,waterpath)
    watersrc=stack.enter_context(rasterio.open(waterpath))
    forest=exact_source_vrt(stack,masksrc,target,Resampling.average)
    water=exact_source_vrt(stack,watersrc,target,Resampling.average)
    bm={}
    for year,path,size in ((2015,opts.biomass2015,12.5),(2018,opts.biomass2018,10)):
        src=stack.enter_context(rasterio.open(path))
        check_coordinate_system(src,size,"Original biomass "+str(year))
        require(src.count==1 and src.nodata is not None
                and src.scales[0]==1 and src.offsets[0]==0,
                "Biomass raster metadata changed")
        bm[year]=exact_source_vrt(stack,src,target,Resampling.average)
    age_src=stack.enter_context(rasterio.open(opts.age2010))
    require(matches_expected_crs(age_src.crs,3021)
            and all(abs(v-25)<.01 for v in age_src.res)
            and age_src.count==1 and age_src.nodata is not None,
            "SLU2010 age original header differs")
    age=exact_source_vrt(stack,age_src,target,Resampling.nearest)
    return target,forest,water,bm,age


def run(opts):
    prior=original_json(opts.prior275,PRIOR_STATUS)
    require(prior["analysis_crs"]=="EPSG:3006" and prior["cell_size_m"]==25
            and prior["locked_2003_2018_no_registered_harvest_cells"]==1286044,
            "Source population changed")
    strata={key:empty_stats() for key in ("age2010_model","biomass2015","block","block_age2010_model")}
    sums=np.zeros(8,dtype=np.float64)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff,.zip",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
      with ExitStack() as st:
        target,forest,water,bm,age=build_required_layers(st,opts)
        require(matches_expected_crs(target.crs,3006) and tuple(target.res)==(25,25),
                "Incorrect true analysis CRS/grid")
        for _,window in target.block_windows(1):
            _,_,locked,_,_,b15,b18,_,_=locked_in_window(target,forest,water,bm,window)
            if not np.any(locked):continue
            rr,cc=np.nonzero(locked)
            x=b15[rr,cc].astype(np.float64);y=b18[rr,cc].astype(np.float64)
            a=read_valid(age,window)[rr,cc]
            ages=age_code(a)
            bio=biomass_code(x)
            eb,nb=spatial_block_values(target,window,rr,cc)
            pairs=np.stack([eb,nb],axis=1)
            identifiers,inv=np.unique(pairs,axis=0,return_inverse=True)
            codes=np.array([int(e)*1000+int(n) for e,n in identifiers],dtype=np.int64)
            blocks=codes[inv]
            accumulate(strata["age2010_model"],ages,x,y)
            accumulate(strata["biomass2015"],bio,x,y)
            accumulate(strata["block"],blocks,x,y)
            for key in np.unique(blocks):
                subset=blocks==key
                accumulate(strata["block_age2010_model"],blocks[subset]*10+ages[subset],x[subset],y[subset])
            d=y-x
            sums += np.array([len(x),x.sum(dtype=np.float64),y.sum(dtype=np.float64),
                              d.sum(dtype=np.float64),np.abs(d).sum(dtype=np.float64),
                              np.square(d).sum(dtype=np.float64),
                              np.count_nonzero(d>0),np.count_nonzero(d<0)])
    require(int(sums[0])==1286044,"Locked cell count differs from PR275")
    require(math.isclose(sums[1],prior["locked_2015_model_product_raw_sum"],abs_tol=.1,rel_tol=1e-10),
            "SLU2015 sum does not reproduce original #275")
    require(math.isclose(sums[2],prior["locked_2018_model_product_raw_sum"],abs_tol=.1,rel_tol=1e-10),
            "SGD2 sum does not reproduce original #275")
    for group,groupstats in strata.items():
        total=np.sum(np.array(list(groupstats.values()),dtype=np.float64),axis=0)
        require(int(total[0])==1286044 and np.allclose(total,sums,atol=.2,rtol=1e-10),
                "Strata do not sum to entire locked population: "+group)
    require(len(strata["block"])==len(prior["geographic_20km_blocks"])==17,
            "20km block partition changed")
    for b in prior["geographic_20km_blocks"]:
        key=int(b["east_block"])*1000+int(b["north_block"])
        r=strata["block"][key]
        require(int(r[0])==b["cells"] and math.isclose(r[1],b["sum2015"],abs_tol=.1)
                and math.isclose(r[2],b["sum2018"],abs_tol=.1),
                "Stratified block does not match published #275")
    report={
       "status":STATUS,"source_pr":275,"analysis_crs":"EPSG:3006",
       "cell_size_m":25,"locked_population_cells":1286044,
       "mask_definition":"NMD2018 strict forest, both biomass products valid, no recorded Avvdatum 2003-2018 or undated flag",
       "source_product_pairing":"SLU2015 Biomass_leaf / SGD2_BIO; modeled products not ground truth or proven same component",
       "full_original_raster_grid_reprojection":True,
       "stand_year_age_independently_observed":False,
       "age_strata_source":"SLU2010 kNN AGE model, EPSG:3021 25m, warped nearest to EPSG:3006 25m; NOT field stand age",
       "biomass_strata_source":"SLU2015 modeled biomass; conditioning creates mathematical coupling with source difference",
       "forest_growth_estimated":False,"field_accuracy_estimated":False,
       "overall":summary(sums),
       "strata":{
            group:[{"code":str(code),"metric":summary(values)}
                   for code,values in sorted(stats.items())]
            for group,stats in strata.items()
       },
       "age_class_labels":{"0":"0–39 (2010 proxy)","1":"40–79 (2010 proxy)",
                           "2":"80–119 (2010 proxy)","3":"120+ (2010 proxy)",
                           "4":"unknown"},
       "biomass2015_class_labels":{"0":"0–<25","1":"25–<50","2":"50–<100",
                                   "3":"100–<150","4":"150–<200","5":"200+"},
       "not_run_without_verified_source":{
          "tree_species":"No verified original same-grid species raster introduced by PR344",
          "tree_height":"No verified exact height raster introduced by PR344",
          "true_product_bias":"No independent biomass field reference",
       },
       "model_decision":"NO_A0_A1_A2_RANKING_NO_V4_V2_V3_UNCHANGED"
    }
    opts.output.parent.mkdir(exist_ok=True,parents=True)
    opts.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_PAIRED_STRATIFIED_PRODUCT_DIFF_344",json.dumps({
       "cells":int(sums[0]),"blocks":len(strata["block"]),
       "mean_delta":summary(sums)["mean_SGD2_minus_SLU2015_tTS_ha"]}))


def main():
    p=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018",
                "age2010","prior275","workdir","output"):
        p.add_argument("--"+arg,required=True,type=Path)
    opt=p.parse_args()
    # Inputs are exact original sources; no unrelated volume/SIS downloads.
    run(opt)

if __name__=="__main__":
    main()
