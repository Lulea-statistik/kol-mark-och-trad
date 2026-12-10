#!/usr/bin/env python3
"""#287: exact same-cell M3 data eligibility, no regression or physical growth."""
import argparse, contextlib, json, zipfile
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_locked_full_city_structure_276 import FOREST_MIN,KNOWN_MIN,WATER_MAX,check_coordinate_system
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_sis_norrbotten_raster_headers import FEEDS,source_url
from audit_sis_norrbotten_zip_structure import HTTPRangeFile
from fetch_and_compare_biomass_native import matches_expected_crs

def main():
    parser=argparse.ArgumentParser()
    for name in ("timeline","nmd","biomass2015","biomass2018",
                 "height2015","diameter2015","height2018","diameter2018",
                 "age2010","workdir","output"):
        parser.add_argument("--"+name.replace("_","-"),type=Path,required=True)
    opt=parser.parse_args()
    opt.workdir.mkdir(parents=True,exist_ok=True)
    total=Counter()
    byblock=defaultdict(Counter)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=128):
      with contextlib.ExitStack() as stack:
        target=stack.enter_context(rasterio.open(opt.timeline))
        native=stack.enter_context(rasterio.open(opt.nmd))
        check_coordinate_system(target,25,"2003-2018 harvest timeline")
        check_coordinate_system(native,10,"native NMD2018")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003" or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Unverified harvest timeline")
        make_indicators(native,opt.workdir/"nmd_native_287.tif",target.bounds)
        masksrc=stack.enter_context(rasterio.open(opt.workdir/"nmd_native_287.tif"))
        make_water_indicators_263(native,masksrc,opt.workdir/"water_native_287.tif")
        watersrc=stack.enter_context(rasterio.open(opt.workdir/"water_native_287.tif"))
        forest=stack.enter_context(WarpedVRT(masksrc,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=stack.enter_context(WarpedVRT(watersrc,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        layers={}
        for name,sz,resampling in (
            ("biomass2015",12.5,Resampling.average),("biomass2018",10.,Resampling.average),
            ("height2015",12.5,Resampling.average),("diameter2015",12.5,Resampling.average),
            ("height2018",10.,Resampling.average),("diameter2018",10.,Resampling.average)):
            src=stack.enter_context(rasterio.open(getattr(opt,name)))
            check_coordinate_system(src,sz,name)
            if src.nodata is None or src.count!=1:
                raise ValueError("NoData/band missing: "+name)
            layers[name]=stack.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,nodata=-9999.,
                resampling=resampling,dtype="float32"))
        age=stack.enter_context(rasterio.open(opt.age2010))
        if not matches_expected_crs(age.crs,3021) or age.count!=1 or age.nodata is None or any(abs(z-25.)>.01 for z in age.res):
            raise ValueError("Age 2010 source must be native EPSG:3021 25 m with NoData")
        layers["age2010"]=stack.enter_context(WarpedVRT(age,crs=target.crs,
            transform=target.transform,width=target.width,height=target.height,
            src_nodata=age.nodata,nodata=-9999.,resampling=Resampling.nearest,dtype="float32"))
        for species,(feed,filename) in FEEDS.items():
            url=source_url(feed,filename)
            with zipfile.ZipFile(HTTPRangeFile(url)) as arc:
                files=[x.filename for x in arc.infolist() if x.filename.lower().endswith((".tif",".tiff"))]
            if len(files)!=1:raise ValueError("Expected one official "+species+" SIS GeoTIFF")
            path="/vsizip//vsicurl/"+url+"/"+files[0]
            sis=stack.enter_context(rasterio.open(path))
            if not matches_expected_crs(sis.crs,3006) or sis.count!=1 or sis.nodata is None or any(abs(z-10.)>.01 for z in sis.res):
                raise ValueError("SIS source unexpected EPSG, cell size or NoData")
            layers["sis_"+species]=stack.enter_context(WarpedVRT(sis,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=sis.nodata,nodata=-9999.,resampling=Resampling.nearest,dtype="float32"))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            w=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)&(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX))
            if not strict.any():continue
            bits=target.read(1,window=window)
            undated=target.read(2,window=window)
            if np.any((bits[strict] >> np.uint32(16)) != 0):
                raise ValueError("Unexpected event bits outside 2003-2018")
            def arr(name):
                return np.ma.asarray(layers[name].read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            b15,b18=arr("biomass2015"),arr("biomass2018")
            lock=(strict&(bits==0)&(undated==0)&np.isfinite(b15)&(b15>=0)&np.isfinite(b18)&(b18>=0))
            if not lock.any():continue
            ageval=arr("age2010")
            ageok=np.isfinite(ageval)&(ageval>0)&(ageval<300)
            sisok=[]
            for species in FEEDS:
                z=arr("sis_"+species)
                sisok.append(np.isfinite(z)&(z>0)&(z<100))
            sis_both=sisok[0]&sisok[1]
            vals={}
            for yr in (2015,2018):
                h,d=arr("height"+str(yr)),arr("diameter"+str(yr))
                structural=np.isfinite(h)&(h>0)&np.isfinite(d)&(d>0)
                vals[yr]={
                    "m1_height":lock&np.isfinite(h)&(h>0),
                    "m2_height_diameter":lock&structural,
                    "m3_age2010_sis_both":lock&structural&ageok&sis_both
                }
            total["locked"]+=int(lock.sum())
            total["age2010_on_locked"]+=int((lock&ageok).sum())
            total["SIS_both_on_locked"]+=int((lock&sis_both).sum())
            for yr in (2015,2018):
                for label,m in vals[yr].items():
                    total[str(yr)+"_"+label]+=int(m.sum())
            rr,cc=np.nonzero(lock)
            east=target.transform.c+(window.col_off+cc+.5)*25
            north=target.transform.f-(window.row_off+rr+.5)*25
            xy=np.column_stack((np.floor(east/20000).astype(int),np.floor(north/20000).astype(int)))
            keys,idx=np.unique(xy,axis=0,return_inverse=True)
            for k,coord in enumerate(keys):
                pick=idx==k
                row,col=rr[pick],cc[pick]
                blk=byblock[tuple(map(int,coord))]
                blk["locked"]+=int(pick.sum())
                for yr in (2015,2018):
                    blk[str(yr)+"_m3"]+=int(vals[yr]["m3_age2010_sis_both"][row,col].sum())
    if total["locked"]!=1286044:raise ValueError("Population differs from #275: "+str(total["locked"]))
    for yr in (2015,2018):
        if not (total[str(yr)+"_m3_age2010_sis_both"]<=total[str(yr)+"_m2_height_diameter"]<=total["locked"]):
            raise ValueError("M3 must be subset of paired structural cells")
    report={"status":"REAL_SAME_CELL_M3_RASTER_INTERSECTION_287_NOT_REGRESSION",
       "biomass_anchors":[2015,2018],"working_crs":"EPSG:3006","cell_size_m":25,
       "age2010_native_crs":"EPSG:3021","age2010_source_year":2010,
       "SIS_native_crs":"EPSG:3006","SIS_source_year_verified":False,
       "age2010_is_date_aligned_to_2015_or_SGD2":False,
       "age2010_use_is_retrospective_eligibility_diagnostic_only":True,
       "full_raster_grid_reprojection":True,"same_cell_counts":dict(total),
       "geographic_20km_blocks":[{"east_block":k[0],"north_block":k[1],**dict(v)}
                                 for k,v in sorted(byblock.items())],
       "M3_RMSE_calculated":False,"physical_growth_fitted":False,
       "decision":"Use these exact intersections only to evaluate source coverage. Do not compare M3 to M1/M2 on mismatched cells or treat 2010 age and undated SIS as verified contemporaneous predictors."}
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_M3_EXACT_COHORT_287",json.dumps(dict(total)))
if __name__=="__main__":
    main()
