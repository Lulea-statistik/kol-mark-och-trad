#!/usr/bin/env python3
"""PR356: investigate age-source switch, matched raw volume / height support.
No field validation, source-switch causality, or inferred physical biomass.
"""
import argparse,json,math
from collections import defaultdict,Counter
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_preharvest_age_2003_2018_354 import AGES,first_event,anchor_for,prior_event_mask,arr,require,sha
from audit_preharvest_age_inclusion_cost_355 import calculate_scenarios,add_stats,summarise
from fetch_and_compare_biomass_native import matches_expected_crs

STATUS="SOURCE_VERIFIED_AGE_ANCHOR_SWITCH_VOLUME_HEIGHT_DIAGNOSTIC_356_NOT_FIELD_ACCURACY"
METHODS=("B","C","D","E")
def estimates(candidates,year):
    s,n,gap=calculate_scenarios(candidates)
    valid=np.isfinite(candidates)
    weights=np.array([1.,.5,1.])[:,None]
    denom=(weights*valid).sum(axis=0)
    e=np.divide((weights*np.where(valid,candidates,0.)).sum(axis=0),denom,
                out=np.full(denom.shape,np.nan),where=denom>0)
    return dict(B=s["B_balanced"],C=s["C_inclusive"],D=candidates[AGES.index(anchor_for(year))],E=e)

def stats_add(dest,vals):
    for k,v in vals.items():
        x=np.asarray(v,dtype="float64")
        require(np.isfinite(x).all(),"Non-finite diagnostic values: "+k)
        if not len(x):continue
        d=dest[k];d["n"]+=len(x);d["sum"]+=float(x.sum());d["sq"]+=float(np.dot(x,x))
        d["neg"]+=int((x<0).sum());d["lt15"]+=int((x< -15).sum())
def stats_finish(dest):
    return {k:{"cells":int(d["n"]),"mean":d["sum"]/d["n"],
               "sd":math.sqrt(max(0,d["sq"]/d["n"]-(d["sum"]/d["n"])**2)),
               "fraction_negative":d["neg"]/d["n"],"fraction_below_minus15":d["lt15"]/d["n"]}
            for k,d in dest.items() if d["n"]}
def residuals(a,b,v0,v5):
    return {"age2000":a,"age2005":b,"age05_minus_age00_minus5":b-a-5,
            "volume2000_raw":v0,"volume2005_raw":v5,
            "volume05_minus_00_raw":v5-v0}
def validage(x):return np.isfinite(x)&(x>0)&(x<300)
def validvol(x):return np.isfinite(x)&(x>0)
def main(args):
    old=json.loads(args.source355.read_text())
    source=json.loads(args.source353.read_text())
    require(old["status"].startswith("SOURCE_VERIFIED_PREHARVEST_AGE_DATA_INCLUSION_"),"PR355 unavailable")
    require(source["status"]=="REAL_SAME_GRID_MULTI_VINTAGE_SOURCE_PRODUCTS_353_NOT_FIELD_ACCURACY_OR_GROWTH","PR353 unavailable")
    qa=source["native_source_product_crs_resolution_sha256"]
    paths={k:args.sources/qa[k]["original_source_name"] for k in ("age2000","age2005","age2010","vol2000","vol2005","vol2010","height2000")}
    annual={y:{s:Counter() for s in METHODS} for y in range(2003,2019)}
    matched={y:{s:Counter() for s in METHODS} for y in annual}
    rawvol={y:{s:Counter() for s in METHODS} for y in annual}
    events=Counter()
    groups=defaultdict(lambda:defaultdict(Counter))
    blocks=defaultdict(lambda:defaultdict(Counter))
    height_groups=defaultdict(lambda:defaultdict(Counter))
    complete_control=defaultdict(Counter)
    with ExitStack() as st:
        ev=st.enter_context(rasterio.open(args.timeline))
        require(matches_expected_crs(ev.crs,3006) and ev.count==4 and all(abs(abs(x)-25)<.01 for x in ev.res)
                and ev.tags().get("YEAR_ZERO")=="2003" and ev.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)","Timeline contract")
        views={}
        for k,p in paths.items():
            require(sha(p)==qa[k]["sha256"],"Source differs from PR353: "+k)
            ds=st.enter_context(rasterio.open(p))
            require(matches_expected_crs(ds.crs,3021) and ds.count==1 and ds.nodata==-9999 and all(abs(abs(x)-25)<.05 for x in ds.res)
                    and ds.scales[0]==1 and ds.offsets[0]==0,"Source CRS or scale: "+k)
            views[k]=st.enter_context(WarpedVRT(ds,crs=ev.crs,transform=ev.transform,width=ev.width,height=ev.height,
                    resampling=Resampling.nearest,src_nodata=ds.nodata,nodata=-9999,dtype="float32"))
        for _,w in ev.block_windows(1):
            inside=ev.read(3,window=w)!=0
            if not inside.any():continue
            bits=ev.read(1,window=w).astype("uint32")
            unknown=ev.read(2,window=w)!=0
            years=first_event(bits)
            vals={k:arr(v,w) for k,v in views.items()}
            a,b,c=(vals["age"+str(y)] for y in AGES)
            v0,v5,v10=(vals["vol"+str(y)] for y in AGES)
            h=vals["height2000"]
            # 2005 is before the first registration in all of these groups.
            # Common positive age and volume, with or without height; height not required for main comparison.
            eligible=inside&~unknown&validage(a)&validage(b)&validvol(v0)&validvol(v5)
            control=eligible&(years>2010)
            rr,cc=np.indices(bits.shape)
            codes=np.floor((ev.transform.c+(w.col_off+cc+.5)*25)/20000).astype("int32")*1000+np.floor((ev.transform.f-(w.row_off+rr+.5)*25)/20000).astype("int32")
            pairgroups={"no_registered_2003_2010":control}
            pairgroups.update({str(y):eligible&(years==y) for y in range(2006,2011)})
            for g,m in pairgroups.items():
                if not m.any():continue
                q=residuals(a[m],b[m],v0[m],v5[m])
                stats_add(groups[g],q)
                for block in np.unique(codes[m]):
                    take=m&(codes==block)
                    stats_add(blocks[(g,int(block))],residuals(a[take],b[take],v0[take],v5[take]))
                for lo,hi in ((0,5),(5,10),(10,15),(15,20),(20,float("inf"))):
                    take=m&np.isfinite(h)&(h>0)&(h>=lo)&(h<hi)
                    if take.any():stats_add(height_groups[(g,str(lo)+"_"+str(hi))],residuals(a[take],b[take],v0[take],v5[take])|{"height2000_raw":h[take]})
            # 2010 used ONLY in uncut-through-2010 controls, never post-event age inference.
            m=control&validage(c)&validvol(v10)
            if m.any():
                stats_add(complete_control,residuals(a[m],b[m],v0[m],v5[m])|{
                    "age2010":c[m],"volume2010_raw":v10[m],
                    "age2010_minus_age2005_minus5":c[m]-b[m]-5,
                    "age2010_minus_age2000_minus10":c[m]-a[m]-10,
                    "age2005_midpoint_residual":b[m]-(a[m]+c[m])/2,
                    "volume2005_midpoint_residual_raw":v5[m]-(v0[m]+v10[m])/2})
            for y in annual:
                event=inside&(years==y)
                events[y]+=int(event.sum())
                m=event&~unknown
                if not m.any():continue
                cand=[]
                for anchor,x in zip(AGES,(a,b,c)):
                    valid=(anchor<y)&validage(x[m])&~prior_event_mask(bits,anchor,y)[m]
                    cand.append(np.where(valid,x[m]+y-anchor,np.nan))
                e=estimates(np.stack(cand),y)
                common=np.logical_and.reduce([np.isfinite(x) for x in e.values()])
                # Same pre-event 2000 volume proxy (raw units, not biomass) on all methods.
                vm=common&validvol(v0[m])
                for s,x in e.items():
                    add_stats(annual[y][s],x[np.isfinite(x)])
                    add_stats(matched[y][s],x[common])
                    q=rawvol[y][s];q["cells"]+=int(vm.sum())
                    q["sum_raw"]+=float(v0[m][vm].sum())
                    q["under40_raw"]+=float(v0[m][vm&(x<40)].sum())
                    q["100plus_raw"]+=float(v0[m][vm&(x>=100)].sum())
    rows=[]
    for y in annual:
        own={s:summarise(annual[y][s]) for s in METHODS}
        common={s:summarise(matched[y][s]) for s in METHODS}
        p=next(x for x in old["annual"] if x["year"]==y)
        require(events[y]==p["registered_first_cut_cells"],"PR355 registration count changed")
        for s,key in zip(("B","C","D"),("B_balanced","C_inclusive","D_nearest_pre_event_354")):
            v=p["by_strategy"][key]
            require(own[s]["cells"]==v["cells"] and (not v["cells"] or abs(own[s]["mean_modelled_age_years"]-v["mean_modelled_age_years"])<1e-6),"PR355 baseline changed: "+s+str(y))
        require(own["E"]["cells"]==own["B"]["cells"] and all(z["cells"]==common["D"]["cells"] for z in common.values()),"Coverage mismatch")
        rows.append({"year":y,"registered_cells":events[y],"own":own,"matched":common,
            "common_2000_volume_proxy_by_age_class":{s:dict(rawvol[y][s]) for s in METHODS}})
    gg={k:stats_finish(v) for k,v in groups.items()}
    for k,v in gg.items():
        require(sum(b["age2000"]["n"] for (g,_),b in blocks.items() if g==k)==v["age2000"]["cells"],"Block closure")
    require(complete_control["age2000"]["n"]>0 and gg["2006"]["age2000"]["cells"]>0,"No actual controls or 2006 data")
    result={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,"source_crs":"EPSG:3021",
        "full_grid_warp":True,"source_hashes":{k:qa[k]["sha256"] for k in paths},
        "registered_cells":sum(events.values()),"annual":rows,
        "pair_on_same_age_volume_cells":gg,
        "pair_by_20km_block":[{"group":g,"block":b,"statistics":stats_finish(v)} for (g,b),v in sorted(blocks.items())],
        "pair_by_2000_raw_height_class":[{"group":g,"height_raw_interval":h,"statistics":stats_finish(v)} for (g,h),v in sorted(height_groups.items())],
        "control_triple_age_volume_same_cells":stats_finish(complete_control),
        "E_weights":{"2000":1,"2005":.5,"2010":1},"weights_empirically_calibrated":False,
        "height_2005_2010_available":False,"height_2000_raw_units_not_certified":True,
        "control_no_registered_2003_2010_is_not_verified_undisturbed":True,
        "volume_proxy_is_not_biomass":True,"field_accuracy_verified":False,"physical_V4_authorized":False,
        "V2_V3_changed":False,"source_switch_causality_verified":False}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_356",result["registered_cells"],"control cells",complete_control["age2000"]["n"],"2006",gg["2006"]["age2000"]["cells"])
def synthetic():
    a=np.array([[100.,100.,np.nan],[40.,np.nan,40.],[np.nan,np.nan,np.nan]])
    v=estimates(a,2006)
    assert np.allclose(v["E"],[80.,100.,40.])
    assert np.allclose(v["B"],[70.,100.,40.])
    assert np.isnan(v["D"][1])
    q=residuals(np.array([90.]),np.array([40.]),np.array([100.]),np.array([90.]))
    assert q["age05_minus_age00_minus5"][0]==-55 and q["volume05_minus_00_raw"][0]==-10
    print("PASS_SYNTHETIC_356")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--synthetic",action="store_true")
    for k in ("sources","timeline","source353","source355","output"):p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    synthetic()
    if not args.synthetic:main(args)
