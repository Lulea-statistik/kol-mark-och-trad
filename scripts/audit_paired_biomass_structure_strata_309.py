#!/usr/bin/env python3
"""PR309: same-cell 2015/SGD2 biomass product difference stratified by source structure.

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
STRUCTURE_BANDS={"height":((0,100,"under100_raw"),(100,150,"100_149_raw"),(150,200,"150_199_raw"),(200,float("inf"),"200plus_raw")),"diameter":((0,10,"under10_raw"),(10,15,"10_14_raw"),(15,20,"15_19_raw"),(20,30,"20_29_raw"),(30,float("inf"),"30plus_raw"))}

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
    paired_strata=defaultdict(Counter)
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
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                    &(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            count["strict"]+=int(strict.sum())
            if not strict.any():continue
            # This 25m mask is EXACTLY #275's locked set.
            bits=target.read(1,window=window)
            undated=target.read(2,window=window)
            if np.any((bits[strict]>>np.uint32(16))!=0):
                raise ValueError("Unexpected post-2018 year bit")
            arrays={}
            for name,vrt in raw.items():
                arrays[name]=np.ma.asarray(vrt.read(1,window=window,masked=True),
                    dtype="float64").filled(np.nan)
            lock=(strict&(bits==0)&(undated==0)&
                  np.isfinite(arrays["biomass2015"])&(arrays["biomass2015"]>=0)&
                  np.isfinite(arrays["biomass2018"])&(arrays["biomass2018"]>=0))
            count["locked"]+=int(lock.sum())
            if not lock.any():continue
            # Same original 2015/SGD2 biomass cell pairs in each structural
            # class. Never use a 2015-only or SGD2-only target population.
            y15=arrays["biomass2015"]
            y18=arrays["biomass2018"]
            for reference_year in (2015,2018):
                for variable in ("height","diameter"):
                    x=arrays[variable+str(reference_year)]
                    good=lock&np.isfinite(x)&(x>0)
                    count[f"structure_valid_{reference_year}_{variable}"]+=int(good.sum())
                    for lo,hi,label in STRUCTURE_BANDS[variable]:
                        binned=good&(x>=lo)&(x<hi)
                        if not binned.any():continue
                        rr,cc=np.nonzero(binned)
                        east=np.floor((target.transform.c+(window.col_off+cc+.5)*25)/20000).astype(int)
                        north=np.floor((target.transform.f-(window.row_off+rr+.5)*25)/20000).astype(int)
                        aa=y15[binned];bb=y18[binned]
                        for ex,ny in np.unique(np.column_stack((east,north)),axis=0):
                            selector=(east==ex)&(north==ny)
                            dst=paired_strata[(reference_year,variable,label,int(ex),int(ny))]
                            dst["cells"]+=int(selector.sum())
                            dst["sum2015"]+=float(aa[selector].sum(dtype="float64"))
                            dst["sum2018"]+=float(bb[selector].sum(dtype="float64"))
                            dst["sum_delta"]+=float((bb[selector]-aa[selector]).sum(dtype="float64"))
            # Each variable and its corresponding anchor product assessed on
            # exactly same cells; raw 2015 and SGD2 densities never pooled.
            for anchor in (2015,2018):
                dependent=arrays["biomass"+str(anchor)]
                valid_two=lock.copy()
                for var in ("height","diameter"):
                    x=arrays[var+str(anchor)]
                    ok=lock&np.isfinite(x)&(x>0)
                    z=stats[(anchor,var)]
                    z["source_locked_cells"]+=int(lock.sum())
                    z["paired_positive_cells"]+=int(ok.sum())
                    if not ok.any():continue
                    vx=np.asarray(x[ok],dtype="float64")
                    vy=np.asarray(dependent[ok],dtype="float64")
                    z["sx"]+=float(vx.sum(dtype="float64"))
                    z["sy"]+=float(vy.sum(dtype="float64"))
                    z["sxx"]+=float(np.dot(vx,vx))
                    z["syy"]+=float(np.dot(vy,vy))
                    z["sxy"]+=float(np.dot(vx,vy))
                    # The 20km blocks below are used only for coverage and
                    # grouped descriptive contrasts, not cross-product growth.
                    rows,cols=np.nonzero(ok)
                    east=np.floor((target.transform.c+(window.col_off+cols+.5)*25)/20000).astype(int)
                    north=np.floor((target.transform.f-(window.row_off+rows+.5)*25)/20000).astype(int)
                    for ex,ny in np.unique(np.column_stack((east,north)),axis=0):
                        sel=(east==ex)&(north==ny)
                        bucket=stats[(anchor,var,int(ex),int(ny))]
                        bucket["cells"]+=int(sel.sum())
                        bucket["sx"]+=float(vx[sel].sum(dtype="float64"))
                        bucket["sy"]+=float(vy[sel].sum(dtype="float64"))
    if count["strict"]!=prior["strict_NMD2018_forest_cells"] or count["locked"]!=prior["locked_2003_2018_no_registered_harvest_cells"]:
        raise ValueError("Locked full-city 25m cohort does not match PR275")
    summaries=[]
    blockrows=[]
    for anchor in (2015,2018):
        for var in ("height","diameter"):
            z=stats[(anchor,var)]
            n=z["paired_positive_cells"]
            if n==0:raise ValueError("No matching real structural pixel values")
            if z["source_locked_cells"]!=count["locked"]:raise ValueError("Structural coverage denominator mismatch")
            mx=z["sx"]/n;my=z["sy"]/n
            vx=z["sxx"]/n-mx*mx
            vy=z["syy"]/n-my*my
            cov=z["sxy"]/n-mx*my
            corr=cov/np.sqrt(vx*vy) if vx>0 and vy>0 else None
            b=[{"anchor":anchor,"variable":var,"east_block":k[2],
                "north_block":k[3],"cells":v["cells"],
                "source_mean":v["sx"]/v["cells"],
                "anchor_product_mean_on_paired_cells":v["sy"]/v["cells"]}
                for k,v in sorted(stats.items()) if len(k)==4 and k[:2]==(anchor,var)]
            if sum(v["cells"] for v in b)!=n:raise ValueError("20km block sum mismatch")
            if not np.isclose(sum(v["source_mean"]*v["cells"] for v in b),z["sx"],rtol=1e-10,atol=.01):
                raise ValueError("20km structural mean closure")
            summaries.append({
              "anchor":anchor,"variable":var,
              "locked_cohort_cells":count["locked"],
              "positive_finite_structural_cells":n,
              "coverage_on_locked_cohort":n/count["locked"],
              "mean_native_product_structural_value":mx,
              "mean_anchor_biomass_product_on_paired_pixels":my,
              "same_product_cross_section_pearson_r_not_growth":float(corr) if corr is not None else None,
              "2018_structural_layer_is_omdrev2_not_verified_exact2018_scan":anchor==2018})
            blockrows.extend(b)
    # For each source-year structure reference, bins must recover all pixels
    # with a positive finite structural estimate. Missingness is kept separate.
    structural_contrasts=[]
    for year in (2015,2018):
        for var in ("height","diameter"):
            subset=[(k,v) for k,v in sorted(paired_strata.items()) if k[0]==year and k[1]==var]
            valid=count[f"structure_valid_{year}_{var}"]
            if sum(v["cells"] for _,v in subset)!=valid:
                raise ValueError(f"PR309 structure-bin closure changed: {year} {var}")
            if valid<1000:raise ValueError("Insufficient matched structure")
            blocks={}
            for (yr,metric,band,e,n),v in subset:
                key=(yr,metric,band)
                b=blocks.setdefault(key,Counter())
                for field in ("cells","sum2015","sum2018","sum_delta"):
                    b[field]+=v[field]
                ncell=v["cells"]
                structural_contrasts.append({
                    "structure_source_year":yr,"variable":metric,"raw_source_band":band,
                    "east_block":e,"north_block":n,"cells":ncell,
                    "biomass2015_mean":v["sum2015"]/ncell,
                    "biomass2018_mean":v["sum2018"]/ncell,
                    "source_product_delta_mean_not_growth":v["sum_delta"]/ncell,
                    "relative_source_product_difference_of_2015":v["sum_delta"]/v["sum2015"] if v["sum2015"]>0 else None,
                    "geographic_block_large_n":ncell>=1000})
            for _,b in blocks.items():
                if not np.isclose(b["sum2018"]-b["sum2015"],b["sum_delta"],rtol=1e-8,atol=.2):
                    raise ValueError("Summation/paired differences disagree")
    # Same locked population exact biomass closure, independently of structure.
    # Structural 2015 and SGD2 values are post-model covariates, not
    # explanations whose influence can be identified causally.
    result={
      "status":"REAL_MATCHED_LOCKED_BIOMASS_PRODUCT_DELTA_BY_HEIGHT_DIAMETER_STRATA_309_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "structural_strata_same_biomass_cells":True,
      "structural_strata_are_post_model_product_covariates_not_causal_growth":True,
      "volume_and_species_not_silently_substituted":True,
      "native_structural_heights_are_source_raw_model_values_no_field_unit_calibration":True,
      "paired_stratified_blocks_20km":structural_contrasts,
      "physical_historical_growth_model_authorized":False,
      "strict_NMD2018_forest_cells":count["strict"],
      "locked_2003_2018_same_cell_cohort":count["locked"],
      "2015_original_structural_pixel_m":12.5,
      "sgd2_original_structural_pixel_m":10,
      "whole_source_rasters_warped_to_actual_grid":True,
      "structural_positive_values_and_scale_are_not_independent_field_unit_validation":True,
      "2018_SGD2_assumed_exact_acquisition_year_verified":False,
      "data_from_2025":False,"growth_model_fitted":False,
      "cross_product_differences_interpreted_as_growth":False,
      "site_index_or_basal_area_used":False,
      "unregistered_harvest_excluded_with_certainty":False,
      "independent_field_validation_completed":False,
      "physical_historical_backcast_authorized":False,
      "summaries":summaries,
      "blocks_20km":blockrows,
      "decision":"Use actual coverage and same-product structure association to choose candidates; next seek verified dated basal area/site index and independent validation, without fitting 2015-vs-SGD2 difference as growth."
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_PAIRED_BIOMASS_STRUCTURE_STRATA_309",count["locked"],len(structural_contrasts))
    for key in ((2015,"height"),(2015,"diameter"),(2018,"height"),(2018,"diameter")):
        grouped={}
        for r in structural_contrasts:
            if (r["structure_source_year"],r["variable"])!=key:continue
            z=grouped.setdefault(r["raw_source_band"],[0,0.,0.])
            z[0]+=r["cells"]
            z[1]+=r["biomass2015_mean"]*r["cells"]
            z[2]+=r["biomass2018_mean"]*r["cells"]
        print("PR309_STRUCTURE_STRATA",key,json.dumps({k:{"cells":v[0],"delta_raw":(v[2]-v[1])/v[0],"difference_percent":100*(v[2]-v[1])/v[1] if v[1] else None} for k,v in grouped.items()},ensure_ascii=False))

if __name__=="__main__":main()
