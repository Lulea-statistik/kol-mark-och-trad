#!/usr/bin/env python3
"""PR345: paired SLU2015/SGD2 biomass source-product differences conditioned on
SLU2015 MODELLED species-volume dominance and raw source HGV height classes.

Not field accuracy, not observed growth; never convert HGV raw values to metres
without an independently verified exact-product scale.
"""
from __future__ import annotations
import argparse, json, math
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling

from audit_biomass_stratified_products_344 import (
    STATUS as SOURCE344_STATUS, PRIOR_STATUS, build_required_layers,
    age_code, accumulate, empty_stats, summary, require
)
from audit_biomass_age_sis_a0_a2_339 import (
    locked_in_window, read_valid, spatial_block_values, exact_source_vrt
)
from audit_locked_full_forest_backcast_275 import check_coordinate_system
from fetch_and_compare_biomass_native import matches_expected_crs

STATUS="REAL_PAIRED_SPECIES_VOLUME_DOMINANCE_RAW_HEIGHT_PRODUCT_DIFFERENCES_345_NO_FIELD_TRUTH"
SLU2015_ROOT="https://gis.slu.se/data/slu_forest_map/2015/data/"
VOLUME_FILES=("VolTot_leaf.tif","TallVol_leaf.tif","GranVol_leaf.tif","LovVol_leaf.tif")
HEIGHT_URLS={
    "height2015":"https://gis.slu.se/data/slu_forest_map/2015/data/HGV_leaf.tif",
    "height2018":"https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_HGV.tif",
}
HEIGHT_EDGES=(0,70,100,150,200,float("inf"))
SPECIES_NAMES=("tall_ge60pct_volym","gran_ge60pct_volym",
               "lov_ge60pct_volym","blandat_ingen_ge60pct",
               "saknad_eller_ogiltig_artvolym")
HEIGHT_NAMES=("0_69_raw","70_99_raw","100_149_raw","150_199_raw","200plus_raw","saknad_raw")
LOCKED=1286044


def species_class(total,pine,spruce,deciduous):
    """Use exactly the documented PR328 conservative closure and 60% rule."""
    spp=np.stack([pine,spruce,deciduous],axis=0)
    finite=(np.isfinite(total)&(total>=0)&
            np.all(np.isfinite(spp)&(spp>=0),axis=0))
    positive=finite&(total>0)&(np.sum(spp,axis=0)>0)
    tol=np.maximum(1.,.05*np.maximum(total,1.))
    closed=positive&(np.abs(np.sum(spp,axis=0)-total)<=tol)
    out=np.full(total.shape,4,dtype=np.int16)
    out[closed]=3
    maximum=np.max(spp,axis=0)
    dominance=closed&(maximum>=.6*total)
    which=np.argmax(spp,axis=0)
    out[dominance]=which[dominance].astype(np.int16)
    return out


def height_class(raw):
    out=np.full(raw.shape,5,dtype=np.int16)
    good=np.isfinite(raw)&(raw>=0)
    out[good]=np.digitize(raw[good],HEIGHT_EDGES[1:-1],right=False)
    return out


def key_block(e,n):
    return int(e)*1000+int(n)


def load_raster_views(st,target):
    volumes=[]
    for filename in VOLUME_FILES:
        src=st.enter_context(rasterio.open("/vsicurl/"+SLU2015_ROOT+filename))
        check_coordinate_system(src,12.5,"SLU2015 species volume "+filename)
        require(src.count==1 and src.nodata is not None
                and src.scales[0]==1 and src.offsets[0]==0,
                "Invalid species raster header "+filename)
        volumes.append(exact_source_vrt(st,src,target,Resampling.average))
    heights={}
    for name,url in HEIGHT_URLS.items():
        src=st.enter_context(rasterio.open("/vsicurl/"+url))
        check_coordinate_system(src,12.5 if name=="height2015" else 10,
                                "Original raw HGV "+name)
        require(src.count==1 and src.nodata is not None
                and src.scales[0]==1 and src.offsets[0]==0,
                "Invalid height raster header "+name)
        heights[name]=exact_source_vrt(st,src,target,Resampling.average)
    return volumes,heights


def run(args):
    prior=json.loads(args.prior275.read_text(encoding="utf-8"))
    parent=json.loads(args.prior344.read_text(encoding="utf-8"))
    require(prior.get("status")==PRIOR_STATUS
            and prior["analysis_crs"]=="EPSG:3006"
            and prior["cell_size_m"]==25
            and prior["locked_2003_2018_no_registered_harvest_cells"]==LOCKED,
            "Source PR275 mask provenance changed")
    require(parent.get("status")==SOURCE344_STATUS
            and parent["locked_population_cells"]==LOCKED
            and not parent["field_accuracy_estimated"],
            "PR344 published real same-cell report required")
    stores={name:empty_stats() for name in (
        "species2015_volume","height2015_raw","height2018_raw",
        "species2015_x_age2010","species2015_x_block",
        "height2018_raw_x_age2010","height2018_raw_x_block")}
    totals=empty_stats()
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff,.zip",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
      with ExitStack() as st:
        target,forest,water,bm,age=build_required_layers(st,args)
        require(matches_expected_crs(target.crs,3006) and
                all(abs(v-25)<.01 for v in target.res),
                "Actual working raster CRS/grid changed")
        species,heights=load_raster_views(st,target)
        for _,window in target.block_windows(1):
            _,_,locked,_,_,b15,b18,_,_=locked_in_window(
                target,forest,water,bm,window)
            if not np.any(locked):continue
            rr,cc=np.nonzero(locked)
            x=b15[rr,cc].astype("float64")
            y=b18[rr,cc].astype("float64")
            ag=age_code(read_valid(age,window)[rr,cc])
            v=[read_valid(layer,window)[rr,cc] for layer in species]
            sp=species_class(*v)
            h15=height_class(read_valid(heights["height2015"],window)[rr,cc])
            h18=height_class(read_valid(heights["height2018"],window)[rr,cc])
            east,north=spatial_block_values(target,window,rr,cc)
            blocks=east.astype("int64")*1000+north.astype("int64")
            accumulate(totals,np.zeros(len(x),dtype=np.int16),x,y)
            accumulate(stores["species2015_volume"],sp,x,y)
            accumulate(stores["height2015_raw"],h15,x,y)
            accumulate(stores["height2018_raw"],h18,x,y)
            accumulate(stores["species2015_x_age2010"],sp*10+ag,x,y)
            accumulate(stores["height2018_raw_x_age2010"],h18*10+ag,x,y)
            accumulate(stores["species2015_x_block"],blocks*10+sp,x,y)
            accumulate(stores["height2018_raw_x_block"],blocks*10+h18,x,y)
    base=totals[0]
    require(int(base[0])==LOCKED,"No longer exact PR275 population")
    for idx,year in ((1,"2015"),(2,"2018")):
        require(math.isclose(base[idx],
                  prior[f"locked_{year}_model_product_raw_sum"],
                  rel_tol=1e-10,abs_tol=.2),
                  "Biomass product sum differs from original PR275")
    require(math.isclose(summary(base)["mean_absolute_product_difference_tTS_ha_not_field_MAE"],
                         parent["overall"]["mean_absolute_product_difference_tTS_ha_not_field_MAE"],
                         abs_tol=.0001),"PR344 absolute cell product difference changed")
    for name,group in stores.items():
        stats=np.array(list(group.values()),dtype=np.float64)
        require(len(stats)>0 and int(stats[:,0].sum())==LOCKED,
                "Stratification does not close "+name)
        require(np.allclose(stats.sum(axis=0),base,atol=.2,rtol=1e-10),
                "Aggregate sources differ for "+name)
    report={
        "status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
        "locked_population_cells":LOCKED,
        "locked_population_matches_pr344":True,
        "raster_grids_fully_reprojected_to_actual_working_grid":True,
        "species_definition":"SLU2015 modeled tree-species wood volume, 60% of modeled total after max(1 raw,5%) sum-closure; NOT basal area or field forest type",
        "height_definition":"Original HGV raw model values, not verified as metres for exact raster versions",
        "HGV_raw_to_metre_scale_independently_verified":False,
        "tree_species_field_observed":False,"height_field_observed":False,
        "product_differences_are_biological_growth":False,
        "field_accuracy_estimated":False,"A0_A1_A2_physical_ranking_authorized":False,
        "V4_authorized":False,"V2_V3_changed":False,
        "source_rasters":{"SLU2015_species":list(VOLUME_FILES),
                           "SLU2015_HGV":"HGV_leaf.tif",
                           "SGD2_HGV":"SGD2_HGV.tif"},
        "overall":summary(base),
        "groups":{key:[{"code":str(code),"metric":summary(s)}
                       for code,s in sorted(value.items())]
                  for key,value in stores.items()},
        "labels":{"species":list(SPECIES_NAMES),"height_raw":list(HEIGHT_NAMES)},
        "decision":"NO_FIELD_BIAS_NO_SOURCE_CORRECTION_NO_V4_AGE_AND_SPECIES_MODELED"}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_PAIRED_SPECIES_HEIGHT_345",
          json.dumps({"cells":int(base[0]),"species_class_counts":
                      [int(stores["species2015_volume"][k][0]) for k in range(5)],
                      "height2018_valid":LOCKED-int(stores["height2018_raw"][5][0])}))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018",
                "age2010","prior275","prior344","workdir","output"):
        p.add_argument("--"+arg,required=True,type=Path)
    run(p.parse_args())
