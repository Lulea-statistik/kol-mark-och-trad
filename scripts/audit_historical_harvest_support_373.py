#!/usr/bin/env python3
"""PR373: historical harvest support; no physical stock or new V4.
Aggregate from verified PR358 first-event records; exact annual overlay in CI.
"""
import argparse,json
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/"docs/data"
AREA=.0625
CLASSES=("strict_forest","other_tree_cover","temporary_treeless","other_land","mixed","water_majority","unknown")
YEARS=(2000,2005,2010)
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def require(ok,msg):
    if not ok: raise ValueError(msg)
def dump(p,j):
    Path(p).parent.mkdir(parents=True,exist_ok=True)
    Path(p).write_text(json.dumps(j,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def aggregate():
    src=load(D/"historic_forest_population_358.json")
    event=load(D/"avverkning_rutnatsanalys_2003_2018.json")
    require(src["status"]=="REAL_HISTORIC_FOREST_SUPPORT_AND_VOLUME_BIOMASS_PRODUCT_SENSITIVITY_358_NOT_FIELD_STOCK" and src["full_grid_warp"],"PR358 lineage")
    require(src["analysis_crs"]==event["crs"]=="EPSG:3006" and src["cell_size_m"]==event["cell_size_m"]==25,"grid")
    q={k:Counter() for k in CLASSES}
    for r in src["first_harvest_by_NMD2018_class"]:
        k=r["class"];d=q[k]
        d["registered"]+=r["cells"];d["undated_overlap"]+=r["undated_overlap"]
        d["pre_event_evidence"]+=r.get("pre_event_evidence_cells",0)
        d["pre_event_raw_volume_sum"]+=r.get("pre_event_volume_raw_sum",0)
        for y in YEARS:d["source_"+str(y)]+=r.get("source_"+str(y),0)
    rows=[]
    for k,d in q.items():
        n=d["registered"]-d["undated_overlap"];e=d["pre_event_evidence"]
        require(0<=e<=n and sum(d["source_"+str(y)] for y in YEARS)==e,"evidence closure")
        rows.append({"class":k,"dated_unique_cells":n,"dated_unique_ha":n*AREA,"undated_overlap_cells":d["undated_overlap"],"pre_event_evidence_cells":e,"pre_event_evidence_ha":e*AREA,"pre_event_raw_volume_area_sum":d["pre_event_raw_volume_sum"]*AREA,"source_counts":{str(y):d["source_"+str(y)] for y in YEARS}})
    total=sum(r["dated_unique_cells"] for r in rows)
    require(total+sum(r["undated_overlap_cells"] for r in rows)==event["cells_with_recorded_harvest"],"PR350 union closure")
    sc=[]
    for name in ("S0","S1","S2"):
        base=rows[:1] if name=="S0" else rows[:3]
        extra=rows[3:5] if name=="S2" else []
        n=sum(r["dated_unique_cells"] for r in base)+sum(r["pre_event_evidence_cells"] for r in extra)
        e=sum(r["pre_event_evidence_cells"] for r in base+extra)
        require(0<=e<=n<=total,"scenario closure")
        sc.append({"scenario":name,"covered_cells":n,"covered_ha":n*AREA,"covered_pct":100*n/total,"pre_event_evidence_cells":e,"pre_event_evidence_ha":e*AREA,"pre_event_evidence_pct_of_all_events":100*e/total,"included_without_pre_event_evidence_ha":(n-e)*AREA,"outside_scenario_ha":(total-n)*AREA})
    return {"status":"VERIFIED_PRIOR_FIRST_EVENT_SUPPORT_373_NOT_TARGET_YEAR_STOCK","analysis_crs":"EPSG:3006","cell_size_m":25,"event_period":[2003,2018],"event_unit":"unique cells, first registered event, undated overlap excluded","whole_dated_unique_cells":total,"whole_dated_unique_ha":total*AREA,"classes":rows,"scenarios":sc,"pre_event_evidence_is_not_pre_target_evidence":True,"same_exact_interval_as_PR372":False,"physical_stock_verified":False,"V2_V3_changed":False}
def mask_years(start,end):
    return sum(1<<(y-2003) for y in range(max(start,2003),min(end,2018)+1))
def evidence(a,v):
    import numpy as np
    return np.isfinite(a)&(a>0)&(a<300)&np.isfinite(v)&(v>0)
def target_support(bits,age,vol,target):
    """Newest strictly earlier nominal vintage with positive modeled age/volume and
    no registered cut after its nominal year through target inclusive. Same-year
    raster excluded; before 2003 missing event history is explicitly unresolved."""
    import numpy as np
    selected=np.zeros(bits.shape,dtype=np.int16)
    for y in YEARS:
        if y>=target:continue
        ok=evidence(age[y],vol[y]) & ((bits & np.uint32(mask_years(y,target)))==0)
        selected[ok]=y
    return selected
def synthetic():
    import numpy as np
    bits=np.array([0,1,1<<3,1<<7,1<<15],dtype="uint32")
    age={y:np.full(5,50.) for y in YEARS};vol={y:np.full(5,100.) for y in YEARS}
    assert target_support(bits,age,vol,2003).tolist()==[2000,0,2000,2000,2000]
    assert target_support(bits,age,vol,2010).tolist()==[2005,2005,0,0,2005]
    print("PASS_SYNTHETIC_373")
def raster(a):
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
        for y in (2015,2018):
            f=a.biomass/f"lulea_biomass_{y}_source_crs_clip.tif"
            require(sha(f)==qa["years"][str(y)]["sha256"]==prior["biomass_hashes"][str(y)],"biomass hash")
            ds=st.enter_context(rasterio.open(f));require(matches_expected_crs(ds.crs,3006) and ds.count==1 and ds.nodata==-9999 and all(abs(abs(x)-{2015:12.5,2018:10}[y])<.05 for x in ds.res),"biomass raster")
            rs["bio"+str(y)]=warp(ds,Resampling.average)
        for _,w in ev.block_windows(1):
            inside=ev.read(3,window=w)!=0
            if not inside.any():continue
            bits=ev.read(1,window=w).astype("uint32");unknown=ev.read(2,window=w)!=0
            require(not ((bits[inside]>>np.uint32(16))!=0).any(),"event bits")
            cat=categories(fv.read(window=w),wv.read(window=w));fe=first_event(bits)
            vals={k:arr(ds,w) for k,ds in rs.items()}
            age={y:vals["age"+str(y)] for y in YEARS};vol={y:vals["vol"+str(y)] for y in YEARS}
            selected={y:target_support(bits,age,vol,y) for y in range(2003,2019)}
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
    require(dict(land)==prior["NMD2018_class_counts"],"PR358 class closure")
    first_ref={(r["year"],r["class"]):r["cells"] for r in prior["first_harvest_by_NMD2018_class"]}
    require(all(n==first_ref.get(k,0) for k,n in first.items()),"PR358 first-event closure")
    rows=[]
    for anchor,y in windows:
        old=next(r for r in ref["annual"] if r["anchor"]==anchor and r["year"]==y)
        n=sum(counts[anchor,y,k]["dated_cells"] for k in CLASSES)
        require(n==old["whole_dated_cells"] and counts[anchor,y,"strict_forest"]["anchor_valid_cells"]==old["in_model_dated_cells"],"PR372 same-window closure")
        scenarios=[]
        for name in ("S0","S1","S2"):
            q=sc[anchor,y,name];c=q["covered_cells"]
            require(0<=q["pre_target_evidence_cells"]<=c<=n and q["anchor_valid_cells"]<=c,"scenario bounds")
            scenarios.append({"scenario":name,**dict(q),"covered_ha":c*AREA,"covered_pct":100*c/n if n else None,"outside_ha":(n-c)*AREA})
        require(scenarios[0]["covered_cells"]<=scenarios[1]["covered_cells"]<=scenarios[2]["covered_cells"],"nested masks")
        rows.append({"anchor":anchor,"target_year":y,"whole_dated_cells":n,"whole_dated_ha":n*AREA,"scenarios":scenarios,"classes":[{"class":k,**dict(counts[anchor,y,k])} for k in CLASSES]})
    dump(a.output,{"status":"REAL_SAME_WINDOW_HISTORICAL_HARVEST_SUPPORT_373_NOT_STOCK","analysis_crs":"EPSG:3006","cell_size_m":25,"full_grid_warp":True,"PR358_class_and_first_event_closure":True,"PR372_window_closure":True,"source_epoch_rule":"strictly earlier nominal vintage; positive modeled age and volume, no registered event from vintage through target; 2000-2002 unknown","same_year_vintage_excluded":True,"physical_stock_verified":False,"V2_V3_changed":False,"annual":rows})
    print("PASS_REAL_373",[(r["anchor"],r["target_year"],r["scenarios"][2]["covered_pct"]) for r in rows if r["target_year"]==2003])
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--check-aggregate",action="store_true");p.add_argument("--write-aggregate",action="store_true");p.add_argument("--synthetic",action="store_true");p.add_argument("--raster",action="store_true")
    for k in ("timeline","nmd","sources","biomass","biomassqa","workdir","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.synthetic:synthetic()
    if a.check_aggregate:require(load(D/"historical_harvest_support_373.json")==aggregate(),"aggregate mismatch");print("PASS_AGGREGATE_373")
    if a.write_aggregate:dump(D/"historical_harvest_support_373.json",aggregate())
    if a.raster:raster(a)
