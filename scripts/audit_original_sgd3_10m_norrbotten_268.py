#!/usr/bin/env python3
"""PR268: compare source-Norrbotten native SGD3 pixels with archived Lulea pixels.

Diagnoses only specifically sampled 10m source cells, not population-wide source
absence or growth. Uses real PR265 full-grid NMD 10m->25m eligibility, and
published PR266/267 for count closure. No geopandas.
"""
import argparse,contextlib,json,math
from collections import Counter
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window
from audit_full_city_forest_coast_265 import (marine_distances,zone_for_grid,
    check_coordinate_system,COAST_LABELS,FOREST_MIN,KNOWN_MIN,WATER_MAX)
from audit_real_marine_distance_261 import MarineCoast261
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263

def mask_valid(x,nodata):
    return bool(np.isfinite(x) and x>=0 and x!=nodata)

def compare_source_and_clip(source,clip,x,y):
    # Source and archive must already be verified native EPSG:3006/10m rasters.
    raw_row,raw_col=source.index(float(x),float(y))
    clip_row,clip_col=clip.index(float(x),float(y))
    src_in=(0<=raw_row<source.height and 0<=raw_col<source.width)
    clip_in=(0<=clip_row<clip.height and 0<=clip_col<clip.width)
    if not src_in or not clip_in:
        return {"source_inside_raster":src_in,"archive_inside_raster":clip_in,
                "source_valid":None,"archive_valid":None,"comparison":"OUTSIDE_ONE_NATIVE_RASTER"}
    src=float(source.read(1,window=Window(raw_col,raw_row,1,1))[0,0])
    arc=float(clip.read(1,window=Window(clip_col,clip_row,1,1))[0,0])
    src_valid=mask_valid(src,source.nodata)
    arc_valid=mask_valid(arc,clip.nodata)
    if src_valid and arc_valid:
        equal=bool(math.isclose(src,arc,rel_tol=1e-5,abs_tol=1e-4))
        status="VALID_EQUAL" if equal else "VALID_DIFFERENT"
    elif src_valid and not arc_valid:
        status="SOURCE_VALID_ARCHIVE_NODATA"
    elif not src_valid and arc_valid:
        status="SOURCE_NODATA_ARCHIVE_VALID"
    else:
        status="BOTH_NODATA"
    return {"source_inside_raster":True,"archive_inside_raster":True,
            "source_valid":src_valid,"archive_valid":arc_valid,
            "source_raw":src,"archive_raw":arc,"comparison":status}

def choose_positions(best,rr,cc,e,n,zones,valid,window):
    """Fixed deterministic min-hash one site per 20km block * coast band * archive status."""
    if len(rr)==0:return
    eb=np.floor(e/20000).astype(int);nb=np.floor(n/20000).astype(int)
    # Pixel coordinate hash stable independent of block window order and seed.
    globalrow=window.row_off+rr
    globalcol=window.col_off+cc
    hashnum=((globalrow.astype("uint64")*np.uint64(0x9E3779B185EBCA87)) ^
             (globalcol.astype("uint64")*np.uint64(0xC2B2AE3D27D4EB4F)))
    combos=np.column_stack((eb,nb,zones,valid.astype(int)))
    for k in np.unique(combos,axis=0):
        m=np.all(combos==k,axis=1)
        idx=np.flatnonzero(m)
        j=idx[np.argmin(hashnum[m])]
        key=tuple(int(x) for x in k)
        cand=(int(hashnum[j]),float(e[j]),float(n[j]),int(globalrow[j]),int(globalcol[j]))
        if key not in best or cand[0]<best[key][0]:
            best[key]=cand

def main():
    p=argparse.ArgumentParser()
    for name in ("timeline","nmd","archived2025","provenance2025","marine-coast",
                 "prior265","prior266","prior267","workdir","output"):
        p.add_argument("--"+name.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    prior265=json.loads(a.prior265.read_text(encoding="utf-8"))
    prior266=json.loads(a.prior266.read_text(encoding="utf-8"))
    prior267=json.loads(a.prior267.read_text(encoding="utf-8"))
    provenance=json.loads(a.provenance2025.read_text(encoding="utf-8"))
    if prior267["total"]["sgd3_nodata_inside_envelope"]!=508700:
        raise ValueError("PR267 source missingness cohort changed")
    if prior265["strict_NMD2018_forest_cells"]!=1425058:
        raise ValueError("PR265 original forest cohort changed")
    if prior266["all_city"]["individual_product_valid_counts"]["2025"]!=916358:
        raise ValueError("PR266 original product validity cohort changed")
    expected_url="https://geodpags.skogsstyrelsen.se/geodataport/data/sks_Biomassa_omdrev3_25.zip"
    expected_member="sks_Biomassa_omdrev3_25.tif"
    if (provenance.get("archive_url")!=expected_url or
        provenance.get("archive_member")!=expected_member or
        not provenance.get("clip_is_from_official_omdrev3_zip_not_mixed_mosaic")):
        raise ValueError("Official Norrbotten Omdrev3 ZIP provenance changed")
    a.workdir.mkdir(parents=True,exist_ok=True)
    coast=MarineCoast261(a.marine_coast)
    best={}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=64):
      with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        archived=st.enter_context(rasterio.open(a.archived2025))
        check_coordinate_system(target,25,"2003-2018 municipality timeline")
        check_coordinate_system(native,10,"NMD original")
        check_coordinate_system(archived,10,"archived original-grid SGD3")
        if archived.count!=1 or archived.nodata!=-9999:
            raise ValueError("Archived SGD3 TIFF is not the expected single-band source-grid clip")
        if [archived.width,archived.height]!=provenance["clip_dimensions"]:
            raise ValueError("Archived TIFF dimensions differ from release provenance")
        make_indicators(native,a.workdir/"nmd_native_268.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_268.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"water_native_268.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"water_native_268.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        archived25=st.enter_context(WarpedVRT(archived,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,src_nodata=archived.nodata,nodata=-9999,
            resampling=Resampling.average,dtype="float32"))
        coastaffine,coastdist=marine_distances(coast,target.bounds)
        counts=Counter()
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window);w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                &(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            if not strict.any():continue
            rr,cc,e,n,zones=zone_for_grid(coastaffine,coastdist,target.transform,window,strict)
            ar=np.ma.asarray(archived25.read(1,window=window,masked=True),dtype="float64").filled(np.nan)[rr,cc]
            valid=np.isfinite(ar)&(ar>=0)
            counts["strict"]+=len(rr)
            counts["valid"]+=int(valid.sum())
            choose_positions(best,rr,cc,e,n,zones,valid,window)
        if counts["strict"]!=1425058 or counts["valid"]!=916358:
            raise ValueError("PR268 full forest grid or 2025 validity differs from verified PR265/266")
        url=provenance["archive_url"];member=provenance["archive_member"]
        virtual="/vsizip//vsicurl/"+url+"/"+member
        with rasterio.open(virtual) as source:
            check_coordinate_system(source,10,"original Norrbotten SGD3 inside official ZIP")
            if source.count!=1 or source.nodata!=provenance["source_nodata"]:
                raise ValueError("Official native ZIP TIFF header differs from archive provenance")
            samples=[];status=Counter()
            for key,(_,e,n,row,col) in sorted(best.items()):
                point=compare_source_and_clip(source,archived,e,n)
                entry={"east_20km_band":key[0],"north_20km_band":key[1],
                       "coast_zone":COAST_LABELS[key[2]],
                       "archived_25m_cell_valid":bool(key[3]),
                       "point_easting_epsg3006":e,"point_northing_epsg3006":n,
                       "grid_row":row,"grid_col":col,**point}
                samples.append(entry)
                status[point["comparison"]]+=1
            if not samples or "OUTSIDE_ONE_NATIVE_RASTER" in status:
                raise ValueError("Native original sample could not be located inside both rasters")
            if status["VALID_DIFFERENT"] or status["SOURCE_NODATA_ARCHIVE_VALID"]:
                raise ValueError("Archiving changes an original valid native pixel: inspect raw sample mismatch")
            result={
             "status":"REAL_OFFICIAL_NORRBOTTEN_SGD3_NATIVE_10M_SAMPLE_VS_ARCHIVED_CLIP_268",
             "analysis_crs":"EPSG:3006","target_cell_m":25,"source_and_archive_cell_m":10,
             "strict_NMD2018_full_cohort_cells":counts["strict"],
             "archived_SGD3_25m_valid_cells":counts["valid"],
             "archived_SGD3_25m_missing_cells":counts["strict"]-counts["valid"],
             "source_original_url":url,"source_original_member":member,
             "original_source_nodata":float(source.nodata),
             "archived_clip_nodata":float(archived.nodata),
             "original_source_bounds_epsg3006":list(map(float,source.bounds)),
             "archive_clip_bounds_epsg3006":list(map(float,archived.bounds)),
             "source_original_is_wider_than_archive":bool(source.width>archived.width or source.height>archived.height),
             "sampling_design":"One reproducible lowest-hash 25m-cell-center native 10m point per observed (20km easting band,20km northing band,100m-approx coast class,25m SGD3-valid-status) stratum",
             "samples_count":len(samples),
             "sample_comparison_counts":dict(status),
             "samples":samples,
             "sample_does_not_establish_population_wide_original_nodata":True,
             "sample_center_10m_can_differ_from_25m_area_averaged_status":True,
             "archive_polygon_mask_may_explain_source_valid_archive_nodata":True,
             "2025_pixel_acquisition_year_verified":False,
             "no_2025_biomass_imputation":True,
             "biological_growth_estimated":False,
             "physical_v2_approved":False
            }
            a.output.parent.mkdir(parents=True,exist_ok=True)
            a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
            print("PASS_REAL_ORIGINAL_NORRBOTTEN_NATIVE_SGD3_268",len(samples),dict(status))

def synthetic_test_268():
    import tempfile
    from rasterio.transform import from_origin
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"test.tif"
        with rasterio.open(path,"w",driver="GTiff",width=2,height=2,count=1,
            dtype="float32",nodata=-1.,crs="EPSG:3006",transform=from_origin(600000,7300000,10,10)) as out:
            out.write(np.array([[5,-1],[0,7]],dtype="float32"),1)
        with rasterio.open(path) as src:
            a=compare_source_and_clip(src,src,600005,7299995)
            b=compare_source_and_clip(src,src,600015,7299995)
            assert a["comparison"]=="VALID_EQUAL" and b["comparison"]=="BOTH_NODATA"
    assert mask_valid(0.,-1.) and not mask_valid(-1.,-1.)
    print("PASS_SYNTHETIC_268_ORIGINAL_NATIVE_PIXEL_COMPARISON")

if __name__=="__main__":
    synthetic_test_268()
    main()
