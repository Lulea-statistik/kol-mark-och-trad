#!/usr/bin/env python3
"""PR357: time/stand-sensitive age weighting and existing V3 sensitivity.
Age control is another model product, not field truth. V3 uses transferred
event-year/block factors, not identical NMD forest pixels.
"""
import argparse,json,math
from collections import Counter,defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_preharvest_age_2003_2018_354 import AGES,first_event,prior_event_mask,arr,require,sha
from audit_preharvest_age_inclusion_cost_355 import add_stats,summarise
from audit_preharvest_age_switch_356 import estimates,validage,validvol
from fetch_and_compare_biomass_native import matches_expected_crs
from versioned_harvest_backcast_293 import compute as compute293,load,CELL_HA
from audit_felling_age_294 import POWER,MIN_CONTROLS
STATUS="REAL_TIME_STAND_AGE_WEIGHT_AND_V3_TRANSFER_SENSITIVITY_357_NOT_FIELD_VALIDATED"
METHODS=("B","E","F","F_time_only")

def candidates(ages,bits,year):
    return np.stack([np.where((a<year)&validage(x)&~prior_event_mask(bits,a,year),x+(year-a),np.nan)
                     for a,x in zip(AGES,ages)])

def weighted(c,w):
    ok=np.isfinite(c);w=np.where(ok,w,0.)
    return np.divide((w*np.where(ok,c,0.)).sum(axis=0),w.sum(axis=0),
                     out=np.full(c.shape[1],np.nan),where=w.sum(axis=0)>0)

def models(c,vol,h,year):
    # F_time_only isolates recency. F retains E's 2005 downweight, additionally
    # lowers a younger contradictory source when its pre-event volume also drops.
    # All finite candidates keep nonzero weight. Never use a post-event source.
    base=np.array([1/(1+max(year-a,0)/10) for a in AGES])[:,None]
    time=weighted(c,base)
    w=np.repeat(base*np.array([1.,.5,1.])[:,None],c.shape[1],axis=1)
    flagged=np.zeros(c.shape[1],bool)
    for i in (1,2):
        # reference is earliest available eligible predecessor, with paired volume.
        # Missing height does not prohibit use; height2000 is only a raw support proxy.
        for j in range(i):
            earlier=np.isfinite(c[j])
            if j:earlier &= ~np.isfinite(c[0])
            ok=earlier&np.isfinite(c[i])&validvol(vol[j])&validvol(vol[i])
            mature=(c[j]-(year-AGES[j])>=65)
            if j==0:mature |= np.isfinite(h)&(h>=10)
            discord=ok&mature&((c[j]-c[i])>15)&(vol[i]<.8*vol[j])
            risk=.25 if year-AGES[i]<=2 else .5
            w[i,discord]*=risk
            flagged|=discord
    old=estimates(c,year)
    return dict(B=old["B"],E=old["E"],F=weighted(c,w),F_time_only=time),flagged

def errs(dest,values,reference):
    for k,x in values.items():
        d=x-reference
        q=dest[k];q["n"]+=len(d);q["sum"]+=float(d.sum())
        q["abs"]+=float(np.abs(d).sum());q["sq"]+=float(np.dot(d,d))
def finish_err(d):
    return {k:{"cells":int(q["n"]),"bias_years":q["sum"]/q["n"],
               "mae_years":q["abs"]/q["n"],"rmse_years":math.sqrt(q["sq"]/q["n"])}
            for k,q in d.items() if q["n"]}

def v3_transfer(factors):
    """Reuse exact #294 event allocation and central density reference.
    Block/year factors estimated on wider municipality harvest cohort.
    No direct NMD mask join: transfer sensitivity only. Missing -> 80 years.
    """
    base=compute293()
    stock=load("biomass_full_forest_numeric_anchor_stock_271.json")
    hist=load("biomass_full_city_historic_sensitivity_274.json")
    sb=defaultdict(dict)
    for x in stock["geographic_20km_blocks"]:
        sb[x["anchor"],x["target_year"]][(x["east_block"],x["north_block"])]=x
    sr={(x["anchor"],x["target_year"]):x for x in stock["annual"]}
    hr={(x["anchor"],x["target_year"]):x for x in hist["annual"]}
    rows=[]
    for r in base["rows"]:
        anchor,y=r["anchor"],r["target_year"]
        v0=r["scenarios"]["central"]["V0_no_later_harvest_cells_only_tTS_assumed"]
        total={k:0. for k in (*METHODS,"V3_80")}
        n=fallback=0
        for (bx,by),current in sb[anchor,y].items():
            last=int(current["registered_cut_between"])
            if not last:continue
            for cut in range(y+1,anchor+1):
                later=sb[anchor,cut][bx,by]
                delta=last-int(later["registered_cut_between"]);last=int(later["registered_cut_between"])
                require(delta>=0,"Nonmonotonic event allocation")
                if not delta:continue
                n+=delta
                src=sr[anchor,cut]
                den=later["no_registered_intervening_cut"];s=later["raw_anchor_density_sum_no_registered_intervening_cut"]
                avg=s/den if den>=MIN_CONTROLS and s>0 else src["raw_anchor_density_sum_no_registered_intervening_cut"]/src["no_registered_intervening_cut"]
                h=hr[anchor,cut]["scenarios"]["central"]
                ratio=(h["model_raw_source_density_sum_lower"]+h["model_raw_source_density_sum_upper"])/2/src["raw_anchor_density_sum_no_registered_intervening_cut"]
                z=delta*avg*ratio*CELL_HA
                fixed=(max(1.,80-(cut-y))/80)**POWER
                total["V3_80"]+=z*fixed
                q=factors.get((cut,bx*1000+by,y))
                # Declared minimum reliability for transferring a block mean (not cell exclusion).
                good=q is not None and q["n"]>=30
                if not good:fallback+=delta
                for k in METHODS:total[k]+=z*(q[k]/q["n"] if good else fixed)
            require(last==0,"Event allocation did not close")
        require(n==r["later_registered_harvest_cells_for_target"],"V3 cut cohort differs from #293")
        rows.append({"anchor":anchor,"target_year":y,"cut_cells":n,"borrowed_block_year_factor_cells":n-fallback,
            "fallback_80_cells":fallback,"V0_tTS_assumed":v0,
            "cut_component_tTS_assumed":total,"overall_scenario_tTS_assumed":{k:v0+v for k,v in total.items()}})
    # Reproduce original central V3_80 independently; this is a code check, not accuracy.
    from audit_felling_age_294 import compute as compute294
    expected={(x["anchor"],x["target_year"]):x["scenarios"]["central"]["V3_felling_age_sensitivity"]["80"]["overall_scenario_tTS"] for x in compute294()["rows"]}
    for x in rows:require(math.isclose(x["overall_scenario_tTS_assumed"]["V3_80"],expected[x["anchor"],x["target_year"]],rel_tol=1e-10,abs_tol=1e-6),"Original V3_80 baseline differs")
    return rows

def run(args):
    p=json.loads(args.source353.read_text())
    old=json.loads(args.source356.read_text())
    require(old["status"]=="SOURCE_VERIFIED_AGE_ANCHOR_SWITCH_VOLUME_HEIGHT_DIAGNOSTIC_356_NOT_FIELD_ACCURACY","PR356 missing")
    qa=p["native_source_product_crs_resolution_sha256"]
    keys=("age2000","age2005","age2010","vol2000","vol2005","vol2010","height2000")
    annual={y:{s:Counter() for s in METHODS} for y in range(2003,2019)}
    events=Counter();flagged=Counter()
    control=defaultdict(lambda:defaultdict(Counter));blocks=defaultdict(lambda:defaultdict(Counter))
    factor=defaultdict(Counter)
    with ExitStack() as st:
        ev=st.enter_context(rasterio.open(args.timeline))
        require(matches_expected_crs(ev.crs,3006) and ev.count==4 and all(abs(abs(x)-25)<.01 for x in ev.res)
                and ev.tags().get("YEAR_ZERO")=="2003" and ev.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)","Timeline CRS")
        views={}
        for k in keys:
            f=args.sources/qa[k]["original_source_name"]
            require(sha(f)==qa[k]["sha256"],"PR353 hash mismatch "+k)
            ds=st.enter_context(rasterio.open(f))
            require(matches_expected_crs(ds.crs,3021) and ds.count==1 and ds.nodata==-9999 and all(abs(abs(x)-25)<.05 for x in ds.res)
                    and ds.scales[0]==1 and ds.offsets[0]==0,"Native raster metadata "+k)
            views[k]=st.enter_context(WarpedVRT(ds,crs=ev.crs,transform=ev.transform,width=ev.width,height=ev.height,
                resampling=Resampling.nearest,src_nodata=ds.nodata,nodata=-9999,dtype="float32"))
        for _,w in ev.block_windows(1):
            inside=ev.read(3,window=w)!=0
            if not inside.any():continue
            bits=ev.read(1,window=w).astype("uint32");unknown=ev.read(2,window=w)!=0;years=first_event(bits)
            v={k:arr(ds,w) for k,ds in views.items()}
            a=[v["age"+str(y)] for y in AGES];vol=[v["vol"+str(y)] for y in AGES];h=v["height2000"]
            rr,cc=np.indices(bits.shape)
            codes=np.floor((ev.transform.c+(w.col_off+cc+.5)*25)/20000).astype("int32")*1000+np.floor((ev.transform.f-(w.row_off+rr+.5)*25)/20000).astype("int32")
            # Product holdout at 2010: only 2000/2005 ages and pre-2010 volumes
            # used as predictors. 2010 age solely as comparison outcome.
            m=inside&~unknown&(years>2010)&validage(a[0])&validage(a[1])&validage(a[2])&(a[2]>4)
            if m.any():
                for y in (2006,2008,2010):
                    c=candidates([x[m] for x in a],bits[m],y)
                    vv=[np.where(anchor<y,x[m],np.nan) for anchor,x in zip(AGES,vol)]
                    e,_=models(c,vv,h[m],y)
                    ref=a[2][m]-(2010-y)
                    errs(control[y],e,ref)
                    for b in np.unique(codes[m]):
                        sel=codes[m]==b
                        errs(blocks[y,int(b)],{k:x[sel] for k,x in e.items()},ref[sel])
            for y in annual:
                event=inside&(years==y);events[y]+=int(event.sum())
                m=event&~unknown
                if not m.any():continue
                c=candidates([x[m] for x in a],bits[m],y)
                vv=[np.where(anchor<y,x[m],np.nan) for anchor,x in zip(AGES,vol)]
                e,flag=models(c,vv,h[m],y)
                ok=np.isfinite(e["B"])
                require(all(np.array_equal(np.isfinite(x),ok) for x in e.values()),"Methods have different supports")
                flagged[y]+=int((flag&ok).sum())
                for k,x in e.items():add_stats(annual[y][k],x[ok])
                bcodes=codes[m][ok]
                for b in np.unique(bcodes):
                    sel=bcodes==b;n=int(sel.sum())
                    for target in range(2003,y):
                        q=factor[y,int(b),target];q["n"]+=n
                        for k,x in e.items():
                            age=x[ok][sel];q[k]+=float(np.power(np.maximum(1.,age-(y-target))/age,POWER).sum())
    rows=[]
    for y in annual:
        own={k:summarise(v) for k,v in annual[y].items()}
        prior=next(x for x in old["annual"] if x["year"]==y)
        require(events[y]==prior["registered_cells"],"PR356 event population changed")
        for k in ("B","E"):
            x=prior["own"][k];z=own[k]
            require(x["cells"]==z["cells"] and (not x["cells"] or abs(x["mean_modelled_age_years"]-z["mean_modelled_age_years"])<1e-6),"PR356 age baseline changed")
        rows.append({"year":y,"registered_cells":events[y],"discordance_flag_cells":flagged[y],"same_support":own})
    require(sum(events.values())==old["registered_cells"],"Total registration closure")
    for y,q in control.items():
        require(q["B"]["n"]>0 and all(sum(v[k]["n"] for (yr,b),v in blocks.items() if yr==y)==q[k]["n"] for k in METHODS),"Control block closure")
    biomass=v3_transfer(factor)
    margins=[]
    for x in biomass:
        o=x["overall_scenario_tTS_assumed"];c=x["cut_component_tTS_assumed"]
        margins.append({"anchor":x["anchor"],"target_year":x["target_year"],
             "F_vs_E_total_fraction":abs(o["F"]-o["E"])/o["E"] if o["E"] else None,
             "F_vs_E_cut_fraction":abs(c["F"]-c["E"])/c["E"] if c["E"] else None})
    out={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,"source_crs":"EPSG:3021",
        "source_hashes":{k:qa[k]["sha256"] for k in keys},"full_grid_warp":True,"registered_cells":sum(events.values()),
        "annual":rows,"control_2010_product_reference":{str(k):finish_err(v) for k,v in control.items()},
        "control_blocks":[{"pseudo_year":y,"block":b,"methods":finish_err(v)} for (y,b),v in sorted(blocks.items())],
        "central_existing_V3_transfer_scenarios":biomass,"marginal_sensitivity":margins,
        "pragmatic_total_threshold":.02,"pragmatic_cut_threshold":.05,
        "F_policy":{"recency_scale_years":10,"2005_base_multiplier":.5,"age_disagreement_gt":15,"volume_ratio_lt":.8,
          "earlier_age_ge":65,"height2000_raw_ge":10,"near_cut_lag_years_le":2,"near_penalty":.25,"other_penalty":.5},
        "weights_field_calibrated":False,"field_accuracy_verified":False,"control_2010_product_is_field_truth":False,
        "control_is_confirmed_undisturbed":False,"V3_transfer_is_exact_NMD_cell_match":False,"transfer_minimum_age_cells_per_block_year":30,
        "V3_transfer_fallback_age":80,"V2_V3_changed":False,"physical_V4_authorized":False}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_357",out["registered_cells"],"control",control[2006]["B"]["n"],"V3 rows",len(biomass))

def synthetic():
    c=np.array([[100.,100.,np.nan],[40.,40.,40.],[np.nan,np.nan,np.nan]])
    v=[np.array([150.,150.,np.nan]),np.array([70.,150.,70.]),np.full(3,np.nan)]
    e,flag=models(c,v,np.array([15.,15.,np.nan]),2006)
    assert flag.tolist()==[True,False,False] and e["F"][0]>e["F"][1]>40 and e["F"][2]==40
    assert all(np.isfinite(x).all() for x in e.values())
    # If new source is ineligible it cannot be selected, even if volume is present.
    c=candidates([np.array([90.]),np.array([40.]),np.array([5.])],np.array([0],dtype=np.uint32),2006)
    assert np.isnan(c[2,0])
    print("PASS_SYNTHETIC_357")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--synthetic",action="store_true")
    for k in ("sources","timeline","source353","source356","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args();synthetic()
    if not a.synthetic:run(a)
