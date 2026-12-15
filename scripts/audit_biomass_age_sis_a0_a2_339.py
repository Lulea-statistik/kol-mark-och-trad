#!/usr/bin/env python3
"""PR339. Real-pixel A0/A1/A2 source-anchored 2003-2018 sensitivity experiment.

A0 = earlier assumed 1.3% annual *net* biomass rate, no measured growth.
A1 = A0 annual rate redistributed over original source cells by official
     Norrbotten age-volume-increment / same-product volume at source anchor.
A2 = A1 plus bounded site-productivity adjustment, separately for pine and
     spruce H100 maps, never silently conflating dominant with site-indicator.
No 2010/2025 biomass/source raster is fit against. Source2010 is a different
kNN model-product comparator, held out from *all* model choices (not field).
No produced annual stock is a verified historical observed biomass.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
import math
from pathlib import Path
import zipfile

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT

from audit_locked_full_forest_backcast_275 import (
    FOREST_MIN, KNOWN_MIN, WATER_MAX, check_coordinate_system)
from audit_locked_biomass_sis_bonitet_317 import potential_bonitet
from audit_sis_norrbotten_zip_structure import FEEDS, HTTPRangeFile, source_url
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263

STATUS = "REAL_LOCKED_PIXEL_A0_A1_A2_AGE_VOLUME_SIS_SPATIAL_DIAGNOSTIC_339_NOT_VALIDATED_BIOMASS_GROWTH"
VOLUME_URLS = {
    2015: "https://gis.slu.se/data/slu_forest_map/2015/data/VolTot_leaf.tif",
    2018: "https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_VOL.tif",
}
YEARS = range(2003, 2019)
ANCHORS = (2015, 2018)
MODELS = ("A0_constant", "A1_age_volume", "A2_pine_SIS", "A2_spruce_SIS")
SCENARIOS = ("low", "central", "high")
AGE_STRATA=("0_39","40_79","80_119","120plus","unknown")
AGE_CODES = ("0_20", "21_40", "41_60", "61_80", "81_100", "101_120", "121_plus")
BAND_NAMES = {"A2_pine_SIS": "pine", "A2_spruce_SIS": "spruce"}
CELL_HA = 0.0625
MIN_VOLUME_M3_HA = 20.0  # denominator floor, explicit sensitivity and invalid-stand flag
SHAPE_CAP_LO = 0.5
SHAPE_CAP_HI = 2.0
SITE_CAP_LO = 0.8
SITE_CAP_HI = 1.2
MIN_VALID_BLOCK = 1000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def original_json(path, expected_status):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    require(d.get("status") == expected_status,
            "Original published file status differs: " + str(path))
    return d


def source_age_increment(age, values):
    """Piecewise official age bands; no implied continuous annual field curve."""
    a = np.asarray(age, dtype=np.float64)
    ret = np.full(a.shape, np.nan, dtype=np.float64)
    edges = [(-np.inf, 20), (20, 40), (40, 60), (60, 80),
             (80, 100), (100, 120), (120, np.inf)]
    for (lo, hi), code in zip(edges, AGE_CODES):
        sel = np.isfinite(a) & (a > 0) & (a <= 300) & (a > lo) & (a <= hi)
        ret[sel] = float(values[code])
    return ret


def age_stratum(age):
    """Same original SLU2010 estimated age, no inferred actual 2015 age."""
    group=np.full(np.asarray(age).shape,4,dtype="uint8")
    good=np.isfinite(age)&(age>0)&(age<300)
    for code,(lo,hi) in enumerate(((0,40),(40,80),(80,120),(120,300))):
        group[good&(age>=lo)&(age<hi)]=code
    return group


def spatial_block_values(target, window, rr, cc):
    east = target.transform.c + (window.col_off + cc + 0.5) * 25
    north = target.transform.f - (window.row_off + rr + 0.5) * 25
    return np.floor(east / 20000).astype("int16"), np.floor(north / 20000).astype("int16")


def read_valid(src, window):
    return np.ma.asarray(src.read(1, window=window, masked=True),
                         dtype="float64").filled(np.nan)


def exact_source_vrt(stack, src, target, resampling):
    # Original EPSG, extent, transform and full raster grid remain attached
    # to GDAL. Reproject/aggregate the COMPLETE source raster grid via GDAL,
    # never approximated through transformed corners/bounds.
    return stack.enter_context(WarpedVRT(
        src, crs=target.crs, transform=target.transform,
        width=target.width, height=target.height,
        src_nodata=src.nodata, nodata=-9999.,
        resampling=resampling, dtype="float32"))


def exact_official_sis(stack, kind, target):
    feed, filename = FEEDS[kind]
    url = source_url(feed, filename)
    with zipfile.ZipFile(HTTPRangeFile(url)) as zz:
        candidates = [i.filename for i in zz.infolist()
                      if i.filename.lower().endswith((".tif", ".tiff")) and not i.is_dir()]
    require(len(candidates) == 1, "Original SIS ZIP TIFF count changed: " + kind)
    member = candidates[0]
    require(not member.startswith("/") and ".." not in member.split("/"),
            "Unsafe SIS ZIP internal path")
    src = stack.enter_context(
        rasterio.open("/vsizip//vsicurl/" + url + "/" + member))
    check_coordinate_system(src, 10, "Official SIS "+kind)
    require(src.count == 1 and src.nodata is not None
            and src.scales[0] == 1 and src.offsets[0] == 0,
            "SIS original raster units, offset or NoData changed: "+kind)
    return exact_source_vrt(stack, src, target, Resampling.nearest)


def build_layers(stack, options):
    target = stack.enter_context(rasterio.open(options.timeline))
    native = stack.enter_context(rasterio.open(options.nmd))
    check_coordinate_system(target, 25, "Original Avvdatum timeline")
    check_coordinate_system(native, 10, "Original native NMD2018")
    require(target.count == 4 and target.tags().get("YEAR_ZERO") == "2003"
            and target.tags().get("YEAR_FIELD") == "Avvdatum (NOT Arendear)",
            "Avvdatum provenance, year or number of bands changed")
    options.workdir.mkdir(parents=True, exist_ok=True)
    maskpath = options.workdir / "native_nmd_339.tif"
    make_indicators(native, maskpath, target.bounds)
    masksrc = stack.enter_context(rasterio.open(maskpath))
    waterpath = options.workdir / "native_water_339.tif"
    make_water_indicators_263(native, masksrc, waterpath)
    watersrc = stack.enter_context(rasterio.open(waterpath))
    forest = exact_source_vrt(stack, masksrc, target, Resampling.average)
    water = exact_source_vrt(stack, watersrc, target, Resampling.average)

    bm = {}
    for year, filename, size in (
        (2010, options.biomass2010, 25),
        (2015, options.biomass2015, 12.5),
        (2018, options.biomass2018, 10),
    ):
        src = stack.enter_context(rasterio.open(filename))
        if year == 2010:
            require(matches_expected_crs(src.crs,3021)
                    and all(abs(v-25) < .01 for v in src.res),
                    "2010 SLU model product must be original EPSG:3021/25m")
        else:
            check_coordinate_system(src,size,str(year)+" original source biom")
        require(src.count == 1 and src.nodata is not None and
                src.scales[0] == 1 and src.offsets[0] == 0,
                "Invalid original biomass raster units and NoData")
        bm[year] = exact_source_vrt(stack, src, target, Resampling.average)

    src_age = stack.enter_context(rasterio.open(options.age2010))
    require(matches_expected_crs(src_age.crs,3021)
            and all(abs(v-25) < .01 for v in src_age.res)
            and src_age.count == 1 and src_age.nodata is not None,
            "2010 AGE must be original SLU EPSG3021 / 25m and NoData defined")
    age = exact_source_vrt(stack, src_age, target, Resampling.nearest)

    volumes = {}
    for year, url in VOLUME_URLS.items():
        src = stack.enter_context(rasterio.open("/vsicurl/"+url))
        check_coordinate_system(src,12.5 if year==2015 else 10,
                                "Same-issuer original wood volume "+str(year))
        require(src.count==1 and src.nodata is not None and
                src.scales[0]==1 and src.offsets[0]==0,
                "Invalid same-product wood-volume source raster")
        volumes[year] = exact_source_vrt(stack, src, target, Resampling.average)
    sis = {sp:exact_official_sis(stack,sp,target) for sp in ("pine","spruce")}
    return target,forest,water,bm,age,volumes,sis


def locked_in_window(target, forest, water, bm, w):
    interior = target.read(3,window=w)!=0
    f = forest.read([1,4],window=w)
    z = water.read([1,2],window=w)
    strict = (interior & (f[0]>=FOREST_MIN) & (f[1]>=KNOWN_MIN)
              & (z[0]<=WATER_MAX) & (z[1]<=WATER_MAX))
    bits = target.read(1,window=w).astype("uint32")
    undated = target.read(2,window=w)!=0
    require(not np.any((bits[strict] >> np.uint32(16)) != 0),
            "Original Avvdatum includes unsupported 2019+ bit")
    b15 = read_valid(bm[2015],w)
    b18 = read_valid(bm[2018],w)
    g15 = np.isfinite(b15)&(b15>=0)
    g18 = np.isfinite(b18)&(b18>=0)
    joint = strict & g15 & g18
    locked = joint & (bits==0) & ~undated
    return strict, joint, locked, bits, undated, b15, b18, g15, g18


def stand_shape(age2010,vol,year,official_profile,denominator):
    a = age2010 + (year - 2010)
    inc = source_age_increment(a,official_profile)
    valid = (np.isfinite(age2010) & (age2010>0) & (age2010<300)
             & np.isfinite(vol) & (vol>0) & np.isfinite(inc) & (a>0))
    ratio = np.full(a.shape,np.nan,dtype="float64")
    ratio[valid] = inc[valid] / np.maximum(vol[valid],MIN_VOLUME_M3_HA)
    return ratio,valid


def site_factor(source,kind):
    """Use alternative H100 maps. Never infer site-indicating species from cover."""
    lo,hi=potential_bonitet(kind,source)
    valid=np.isfinite(lo)&np.isfinite(hi)&(lo>0)&(hi>0)
    response=np.ones(source.shape,dtype="float64")
    # H100=20 potential ranges -> 4.0 m3sk/ha/yr midpoint in both
    # original official #317 tabulations; use square-root dampening.
    response[valid]=np.clip(
        np.sqrt(((lo[valid]+hi[valid])*0.5)/4.0),
        SITE_CAP_LO,SITE_CAP_HI)
    return response,valid


def increment(stats,block,model,values,target):
    # All result values are source-product diagnostic tTS/ha, not field error.
    err=np.asarray(values,dtype="float64")-np.asarray(target,dtype="float64")
    stat=stats[block][model]
    stat[0]+=len(err)
    stat[1]+=float(np.abs(err).sum(dtype="float64"))
    stat[2]+=float(np.square(err).sum(dtype="float64"))
    stat[3]+=float(err.sum(dtype="float64"))


def run(opts):
    prior=original_json(opts.prior275,
        "REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH")
    assumptions=original_json(opts.assumptions235,
        "REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY")
    official=original_json(opts.official339,
        "PINNED_OFFICIAL_SLU_PXWEB_NORRBOTTEN_AGE_VOLUME_INCREMENT_339_SHAPE_REFERENCE_NOT_BIOMASS")
    require(prior["analysis_crs"]=="EPSG:3006" and prior["cell_size_m"]==25
            and prior["locked_2003_2018_no_registered_harvest_cells"]==1286044
            and prior["locked_area_ha"]==80377.75,
            "PR275 real fixed forest 25m source changed")
    require(official["original_json_sha256"]==
            "4c1ad6008ec5bf1d36310486416d222a118c5fe8fc54f95bebfb7c58ff760575",
            "Original official PR319 source JSON fingerprint changed")
    profile=official["profiles"]["2010"]
    require(profile["growth_year_start"]==2006 and profile["growth_year_end"]==2014
            and official["age_class_order"]==list(AGE_CODES)
            and all(float(profile[k])>0 for k in AGE_CODES),
            "Original SLU official age profile changed")
    base_rates={}
    params=assumptions["result"]["assumed_relative_annual_net_growth_parameters"]
    for scenario in SCENARIOS:
        v=params[scenario]
        rate=(float(v["pine"])+float(v["spruce"]))/2
        require(0<rate<.05,"Unexpected PR235 historical assumption")
        base_rates[scenario]=rate
    require(math.isclose(base_rates["central"],.013,rel_tol=0,abs_tol=1e-12),
            "A0 reference central growth no longer 1.3%")
    required=prior["locked_2003_2018_no_registered_harvest_cells"]
    # First pass: normalization is computed strictly from anchor-covariates,
    # NOT from source2010 comparison target. Nothing fitted to historical maps.
    norm_numer=defaultdict(float)
    norm_denom=defaultdict(float)
    # Genuine held-out 20km blocks for source-only rate normalization.
    norm_numer_block=defaultdict(float)
    norm_denom_block=defaultdict(float)
    audit=Counter()
    anchored_sum=defaultdict(float)
    block_source=defaultdict(lambda:defaultdict(float))
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff,.zip",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
        with ExitStack() as st:
            target,forest,water,bm,age,volumes,sis=build_layers(st,opts)
            for _,w in target.block_windows(1):
                strict,joint,locked,bits,undated,b15,b18,g15,g18=locked_in_window(
                    target,forest,water,bm,w)
                audit["strict"]+=int(strict.sum())
                audit["joint"]+=int(joint.sum())
                audit["valid_2015"]+=int((strict&g15).sum())
                audit["valid_2018"]+=int((strict&g18).sum())
                audit["locked"]+=int(locked.sum())
                audit["cut_joint"]+=int((joint&(bits!=0)).sum())
                audit["undated_joint"]+=int((joint&undated).sum())
                if not locked.any():continue
                rr,cc=np.nonzero(locked)
                ag=read_valid(age,w)[rr,cc]
                vol={y:read_valid(v,w)[rr,cc] for y,v in volumes.items()}
                bs={2015:b15[rr,cc],2018:b18[rr,cc]}
                east,north=spatial_block_values(target,w,rr,cc)
                block_keys,block_i=np.unique(
                    np.column_stack((east,north)),axis=0,return_inverse=True)
                for anchor in ANCHORS:
                    base=bs[anchor]
                    v=vol[anchor]
                    anchored_sum[anchor]+=float(base.sum(dtype="float64"))
                    eligible=(np.isfinite(ag)&(ag>0)&(ag<300)
                              &np.isfinite(v)&(v>0)&(base>0))
                    audit[f"eligible_A1_{anchor}"]+=int(eligible.sum())
                    audit[f"age_valid_{anchor}"]+=int(
                        (np.isfinite(ag)&(ag>0)&(ag<300)).sum())
                    audit[f"volume_valid_{anchor}"]+=int((np.isfinite(v)&(v>0)).sum())
                    for year in range(2003,anchor):
                        # Same 2003-2017 transitions as the second pass.
                        u,ok=stand_shape(ag,v,year,profile,0)
                        ok &= eligible
                        if np.any(ok):
                            norm_numer[anchor,year]+=float(
                                np.sum(base[ok]*u[ok],dtype="float64"))
                            norm_denom[anchor,year]+=float(
                                np.sum(base[ok],dtype="float64"))
                            for ix,key in enumerate(block_keys):
                                matched=ok & (block_i==ix)
                                if not matched.any():continue
                                code=(anchor,year,int(key[0]),int(key[1]))
                                norm_numer_block[code]+=float(np.sum(
                                    base[matched]*u[matched],dtype="float64"))
                                norm_denom_block[code]+=float(np.sum(
                                    base[matched],dtype="float64"))
    require(audit["strict"]==1425058 and audit["joint"]==
            prior["joint_valid_biomass_product_cells"]
            and audit["locked"]==required,
            "Source original strict/joint/locked cell population changed")
    require(audit["valid_2015"]>0 and audit["valid_2018"]>0,
            "Source original biomass coverage empty")
    for anchor in ANCHORS:
        require(math.isclose(anchored_sum[anchor],
                prior[f"locked_{anchor}_model_product_raw_sum"],rel_tol=1e-9,abs_tol=.05),
                "Original biomass anchor raw values differ from published PR275")
        require(audit[f"eligible_A1_{anchor}"]/required>=.65,
                "Real age plus source-matched wood-volume overlap too small")
        for year in range(2003,anchor):
            require(norm_denom[anchor,year]>0 and
                    0<norm_numer[anchor,year]/norm_denom[anchor,year]<.3,
                    "No valid normalized SLU age-shape on real original cohort")
    # Second pass: use precommitted A0 growth-rate assumptions; normalize the
    # age-shape by anchor-B weights, never by 2010 observed/model raster labels.
    sums=defaultdict(float)
    age_strata_sums=defaultdict(float)
    age_strata_source=defaultdict(float)
    age_strata_counts=Counter()
    quality=Counter()
    evals=defaultdict(lambda:defaultdict(lambda:[0,0.,0.,0.]))
    anchor_offsets=defaultdict(float)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff,.zip",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
        with ExitStack() as st:
            target,forest,water,bm,age,volumes,sis=build_layers(st,opts)
            for _,w in target.block_windows(1):
                _,_,locked,_,_,b15,b18,_,_=locked_in_window(target,forest,water,bm,w)
                if not locked.any():continue
                rr,cc=np.nonzero(locked)
                ag=read_valid(age,w)[rr,cc]
                age_groups=age_stratum(ag)
                vmap={y:read_valid(v,w)[rr,cc] for y,v in volumes.items()}
                bs={2015:b15[rr,cc],2018:b18[rr,cc]}
                sx={k:read_valid(v,w)[rr,cc] for k,v in sis.items()}
                responses={k:site_factor(v,k) for k,v in sx.items()}
                ref2010=read_valid(bm[2010],w)[rr,cc]
                valid2010=np.isfinite(ref2010)&(ref2010>=0)
                eb,nb=spatial_block_values(target,w,rr,cc)
                keys,inverse=np.unique(np.column_stack((eb,nb)),axis=0,
                                       return_inverse=True)
                for anchor in ANCHORS:
                    base=bs[anchor]
                    av=vmap[anchor]
                    for ix,key in enumerate(AGE_STRATA):
                        group_sel=(age_groups==ix)
                        age_strata_counts[anchor,key]+=int(group_sel.sum())
                        age_strata_source[anchor,key]+=float(
                            np.sum(base[group_sel],dtype="float64"))*CELL_HA
                    eligibility=(np.isfinite(ag)&(ag>0)&(ag<300)
                                 &np.isfinite(av)&(av>0)&(base>0))
                    for kind,(resp,good) in responses.items():
                        quality[f"{anchor}_SIS_{kind}_available"]+=int(
                            (eligibility&good).sum())
                    quality[f"{anchor}_gross_age_shape_eligible"]+=int(eligibility.sum())
                    pred={(model,sc):base.copy() for model in MODELS
                          for sc in SCENARIOS}
                    for year in range(anchor,2002,-1):
                        for model in MODELS:
                            for sc in SCENARIOS:
                                value=pred[model,sc]
                                require(np.isfinite(value).all() and (value>=0).all(),
                                        "Nonfinite or negative trial biomass in "+model)
                                sums[anchor,year,model,sc]+=float(
                                    value.sum(dtype="float64"))*CELL_HA
                                for ix,key in enumerate(AGE_STRATA):
                                    ss=(age_groups==ix)
                                    age_strata_sums[anchor,year,key,model,sc]+=float(
                                        np.sum(value[ss],dtype="float64"))*CELL_HA
                        if year==2010:
                            for ix,key in enumerate(keys):
                                sel=valid2010&(inverse==ix)
                                if not sel.any():continue
                                block=(anchor,int(key[0]),int(key[1]))
                                for model in MODELS:
                                    increment(evals,block,model,
                                              pred[model,"central"][sel],
                                              ref2010[sel])
                        if year==2003:continue
                        u,ok=stand_shape(ag,av,year,profile,0)
                        ok &= eligibility
                        ratio=np.ones(base.shape,dtype="float64")
                        # Each held-out 20km block gets its annual normalizer
                        # from OTHER source pixels. 2010 target remains unseen.
                        normalization=np.ones(base.shape,dtype="float64")
                        for ix,key in enumerate(keys):
                            code=(anchor,year-1,int(key[0]),int(key[1]))
                            top=norm_numer[anchor,year-1]-norm_numer_block[code]
                            bot=norm_denom[anchor,year-1]-norm_denom_block[code]
                            require(bot>0 and top>0,
                                    "Leave-20km-block-out source reference missing")
                            normalization[inverse==ix]=top/bot
                        ratio[ok]=u[ok]/normalization[ok]
                        over=ok&((ratio>SHAPE_CAP_HI)|(ratio<SHAPE_CAP_LO))
                        quality[f"{anchor}_year_{year}_uncapped_ratio"]+=int(over.sum())
                        ratio=np.clip(ratio,SHAPE_CAP_LO,SHAPE_CAP_HI)
                        for sc in SCENARIOS:
                            rate=base_rates[sc]
                            pred["A0_constant",sc] /= 1.+rate
                            pred["A1_age_volume",sc] /= 1.+rate*ratio
                            for name,kind in BAND_NAMES.items():
                                factor,available=responses[kind]
                                # Missing SIS never imputed from the other site
                                # species: identical to age-model A1, flagged.
                                response=np.where(available,factor,1.)
                                pred[name,sc]/=1.+rate*ratio*response
    annual=[]
    annual_age_groups=[]
    for anchor in ANCHORS:
        ref=sums[anchor,anchor,"A0_constant","central"]
        require(math.isclose(ref,anchored_sum[anchor]*CELL_HA,
                             abs_tol=0.1,rel_tol=1e-9),
                "Mass conservation at source anchor failed")
        for year in range(2003,anchor+1):
            values={}
            for model in MODELS:
                scenarios={scenario:{
                    "scenario_tTS_assumed_source_biomass":sums[anchor,year,model,scenario],
                    "index_to_own_anchor_100":100*sums[anchor,year,model,scenario]/ref
                } for scenario in SCENARIOS}
                values[model]=scenarios
            annual.append({"anchor":anchor,"year":year,
                           "locked_same_source_cells":required,
                           "source_anchor_mass_tTS_from_raw_model_product":ref,
                           "models":values})
            for group in AGE_STRATA:
                group_anchor=age_strata_source[anchor,group]
                group_models={}
                for model in MODELS:
                    group_models[model]={}
                    for scenario in SCENARIOS:
                        value=age_strata_sums[anchor,year,group,model,scenario]
                        group_models[model][scenario]={
                            "scenario_tTS_assumed_source_biomass":value,
                            "index_to_own_anchor_100":
                                100*value/group_anchor if group_anchor>0 else None}
                annual_age_groups.append({
                    "anchor":anchor,"year":year,"model_age2010_group":group,
                    "same_locked_original_group_cells":age_strata_counts[anchor,group],
                    "source_anchor_mass_tTS_from_raw_model_product":group_anchor,
                    "models":group_models})
            for model in MODELS:
                for scenario in SCENARIOS:
                    by_groups=sum(age_strata_sums[anchor,year,group,model,scenario]
                                  for group in AGE_STRATA)
                    require(math.isclose(by_groups,sums[anchor,year,model,scenario],
                                         abs_tol=.2,rel_tol=1e-10),
                            "Age strata must sum to the exact full cohort model mass")
        for model in MODELS:
            for sc in SCENARIOS:
                require(math.isclose(sums[anchor,anchor,model,sc],ref,
                                     rel_tol=1e-10,abs_tol=.01),
                        "One model failed to close to its own source product")
        source_2010=next(row for row in annual
                         if row["anchor"]==anchor and row["year"]==2010)
        anchor_offsets[anchor]=source_2010["models"]["A0_constant"]["central"][
            "scenario_tTS_assumed_source_biomass"]
    report_blocks=[]
    summary={}
    for anchor in ANCHORS:
        agg={name:np.zeros(4,dtype="float64") for name in MODELS}
        wins={name:0 for name in MODELS if name!="A0_constant"}
        reliable=0
        for (a,e,n),stats in sorted(evals.items()):
            if a!=anchor:continue
            base=stats["A0_constant"]
            N=int(base[0])
            require(all(int(stats[k][0])==N for k in MODELS),
                    "2010 comparator uses different cell populations between models")
            if N<=0:continue
            row={"anchor":anchor,"east_block":e,"north_block":n,
                 "same_valid_2010_model_reference_cells":N,
                 "at_least_1000_comparable_cells":N>=MIN_VALID_BLOCK,
                 "model_metrics":{}}
            base_mae=base[1]/N
            for name in MODELS:
                v=np.array(stats[name],dtype="float64")
                agg[name]+=v
                mae=v[1]/N
                row["model_metrics"][name]={
                    "mae_against_different_2010_model_tTS_ha":mae,
                    "rmse_against_different_2010_model_tTS_ha":
                        math.sqrt(v[2]/N),
                    "bias_against_different_2010_model_tTS_ha":v[3]/N,
                    "MAE_reduction_vs_A0_fraction_if_positive":
                        1.-mae/base_mae if base_mae>0 else None}
                if N>=MIN_VALID_BLOCK and name!="A0_constant" and mae<base_mae:
                    wins[name]+=1
            if N>=MIN_VALID_BLOCK:reliable+=1
            report_blocks.append(row)
        base=agg["A0_constant"]
        N=int(base[0])
        require(N>=100000 and reliable>=10,
                "Source2010 modeled reference lacks enough common 20km blocks")
        summary[anchor]={
            "different_2010_model_reference_valid_comparison_cells":N,
            "eligible_geographical_20km_blocks_min1000cells":reliable,
            "model_summary":{}}
        for name in MODELS:
            v=agg[name]
            mae=v[1]/N
            base_mae=base[1]/N
            frac=1.-mae/base_mae if base_mae else None
            summary[anchor]["model_summary"][name]={
                "MAE_tTS_ha_against_2010_model_product_not_field":
                    mae,
                "RMSE_tTS_ha_against_2010_model_product_not_field":
                    math.sqrt(v[2]/N),
                "mean_signed_bias_tTS_ha":v[3]/N,
                "relative_MAE_reduction_vs_A0":frac,
                "blocks_with_better_MAE_than_A0":wins.get(name,None),
                "diagnostic_screen_5pct_and_60pct_blocks_not_physical":
                    bool(name!="A0_constant" and frac is not None
                         and frac>=0.05 and
                         wins.get(name,0)>=math.ceil(reliable*.6))}
    out={
        "status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
        "locked_same_cell_population":required,"locked_area_ha":required*CELL_HA,
        "strict_nmd2018_source_forest_cells":audit["strict"],
        "both_biomass_source_products_valid_cells":audit["joint"],
        "source_2015_original_biomass_sum_tTS_per_ha_raw":
            anchored_sum[2015],
        "source_2018_original_biomass_sum_tTS_per_ha_raw":
            anchored_sum[2018],
        "original_biomass_anchors_not_harmonized":True,
        "verified_original_avvdatum_intervening_events_excluded_from_all_four_growth_models":True,
        "joint_source_valid_cells_with_any_registered_2003_2018_harvest":audit["cut_joint"],
        "joint_source_valid_cells_with_undated_avvdatum":audit["undated_joint"],
        "model_A0_source":"PR275 and PR235 original uncalibrated net-assumption rates",
        "model_A1_source":"SLU official Norrbotten 3.31c 2010 mean 2006-2014 age m3sk volume increment relative distribution, same-anchor original wood-volume products",
        "model_A2_source":"PR317 Skogskunskap H100 bonitet potential, separate pine and spruce SIS with conservative square-root max +-20% and unsupported SIS fallback A1",
        "source_age_proxy":"original SLU2010 kNN AGE EPSG3021 25m; anchored hypothetical age(t)=age2010+(t-2010); age products not independent field ages",
        "all_source_rasters_correctly_warped_entire_grid_to_epsg3006_25m":True,
        "official_norrbotten_age_volume_reference":official,
        "age_volume_source_native_urls":VOLUME_URLS,
        "age_ratio_denominator_floor_m3sk_ha":MIN_VOLUME_M3_HA,
        "age_shape_factor_limits":[SHAPE_CAP_LO,SHAPE_CAP_HI],
        "site_sensitivity_factor_limits":[SITE_CAP_LO,SITE_CAP_HI],
        "official_age_volume_increment_is_NET_biomass_growth":False,
        "age_volume_proxy_model_is_independent_field_growth":False,
        "annual_net_rate_source_is_empirical_growth":False,
        "age_shape_normalizations_by_anchor_and_year_NOT_calibrated_with_2010":
            [{"anchor":a,"year":y,
              "biomass_weighted_age_volume_increment_over_source_volume":
                norm_numer[a,y]/norm_denom[a,y]}
             for a in ANCHORS for y in range(2003,a)],
        "base_assumed_annual_relative_rate_by_scenario":base_rates,
        "age_volume_site_source_validity_counts":dict(sorted(quality.items())),
        "source_2010_is_MODEL_PRODUCT_NOT_FIELD_OR_INDEPENDENT_GROWTH":True,
        "source_2010_is_NEVER_used_for_model_fit_or_rate_selection":True,
        "each_20km_block_left_out_of_age_shape_source_only_normalization":True,
        "source_2010_biomass_never_calibrates_any_model_parameter":True,
        "source_age_and_volume_validity_counts":dict(sorted(audit.items())),
        "2010_model_product_component_identity_with_2015_and_SGD2_verified":False,
        "source_2010_model_vs_model_can_test_true_biomass_accuracy":False,
        "blockwise_diagnostic_2010":summary,
        "blocks_20km":report_blocks,
        "annual":annual,
        "age_groups_2010_are_remote_sensing_model_proxies_not_field_stand_ages":True,
        "age_groups_modelled_source_2010":list(AGE_STRATA),
        "annual_by_2010_modelled_age_group":annual_age_groups,
        "no_registered_harvest_does_not_prove_no_other_disturbance":True,
        "historical_forest_mask_2003_independently_validated":False,
        "independent_field_validation_completed":False,
        "confidence_intervals_statistically_calibrated":False,
        "physical_historical_growth_V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"A0 reference versus A1 age-volume shape and two alternative A2 H100 sensitivities on real locked original pixels. Report older 2010 model-product agreement as spatial block diagnostic ONLY, not independent predictive accuracy; recorded harvest handled separately from PR293/294 with different changing cohorts, NOT added to this fixed forest curve. Do not select or publish a physical-growth V4."
    }
    opts.output.parent.mkdir(exist_ok=True,parents=True)
    opts.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                           encoding="utf-8")
    print("PR339_REAL_A0_A2_PIXEL_COHORT",json.dumps({
       "locked":required,"age_volume_eligible_2015":int(audit["eligible_A1_2015"]),
       "age_volume_eligible_2018":int(audit["eligible_A1_2018"]),
       "2010_diagnostic":{str(a):summary[a]["model_summary"] for a in ANCHORS},
       "no_physical_V4":True},ensure_ascii=False))


def synthetic_unit_test():
    assert np.allclose(source_age_increment(
        np.array([10,20,20.1,40,41,60,61,80,81,100,101,120,121,250,np.nan]),
        {"0_20":.8,"21_40":3.8,"41_60":3.7,"61_80":3.5,
         "81_100":3.2,"101_120":3.3,"121_plus":2.6})[:14],
        [.8,.8,3.8,3.8,3.7,3.7,3.5,3.5,3.2,3.2,3.3,3.3,2.6,2.6])
    assert np.isnan(source_age_increment(np.array([-10.]),
        {k:1. for k in AGE_CODES})[0])
    for kind in ("pine","spruce"):
        factor,valid=site_factor(np.array([5.,20.,45.]),kind)
        assert not valid[0] and not valid[2] and valid[1]
        assert math.isclose(factor[1],1.,abs_tol=1e-9)
        assert np.all((factor>=SITE_CAP_LO)&(factor<=SITE_CAP_HI))
    print("PASS_ONLY_SYNTHETIC_AGE_SHAPE_SIS_SOURCE_RULES_339")


if __name__=="__main__":
    synthetic_unit_test()
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("timeline","nmd","biomass2010","biomass2015","biomass2018",
                 "age2010","prior275","assumptions235","official339",
                 "workdir","output"):
        p.add_argument("--"+name.replace("_","-"),type=Path,required=True)
    run(p.parse_args())
