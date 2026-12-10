#!/usr/bin/env python3
"""PR277: independent spatial 20km held-out validation of height and diameter cross-sectional product models, NOT historical growth.

Uses original 10m NMD indicators and genuine 2015/SGD2 model raster clips;
2003-2018 Avvdatum bitmask only. Never infers original stand on cut cells,
2025, unobserved harvest 2000-02, removed mass or calibrated growth.
"""
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
# Historical analysis needs no GSHHG/coast-distance or scipy dependency.
# Mirror PR265's exact verified strict NMD forest thresholds and raster CRS checks.
FOREST_MIN=.99
KNOWN_MIN=.99
WATER_MAX=.001

def check_coordinate_system(src,size,label):
    if (not matches_expected_crs(src.crs,3006)
            or any(abs(float(v)-size)>0.01 for v in src.res)):
        raise ValueError(f"{label} must use verified EPSG:3006 {size}m raster grid")
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from fetch_and_compare_biomass_native import matches_expected_crs

YEAR_ZERO=2003
YEARS=tuple(range(YEAR_ZERO,2019))
ANCHORS=(2015,2018)
HISTORY_MASK=(1<<16)-1

def classify(valid,cutbits,undated,target,anchor):
    if target>anchor:raise ValueError("Target cannot be after anchor")
    # 'Target year' means condition at END of that year. Events strictly after it
    # and through anchor determine whether the anchor can be backcast.
    mask=sum(1<<(yr-YEAR_ZERO) for yr in range(target+1,anchor+1))
    intervene=(cutbits&mask)!=0
    undated_mask=undated!=0
    unknown=valid&undated_mask
    blocked=valid&~undated_mask&intervene
    noevent=valid&~undated_mask&~intervene
    assert np.count_nonzero(unknown)+np.count_nonzero(blocked)+np.count_nonzero(noevent)==np.count_nonzero(valid)
    return unknown,blocked,noevent

def main():
    p=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018",
                "height2015","diameter2015","height2018","diameter2018",
                "prior275","workdir","output"):
        p.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    prior=json.loads(a.prior275.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH":
        raise ValueError("Verified full-city locked cohort #275 required")
    a.workdir.mkdir(parents=True,exist_ok=True)
    stats=defaultdict(Counter)
    count=Counter()
    # Correlation sufficient statistics calculated only on matched valid
    # source cells. Predictor/target association is NOT observed growth.
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(target,25,"2003-2018 recorded harvest")
        check_coordinate_system(native,10,"NMD2018 source")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003" or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Dated Avvdatum source changed")
        make_indicators(native,a.workdir/"nmd_native_276.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_276.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"nmd_water_native_276.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"nmd_water_native_276.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        raw={}
        for name,filename,size in (
            ("biomass2015",a.biomass2015,12.5),("biomass2018",a.biomass2018,10),
            ("height2015",a.height2015,12.5),("diameter2015",a.diameter2015,12.5),
            ("height2018",a.height2018,10),("diameter2018",a.diameter2018,10)):
            src=st.enter_context(rasterio.open(filename))
            check_coordinate_system(src,size,name)
            if src.nodata is None or src.count!=1 or src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unverified NoData or scale for "+name)
            raw[name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32"))
        # Store only sufficient statistics per geographical 20km block:
        # X=[1, original source height, original source diameter], y=biomass
        # on EXACT same locked cells and within each anchor product.
        block_moments={}
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                    &(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            count["strict"]+=int(strict.sum())
            if not strict.any():continue
            bits=target.read(1,window=window)
            undated=target.read(2,window=window)
            if np.any((bits[strict]>>np.uint32(16))!=0):
                raise ValueError("Unexpected post2018 harvest bit")
            arrays={}
            for name,vrt in raw.items():
                arrays[name]=np.ma.asarray(vrt.read(1,window=window,masked=True),
                    dtype="float64").filled(np.nan)
            lock=(strict&(bits==0)&(undated==0)&
                  np.isfinite(arrays["biomass2015"])&(arrays["biomass2015"]>=0)&
                  np.isfinite(arrays["biomass2018"])&(arrays["biomass2018"]>=0))
            count["locked"]+=int(lock.sum())
            if not lock.any():continue
            for anchor in (2015,2018):
                h=arrays["height"+str(anchor)]
                d=arrays["diameter"+str(anchor)]
                y=arrays["biomass"+str(anchor)]
                good=lock&np.isfinite(h)&(h>0)&np.isfinite(d)&(d>0)
                count["valid_structure_"+str(anchor)]+=int(good.sum())
                if not good.any():continue
                rr,cc=np.nonzero(good)
                east=np.floor((target.transform.c+(window.col_off+cc+.5)*25)/20000).astype(int)
                north=np.floor((target.transform.f-(window.row_off+rr+.5)*25)/20000).astype(int)
                hv=np.asarray(h[good],dtype="float64")
                dv=np.asarray(d[good],dtype="float64")
                yy=np.asarray(y[good],dtype="float64")
                for ex,ny in np.unique(np.column_stack((east,north)),axis=0):
                    use=(east==ex)&(north==ny)
                    xv=np.column_stack((np.ones(int(use.sum())),hv[use],dv[use]))
                    zv=yy[use]
                    key=(anchor,int(ex),int(ny))
                    if key not in block_moments:
                        block_moments[key]=[np.zeros((3,3),float),np.zeros(3,float),0.,0]
                    moments=block_moments[key]
                    moments[0][:]+=xv.T@xv
                    moments[1][:]+=xv.T@zv
                    moments[2]+=float(zv@zv)
                    moments[3]+=len(zv)
    if count["strict"]!=prior["strict_NMD2018_forest_cells"] or count["locked"]!=prior["locked_2003_2018_no_registered_harvest_cells"]:
        raise ValueError("Locked full-city 25m cohort differs from PR275")
    candidates={"intercept":(0,),"height":(0,1),"diameter":(0,2),"height_plus_diameter":(0,1,2)}
    output=[]
    block_results=[]
    for anchor in (2015,2018):
        rows=[(k,v) for k,v in sorted(block_moments.items()) if k[0]==anchor]
        require_n=sum(v[3] for _,v in rows)
        if require_n!=count["valid_structure_"+str(anchor)] or require_n==0:
            raise ValueError("Cross-sectional structural sample does not close")
        allxx=sum((v[0] for _,v in rows),np.zeros((3,3),float))
        allxy=sum((v[1] for _,v in rows),np.zeros(3,float))
        allyy=sum(v[2] for _,v in rows)
        if len(rows)<5:raise ValueError("Need at least five geographic validation blocks")
        scores={}
        for name,ids in candidates.items():
            ix=np.array(ids,dtype=int)
            held_sse=0.
            held_n=0
            held_sst=0.
            win=0
            for key,hold in rows:
                xx=allxx-hold[0]
                xy=allxy-hold[1]
                ntrain=require_n-hold[3]
                if ntrain<=0 or hold[3]<=0:raise ValueError("Invalid spatial split")
                m=xx[np.ix_(ix,ix)]
                v=xy[ix]
                if np.linalg.matrix_rank(m,tol=1e-9)<len(ix):
                    raise ValueError("Rank-deficient geographic training source matrix "+name)
                beta=np.linalg.solve(m,v)
                hh=hold[0][np.ix_(ix,ix)]
                hy=hold[1][ix]
                sse=max(0.,float(hold[2]-2.*(beta@hy)+(beta@hh@beta)))
                # Held-out null sum of squares around training-only intercept
                baseline=float(xy[0]/ntrain)
                nullsse=max(0.,float(hold[2]-2*baseline*hold[1][0]+hold[3]*baseline**2))
                held_sse+=sse
                held_sst+=nullsse
                held_n+=hold[3]
                if sse<nullsse:win+=1
                block_results.append({
                   "anchor":anchor,"model":name,"east_block":key[1],
                   "north_block":key[2],"held_out_cells":hold[3],
                   "held_out_rmse_raw_product":float(np.sqrt(sse/hold[3])),
                   "training_only_baseline_rmse_raw_product":float(np.sqrt(nullsse/hold[3])),
                   "improves_over_training_mean":sse<nullsse})
            scores[name]={
              "held_out_cells":held_n,
              "held_out_20km_blocks":len(rows),
              "spatial_holdout_rmse_raw_product":float(np.sqrt(held_sse/held_n)),
              "spatial_holdout_baseline_rmse_raw_product":float(np.sqrt(held_sst/held_n)),
              "improves_over_baseline_in_blocks":win,
              "mean_square_error_vs_training_mean_ratio":held_sse/held_sst if held_sst>0 else None,
              "held_out_global_approx_r2_vs_training_means":1.-held_sse/held_sst if held_sst>0 else None
            }
        best=min(candidates,key=lambda k:scores[k]["spatial_holdout_rmse_raw_product"])
        output.append({
          "anchor":anchor,"fixed_parent_locked_cells":count["locked"],
          "same_cells_with_both_positive_height_diameter_and_anchor_biomass":require_n,
          "joint_structural_coverage":require_n/count["locked"],
          "models":scores,
          "lowest_spatial_holdout_rmse_model":best,
          "height_plus_diameter_better_than_height_only":scores["height_plus_diameter"]["spatial_holdout_rmse_raw_product"]<scores["height"]["spatial_holdout_rmse_raw_product"],
          "height_plus_diameter_relative_rmse_improvement_over_height":
            (1.-scores["height_plus_diameter"]["spatial_holdout_rmse_raw_product"]/
             scores["height"]["spatial_holdout_rmse_raw_product"])
        })
    result={
      "status":"REAL_CITY_SPATIAL_BLOCK_VALIDATED_SOURCE_HEIGHT_DIAMETER_BIOMASS_SURROGATE_277_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "strict_NMD2018_forest_cells":count["strict"],
      "locked_2003_2018_same_cell_cohort":count["locked"],
      "model_comparison_same_pixels_within_each_anchor":True,
      "source_2015_structural_nominal_year":2015,
      "source_SGD2_pixel_scan_year_verified":False,
      "source_height_diameter_units_independently_verified":False,
      "model_type":"cross-sectional raw source-product prediction on native co-modelled covariates",
      "validation":"Leave one geographic 20km block out; fit separately on all other blocks; aggregate held-out SSE",
      "regression_is_not_physical_biomass_growth":True,
      "no_2015_2018_biomass_difference_used_as_growth_label":True,
      "independent_field_validation":False,
      "date_safe_site_index_and_basal_area_used":False,
      "2025_data_used":False,
      "modelled_historical_2003_biomass_created":False,
      "physical_v2_approved":False,
      "anchors":output,
      "geographic_held_out_blocks":block_results,
      "decision":"Use spatial out-of-block results only for predictor screening; no year-to-year growth coefficient or physical historical backcast follows from internal source-product regression."
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    # Catch accidentally serialized literal backslash-n suffixes before CI gate.
    reread=json.loads(a.output.read_text(encoding="utf-8"))
    if reread["status"]!=result["status"] or len(reread["anchors"])!=2:
        raise ValueError("Invalid complete JSON output from spatial validation")
    print("PASS_REAL_SPATIAL_SOURCE_SURROGATE_277",[(z["anchor"],z["lowest_spatial_holdout_rmse_model"]) for z in output])

if __name__=="__main__":main()
