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
    sufficient=defaultdict(lambda: {"n":0,"xx":np.zeros((6,6),dtype="float64"),"xy":np.zeros(6,dtype="float64"),"yy":0.})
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
            sis_raws=[]
            for species in FEEDS:
                z=arr("sis_"+species)
                sis_raws.append(z)
                sisok.append(np.isfinite(z)&(z>0)&(z<100))
            sis_both=sisok[0]&sisok[1]
            vals={}
            arr_cache={}
            for yr in (2015,2018):
                h,d=arr("height"+str(yr)),arr("diameter"+str(yr))
                arr_cache[yr]=(h,d)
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
                    select=vals[yr]["m3_age2010_sis_both"][row,col]
                    if not select.any():continue
                    rows=row[select];cols=col[select]
                    height=arr_cache[yr][0][rows,cols]
                    diameter=arr_cache[yr][1][rows,cols]
                    X=np.column_stack((np.ones(len(rows)),height/100.,diameter/20.,
                                       ageval[rows,cols]/100.,
                                       sis_raws[0][rows,cols]/20.,
                                       sis_raws[1][rows,cols]/20.))
                    y=(b15 if yr==2015 else b18)[rows,cols]
                    item=sufficient[(yr,tuple(map(int,coord)))]
                    item["n"]+=len(y)
                    item["xx"]+=X.T@X
                    item["xy"]+=X.T@y
                    item["yy"]+=float(y@y)
    if total["locked"]!=1286044:raise ValueError("Population differs from #275: "+str(total["locked"]))
    for yr in (2015,2018):
        if not (total[str(yr)+"_m3_age2010_sis_both"]<=total[str(yr)+"_m2_height_diameter"]<=total["locked"]):
            raise ValueError("M3 must be subset of paired structural cells")
    models={"M1_height":[0,1],"M2_height_diameter":[0,1,2],
            "M3_height_diameter_age2010_SIS":[0,1,2,3,4,5]}
    comparisons=[]
    for yr in (2015,2018):
        items=[(k[1],v) for k,v in sufficient.items() if k[0]==yr]
        n=sum(z["n"] for _,z in items)
        if n!=total[str(yr)+"_m3_age2010_sis_both"]:
            raise ValueError("Sufficient statistics do not equal exact M3 intersection")
        XX=sum((z["xx"] for _,z in items),np.zeros((6,6)))
        XY=sum((z["xy"] for _,z in items),np.zeros(6))
        YY=sum(z["yy"] for _,z in items)
        models_out={}
        for name,indices in models.items():
            idx=np.asarray(indices)
            held=[]
            total_sse=0.
            for block,z in items:
                tr_xx=(XX-z["xx"])[np.ix_(idx,idx)]
                tr_xy=(XY-z["xy"])[idx]
                # Linear least squares on training blocks only; source-product diagnostic.
                coeff=np.linalg.pinv(tr_xx,rcond=1e-10)@tr_xy
                te_xx=z["xx"][np.ix_(idx,idx)]
                te_xy=z["xy"][idx]
                sse=float(z["yy"]-2.*(coeff@te_xy)+coeff@te_xx@coeff)
                if sse<0 and sse>-1e-5*max(1.,z["yy"]):sse=0.
                if sse<0 or not np.isfinite(sse):
                    raise ValueError("Invalid heldout SSE "+name)
                total_sse+=sse
                held.append({"east_block":block[0],"north_block":block[1],
                             "cells":z["n"],"sse":sse,"rmse":float(np.sqrt(sse/z["n"]))})
            models_out[name]={"paired_cells":n,"heldout_blocks":len(items),
                               "rmse":float(np.sqrt(total_sse/n)),
                               "blocks":held}
        result=[]
        for challenger,baseline in (("M2_height_diameter","M1_height"),
                                     ("M3_height_diameter_age2010_SIS","M2_height_diameter")):
            base=models_out[baseline];new=models_out[challenger]
            paired=[(a,b) for a,b in zip(base["blocks"],new["blocks"]) if a["cells"]>=1000]
            count=sum(b["rmse"]<a["rmse"] for a,b in paired)
            gain=(base["rmse"]-new["rmse"])/base["rmse"]
            result.append({"comparison":challenger+"_vs_"+baseline,
                "relative_rmse_improvement":gain,"blocks_ge_1000":len(paired),
                "improved_blocks_ge_1000":count,
                "passes_screening_rule":bool(gain>=.02 and len(paired)>=5 and 2*count>len(paired))})
        comparisons.append({"anchor":yr,"same_rows":n,
                            "models":models_out,"incremental_tests":result,
                            "M3_can_be_approved_as_historical_growth_model":False})
    report={"status":"REAL_SAME_CELL_RETROSPECTIVE_M3_SPATIAL_REGRESSION_288_NOT_GROWTH",
       "biomass_anchors":[2015,2018],"working_crs":"EPSG:3006","cell_size_m":25,
       "age2010_native_crs":"EPSG:3021","age2010_source_year":2010,
       "SIS_native_crs":"EPSG:3006","SIS_source_year_verified":False,
       "age2010_is_date_aligned_to_2015_or_SGD2":False,
       "age2010_use_is_retrospective_eligibility_diagnostic_only":True,
       "full_raster_grid_reprojection":True,"same_cell_counts":dict(total),
       "geographic_20km_blocks":[{"east_block":k[0],"north_block":k[1],**dict(v)}
                                 for k,v in sorted(byblock.items())],
       "M3_RMSE_calculated":True,"physical_growth_fitted":False,
       "retrospective_cross_sectional_M1_M2_M3":comparisons,
       "decision":"M1/M2/M3 are compared on identical valid rows, held out by 20km blocks. This is retrospective source-product sensitivity only: age2010 and undated SIS are NOT verified contemporary or causal predictors, and no physical growth model is approved."}
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_M3_EXACT_COHORT_288",json.dumps(dict(total)))
    for c in comparisons:
        print("ANCHOR_M3_HOLDOUT_288",c["anchor"],"N",c["same_rows"],"RMSE",[(k,round(v["rmse"],4)) for k,v in c["models"].items()],"GATES",[(v["comparison"],v["passes_screening_rule"]) for v in c["incremental_tests"]])
    print("PASS_RETROSPECTIVE_M3_NOT_PHYSICAL_GROWTH_288")
if __name__=="__main__":
    main()
