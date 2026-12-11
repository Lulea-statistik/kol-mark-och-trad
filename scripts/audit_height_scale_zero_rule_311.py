#!/usr/bin/env python3
"""PR311: audit original structure raster physical scaling, biomass model zero and 3m threshold candidates.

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
HEIGHT_CANDIDATE_BANDS=((float("-inf"),0,"zero_or_negative"),(0,3,"positive_below3_raw"),(3,30,"3_to_below30_raw"),(30,100,"30_to_below100_raw"),(100,150,"100_to_below150_raw"),(150,200,"150_to_below200_raw"),(200,float("inf"),"200plus_raw"))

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
    native_headers={}
    height_zero_strata=defaultdict(Counter)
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
            native_headers[name]={
              "native_crs":src.crs.to_string() if src.crs is not None else None,
              "native_resolution_m":[float(v) for v in src.res],
              "native_dtype":src.dtypes[0],
              "native_nodata":float(src.nodata),
              "gdal_scale":float(src.scales[0]),"gdal_offset":float(src.offsets[0]),
              "dataset_tags":{str(k):str(v) for k,v in src.tags().items()},
              "band_tags":{str(k):str(v) for k,v in src.tags(1).items()},
              "band_unit":src.units[0],
              "band_description":src.descriptions[0],
              "header_alone_confirms_raw_to_metre_factor":False}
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
            # Compare both original biomass products against identical
            # structural height raw bands; zero values are valid product codes.
            # Threshold 3 and 30 are HYPOTHESES, not assumed metres.
            for reference_year in (2015,2018):
                x=arrays["height"+str(reference_year)]
                cov=lock&np.isfinite(x)&(x>=0)
                count[f"valid_nonnegative_height_{reference_year}"]+=int(cov.sum())
                for lo,hi,label in HEIGHT_CANDIDATE_BANDS:
                    subset=cov&(x>=lo)&(x<hi)
                    if not subset.any():continue
                    cells=int(subset.sum())
                    d=height_zero_strata[(reference_year,label)]
                    d["cells"]+=cells
                    d["source_height_sum_raw"]+=float(x[subset].sum(dtype="float64"))
                    for yr in (2015,2018):
                        biom=arrays["biomass"+str(yr)][subset]
                        d[f"biomass{yr}_zero_cells"]+=int((biom==0).sum())
                        d[f"biomass{yr}_positive_cells"]+=int((biom>0).sum())
                        d[f"biomass{yr}_sum"]+=float(biom.sum(dtype="float64"))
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
    height_qa=[]
    for year in (2015,2018):
        result_count=0
        for lo,hi,label in HEIGHT_CANDIDATE_BANDS:
            c=height_zero_strata[(year,label)]
            n=int(c["cells"])
            result_count+=n
            height_qa.append({
              "source_structure_year":year,"height_raw_code_range":label,
              "raw_lower_bound":lo if np.isfinite(lo) else None,
              "raw_upper_bound_exclusive":hi if np.isfinite(hi) else None,
              "paired_valid_biomass_cells":n,
              "mean_native_height_raw":c["source_height_sum_raw"]/n if n else None,
              "biomass2015_zero_fraction":c["biomass2015_zero_cells"]/n if n else None,
              "biomass2018_zero_fraction":c["biomass2018_zero_cells"]/n if n else None,
              "biomass2015_mean":c["biomass2015_sum"]/n if n else None,
              "biomass2018_mean":c["biomass2018_sum"]/n if n else None
            })
            if n:
                for yr in (2015,2018):
                    if c[f"biomass{yr}_zero_cells"]+c[f"biomass{yr}_positive_cells"]!=n:
                        raise ValueError(f"PR311 biomass zero/positive count mismatch {year} {yr}")
        if result_count!=count[f"valid_nonnegative_height_{year}"]:
            raise ValueError(f"PR311 height histogram closure mismatch {year}")
    result={
      "status":"REAL_ORIGINAL_HEIGHT_SCALE_AND_BIOMASS_ZERO_RULE_DIAGNOSTIC_311_NOT_PHYSICAL_CALIBRATION",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "source_structure_geotiff_headers":native_headers,
      "height_raw_candidate_bands_and_biomass_model_zeros":height_qa,
      "source_height_raw_to_metres_2015_verified":False,
      "source_height_raw_to_metres_SGD2_verified":False,
      "candidate_threshold_3_raw_equals_3_metres":False,
      "candidate_threshold_30_raw_equals_3_metres":False,
      "3m_rule_pixelwise_causally_verified":False,
      "alternative_height_mask_and_foliage_mechanisms_excluded":False,
      "2025_used_as_anchor":False,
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
    print("PASS_REAL_SOURCE_HEADER_HEIGHT_ZERO_RULE_311",count["locked"],json.dumps(native_headers,ensure_ascii=False))
    for z in height_qa:
        print("PR311_RAW_HEIGHT_MODEL_ZERO",json.dumps(z,ensure_ascii=False))
    print("PASS_RAW_CODE_CANDIDATES_NOT_ASSERTED_METRES_311")

if __name__=="__main__":main()
