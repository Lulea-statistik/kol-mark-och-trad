#!/usr/bin/env python3
"""Separate experimental V4; no measured biomass or estimate of removed wood."""
from audit_historical_harvest_support_373 import D,AREA,CLASSES,YEARS,load,dump,require,mask_years,target_support
from collections import Counter,defaultdict
from pathlib import Path
import argparse,math

def add_metrics(q,p,r):
    import numpy as np
    p=p.astype("float64");r=r.astype("float64");d=p-r
    q["n"]+=len(d);q["ref"]+=float(r.sum());q["pred"]+=float(p.sum())
    q["abs"]+=float(np.abs(d).sum());q["sq"]+=float((d*d).sum())

def metrics(q):
    n=q["n"]; ref=q["ref"]; nmae=100*q["abs"]/ref if ref>0 else None
    cls="E" if n<1000 or nmae is None else ("A" if nmae<=10 else "B" if nmae<=20 else "C" if nmae<=35 else "D")
    return {"cells":n,"reference_sum_assumed_tTS":ref*AREA,"prediction_sum_assumed_tTS":q["pred"]*AREA,
        "normalized_absolute_difference_pct":nmae,"bias_pct":100*(q["pred"]-ref)/ref if ref else None,
        "rmse_raw":math.sqrt(q["sq"]/n) if n else None,"product_class":cls,"physical_error_class":"E"}

def synthetic():
    import numpy as np
    q=Counter();add_metrics(q,np.full(1000,90.),np.full(1000,100.))
    assert metrics(q)["product_class"]=="A" and metrics(q)["bias_pct"]==-10
    q=Counter();add_metrics(q,np.array([0.,40.]),np.array([10.,30.]))
    assert metrics(q)["normalized_absolute_difference_pct"]==50 and metrics(q)["product_class"]=="E"
    cut=np.array([True,True,True,False]);old=np.array([True,False,False,False]);support=np.array([True,True,False,True])
    extra=cut&support&~old
    assert extra.tolist()==[False,True,False,False] and not (extra&old).any()
    print("PASS_SYNTHETIC_374")
def raster(a):
    import math
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT
    from contextlib import ExitStack
    from audit_historic_forest_population_358 import categories,valid
    from audit_full_city_numeric_anchor_stock_271 import check_coordinate_system
    from join_nmd2018_to_2010_2003_eligibility import make_indicators
    from make_native_nmd_water_indicators_263 import make_water_indicators_263
    from audit_preharvest_age_2003_2018_354 import arr,sha,first_event
    from fetch_and_compare_biomass_native import matches_expected_crs
    prior=load(D/"historic_forest_population_358.json")
    ref=load(D/"published_harvest_audit_372.json")
    original=load(D/"slu_vintage_common_grid_353.json")
    coverage=load(D/"historical_harvest_windows_373.json")
    require(coverage["PR372_window_closure"] and coverage["PR358_class_and_first_event_closure"],"PR373 coverage")
    slopes={}
    for r in prior["2010_volume_biomass_product_heldout_blocks"]:
        b=r["block"]; v=r["heldout_slope"]
        require(math.isfinite(v) and v>0 and (b not in slopes or slopes[b]==v),"Invalid heldout slope")
        slopes[b]=v
    mass=defaultdict(Counter);diagnostic=defaultdict(Counter)
    qa=load(a.biomassqa)
    require(qa["status"]=="byte_and_raster_checks_passed","biomass QA")
    meta=original["native_source_product_crs_resolution_sha256"]
    a.workdir.mkdir(parents=True,exist_ok=True)
    counts=defaultdict(Counter);sc=defaultdict(Counter);land=Counter();first=Counter()
    windows=[(anchor,y) for anchor in (2015,2018) for y in range(2003,anchor+1)]
    with ExitStack() as st:
        ev=st.enter_context(rasterio.open(a.timeline));nmd=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(ev,25,"Harvest");check_coordinate_system(nmd,10,"NMD")
        require(ev.count==4 and ev.tags().get("YEAR_ZERO")=="2003" and ev.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)","Timeline metadata")
        ip=a.workdir/"native.tif";wp=a.workdir/"water.tif"
        make_indicators(nmd,ip,ev.bounds)
        indicator=st.enter_context(rasterio.open(ip))
        make_water_indicators_263(nmd,indicator,wp)
        water=st.enter_context(rasterio.open(wp))
        def warp(ds,mode,indicator=False):
            kw={} if indicator else {"src_nodata":ds.nodata,"nodata":-9999}
            return st.enter_context(WarpedVRT(ds,crs=ev.crs,transform=ev.transform,width=ev.width,height=ev.height,resampling=mode,dtype="float32",**kw))
        fv=warp(indicator,Resampling.average,True);wv=warp(water,Resampling.average,True)
        rs={}
        for prefix in ("age","vol"):
            for y in YEARS:
                k=prefix+str(y);f=a.sources/meta[k]["original_source_name"]
                require(sha(f)==meta[k]["sha256"],"source hash "+k)
                ds=st.enter_context(rasterio.open(f));require(matches_expected_crs(ds.crs,3021) and ds.count==1 and ds.nodata==-9999 and all(abs(abs(x)-25)<.05 for x in ds.res) and ds.scales[0]==1 and ds.offsets[0]==0,"source raster "+k)
                rs[k]=warp(ds,Resampling.nearest)
        for y in (2010,2015,2018):
            f=a.biomass/f"lulea_biomass_{y}_source_crs_clip.tif"
            require(sha(f)==qa["years"][str(y)]["sha256"]==prior["biomass_hashes"][str(y)],"biomass hash")
            ds=st.enter_context(rasterio.open(f));require(matches_expected_crs(ds.crs,3021 if y==2010 else 3006) and ds.count==1 and ds.nodata==-9999 and ds.scales[0]==1 and ds.offsets[0]==0 and all(abs(abs(x)-{2010:25,2015:12.5,2018:10}[y])<.05 for x in ds.res),"biomass raster")
            rs["bio"+str(y)]=warp(ds,Resampling.nearest if y==2010 else Resampling.average)
        for _,w in ev.block_windows(1):
            inside=ev.read(3,window=w)!=0
            if not inside.any():continue
            bits=ev.read(1,window=w).astype("uint32");unknown=ev.read(2,window=w)!=0
            require(not ((bits[inside]>>np.uint32(16))!=0).any(),"event bits")
            cat=categories(fv.read(window=w),wv.read(window=w));fe=first_event(bits)
            vals={k:arr(ds,w) for k,ds in rs.items()}
            age={y:vals["age"+str(y)] for y in YEARS};vol={y:vals["vol"+str(y)] for y in YEARS}
            selected={y:target_support(bits,age,vol,y) for y in range(2003,2019)}
            rr,cc=np.indices(bits.shape)
            codes=np.floor((ev.transform.c+(w.col_off+cc+.5)*25)/20000).astype("int32")*1000+np.floor((ev.transform.f-(w.row_off+rr+.5)*25)/20000).astype("int32")
            slope=np.zeros(bits.shape,dtype="float64")
            for b in np.unique(codes[inside]):
                slope[codes==b]=slopes.get(int(b),0.)
            predictions={}
            for y in range(2003,2019):
                pred=np.zeros(bits.shape,dtype="float64")
                for v in YEARS:
                    hit=(selected[y]==v)&(slope>0)
                    pred[hit]=vol[v][hit].astype("float64")*slope[hit]
                predictions[y]=pred
            for y in (2010,2015,2018):
                cohort=(bits&np.uint32(mask_years(y+1,2018)))!=0 if y<2018 else bits==0
                hit=inside&~unknown&cohort&(selected[y]>0)&(slope>0)&valid(vals["bio"+str(y)])&(cat<=4)
                for b in np.unique(codes[hit]):
                    for i,k in enumerate(CLASSES[:5]):
                        m=hit&(codes==b)&(cat==i)
                        if m.any():
                            add_metrics(diagnostic[y,int(b),k],predictions[y][m],vals["bio"+str(y)][m])
            for i,k in enumerate(CLASSES):
                m=inside&(cat==i);land[k]+=int(m.sum())
                for y in range(2003,2019):first[y,k]+=int((m&(fe==y)).sum())
            for anchor,y in windows:
                cut=inside&~unknown&((bits&np.uint32(mask_years(y+1,anchor)))!=0)
                supp=selected[y]>0;av=valid(vals["bio"+str(anchor)])
                for i,k in enumerate(CLASSES):
                    hit=cut&(cat==i);q=counts[anchor,y,k]
                    q["dated_cells"]+=int(hit.sum());q["anchor_valid_cells"]+=int((hit&av).sum());q["strictly_pre_target_evidence_cells"]+=int((hit&supp).sum())
                    for v in YEARS:q["source_"+str(v)]+=int((hit&(selected[y]==v)).sum())
                base=cut&(cat<=2)
                for name,m in (("S0",cut&(cat==0)),("S1",base),("S2",base|(cut&(cat>=3)&(cat<=4)&supp))):
                    q=sc[anchor,y,name];q["covered_cells"]+=int(m.sum());q["anchor_valid_cells"]+=int((m&av).sum());q["pre_target_evidence_cells"]+=int((m&supp).sum())
                    q["prior_registered_event_cells"]+=int((m&((bits&np.uint32(mask_years(2003,y)))!=0)).sum())
                    legacy=cut&(cat==0)&av
                    p=predictions[y]
                    usable=m&supp&(slope>0)
                    extra=usable&~legacy
                    same=usable&legacy
                    z=mass[anchor,y,name]
                    z["legacy_cells"]+=int(legacy.sum())
                    z["extra_geometric_cells"]+=int((m&~legacy).sum())
                    z["extra_supported_cells"]+=int(extra.sum())
                    z["legacy_supported_cells"]+=int(same.sum())
                    z["extra_proxy_tTS_assumed"]+=float(p[extra].sum(dtype="float64"))*AREA
                    z["legacy_supported_proxy_tTS_assumed"]+=float(p[same].sum(dtype="float64"))*AREA
                    for v in YEARS:
                        z["extra_source_"+str(v)]+=int((extra&(selected[y]==v)).sum())
    require(dict(land)==prior["NMD2018_class_counts"],"PR358 class closure")
    first_ref={(r["year"],r["class"]):r["cells"] for r in prior["first_harvest_by_NMD2018_class"]}
    require(all(n==first_ref.get(k,0) for k,n in first.items()),"PR358 first-event closure")
    rows=[]
    for anchor,y in windows:
        old=next(r for r in ref["annual"] if r["anchor"]==anchor and r["year"]==y)
        n=sum(counts[anchor,y,k]["dated_cells"] for k in CLASSES)
        require(n==old["whole_dated_cells"] and counts[anchor,y,"strict_forest"]["anchor_valid_cells"]==old["in_model_dated_cells"],"PR372 same-window closure")
        scenarios=[]
        c373=next(r for r in coverage["annual"] if r["anchor"]==anchor and r["target_year"]==y)
        for name in ("S0","S1","S2"):
            q=sc[anchor,y,name];c=q["covered_cells"]
            require(0<=q["pre_target_evidence_cells"]<=c<=n and q["anchor_valid_cells"]<=c,"scenario bounds")
            r373=next(r for r in c373["scenarios"] if r["scenario"]==name)
            require(all(q[k]==r373[src] for k,src in (("covered_cells","covered_cells"),("anchor_valid_cells","anchor_valid_cells"),("pre_target_evidence_cells","pre_target_evidence_cells"),("prior_registered_event_cells","prior_registered_event_cells"))),"PR373 exact scenario counts")
            z=mass[anchor,y,name]
            require(z["legacy_cells"]==old["in_model_dated_cells"] and z["extra_geometric_cells"]+z["legacy_cells"]==c,"V3 cohort disjoint closure")
            require(z["extra_supported_cells"]<=z["extra_geometric_cells"] and z["legacy_supported_cells"]<=z["legacy_cells"] and sum(z["extra_source_"+str(v)] for v in YEARS)==z["extra_supported_cells"],"supported population closure")
            v3=old["V3_80_chart_tTS_assumed"];v2=old["V2_tTS_assumed"];v0=old["V0_tTS_assumed"]
            hybrid=v3+z["extra_proxy_tTS_assumed"]
            replacement=v0+z["legacy_supported_proxy_tTS_assumed"]+z["extra_proxy_tTS_assumed"]
            scenarios.append({"scenario":name,**dict(q),**dict(z),"covered_ha":c*AREA,"covered_pct":100*c/n if n else None,
                "V0_tTS_assumed":v0,"V2_tTS_assumed":v2,"V3_80_tTS_assumed":v3,
                "V4_hybrid_tTS_assumed":hybrid,"V4_minus_V3_tTS_assumed":hybrid-v3,
                "V4_minus_V3_pct":100*(hybrid-v3)/v3 if v3 else None,
                "V4_minus_V2_tTS_assumed":hybrid-v2,"V4_minus_V2_pct":100*(hybrid-v2)/v2 if v2 else None,
                "V4_replacement_supported_only_tTS_assumed":replacement,
                "hybrid_unresolved_geometric_cells":z["extra_geometric_cells"]-z["extra_supported_cells"],
                "replacement_unresolved_geometric_cells":c-z["extra_supported_cells"]-z["legacy_supported_cells"]})
        require(scenarios[0]["covered_cells"]<=scenarios[1]["covered_cells"]<=scenarios[2]["covered_cells"],"nested masks")
        rows.append({"anchor":anchor,"target_year":y,"whole_dated_cells":n,"whole_dated_ha":n*AREA,"scenarios":scenarios,"classes":[{"class":k,**dict(counts[anchor,y,k])} for k in CLASSES]})
    val=[]
    for (y,b,k),q in sorted(diagnostic.items()):
        val.append({"reference_year":y,"block":b,"class":k,**metrics(q)})
    summaries=[]
    for y in (2010,2015,2018):
        for name,cc in (("S0",CLASSES[:1]),("S1",CLASSES[:3]),("S2",CLASSES[:5])):
            group=Counter()
            for (yr,b,k),q in diagnostic.items():
                if yr==y and k in cc:group.update(q)
            summaries.append({"reference_year":y,"scenario":name,"cohort":"future registered harvest" if y<2018 else "no recorded event 2003-2018 (separate control)",**metrics(group)})
    for r in rows:
        for z in r["scenarios"]:
            q=next((x for x in summaries if x["reference_year"]==r["target_year"] and x["scenario"]==z["scenario"]),None)
            z["product_diagnostic_class"]=q["product_class"] if q and r["anchor"]==2018 and r["target_year"]<2018 else "E"
            z["physical_error_class"]="E"
    dump(a.output,{"status":"REAL_V4_EXPANDED_HARVEST_PRODUCT_SENSITIVITY_374_NOT_FIELD_STOCK",
        "analysis_crs":"EPSG:3006","cell_size_m":25,"full_grid_warp":True,"PR358_class_and_first_event_closure":True,"PR372_window_closure":True,"PR373_scenario_closure":True,
        "V2_V3_changed":False,"physical_stock_verified":False,"physical_V4_authorized":False,
        "model":"V3 plus disjoint supported cells, latest strictly earlier nominal age/volume and no registered event through target, 2010 product-scale slope excluding the same 20 km block. Carry-forward of volume, no growth or felled mass modeled. Replacement variant uses V0 plus supported cut cells only.",
        "units":"assumed t TS based on raw biomass product density; not physically certified",
        "quality":"A <=10%, B <=20%, C <=35%, D >35% normalized absolute product difference; E insufficient comparable reference. All field-error classes E. Not confidence intervals. 2018 control is not equivalent to cut-cell validation.",
        "annual":rows,"validation_summary":summaries,"validation_by_block":val})
    print("PASS_REAL_V4_374",len(rows),len(val))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--synthetic",action="store_true")
    for k in ("timeline","nmd","sources","biomass","biomassqa","workdir","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    synthetic()
    if not a.synthetic:raster(a)
