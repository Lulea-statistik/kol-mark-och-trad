#!/usr/bin/env python3
"""PR317: observed SIS H100 and old model age/species vs SAME biomass-product cells.

Uses verified native SIS county source rasters, original 2010 age/species
proxies and SLU2015/SGD2 biomass, all fully warped to EPSG:3006 25m.
H100->bonitet is a DOCUMENTED potential-rotation-yield table, NOT measured
annual 2015-2018 growth. No false dry-mass/wood-volume conversion or V4.
"""
from __future__ import annotations
import argparse,contextlib,json,math,zipfile
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_full_city_historical_harvest_270 import FOREST_MIN,KNOWN_MIN,WATER_MAX,check_coordinate_system
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_sis_norrbotten_raster_headers import FEEDS,source_url
from audit_sis_norrbotten_zip_structure import HTTPRangeFile

ROOT=Path(__file__).resolve().parents[1]
H100_BANDS=((0,15,"under15"),(15,20,"15_19"),(20,25,"20_24"),(25,30,"25_29"),(30,60,"30_59"))
H100_LABELS=("missing_or_invalid",)+(tuple(x[2] for x in H100_BANDS))
AGE_LABELS=("unknown_model_age2010","age2010_0_39","age2010_40_79","age2010_80_119","age2010_120plus")
SPECIES_LABELS=("pine_dominant_model2010","spruce_dominant_model2010","other_mixed_model2010","unresolved_model2010")
# Official Skogskunskap bonitet table from Skogsstyrelsen "Del 2 Diagram och tabeller".
# No elevation, vegetation type, SI-indicating species, or local annual growth is inferred.
TABLE_URL="https://www.skogskunskap.se/rakna-med-verktyg/mata-skogen/bonitet/om-bonitet---skogshogskolans-system/"
BONITET={
 "pine":{
   "H100":[10,12,14,16,18,20,22,24,26,28],
   "northern_over_200m":[1.1,1.6,1.9,2.5,3.1,3.7,4.4,5.2,6.0,7.1],
   "other_sites_poor":[1.1,1.6,1.9,2.5,3.1,3.7,4.4,5.2,6.0,7.1],
   "other_sites_better":[1.4,1.9,2.4,2.9,3.6,4.3,5.1,5.9,6.8,7.7]
 },
 "spruce":{
   "H100":[10,12,14,16,18,20,22,24],
   "northern_herb_grass":[1.4,2.0,2.4,3.0,3.6,4.2,4.9,5.5],
   "northern_bilberry_or_poorer":[1.4,1.8,2.3,2.8,3.3,3.8,4.3,5.0]
 }
}
def model_arr(dataset,window):
    return np.ma.asarray(dataset.read(1,window=window,masked=True),dtype="float64").filled(np.nan)

def potential_bonitet(kind,h100):
    table=BONITET[kind]
    nodes=np.asarray(table["H100"],dtype="float64")
    valid=np.isfinite(h100)&(h100>=nodes[0])&(h100<=nodes[-1])
    lower=np.full(h100.shape,np.nan,dtype="float64")
    upper=np.full(h100.shape,np.nan,dtype="float64")
    if np.any(valid):
        curves=[np.interp(h100[valid],nodes,values) for name,values in table.items() if name!="H100"]
        lower[valid]=np.minimum.reduce(curves)
        upper[valid]=np.maximum.reduce(curves)
    return lower,upper

def band_codes(v):
    c=np.zeros(v.shape,dtype="int16")
    for idx,(lo,hi,label) in enumerate(H100_BANDS,1):
        c[np.isfinite(v)&(v>=lo)&(v<hi)]=idx
    return c

def source_stand_species(volume,pine,spruce):
    s=np.full(volume.shape,3,dtype="int16")
    ok=np.isfinite(volume)&(volume>=20)&np.isfinite(pine)&(pine>=0)&np.isfinite(spruce)&(spruce>=0)&((pine+spruce)<=1.2*volume)
    s[ok]=2
    if np.any(ok&(pine>=.6*volume)&(spruce>=.6*volume)):
        raise ValueError("2010 proxy contradictory pine/spruce fractions")
    s[ok&(pine>=.6*volume)]=0
    s[ok&(spruce>=.6*volume)]=1
    return s

def source_age(age):
    c=np.zeros(age.shape,dtype="int16")
    for idx,(lo,hi) in enumerate(((0,40),(40,80),(80,120),(120,300)),1):
        c[np.isfinite(age)&(age>0)&(age>=lo)&(age<hi)]=idx
    return c

def main():
    parser=argparse.ArgumentParser()
    for flag in ("timeline","nmd","biomass2015","biomass2018","age2010","volume2010",
                 "pine2010","spruce2010","prior275","workdir","output"):
        parser.add_argument("--"+flag.replace("_","-"),type=Path,required=True)
    opt=parser.parse_args()
    prior=json.loads(opt.prior275.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH":
        raise ValueError("Original locked cohort #275 required")
    if prior["analysis_crs"]!="EPSG:3006" or prior["cell_size_m"]!=25 or prior["locked_2003_2018_no_registered_harvest_cells"]!=1286044:
        raise ValueError("Unexpected source locked population or CRS")
    opt.workdir.mkdir(exist_ok=True,parents=True)
    stats=defaultdict(Counter)
    count=Counter()
    source_meta={}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
             CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
             GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",GDAL_CACHEMAX=256):
      with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(opt.timeline))
        native=st.enter_context(rasterio.open(opt.nmd))
        check_coordinate_system(target,25,"original Avvdatum timeline")
        check_coordinate_system(native,10,"original NMD2018")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003" or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Dated harvest timeline provenance mismatch")
        make_indicators(native,opt.workdir/"nmd_native_317.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(opt.workdir/"nmd_native_317.tif"))
        make_water_indicators_263(native,indicator,opt.workdir/"nmd_water_native_317.tif")
        nativewater=st.enter_context(rasterio.open(opt.workdir/"nmd_water_native_317.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        biomass={}
        for year,path,size in ((2015,opt.biomass2015,12.5),(2018,opt.biomass2018,10)):
            src=st.enter_context(rasterio.open(path))
            check_coordinate_system(src,size,f"real original biomass {year}")
            if src.nodata is None or src.count!=1 or src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Original biomass NoData/scale invalid")
            biomass[year]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32"))
        cov={}
        for key,path in (("age2010",opt.age2010),("volume2010",opt.volume2010),
                          ("pine2010",opt.pine2010),("spruce2010",opt.spruce2010)):
            src=st.enter_context(rasterio.open(path))
            if (not matches_expected_crs(src.crs,3021) or src.count!=1 or src.nodata is None
                 or any(abs(z-25)>.05 for z in src.res)):
                raise ValueError(f"{key} must have native original EPSG:3021 25m grid")
            cov[key]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,
                nodata=-9999,resampling=(Resampling.nearest if key=="age2010" else Resampling.average),
                dtype="float32"))
        sis={}
        for kind,(feed,filename) in FEEDS.items():
            remote=source_url(feed,filename)
            with zipfile.ZipFile(HTTPRangeFile(remote)) as z:
                members=[i.filename for i in z.infolist() if not i.is_dir()
                   and i.filename.lower().endswith((".tif",".tiff"))]
            if len(members)!=1 or members[0].startswith("/") or ".." in members[0].split("/"):
                raise ValueError("Ambiguous/unsafe SIS county raster archive")
            src=st.enter_context(rasterio.open("/vsizip//vsicurl/"+remote+"/"+members[0]))
            if (not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None
                    or any(abs(z-10)>.05 for z in src.res) or src.scales[0]!=1 or src.offsets[0]!=0):
                raise ValueError("Real SIS native file CRS/NoData/scale unexpected")
            source_meta[kind]={
              "official_county_zip_archive":filename,"zip_tif_member":members[0],
              "native_crs":"EPSG:3006","native_resolution_m":10,
              "native_nodata":float(src.nodata),
              "dtype":src.dtypes[0],
              "source_2025_county_archive_bytes_identical_to_2026_product":False,
              "h100_physical_metre_scale_exact_zip_certified":False}
            sis[kind]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
               width=target.width,height=target.height,src_nodata=src.nodata,
               nodata=-9999,resampling=Resampling.nearest,dtype="float32"))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            waterfr=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                    &(waterfr[0]<=WATER_MAX)&(waterfr[1]<=WATER_MAX))
            count["strict"]+=int(strict.sum())
            if not strict.any():continue
            bits=target.read(1,window=window).astype("uint32")
            undated=target.read(2,window=window)!=0
            if np.any((bits[strict]>>np.uint32(16))!=0):
                raise ValueError("Unexpected registered harvest years")
            b15=model_arr(biomass[2015],window)
            b18=model_arr(biomass[2018],window)
            lock=(strict&(bits==0)&(~undated)&np.isfinite(b15)&(b15>=0)&np.isfinite(b18)&(b18>=0))
            count["locked"]+=int(lock.sum())
            if not lock.any():continue
            a15=b15[lock];a18=b18[lock]
            count["sum15"]+=float(a15.sum(dtype="float64"))
            count["sum18"]+=float(a18.sum(dtype="float64"))
            age=source_age(model_arr(cov["age2010"],window))
            species=source_stand_species(model_arr(cov["volume2010"],window),
                model_arr(cov["pine2010"],window),model_arr(cov["spruce2010"],window))
            rr,cc=np.nonzero(lock)
            east=np.floor((target.transform.c+(window.col_off+cc+.5)*25)/20000).astype("int16")
            north=np.floor((target.transform.f-(window.row_off+rr+.5)*25)/20000).astype("int16")
            for kind,vrt in sis.items():
                values=model_arr(vrt,window)[lock]
                bands=band_codes(values)
                good_h=(np.isfinite(values)&(values>=0)&(values<60))
                count[f"{kind}_h100_valid"]+=int(good_h.sum())
                lower,upper=potential_bonitet(kind,values)
                bench=np.isfinite(lower)&np.isfinite(upper)
                count[f"{kind}_bonitet_table_valid"]+=int(bench.sum())
                count[f"{kind}_bonitet_lower_sum"]+=float(np.nansum(lower))
                count[f"{kind}_bonitet_upper_sum"]+=float(np.nansum(upper))
                group_matrix=np.column_stack((bands,age[lock],species[lock],east,north)).astype("int32")
                unique,inv=np.unique(group_matrix,axis=0,return_inverse=True)
                ns=np.bincount(inv,minlength=len(unique))
                sums15=np.bincount(inv,weights=a15,minlength=len(unique))
                sums18=np.bincount(inv,weights=a18,minlength=len(unique))
                hcounts=np.bincount(inv,weights=good_h.astype("float64"),minlength=len(unique))
                hsums=np.bincount(inv,weights=np.where(good_h,values,0),minlength=len(unique))
                bcounts=np.bincount(inv,weights=bench.astype("float64"),minlength=len(unique))
                lows=np.bincount(inv,weights=np.where(bench,lower,0),minlength=len(unique))
                ups=np.bincount(inv,weights=np.where(bench,upper,0),minlength=len(unique))
                for i,(band,aged,stand,ex,ny) in enumerate(unique):
                    idx=(kind,int(band),int(aged),int(stand),int(ex),int(ny))
                    z=stats[idx]
                    z["cells"]+=int(ns[i])
                    z["sum15"]+=float(sums15[i])
                    z["sum18"]+=float(sums18[i])
                    z["valid_h100_cells"]+=int(round(hcounts[i]))
                    z["sum_h100_raw"]+=float(hsums[i])
                    z["bonitet_benchmark_cells"]+=int(round(bcounts[i]))
                    z["sum_bonitet_low_m3sk_ha_year"]+=float(lows[i])
                    z["sum_bonitet_high_m3sk_ha_year"]+=float(ups[i])
    if count["strict"]!=1425058 or count["locked"]!=prior["locked_2003_2018_no_registered_harvest_cells"]:
        raise ValueError(f"PR317 cohort did not match PR275: {dict(count)}")
    if not np.isclose(count["sum15"],prior["locked_2015_model_product_raw_sum"],rtol=2e-6):
        raise ValueError("2015 biomass SUM differs from original locked population #275")
    if not np.isclose(count["sum18"],prior["locked_2018_model_product_raw_sum"],rtol=2e-6):
        raise ValueError("2018 biomass SUM differs from original locked population #275")
    result_rows=[]
    rollup=defaultdict(Counter)
    for (kind,b,aged,species,e,n),v in sorted(stats.items()):
        ncell=int(v["cells"])
        if ncell<=0:raise ValueError("Empty group")
        base={"SIS_map":kind,"H100_raw_band":H100_LABELS[b],
          "age2010_model_class":AGE_LABELS[aged],
          "standing_species_2010_model_class":SPECIES_LABELS[species],
          "east_20km_block":e,"north_20km_block":n,
          "cells":ncell,"ha":ncell*.0625,
          "original_biomass2015_model_mean_tTS_ha":v["sum15"]/ncell,
          "original_SGD2_model_mean_tTS_ha":v["sum18"]/ncell,
          "paired_product_difference_mean_tTS_ha_not_growth":(v["sum18"]-v["sum15"])/ncell,
          "conditional_H100_hundred_year_production_min_m3sk_ha_year":v["sum_bonitet_low_m3sk_ha_year"]/v["bonitet_benchmark_cells"] if v["bonitet_benchmark_cells"]>0 else None,
          "conditional_H100_hundred_year_production_max_m3sk_ha_year":v["sum_bonitet_high_m3sk_ha_year"]/v["bonitet_benchmark_cells"] if v["bonitet_benchmark_cells"]>0 else None,
          "bonitet_lookup_eligible_cells":int(v["bonitet_benchmark_cells"]),
          "source_H100_valid_cells":int(v["valid_h100_cells"])}
        result_rows.append(base)
        rr=rollup[(kind,b)]
        for label in ("cells","sum15","sum18","valid_h100_cells","sum_h100_raw",
                      "bonitet_benchmark_cells","sum_bonitet_low_m3sk_ha_year","sum_bonitet_high_m3sk_ha_year"):
            rr[label]+=v[label]
    summaries=[]
    for kind in ("pine","spruce"):
        if sum(v["cells"] for (k,_),v in rollup.items() if k==kind)!=1286044:
            raise ValueError(f"PR317 band/age/species/block closure failed for {kind}")
        if sum(v["bonitet_benchmark_cells"] for (k,_),v in rollup.items() if k==kind)!=count[f"{kind}_bonitet_table_valid"]:
            raise ValueError("Published bonitet lookup window coverage mismatch")
        for idx,band in enumerate(H100_LABELS):
            z=rollup[(kind,idx)]
            n=int(z["cells"])
            summaries.append({
              "SIS_map":kind,"H100_raw_band":band,
              "locked_paired_cells":n,"area_ha":n*.0625,
              "H100_valid_cells":int(z["valid_h100_cells"]),
              "mean_H100_raw_in_band":z["sum_h100_raw"]/z["valid_h100_cells"] if z["valid_h100_cells"] else None,
              "original_biomass2015_mean_tTS_ha":z["sum15"]/n if n else None,
              "original_SGD2_mean_tTS_ha":z["sum18"]/n if n else None,
              "mean_model_product_difference_tTS_ha":(z["sum18"]-z["sum15"])/n if n else None,
              "conditional_bonitet_lookup_cells":int(z["bonitet_benchmark_cells"]),
              "potential_bonitet_min_m3sk_ha_year":z["sum_bonitet_low_m3sk_ha_year"]/z["bonitet_benchmark_cells"] if z["bonitet_benchmark_cells"] else None,
              "potential_bonitet_max_m3sk_ha_year":z["sum_bonitet_high_m3sk_ha_year"]/z["bonitet_benchmark_cells"] if z["bonitet_benchmark_cells"] else None,
              "raw_2015_minus_SGD2_is_true_growth":False
            })
    difference=(count["sum18"]-count["sum15"])/count["locked"]
    report={
      "status":"REAL_LOCKED_2015_SGD2_SIS_H100_AGE2010_SPECIES2010_BONITET_REFERENCE_317_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","analysis_pixel_m":25,
      "strict_nmd2018_forest_cells":count["strict"],
      "locked_paired_cells":count["locked"],
      "locked_ha":count["locked"]*.0625,
      "same_cell_raw_product_difference_tTS_ha_not_growth":difference,
      "nominal_2015_2018_3yr_difference_annualized_tTS_ha_year_not_growth":difference/3,
      "raw_SLU2015_model_mean":count["sum15"]/count["locked"],
      "raw_SGD2_model_mean":count["sum18"]/count["locked"],
      "regional_comparison":{
        "county":"Norrbotten","source":"SLU Skogsdata 2025 theme p18 fig5B",
        "source_url":"https://internt.slu.se/globalassets/ew/org/centrb/rt/dokument/skogsdata/skogsdata_2025_web.pdf",
        "actual_growth_reference_year":2019,
        "average_volume_growth_m3sk_per_ha_year":2.7,
        "not_a_2015_2023_mean":True,
        "site_specific_or_Lulea_verified":False,
        "same_physical_unit_as_biomass":False,
        "not_a_growth_or_absolute_biomass_ceiling":True
      },
      "site_production_benchmark":{
        "method":"Skogshogskolans Boniteringssystem, Skogskunskap table using Skogsstyrelsen handbook Del2",
        "source_url":TABLE_URL,
        "H100_to_potential_rotation_mean_yield_table_m3sk_per_ha_year":BONITET,
        "linear_interpolation_between_published_H100_rows":True,
        "interpolation_not_causal_growth_observation":True,
        "out_of_table_range_not_extrapolated":True,
        "site_vegetation_and_elevation_classes_not_verified":True,
        "site_indicating_species_known_from_dominant_species":False,
        "original_county_zip_H100_scale_identical_to_2026_product_verified":False,
        "SIS_pine_and_spruce_maps_independently_reported":True,
        "does_not_turn_volume_into_biomass":True
      },
      "source_SIS_original_county_zip_metadata":source_meta,
      "source_2010_species_and_age_are_modeled_not_field_truth":True,
      "source_2010_2015_2018_remote_sensing_model_years_may_differ":True,
      "source_2025_county_SIS_is_historical_2003_site_index_observation":False,
      "all_source_rasters_fully_resampled_or_reprojected_to_actual_grid_before_join":True,
      "no_unregistered_harvest_2003_2018_proven":False,
      "source_product_biomass_components_harmonized":False,
      "physical_tTS_per_m3sk_conversion_used":None,
      "numeric_growth_model_or_V4_created":False,
      "same_population_grid_proof_PR275":True,
      "H100_map_coverage_summary":{kind:{
        "locked_cells":count["locked"],
        "H100_valid_in_0_60_cells":int(count[f"{kind}_h100_valid"]),
        "within_published_bonitet_table_range_cells":int(count[f"{kind}_bonitet_table_valid"]),
        "out_of_bonitet_table_range_or_missing_cells":count["locked"]-int(count[f"{kind}_bonitet_table_valid"])
      } for kind in ("pine","spruce")},
      "by_H100_site_index_bands":summaries,
      "by_H100_2010_age_species_geographic_20km_block":result_rows,
      "decision":"H100 is a site-potential benchmark, not age-dependent stand growth. Source model disagreement can be stratified by real SIS, 2010 age proxy and 2010 stand species proxy on locked cohort; no physical 2015-2018 biomass change or regional carbon balance can be inferred without species-matched growth, component/volume conversion and reference-date validation. Keep V2/V3, no V4."
    }
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PR317_LOCKED_SIS_BONITET_OVERVIEW",json.dumps({
       "cells":count["locked"],"raw_product_delta":difference,
       "H100_coverage":report["H100_map_coverage_summary"],
       "group_rows":len(result_rows)},ensure_ascii=False))
    for row in summaries:
        print("PR317_H100_STRATUM",json.dumps(row,ensure_ascii=False))
    print("PASS_REAL_LOCKED_SIS_BONITET_REFERENCE_NOT_BIOMASS_GROWTH_317")
if __name__=="__main__":main()
