#!/usr/bin/env python3
"""PR375: age-dependent forward volume sensitivity on exactly PR374's added cells.
Regional gross increment is a scenario, not local net biomass growth or field error.
"""
from audit_historical_harvest_support_373 import D,AREA,CLASSES,YEARS,load,dump,require,mask_years,target_support
from audit_v4_harvest_sensitivity_374 import add_metrics,metrics
from collections import Counter,defaultdict
from pathlib import Path
import argparse,math

METHODS=("V40","V41_age_half","V41_age_full","V41_constant_half")
AGE_KEYS=("0_20","21_40","41_60","61_80","81_100","101_120","121_plus")
def increment(age,profile):
    import numpy as np
    # Nominal integer age classes, never extrapolate from a negative age.
    return np.asarray(profile,dtype="float64")[np.searchsorted([21,41,61,81,101,121],np.floor(age),side="right")]

def forecast_arrays(age,vol,selected,slope,inside,profile,average):
    import numpy as np
    base={y:np.zeros(slope.shape,dtype="float64") for y in range(2003,2019)}
    age_delta={y:np.zeros(slope.shape,dtype="float64") for y in base}
    constant_delta={y:np.zeros(slope.shape,dtype="float64") for y in base}
    for v in YEARS:
        eligible=inside&(slope>0)&np.isfinite(age[v])&(age[v]>0)&(age[v]<300)&np.isfinite(vol[v])&(vol[v]>0)
        av=age[v][eligible].astype("float64")
        sv=slope[eligible]
        vv=vol[v][eligible].astype("float64")
        cum=np.zeros(av.shape,dtype="float64")
        for y in range(v+1,2019):
            cum+=increment(av+y-v-1,profile)
            if y not in base:continue
            local=selected[y][eligible]==v
            hit=eligible.copy();hit[eligible]=local
            base[y][hit]=vv[local]*sv[local]
            age_delta[y][hit]=cum[local]*sv[local]
            constant_delta[y][hit]=(y-v)*average*sv[local]
    return base,age_delta,constant_delta

def choices(base,age,constant):
    return {"V40":base,"V41_age_half":base+.5*age,"V41_age_full":base+age,"V41_constant_half":base+.5*constant}

def synthetic():
    import numpy as np
    profile=[.8,3.8,3.7,3.5,3.2,3.3,2.6]
    assert np.allclose(increment(np.array([20,21,40,41,60,61,80,81,100,101,120,121]),profile),[.8,3.8,3.8,3.7,3.7,3.5,3.5,3.2,3.2,3.3,3.3,2.6])
    age={v:np.array([19.,60.,50.]) for v in YEARS};vol={v:np.array([100.,200.,100.]) for v in YEARS}
    bits=np.array([0,0,1],dtype="uint32");sel={y:target_support(bits,age,vol,y) for y in range(2003,2019)}
    b,d,c=forecast_arrays(age,vol,sel,np.array([.7,.7,.7]),np.ones(3,bool),profile,3.)
    # 19, 20, 21-year classes across 2000 to 2003. Year-of-cut invalidates third cell.
    assert np.allclose(b[2003],[70,140,0])
    assert np.allclose(d[2003],[.7*(.8+.8+3.8),.7*(3.7+3.5+3.5),0])
    assert np.allclose(c[2003],[6.3,6.3,0])
    assert np.allclose(choices(b[2003],d[2003],c[2003])["V41_age_half"],b[2003]+.5*d[2003])
    print("PASS_SYNTHETIC_375")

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
    previous=load(D/"v4_harvest_sensitivity_374.json")
    require(previous["status"]=="REAL_V4_EXPANDED_HARVEST_PRODUCT_SENSITIVITY_374_NOT_FIELD_STOCK" and previous["PR373_scenario_closure"],"PR374 baseline missing")
    official=load(D/"biomass_official_norrbotten_age_increment_339.json")
    require(official["status"]=="PINNED_OFFICIAL_SLU_PXWEB_NORRBOTTEN_AGE_VOLUME_INCREMENT_339_SHAPE_REFERENCE_NOT_BIOMASS" and official["unit"]=="m3sk/ha/year" and official["geography"]=="Norrbottens län","official profile")
    prof=official["profiles"]["2010"]
    require(prof["growth_year_start"]==2006 and prof["growth_year_end"]==2014,"profile period")
    profile=[prof[k] for k in AGE_KEYS];average=prof["all"]
    require(all(math.isfinite(x) and x>0 for x in profile+[average]),"profile values")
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
            predictions,age_delta,constant_delta=forecast_arrays(age,vol,selected,slope,inside,profile,average)
            for y in (2010,2015,2018):
                cohort=(bits&np.uint32(mask_years(y+1,2018)))!=0 if y<2018 else bits==0
                hit=inside&~unknown&cohort&(selected[y]>0)&(slope>0)&valid(vals["bio"+str(y)])&(cat<=4)
                for b in np.unique(codes[hit]):
                    for i,k in enumerate(CLASSES[:5]):
                        m=hit&(codes==b)&(cat==i)
                        if m.any():
                            for method,p in choices(predictions[y][m],age_delta[y][m],constant_delta[y][m]).items():
                                add_metrics(diagnostic[y,int(b),k,method],p,vals["bio"+str(y)][m])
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
                    z["age_delta_extra_tTS_assumed"]+=float(age_delta[y][extra].sum(dtype="float64"))*AREA
                    z["constant_delta_extra_tTS_assumed"]+=float(constant_delta[y][extra].sum(dtype="float64"))*AREA
                    z["age_delta_legacy_tTS_assumed"]+=float(age_delta[y][same].sum(dtype="float64"))*AREA
                    z["constant_delta_legacy_tTS_assumed"]+=float(constant_delta[y][same].sum(dtype="float64"))*AREA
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
        prevrow=next(r for r in previous["annual"] if r["anchor"]==anchor and r["target_year"]==y)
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
            baseline=next(r for r in prevrow["scenarios"] if r["scenario"]==name)
            for k in ("extra_supported_cells","legacy_supported_cells","legacy_cells","extra_geometric_cells"):
                require(z[k]==baseline[k],"PR374 cell closure "+k)
            for k in ("extra_proxy_tTS_assumed","legacy_supported_proxy_tTS_assumed"):
                require(math.isclose(z[k],baseline[k],rel_tol=0,abs_tol=.001),"PR374 mass closure "+k)
            require(math.isclose(hybrid,baseline["V4_hybrid_tTS_assumed"],rel_tol=0,abs_tol=.001),"PR374 baseline")
            growth=choices(0.,z["age_delta_extra_tTS_assumed"],z["constant_delta_extra_tTS_assumed"])
            totals={k:hybrid+v for k,v in growth.items()}
            replacement_totals={k:replacement+v for k,v in choices(0.,z["age_delta_extra_tTS_assumed"]+z["age_delta_legacy_tTS_assumed"],z["constant_delta_extra_tTS_assumed"]+z["constant_delta_legacy_tTS_assumed"]).items()}
            require(all(totals[k]>=hybrid for k in METHODS) and (n>0 or totals["V41_age_full"]==hybrid),"nonnegative growth/end anchor")
            scenarios.append({"scenario":name,**dict(q),**dict(z),"covered_ha":c*AREA,
                "V2_tTS_assumed":v2,"V3_80_tTS_assumed":v3,"V40_tTS_assumed":hybrid,
                "hybrid_totals_tTS_assumed":totals,"added_growth_tTS_assumed":growth,
                "supported_only_replacement_tTS_assumed":replacement_totals,
                "hybrid_unresolved_geometric_cells":z["extra_geometric_cells"]-z["extra_supported_cells"],
                "physical_error_class":"E"})
        require(scenarios[0]["covered_cells"]<=scenarios[1]["covered_cells"]<=scenarios[2]["covered_cells"],"nested masks")
        rows.append({"anchor":anchor,"target_year":y,"whole_dated_cells":n,"whole_dated_ha":n*AREA,"scenarios":scenarios,"classes":[{"class":k,**dict(counts[anchor,y,k])} for k in CLASSES]})
    val=[]
    oldblocks={(x["reference_year"],x["block"],x["class"]):x for x in previous["validation_by_block"]}
    require({(y,b,k) for y,b,k,m in diagnostic if m=="V40"}==set(oldblocks),"PR374 validation strata closure")
    for (y,b,k,method),q in sorted(diagnostic.items()):
        r=metrics(q)
        old=oldblocks[y,b,k]
        require(r["cells"]==old["cells"] and math.isclose(r["reference_sum_assumed_tTS"],old["reference_sum_assumed_tTS"],rel_tol=0,abs_tol=.001),"PR374 reference closure")
        if method=="V40":
            require(math.isclose(r["prediction_sum_assumed_tTS"],old["prediction_sum_assumed_tTS"],rel_tol=0,abs_tol=.001) and (r["normalized_absolute_difference_pct"]==old["normalized_absolute_difference_pct"] or (r["normalized_absolute_difference_pct"] is not None and old["normalized_absolute_difference_pct"] is not None and math.isclose(r["normalized_absolute_difference_pct"],old["normalized_absolute_difference_pct"],abs_tol=.000001))),"PR374 validation baseline")
        val.append({"reference_year":y,"block":b,"class":k,"method":method,**r})
    summaries=[]
    # Extra = outside strict forest; in the 2018 anchor all strict forest cells are valid.
    # Therefore S1_extra isolates the new term actually changed by V4.1, conditional on reference validity.
    groups=(("S0",CLASSES[:1]),("S1",CLASSES[:3]),("S2",CLASSES[:5]),("S1_extra",CLASSES[1:3]),("S2_extra",CLASSES[1:5]))
    for y in (2010,2015,2018):
        for name,cc in groups:
            for method in METHODS:
                group=Counter();blocks=defaultdict(Counter)
                for (yr,b,k,m),q in diagnostic.items():
                    if yr==y and k in cc and m==method:group.update(q);blocks[b].update(q)
                r=metrics(group)
                block_abs=sum(abs(q["pred"]-q["ref"]) for q in blocks.values())
                wins=eligible=0
                for b,q in blocks.items():
                    old=Counter()
                    for k in cc:old.update(diagnostic.get((y,b,k,"V40"),{}))
                    if q["n"]>=1000 and q["ref"]>0:
                        eligible+=1
                        wins+=int(q["abs"]<old["abs"])
                summaries.append({"reference_year":y,"scenario":name,"method":method,
                    "cohort":"future registered harvest" if y<2018 else "no recorded event 2003-2018 (separate control)",
                    **r,"block_normalized_abs_sum_difference_pct":100*block_abs/group["ref"] if group["ref"] else None,
                    "blocks_min1000":eligible,"blocks_improved_abs_error":wins})
    def summary(y,method):
        return next(x for x in summaries if x["reference_year"]==y and x["scenario"]=="S1_extra" and x["method"]==method)
    decisions=[]
    for method in METHODS[1:]:
        tests=[]
        for y in (2010,2015):
            q=summary(y,method);base=summary(y,"V40")
            require(q["cells"]==base["cells"] and q["cells"]>=1000,"decision support")
            improve=base["normalized_absolute_difference_pct"]-q["normalized_absolute_difference_pct"]
            bias_ok=abs(q["bias_pct"])<=abs(base["bias_pct"])
            block_ok=q["blocks_min1000"]>0 and q["blocks_improved_abs_error"]*2>q["blocks_min1000"]
            tests.append({"year":y,"local_error_improvement_percentage_points":improve,
                          "absolute_bias_not_worse":bias_ok,"majority_blocks_improve":block_ok,
                          "pass":improve>=1 and bias_ok and block_ok})
        decisions.append({"method":method,"tests":tests,"eligible_for_product_further_testing":all(t["pass"] for t in tests)})
    for r in rows:
        for z in r["scenarios"]:
            z["direct_product_diagnostics"]={m:summary(r["target_year"],m)["product_class"] for m in METHODS} if r["anchor"]==2018 and r["target_year"] in (2010,2015) and z["scenario"]=="S1" else None
    dump(a.output,{"status":"REAL_V41_AGE_INCREMENT_SENSITIVITY_375_NOT_FIELD_STOCK",
        "analysis_crs":"EPSG:3006","cell_size_m":25,"full_grid_warp":True,"PR374_baseline_and_validation_closure":True,"PR373_scenario_closure":True,
        "V2_V3_V40_changed":False,"physical_stock_verified":False,"physical_V41_authorized":False,
        "growth_reference":{"source":official["official_source"],"reference_year":2010,"period":[2006,2014],"geography":official["geography"],"age_keys":list(AGE_KEYS),"gross_increment_m3sk_ha_year":profile,"all_age_mean":average},
        "assumptions":["Historic raw volume values treated as if m3sk per ha for sensitivity only; exact physical units and component equivalence not certified.",
           "Apply regional gross volume increment at nominal age plus elapsed years; same fixed 2006-2014 profile for all source and target years, including extrapolation to 2000-2005.",
           "Half and full gross increment are scenarios, not local net growth, not confidence bounds. Constant half mean is comparison control.",
           "V3 legacy stays identical. Add growth only to V4.0 disjoint supported new cut cells; no model for removals or post-cut recovery. 2000-2002 event gap remains.",
           "2010 product-based slopes from PR358 exclude validation block. References not field observations; 2018 distinct control not used in decision."],
        "decision_rule":"S1_extra must improve NMAE by >=1 percentage point without worse absolute aggregate bias and improve majority of >=1000-cell blocks in BOTH 2010 and 2015. Pragmatic product gate, not physical adoption.",
        "decision":decisions,"annual":rows,"validation_summary":summaries,"validation_by_block":val})
    print("PASS_REAL_V41_375",len(rows),decisions)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--synthetic",action="store_true")
    for k in ("timeline","nmd","sources","biomass","biomassqa","workdir","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    synthetic()
    if not a.synthetic:raster(a)
