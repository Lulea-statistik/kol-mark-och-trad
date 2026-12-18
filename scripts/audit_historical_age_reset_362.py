#!/usr/bin/env python3
"""PR362: joint volume/age product signatures for registered and unregistered losses.
Age values are model estimates, not field-verified observations. No reclassification of harvest.
"""
import argparse,json
from collections import Counter,defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_historic_forest_population_358 import YEARS,CLASSES,valid,categories
from audit_harvest_volume_change_361 import STATUS as STATUS361,GROUPS,event_groups,record,finish
from audit_full_city_numeric_anchor_stock_271 import check_coordinate_system
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_preharvest_age_2003_2018_354 import arr,require,sha
from fetch_and_compare_biomass_native import matches_expected_crs

AREA=.0625
PERIODS=((2000,2005),(2005,2010))
THRESHOLDS=(25,50,75)
PROFILES=("no_loss","smaller_loss","large_loss_age_missing","large_loss_positive_reset","large_loss_zero_end","large_loss_other_age")
STATUS="REAL_HISTORIC_AGE_VOLUME_SIGNATURE_362_NOT_HARVEST_CLASSIFICATION"
def age_valid(a):
    return np.isfinite(a)&(a>=0)&(a<300)
def profiles(x,y,a,b,threshold):
    large=(x>0)&((x-y)>=threshold/100.*x)
    ageok=age_valid(a)&age_valid(b)
    reset=ageok&(a>=30)&(b<=20)&((a-b)>=20)
    p=np.zeros(x.shape,dtype=np.int8)
    p[y<x]=1
    p[large&~ageok]=2
    p[large&ageok]=5
    p[large&reset&(b>0)]=3
    p[large&reset&(b==0)]=4
    return p
def run(a):
    prev=json.loads(a.source361.read_text());original=json.loads(a.source353.read_text())
    require(prev["status"]==STATUS361 and prev["full_grid_warp"] and prev["analysis_crs"]=="EPSG:3006","PR361 lineage")
    require(original["status"]=="REAL_SAME_GRID_MULTI_VINTAGE_SOURCE_PRODUCTS_353_NOT_FIELD_ACCURACY_OR_GROWTH","PR353")
    meta=original["native_source_product_crs_resolution_sha256"]
    a.workdir.mkdir(exist_ok=True,parents=True)
    stats=defaultdict(Counter)
    with ExitStack() as st:
        ev=st.enter_context(rasterio.open(a.timeline));nmd=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(ev,25,"Harvest");check_coordinate_system(nmd,10,"NMD")
        require(ev.count==4 and ev.tags().get("YEAR_ZERO")=="2003" and ev.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)","Timeline metadata")
        ip=a.workdir/"nmd_native.tif";wp=a.workdir/"nmd_water.tif"
        make_indicators(nmd,ip,ev.bounds)
        indicator=st.enter_context(rasterio.open(ip))
        make_water_indicators_263(nmd,indicator,wp)
        water=st.enter_context(rasterio.open(wp))
        def warp(ds,mode,indicator=False):
            kw={} if indicator else {"src_nodata":ds.nodata,"nodata":-9999}
            return st.enter_context(WarpedVRT(ds,crs=ev.crs,transform=ev.transform,width=ev.width,height=ev.height,
                resampling=mode,dtype="float32",**kw))
        fv=warp(indicator,Resampling.average,True);wv=warp(water,Resampling.average,True)
        rasters={}
        for prefix in ("vol","age"):
          for y in YEARS:
            k=prefix+str(y);f=a.sources/meta[k]["original_source_name"]
            require(sha(f)==meta[k]["sha256"],"PR353 checksum "+k)
            ds=st.enter_context(rasterio.open(f))
            require(matches_expected_crs(ds.crs,3021) and ds.count==1 and ds.nodata==-9999 and all(abs(abs(x)-25)<.05 for x in ds.res)
                    and ds.scales[0]==1 and ds.offsets[0]==0,"Historical raster metadata "+k)
            rasters[k]=warp(ds,Resampling.nearest)
        for _,w in ev.block_windows(1):
            inside=ev.read(3,window=w)!=0
            if not inside.any():continue
            bits=ev.read(1,window=w).astype("uint32");unknown=ev.read(2,window=w)!=0
            require(not ((bits[inside]>>np.uint32(16))!=0).any(),"Unexpected harvest bits")
            cat=categories(fv.read(window=w),wv.read(window=w))
            vol={y:arr(rasters["vol"+str(y)],w) for y in YEARS}
            age={y:arr(rasters["age"+str(y)],w) for y in YEARS}
            common=inside.copy()
            for y in YEARS:common &= valid(vol[y])
            for start,end in PERIODS:
                g=event_groups(bits,unknown,start,end)
                x,y=vol[start],vol[end];ag,bg=age[start],age[end]
                # Later-vintage diagnostic is not evidence of genuine growth or regeneration.
                rebound=(x>0)&(vol[2010]>=.8*x)
                age_rebound=age_valid(ag)&age_valid(age[2010])&(age[2010]>=ag-5)
                for threshold in THRESHOLDS:
                    p=profiles(x,y,ag,bg,threshold)
                    for i,k in enumerate(CLASSES):
                        m=common&(cat==i)
                        if not m.any():continue
                        for gi,name in enumerate(GROUPS):
                            base=m&(g==gi)
                            if not base.any():continue
                            for pi,profile in enumerate(PROFILES):
                                hit=base&(p==pi)
                                if not hit.any():continue
                                q=stats[start,end,threshold,k,name,profile]
                                record(q,x[hit],y[hit])
                                if end==2005:
                                    q["volume_rebound_cells"]+=int((hit&rebound).sum())
                                    q["age_volume_rebound_cells"]+=int((hit&rebound&age_rebound).sum())
                                    q["rebound_gross_loss_raw"]+=float(np.maximum(x[hit&rebound]-y[hit&rebound],0).sum(dtype="float64"))
                                    q["age_volume_rebound_gross_loss_raw"]+=float(np.maximum(x[hit&rebound&age_rebound]-y[hit&rebound&age_rebound],0).sum(dtype="float64"))
    ref={(r["start"],r["end"],r["class"],r["group"]):r for r in prev["rows"] if r["support"]=="common3"}
    rows=[];summary=[]
    def format_row(q,end):
        return {**finish(q),"volume_rebound_cells":q["volume_rebound_cells"] if end==2005 else None,
            "age_volume_rebound_cells":q["age_volume_rebound_cells"] if end==2005 else None,
            "rebound_gross_loss_volume":q["rebound_gross_loss_raw"]*AREA if end==2005 else None,
            "age_volume_rebound_gross_loss_volume":q["age_volume_rebound_gross_loss_raw"]*AREA if end==2005 else None}
    for start,end in PERIODS:
        for threshold in THRESHOLDS:
            for k in CLASSES:
                for g in GROUPS:
                    total=Counter()
                    for p in PROFILES:
                        q=stats[start,end,threshold,k,g,p];total.update(q)
                        rows.append({"start":start,"end":end,"threshold_pct":threshold,"class":k,"group":g,"profile":p,**format_row(q,end)})
                    z=finish(total);r=ref[start,end,k,g]
                    require(z["cells"]==r["cells"],"PR361 exact cell partition")
                    for key in ("start_volume","end_volume","change_volume","gross_loss_volume","gross_gain_volume","positive_to_zero_cells"):
                        require(abs(z[key]-r[key])<.001,"PR361 exact volume closure "+key)
            for scenario,keys in (("S0",CLASSES[:1]),("S1",CLASSES[:3])):
                for g in GROUPS:
                    for p in PROFILES:
                        q=Counter()
                        for k in keys:q.update(stats[start,end,threshold,k,g,p])
                        summary.append({"start":start,"end":end,"threshold_pct":threshold,"scenario":scenario,"group":g,"profile":p,**format_row(q,end)})
    out={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,"historical_source_crs":"EPSG:3021",
        "full_grid_warp":True,"event_coverage_years":[2003,2018],"event_date_field":"Avvdatum",
        "source361_exact_cell_and_volume_closure":True,"source_hashes":{k:meta[k]["sha256"] for k in rasters},
        "thresholds_pct":list(THRESHOLDS),"profiles":list(PROFILES),"groups":list(GROUPS),
        "rows":rows,"summary":summary,"age_reset_is_verified_harvest":False,"rebound_is_measured_growth":False,
        "physical_V4_authorized":False,"V2_V3_changed":False}
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_362",len(rows),len(summary))

def synthetic():
    x=np.array([100,100,100,100,100,0,100,100],float)
    y=np.array([40,40,40,40,80,0,120,40],float)
    a=np.array([80,80,80,80,80,0,80,10],float)
    b=np.array([10,0,np.nan,70,10,0,80,0],float)
    assert profiles(x,y,a,b,50).tolist()==[3,4,2,5,1,0,0,5]
    assert profiles(x,y,a,b,75).tolist()==[1,1,1,1,1,0,0,1]
    assert profiles(x,y,a,b,25).tolist()==[3,4,2,5,1,0,0,5]
    print("PASS_SYNTHETIC_362")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--synthetic",action="store_true")
    for k in ("timeline","nmd","sources","source353","source361","workdir","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args();synthetic()
    if not a.synthetic:run(a)
