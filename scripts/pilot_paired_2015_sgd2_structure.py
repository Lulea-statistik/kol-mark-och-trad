#!/usr/bin/env python3
"""Real-data, systematic spatial pilot of 2015 vs SGD2 forest structure.

Observe modelled HGV, DGV, VOL on identical 25 m EPSG:3006 cells.
Stratify by 2018 NMD source-class FIRST area fractions and registered
2011-2018 harvests. These are DIFFERENT MODEL PRODUCTS. Differences are
not growth, 2018 measurement date, tree age, or physical-unit verification.
The flawed 2010 biomass raster is not opened or used.
"""
from __future__ import annotations
import argparse,collections,contextlib,json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators

URL2015="https://gis.slu.se/data/slu_forest_map/2015/data/"
URL2018="https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/"
SOURCE={
 "height":{"2015":URL2015+"HGV_leaf.tif","2018":URL2018+"SGD2_HGV.tif"},
 "diameter":{"2015":URL2015+"DGV_leaf.tif","2018":URL2018+"SGD2_DGV.tif"},
 "volume":{"2015":URL2015+"VolTot_leaf.tif","2018":URL2018+"SGD2_VOL.tif"}}
BASE=2003
EARLY=np.uint32(sum(1<<(yr-BASE) for yr in range(2011,2016)))
LATE=np.uint32(sum(1<<(yr-BASE) for yr in range(2016,2019)))
GROUPS=("no_recorded_2011_2018_harvest","registered_2011_2015_only",
        "registered_2016_2018_only","registered_both_2011_2015_and_2016_2018")
LAND=("forest_tree_cover_2018","temporarily_nonforest_2018",
      "other_2018","mixed_2018","nmd_partial_or_unknown_2018")

def group_events(bits):
    earlier=(bits&EARLY)!=0
    later=(bits&LATE)!=0
    return (earlier.astype(np.uint8)+2*later.astype(np.uint8))

def land_group(indicators):
    """fractions 4 x rows x cols; NMD class indicators made at native 10m."""
    f,t,o,known=np.asarray(indicators,dtype="float64")
    share=np.stack((f,t,o),axis=0)
    idx=share.argmax(axis=0).astype("uint8")
    idx[(known>=.99)&(share.max(axis=0)<.5)]=3
    idx[known<.99]=4
    return idx

def stats(values):
    if not values:return {"sample_cells":0}
    a=np.concatenate(values,axis=0)
    return {"sample_cells":int(a.shape[0]),
       "2015_raw_mean":float(a[:,0].mean()),"sgd2_raw_mean":float(a[:,1].mean()),
       "model_difference_raw_mean":float((a[:,1]-a[:,0]).mean()),
       "model_difference_raw_median":float(np.median(a[:,1]-a[:,0])),
       "model_difference_raw_p10":float(np.quantile(a[:,1]-a[:,0],.1)),
       "model_difference_raw_p90":float(np.quantile(a[:,1]-a[:,0],.9)),
       "share_sgd2_gt_2015":float(np.mean(a[:,1]>a[:,0])),
       "share_sgd2_lt_2015":float(np.mean(a[:,1]<a[:,0])),
       "share_equal":float(np.mean(a[:,1]==a[:,0]))}

def analyze(args):
    with contextlib.ExitStack() as st:
        ev=st.enter_context(rasterio.open(args.timeline))
        if not matches_expected_crs(ev.crs,3006) or ev.res!=(25.,25.) or ev.count<3:
            raise ValueError("Timeline must be source verified 25m EPSG3006 grid")
        if ev.tags().get("YEAR_ZERO")!="2003":
            raise ValueError("Unexpected harvest event bit base")
        nmd=st.enter_context(rasterio.open(args.nmd))
        if not matches_expected_crs(nmd.crs,3006) or nmd.res!=(10.,10.):
            raise ValueError("Unexpected NMD2018 source raster grid")
        native_path=args.workdir/"nmd_native_10m_indicators.tif"
        nmdqa=make_indicators(nmd,native_path,ev.bounds)
        indicator=st.enter_context(rasterio.open(native_path))
        nmd25=st.enter_context(WarpedVRT(indicator,crs=ev.crs,
                  transform=ev.transform,width=ev.width,height=ev.height,
                  resampling=Resampling.average,dtype="float32"))
        views={}
        for metric,years in SOURCE.items():
            for yr,url in years.items():
                source=st.enter_context(rasterio.open("/vsicurl/"+url))
                if not matches_expected_crs(source.crs,3006):
                    raise ValueError(f"{metric} {yr}: unexpected source CRS")
                wanted=12.5 if yr=="2015" else 10.
                if any(abs(float(r)-wanted)>.1 for r in source.res) or source.count!=1:
                    raise ValueError(f"{metric} {yr}: unexpected native pixel size or bands")
                if source.nodata is None:
                    raise ValueError(f"{metric} {yr}: NoData missing; cannot track valid pixels")
                if source.scales[0]!=1 or source.offsets[0]!=0:
                    raise ValueError(f"{metric} {yr}: nonidentity scale needs independent review")
                views[metric,yr]=st.enter_context(WarpedVRT(source,crs=ev.crs,
                    transform=ev.transform,width=ev.width,height=ev.height,
                    src_nodata=source.nodata,nodata=-9999.,resampling=Resampling.average,
                    dtype="float32"))
        # Sample one every N spatial 25m blocks along both raster dimensions.
        # This is systematic spatial sampling, not an unbiased estimate of total ha.
        vals=collections.defaultdict(list)
        counts=collections.Counter()
        all_windows=0
        used_windows=0
        for _,window in ev.block_windows(1):
            all_windows+=1
            r=int(window.row_off)//int(window.height) if window.height else 0
            c=int(window.col_off)//int(window.width) if window.width else 0
            # block x size usually fixed except edge; div by own width would
            # bias edge windows. Use absolute index based on nominal 256.
            if (int(window.row_off)//256)%args.stride!=0 or (int(window.col_off)//256)%args.stride!=0:
                continue
            inside=ev.read(3,window=window)!=0
            if not inside.any():continue
            undated=ev.read(2,window=window)!=0
            valid=inside&~undated
            used_windows+=1
            group=group_events(ev.read(1,window=window))
            class_id=land_group(nmd25.read([1,2,3,4],window=window))
            counts["sample_inside_cells"]+=int(inside.sum())
            counts["sample_undated_harvest_cells"]+=int((inside&undated).sum())
            for land_id,label in enumerate(LAND):
                for event_id,event_label in enumerate(GROUPS):
                    mask=valid&(class_id==land_id)&(group==event_id)
                    if not mask.any():continue
                    counts["sample_land_event_"+label+"__"+event_label]+=int(mask.sum())
            for metric in SOURCE:
                a15=np.ma.asarray(views[metric,"2015"].read(1,window=window,masked=True),
                    dtype="float64").filled(np.nan)
                a18=np.ma.asarray(views[metric,"2018"].read(1,window=window,masked=True),
                    dtype="float64").filled(np.nan)
                eligible=valid&np.isfinite(a15)&np.isfinite(a18)&(a15>=0)&(a18>=0)
                counts["valid_pair_"+metric]+=int(eligible.sum())
                for land_id,label in enumerate(LAND):
                    for event_id,event_label in enumerate(GROUPS):
                        mask=eligible&(class_id==land_id)&(group==event_id)
                        if mask.any():
                            vals[metric,label,event_label].append(np.column_stack((a15[mask],a18[mask])))
        if used_windows==0:raise ValueError("No municipal raster blocks sampled")
        if counts["valid_pair_volume"]<1000:
            raise ValueError("Not enough real source volume pairs")
        report={
            "status":"REAL_2015_SGD2_PAIRED_STRUCTURE_SPATIAL_PILOT_NOT_GROWTH_OR_AGE",
            "analysis_crs":"EPSG:3006","analysis_resolution_m":25,
            "nmd_original_crs":"EPSG:3006","nmd_original_resolution_m":10,
            "nmd_classes_native_before_reprojection":True,
            "source_products":SOURCE,"source_2015_nominal_year":2015,
            "sgd2_lulea_measurement_date_independently_verified":False,
            "source_physical_units_verified":False,
            "2010_model_used":False,"2025_age_used":False,"historical_2003_2010_stock_estimated":False,
            "spatial_sampling":{"method":"systematic 25m tile blocks with row and col indices divisible by stride",
               "stride_blocks":args.stride,"blocks_total":all_windows,"blocks_sampled_inside":used_windows,
               "is_unbiased_area_estimate":False},
            "nmd_crop_qa":nmdqa,
            "counts":dict(counts),
            "pairs_by_metric_land2018_registered_harvest":{
                metric:{land:{
                    event:stats(vals[metric,land,event]) for event in GROUPS
                    } for land in LAND} for metric in SOURCE},
            "caveats":[
              "The 2015 Skogskarta and SGD2 are different models; numerical differences are NOT measured biological increment",
              "Model year SGD2 does not establish a dated actual observation per cell",
              "No species-specific SGD2 volume; do not infer pine/spruce transition from this comparison",
              "2018 NMD forest/nonforest masks are not historical 2010/2003 land cover",
              "Recorded harvest data may omit events and may be detection rather than exact logging dates",
              "This systematic block sample is a diagnostic subset, NOT full municipality total or area estimator",
              "All comparisons use source raw model numbers; units are not yet independently verified",
              "Height and diameter are not stand age; 2025 age not used for 2018",
              "No 2010 biomass model used; no historical biomass/volume reconstruction performed"] }
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        print("REAL_PAIRWISE_HGV_DGV_VOL_DIAGNOSTIC",json.dumps({"counts":dict(counts),
          "sampled_blocks":used_windows,"sample_strategy":args.stride},ensure_ascii=False))
        return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeline",type=Path,required=True)
    p.add_argument("--nmd",type=Path,required=True)
    p.add_argument("--workdir",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--stride",type=int,default=3)
    a=p.parse_args()
    if not 1<=a.stride<=16:raise ValueError("stride must be 1..16")
    a.workdir.mkdir(parents=True,exist_ok=True)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_HTTP_RETRY_DELAY="2",GDAL_CACHEMAX=256):
        analyze(a)
if __name__=="__main__":main()
