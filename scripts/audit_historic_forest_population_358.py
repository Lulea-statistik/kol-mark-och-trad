#!/usr/bin/env python3
"""PR358: historical forest-support opportunity cost on the full municipal grid.
SLU model raster evidence is not verified land cover. Volume-to-2010-biomass
transfer is a raw product sensitivity, not physical ton TS or observed growth.
"""
import argparse,json,math
from collections import Counter,defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_full_city_numeric_anchor_stock_271 import FOREST_MIN,KNOWN_MIN,WATER_MAX,check_coordinate_system
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_preharvest_age_2003_2018_354 import first_event,anchor_for,arr,require,sha
from fetch_and_compare_biomass_native import matches_expected_crs

STATUS="REAL_HISTORIC_FOREST_SUPPORT_AND_VOLUME_BIOMASS_PRODUCT_SENSITIVITY_358_NOT_FIELD_STOCK"
YEARS=(2000,2005,2010)
CLASSES=("strict_forest","other_tree_cover","temporary_treeless","other_land","mixed","water_majority","unknown")
def valid(x):return np.isfinite(x)&(x>=0)
def evidence(a,v):return np.isfinite(a)&(a>0)&(a<300)&np.isfinite(v)&(v>0)
def categories(f,w):
    strict=(f[0]>=FOREST_MIN)&(f[3]>=KNOWN_MIN)&(w[0]<=WATER_MAX)&(w[1]<=WATER_MAX)
    out=np.full(f[0].shape,4,dtype=np.int8)
    majority=np.argmax(f[:3],axis=0);m=f[:3].max(axis=0)>=.5
    out[m]=majority[m]+1
    out[(w[0]+w[1])>=.5]=5
    out[f[3]<KNOWN_MIN]=6
    out[strict]=0
    return out

def add_pair(q,v,b):
    if not len(v):return
    q["n"]+=len(v);q["v"]+=float(v.sum());q["b"]+=float(b.sum())
    q["vv"]+=float(np.dot(v,v));q["bb"]+=float(np.dot(b,b));q["vb"]+=float(np.dot(v,b))

def evaluate(q,slope):
    n=q["n"]
    if not n:return {"cells":0,"mean_product_bias_raw":None,"rmse_raw":None,"predicted_raw_density_area_sum":0,"actual_raw_density_area_sum":0}
    return {"cells":int(n),"mean_product_bias_raw":(slope*q["v"]-q["b"])/n,
        "rmse_raw":math.sqrt(max(0,(slope*slope*q["vv"]-2*slope*q["vb"]+q["bb"])/n)),
        "predicted_raw_density_area_sum":slope*q["v"]*.0625,"actual_raw_density_area_sum":q["b"]*.0625}
def record(q,m,age,volume):
    q["cells"]+=int(m.sum())
    v=m&valid(volume);e=m&evidence(age,volume)
    q["valid_volume_cells"]+=int(v.sum())
    q["zero_volume_cells"]+=int((v&(volume==0)).sum())
    q["positive_age_volume_cells"]+=int(e.sum())
    q["raw_volume_density_sum"]+=float(volume[v].sum())
    q["evidence_raw_volume_density_sum"]+=float(volume[e].sum())
def finish(q):
    return dict(q)|{"area_ha":q["cells"]*.0625,
        "valid_volume_area_ha":q["valid_volume_cells"]*.0625,
        "evidence_area_ha":q["positive_age_volume_cells"]*.0625,
        "missing_volume_cells":q["cells"]-q["valid_volume_cells"]}
def run(a):
    prev=json.loads(a.source357.read_text())
    original=json.loads(a.source353.read_text())
    prior=json.loads(a.prior265.read_text())
    qa=json.loads(a.biomassqa.read_text())
    require(prev["status"]=="REAL_TIME_STAND_AGE_WEIGHT_AND_V3_TRANSFER_SENSITIVITY_357_NOT_FIELD_VALIDATED","PR357 missing")
    require(original["status"]=="REAL_SAME_GRID_MULTI_VINTAGE_SOURCE_PRODUCTS_353_NOT_FIELD_ACCURACY_OR_GROWTH","PR353 missing")
    require(qa["status"]=="byte_and_raster_checks_passed","Biomass release QA missing")
    meta=original["native_source_product_crs_resolution_sha256"]
    a.workdir.mkdir(exist_ok=True,parents=True)
    total=Counter();land=Counter()
    vintage=defaultdict(Counter);support=defaultdict(Counter);common=defaultdict(Counter)
    event=defaultdict(Counter);recovery=defaultdict(Counter);paired=defaultdict(Counter)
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
        for prefix in ("age","vol"):
            for y in YEARS:
                k=prefix+str(y);f=a.sources/meta[k]["original_source_name"]
                require(sha(f)==meta[k]["sha256"],"PR353 checksum "+k)
                ds=st.enter_context(rasterio.open(f))
                require(matches_expected_crs(ds.crs,3021) and ds.count==1 and ds.nodata==-9999 and all(abs(abs(x)-25)<.05 for x in ds.res)
                    and ds.scales[0]==1 and ds.offsets[0]==0,"Historical raster metadata "+k)
                rasters[k]=warp(ds,Resampling.nearest)
        for y in (2010,2015,2018):
            f=a.biomass/f"lulea_biomass_{y}_source_crs_clip.tif";m=qa["years"][str(y)]
            require(sha(f)==m["sha256"],"Biomass checksum "+str(y))
            ds=st.enter_context(rasterio.open(f))
            require(matches_expected_crs(ds.crs,3021 if y==2010 else 3006)
                and all(abs(abs(x)-{2010:25,2015:12.5,2018:10}[y])<.05 for x in ds.res)
                and ds.count==1 and ds.nodata==-9999 and ds.scales[0]==1 and ds.offsets[0]==0,"Biomass raster metadata")
            rasters["bio"+str(y)]=warp(ds,Resampling.nearest if y==2010 else Resampling.average)
        for _,w in ev.block_windows(1):
            inside=ev.read(3,window=w)!=0
            if not inside.any():continue
            bits=ev.read(1,window=w).astype("uint32");unknown=ev.read(2,window=w)!=0;first=first_event(bits)
            require(not ((bits[inside]>>np.uint32(16))!=0).any(),"Unexpected harvest bits")
            cat=categories(fv.read(window=w),wv.read(window=w))
            strict=inside&(cat==0)
            total["inside"]+=int(inside.sum());total["strict"]+=int(strict.sum())
            vals={k:arr(ds,w) for k,ds in rasters.items()}
            age={y:vals["age"+str(y)] for y in YEARS};vol={y:vals["vol"+str(y)] for y in YEARS}
            bio={y:vals["bio"+str(y)] for y in (2010,2015,2018)}
            for y in (2015,2018):total["strict_valid_"+str(y)]+=int((strict&valid(bio[y])).sum())
            # Reproduce previous V3 2003 eligibility counts: events after 2003 and through each anchor.
            for anchor in (2015,2018):
                mask=sum(1<<(y-2003) for y in range(2004,anchor+1))
                total["V3_2003_cut_"+str(anchor)]+=int((strict&valid(bio[anchor])&~unknown&((bits&np.uint32(mask))!=0)).sum())
            rr,cc=np.indices(bits.shape)
            codes=np.floor((ev.transform.c+(w.col_off+cc+.5)*25)/20000).astype("int32")*1000+np.floor((ev.transform.f-(w.row_off+rr+.5)*25)/20000).astype("int32")
            allvalid=inside.copy()
            allevidence=inside.copy()
            for y in YEARS:
                allvalid &= valid(vol[y]);allevidence &= evidence(age[y],vol[y])
            for i,k in enumerate(CLASSES):
                m=inside&(cat==i)
                if not m.any():continue
                land[k]+=int(m.sum())
                for y in YEARS:record(vintage[y,k],m,age[y],vol[y])
                for y in YEARS:
                    record(common[y,k],m&allvalid,age[y],vol[y])
                # Paired 2010 same-product relationship, positive volume and nonnegative biomass.
                p=m&valid(bio[2010])&valid(vol[2010])&(vol[2010]>0)
                for b in np.unique(codes[p]):
                    t=p&(codes==b);add_pair(paired[int(b),k],vol[2010][t],bio[2010][t])
                # Annual first registered harvest; pre-event nearest valid volume with positive age evidence.
                for y in range(2003,2019):
                    cut=m&(first==y)
                    if not cut.any():continue
                    q=event[y,k];q["cells"]+=int(cut.sum());q["undated_overlap"]+=int((cut&unknown).sum())
                    for an in (2015,2018):q["valid_bio"+str(an)]+=int((cut&valid(bio[an])).sum())
                    clean=cut&~unknown;remaining=clean.copy()
                    for yr in reversed(YEARS):
                        if yr>=y:continue
                        hit=remaining&evidence(age[yr],vol[yr]);remaining &= ~hit
                        q["pre_event_evidence_cells"]+=int(hit.sum())
                        q["pre_event_volume_raw_sum"]+=float(vol[yr][hit].sum())
                        q["source_"+str(yr)]+=int(hit.sum())
                    # Recovery diagnostic: exactly one known event through 2010, pre-event volume + 2010 volume.
                    if y<2010:
                        earlybits=bits&np.uint32(255)
                        single=earlybits==np.uint32(1<<(y-2003))
                        z=clean&single&valid(vol[2010])&valid(bio[2010])
                        remain=z.copy()
                        for yr in reversed(YEARS):
                            if yr>=y:continue
                            hit=remain&evidence(age[yr],vol[yr]);remain &= ~hit
                            r=recovery[y,k];r["cells"]+=int(hit.sum())
                            r["pre_volume_raw_sum"]+=float(vol[yr][hit].sum())
                            r["2010_volume_raw_sum"]+=float(vol[2010][hit].sum())
                            r["2010_biomass_raw_sum"]+=float(bio[2010][hit].sum())
                            have=hit&np.isfinite(age[2010])&(age[2010]>0)&(age[2010]<300)
                            r["2010_age_valid_cells"]+=int(have.sum())
                            r["2010_age_sum"]+=float(age[2010][have].sum())
            # S0 fixed strict; S1 strict + contemporaneous positive age-volume outside strict
            # only known, non-majority-water cells; water/unknown separately reported, not silently deleted.
            for y in YEARS:
                ext=inside&(cat>0)&(cat<5)&evidence(age[y],vol[y])
                for name,m in (("S0_strict",strict),("S1_expanded",strict|ext),
                               ("S0_common",strict&allvalid),("S1_common", (strict|((cat>0)&(cat<5)&allevidence))&allvalid)):
                    for b in np.unique(codes[m]):
                        t=m&(codes==b);record(support[y,name,int(b)],t,age[y],vol[y])
    require(total["inside"]==prior["in_city_grid_cells"] and total["strict"]==prior["strict_NMD2018_forest_cells"],"PR265 area changed")
    require(sum(land.values())==total["inside"],"NMD classes not exhaustive")
    require(sum(q["cells"] for q in event.values())==prev["registered_cells"],"PR357 harvest total mismatch")
    for x in prev["annual"]:require(sum(event[x["year"],k]["cells"] for k in CLASSES)==x["registered_cells"],"PR357 annual event count mismatch")
    for y in range(2003,2019):
        for k in CLASSES:
            q=event[y,k]
            require(q["pre_event_evidence_cells"]<=q["cells"]-q["undated_overlap"],"Pre-event coverage exceeds dated support")
            require(sum(q["source_"+str(v)] for v in YEARS)==q["pre_event_evidence_cells"],"Pre-event sources not exclusive")
    for anchor in (2015,2018):
        old=next(x for x in prev["central_existing_V3_transfer_scenarios"] if x["anchor"]==anchor and x["target_year"]==2003)
        require(total["V3_2003_cut_"+str(anchor)]==old["cut_cells"],"V3 same-cohort event count drift")
    require(total["strict_valid_2015"]==1298054 and total["strict_valid_2018"]==1425058,"PR270 anchor counts changed")
    # Fit through-origin slope on OTHER blocks, only strict NMD 2010 matched source pixels.
    training=Counter()
    for (b,k),q in paired.items():
        if k=="strict_forest":training.update(q)
    slopes={}
    for b in {b for _,_,b in support}|{b for b,_ in paired}:
        q=training.copy();q.subtract(paired.get((b,"strict_forest"),{}))
        require(q["n"]>0 and q["vv"]>0,"No other-block 2010 reference")
        slopes[b]=q["vb"]/q["vv"]
    holdout=[{"block":b,"class":k,"heldout_slope":slopes[b],**evaluate(q,slopes[b])}
        for (b,k),q in sorted(paired.items()) if q["n"]]
    result=[]
    for y in YEARS:
        for name in ("S0_strict","S1_expanded","S0_common","S1_common"):
            q=Counter();proxy=0.
            for (yr,n,b),z in support.items():
                if yr==y and n==name:
                    q.update(z);proxy+=z["raw_volume_density_sum"]*slopes[b]*.0625
            result.append({"year":y,"scenario":name,**finish(q),"volume_based_2010_product_scale_proxy_raw_area_sum":proxy})
    for y in YEARS:
        a0=next(x for x in result if x["year"]==y and x["scenario"]=="S0_strict")
        a1=next(x for x in result if x["year"]==y and x["scenario"]=="S1_expanded")
        require(a1["cells"]>=a0["cells"]==total["strict"],"Scenario inclusion closure")
    for name in ("S0_common","S1_common"):
        require(len({x["cells"] for x in result if x["scenario"]==name})==1,"Common vintage support changed")
    out={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,"full_grid_warp":True,
        "historical_source_crs":"EPSG:3021","NMD_native_crs":"EPSG:3006","NMD_native_cell_m":10,
        "source_hashes":{k:meta[k]["sha256"] for k in meta if k.startswith(("age","vol"))},
        "biomass_hashes":{str(y):qa["years"][str(y)]["sha256"] for y in (2010,2015,2018)},
        "population":dict(total),"NMD2018_class_counts":dict(land),"classes":list(CLASSES),
        "vintage_by_class":[{"year":y,"class":k,**finish(q)} for (y,k),q in sorted(vintage.items())],
        "common_vintage_by_class":[{"year":y,"class":k,**finish(q)} for (y,k),q in sorted(common.items())],
        "first_harvest_by_NMD2018_class":[{"year":y,"class":k,**dict(q)} for (y,k),q in sorted(event.items()) if q["cells"]],
        "recovery_product_diagnostic":[{"year":y,"class":k,**dict(q)} for (y,k),q in sorted(recovery.items()) if q["cells"]],
        "forest_support_scenarios":result,"2010_volume_biomass_product_heldout_blocks":holdout,
        "strict_training_pairs":int(training["n"]),"volume_to_biomass_is_field_calibrated":False,
        "historical_cover_is_verified":False,"raw_area_sums_are_physical_tTS":False,
        "regrowth_is_measured":False,"V2_V3_changed":False,"physical_V4_authorized":False}
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_358",total, "strict 2010 matched pairs",training["n"])

def synthetic():
    f=np.array([[1,.6,0,0,.4,0],[0,.4,1,0,.3,0],[0,0,0,1,.3,0],[1,1,1,1,1,0]],float)
    w=np.array([[0,0,0,1,0,0],[0,0,0,0,0,0]],float)
    assert categories(f,w).tolist()==[0,1,2,5,4,6]
    assert evidence(np.array([50,0,50,50]),np.array([10,10,0,np.nan])).tolist()==[True,False,False,False]
    q=Counter();add_pair(q,np.array([1.,2.]),np.array([3.,6.]))
    assert evaluate(q,3)["rmse_raw"]==0
    assert evaluate(q,3)["cells"]==2
    print("PASS_SYNTHETIC_358")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--synthetic",action="store_true")
    for k in ("timeline","nmd","sources","biomass","biomassqa","source353","source357","prior265","workdir","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args();synthetic()
    if not a.synthetic:run(a)
