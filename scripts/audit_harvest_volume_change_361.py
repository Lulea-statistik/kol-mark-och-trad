#!/usr/bin/env python3
"""PR361: registered harvest overlap and historical product volume changes, not causal growth."""
import argparse,json,math
from collections import Counter,defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_historic_forest_population_358 import STATUS as STATUS358,YEARS,CLASSES,valid,categories
from audit_full_city_numeric_anchor_stock_271 import check_coordinate_system
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_preharvest_age_2003_2018_354 import first_event,arr,require,sha
from fetch_and_compare_biomass_native import matches_expected_crs

AREA=.0625
PERIODS=((2000,2005),(2005,2010),(2000,2010))
GROUPS=("interior","boundary","prior_no_inperiod","later_only","no_registered","undated_overlap")
STATUS="REAL_HARVEST_OVERLAP_VOLUME_PRODUCT_CHANGE_361_NOT_CAUSAL"

def mask_years(years):
    return sum(1<<(y-2003) for y in years if 2003<=y<=2018)

def event_groups(bits,unknown,start,end):
    """Exclusive priority: undated, interior, endpoint, prior, later, no registered.
    Counts refer to any recorded event in interval, not necessarily first.
    """
    inside=(bits&mask_years(range(start+1,end)))!=0
    boundary=(bits&mask_years((start,end)))!=0
    prior=(bits&mask_years(range(2003,start)))!=0
    out=np.full(bits.shape,4,dtype=np.int8)
    out[bits!=0]=3
    out[prior]=2
    out[boundary]=1
    out[inside]=0
    out[unknown]=5
    return out

def record(q,x,y):
    d=y.astype("float64")-x.astype("float64")
    q["cells"]+=len(d)
    q["start_raw"]=q.get("start_raw",0.)+float(x.sum(dtype="float64"))
    q["end_raw"]=q.get("end_raw",0.)+float(y.sum(dtype="float64"))
    q["loss_raw"]=q.get("loss_raw",0.)+float(-d[d<0].sum())
    q["gain_raw"]=q.get("gain_raw",0.)+float(d[d>0].sum())
    q["loss_cells"]+=int((d<0).sum())
    q["gain_cells"]+=int((d>0).sum())
    q["positive_to_zero_cells"]+=int(((x>0)&(y==0)).sum())
    q["zero_to_positive_cells"]+=int(((x==0)&(y>0)).sum())

def finish(q):
    n=q["cells"];x=q["start_raw"];y=q["end_raw"];loss=q["loss_raw"];gain=q["gain_raw"]
    require(abs((y-x)-(gain-loss))<1e-5,"gross/net closure")
    return {"cells":n,"area_ha":n*AREA,"start_volume":x*AREA,"end_volume":y*AREA,
        "change_volume":(y-x)*AREA,"gross_loss_volume":loss*AREA,"gross_gain_volume":gain*AREA,
        "change_pct":100*(y-x)/x if x else None,"mean_change_per_ha":(y-x)/n if n else None,
        "loss_cells":q["loss_cells"],"gain_cells":q["gain_cells"],
        "positive_to_zero_cells":q["positive_to_zero_cells"],"zero_to_positive_cells":q["zero_to_positive_cells"]}

def run(a):
    prev=json.loads(a.source358.read_text());original=json.loads(a.source353.read_text())
    p360=json.loads(a.source360.read_text())
    require(prev["status"]==STATUS358 and prev["full_grid_warp"] and prev["analysis_crs"]=="EPSG:3006","PR358")
    require(original["status"]=="REAL_SAME_GRID_MULTI_VINTAGE_SOURCE_PRODUCTS_353_NOT_FIELD_ACCURACY_OR_GROWTH","PR353")
    require(p360["status"]=="VERIFIED_HISTORICAL_VOLUME_COVERAGE_AND_COMMON_SUPPORT_SENSITIVITY_360","PR360")
    meta=original["native_source_product_crs_resolution_sha256"]
    a.workdir.mkdir(exist_ok=True,parents=True)
    total=Counter();land=Counter();first_counts=Counter();unknown_first=Counter()
    stats=defaultdict(Counter);full=defaultdict(Counter);matched=defaultdict(Counter)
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
        for y in YEARS:
            k="vol"+str(y);f=a.sources/meta[k]["original_source_name"]
            require(sha(f)==meta[k]["sha256"],"PR353 checksum "+k)
            ds=st.enter_context(rasterio.open(f))
            require(matches_expected_crs(ds.crs,3021) and ds.count==1 and ds.nodata==-9999 and all(abs(abs(x)-25)<.05 for x in ds.res)
                    and ds.scales[0]==1 and ds.offsets[0]==0,"Historical raster metadata "+k)
            rasters[y]=warp(ds,Resampling.nearest)
        for _,w in ev.block_windows(1):
            inside=ev.read(3,window=w)!=0
            if not inside.any():continue
            bits=ev.read(1,window=w).astype("uint32");unknown=ev.read(2,window=w)!=0;first=first_event(bits)
            require(not ((bits[inside]>>np.uint32(16))!=0).any(),"Unexpected harvest bits")
            cat=categories(fv.read(window=w),wv.read(window=w))
            vol={y:arr(ds,w) for y,ds in rasters.items()}
            allvalid=inside.copy()
            for y in YEARS:allvalid &= valid(vol[y])
            rr,cc=np.indices(bits.shape)
            codes=np.floor((ev.transform.c+(w.col_off+cc+.5)*25)/20000).astype("int32")*1000+np.floor((ev.transform.f-(w.row_off+rr+.5)*25)/20000).astype("int32")
            total["inside"]+=int(inside.sum())
            for i,k in enumerate(CLASSES):
                m=inside&(cat==i);land[k]+=int(m.sum())
                for yr in range(2003,2019):
                    cut=m&(first==yr)
                    first_counts[yr,k]+=int(cut.sum());unknown_first[yr,k]+=int((cut&unknown).sum())
            for start,end in PERIODS:
                g=event_groups(bits,unknown,start,end)
                pair=inside&valid(vol[start])&valid(vol[end])
                # Fixed three-vintage cohort is primary; pair-only gains coverage.
                for i,k in enumerate(CLASSES):
                    m=inside&(cat==i)
                    for gi,name in enumerate(GROUPS):
                        base=m&(g==gi)
                        full[start,end,k,name]["cells"]+=int(base.sum())
                        for support,eligible in (("common3",allvalid),("pair",pair)):
                            hit=base&eligible
                            record(stats[start,end,support,k,name],vol[start][hit],vol[end][hit])
                        # Matched descriptive comparison, common3 only: same class,
                        # 20km block, coarse starting volume category; no field causality.
                        if i<=2 and gi in (0,4):
                            hit=base&allvalid
                            if not hit.any():continue
                            bin_=np.digitize(vol[start][hit],[1,50,100,150,200])
                            block=codes[hit];x=vol[start][hit];y=vol[end][hit]
                            for b in np.unique(block):
                                for v in np.unique(bin_[block==b]):
                                    z=(block==b)&(bin_==v)
                                    record(matched[start,end,k,int(b),int(v),name],x[z],y[z])
    require(total["inside"]==prev["population"]["inside"] and dict(land)==prev["NMD2018_class_counts"],"PR358 municipal classes")
    prior_events={(r["year"],r["class"]):r for r in prev["first_harvest_by_NMD2018_class"]}
    for (yr,k),n in first_counts.items():
        ref=prior_events.get((yr,k),{})
        require(n==ref.get("cells",0) and unknown_first[yr,k]==ref.get("undated_overlap",0),"PR358 event closure")
    rows=[];summary=[]
    ref_common={(r["year"],r["class"]):r for r in prev["common_vintage_by_class"]}
    for start,end in PERIODS:
        for k in CLASSES:
            require(sum(full[start,end,k,g]["cells"] for g in GROUPS)==land[k],"event group partition")
            for support in ("common3","pair"):
                q=Counter()
                for g in GROUPS:
                    z=stats[start,end,support,k,g];q.update(z)
                    rows.append({"start":start,"end":end,"support":support,"class":k,"group":g,
                        "population_cells":full[start,end,k,g]["cells"],**finish(z)})
                if support=="common3":
                    x=ref_common[start,k];y=ref_common[end,k]
                    require(q["cells"]==x["cells"]==y["cells"] and abs(q["start_raw"]-x["raw_volume_density_sum"])<.001
                        and abs(q["end_raw"]-y["raw_volume_density_sum"])<.001,"PR358 fixed cohort closure "+k)
        for support in ("common3","pair"):
            for scenario,keys in (("S0",CLASSES[:1]),("S1",CLASSES[:3])):
                totals=Counter()
                for g in GROUPS:
                    q=Counter()
                    for k in keys:q.update(stats[start,end,support,k,g])
                    totals.update(q)
                    summary.append({"start":start,"end":end,"scenario":scenario,"support":support,"group":g,
                        "population_cells":sum(full[start,end,k,g]["cells"] for k in keys),**finish(q)})
                if support=="common3":
                    src=next(x for x in p360["changes"] if x["scenario"]==scenario and x["from_year"]==start and x["to_year"]==end)
                    require(abs(finish(totals)["change_volume"]-src["common_change"])<.001,"PR360 change closure")
    matchrows=[]
    for start,end in PERIODS:
        for scenario,keys in (("S0",CLASSES[:1]),("S1",CLASSES[:3])):
            gross=Counter();n=0;refn=0;refchange=0.;strata=0
            for (s,e,k,b,v,g),x in matched.items():
                if (s,e)!=(start,end) or k not in keys or g!="interior":continue
                ctrl=matched.get((s,e,k,b,v,"no_registered"),Counter())
                if x["cells"]<10 or ctrl["cells"]<30:continue
                gross.update(x);n+=x["cells"];refn+=ctrl["cells"];strata+=1
                refchange+=(ctrl["end_raw"]-ctrl["start_raw"])/ctrl["cells"]*x["cells"]
            alln=sum(stats[start,end,"common3",k,"interior"]["cells"] for k in keys)
            matchrows.append({"start":start,"end":end,"scenario":scenario,"interior_cells":alln,"matched_cells":n,
                "reference_cells":refn,"strata":strata,"matched_fraction":n/alln if alln else None,
                "interior_mean_change":(gross["end_raw"]-gross["start_raw"])/n if n else None,
                "weighted_no_registered_mean_change":refchange/n if n else None})
    out={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,"historical_source_crs":"EPSG:3021",
        "full_grid_warp":True,"event_coverage_years":[2003,2018],"event_date_field":"Avvdatum",
        "groups":list(GROUPS),"rows":rows,"summary":summary,"matched_descriptive":matchrows,
        "source_hashes":{str(y):meta["vol"+str(y)]["sha256"] for y in YEARS},
        "source358_closure":True,"source360_common_change_closure":True,"physical_V4_authorized":False,"V2_V3_changed":False,
        "no_registered_is_not_no_harvest":True,"causal_effect_estimated":False}
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_361",matchrows)

def synthetic():
    bits=np.array([0,1,4,8,128,1|4,1],dtype="uint32");u=np.array([0,0,0,0,0,0,1],bool)
    assert event_groups(bits,u,2000,2005).tolist()==[4,0,1,3,3,0,5]
    assert event_groups(bits,u,2005,2010).tolist()==[4,2,1,0,1,1,5]
    q=Counter();record(q,np.array([0.,10.,20.]),np.array([5.,0.,25.]))
    f=finish(q);assert f["change_volume"]==0 and f["gross_loss_volume"]==f["gross_gain_volume"]==.625
    assert f["positive_to_zero_cells"]==f["zero_to_positive_cells"]==1
    print("PASS_SYNTHETIC_361")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--synthetic",action="store_true")
    for k in ("timeline","nmd","sources","source353","source358","source360","workdir","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args();synthetic()
    if not a.synthetic:run(a)
