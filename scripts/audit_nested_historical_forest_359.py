#!/usr/bin/env python3
"""Nested forest support and conditional physical reference scenarios; not a new V4."""
import argparse, json, math
from collections import Counter
from pathlib import Path

AREA=.0625
BASE=("strict_forest","other_tree_cover","temporary_treeless")
EXTRA=("other_land","mixed")
SPECIES=("pine2000","spruce2000","birch2000","otherdeciduous2000","contorta2000","oak2000")
NFI_VOLUME=3256.4  # million m3sk, Skogsdata 2011 Table 2.1, p.86
FACTORS={"stem_bark":1385/NFI_VOLUME,"above_stump":1873/NFI_VOLUME,"all_tree":2501/NFI_VOLUME}
# Skogsdata 2011 Table 2.7 p.107: same period and land scope incl protected.
DENSITY=(415.,385.,480.)  # Skogforsk 1130-2022, p.29, dry wood kg/m3
# Neutral index normalized to Norrbotten coast's three known species, Table 2.1 p.77.
NEUTRAL=sum(a*b for a,b in zip(DENSITY,(93.,43.1,34.6)))/(93.+43.1+34.6)
STATUS="REAL_NESTED_HISTORICAL_FOREST_SUPPORT_CONDITIONAL_MASS_REFERENCE_359_NOT_FIELD_STOCK"
def require(condition,msg):
    if not condition:raise ValueError(msg)
def scenarios(rows):
    by={r["class"]:r for r in rows}
    def total(keys,evidence=False):
        keys=list(keys)
        return Counter(cells=sum(by[k]["positive_age_volume_cells" if evidence else "cells"] for k in keys),
            valid_volume_cells=sum(by[k]["positive_age_volume_cells" if evidence else "valid_volume_cells"] for k in keys),
            zero_volume_cells=0 if evidence else sum(by[k]["zero_volume_cells"] for k in keys),
            raw_volume_density_sum=sum(by[k]["evidence_raw_volume_density_sum" if evidence else "raw_volume_density_sum"] for k in keys))
    s0=total(BASE[:1]);s1=total(BASE);s2=s1+total(EXTRA,True)
    result=[]
    for name,q in zip(("S0","S1","S2"),(s0,s1,s2)):
        v=q["raw_volume_density_sum"]*AREA
        require(0<=q["zero_volume_cells"]<=q["valid_volume_cells"]<=q["cells"],"volume support")
        result.append({"scenario":name,**dict(q),"area_ha":q["cells"]*AREA,
          "valid_volume_area_ha":q["valid_volume_cells"]*AREA,
          "missing_volume_area_ha":(q["cells"]-q["valid_volume_cells"])*AREA,
          "volume_m3sk_source_convention":v,
          "volume_coverage_fraction":q["valid_volume_cells"]/q["cells"],
          "mean_m3sk_ha_valid":v/(AREA*q["valid_volume_cells"]) if q["valid_volume_cells"] else None,
          "conditional_reference_tTS":{k:v*f for k,f in FACTORS.items()},
          "change_vs_S0_volume_pct":100*(q["raw_volume_density_sum"]/s0["raw_volume_density_sum"]-1)})
    require(s0["cells"]<=s1["cells"]<=s2["cells"],"non-nested support")
    require(s0["raw_volume_density_sum"]<=s1["raw_volume_density_sum"]<=s2["raw_volume_density_sum"],"non-nested volume")
    return result

def species_overlay(a,old,meta):
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT
    from rasterio.transform import from_origin,array_bounds
    from rasterio.windows import Window,transform as window_transform
    from rasterio.features import geometry_mask
    from shapely.geometry import shape,mapping
    from shapely.ops import transform
    from pyproj import Transformer
    from contextlib import ExitStack
    from audit_historic_forest_population_358 import categories,evidence,valid
    from audit_preharvest_age_2003_2018_354 import arr,sha
    from join_nmd2018_to_2010_2003_eligibility import make_indicators
    from make_native_nmd_water_indicators_263 import make_water_indicators_263
    from fetch_and_compare_biomass_native import matches_expected_crs
    bd=json.loads(a.boundary.read_text())
    require(bd["type"]=="FeatureCollection" and len(bd["features"])==1,"boundary source")
    g=shape(bd["features"][0]["geometry"])
    require(g.is_valid and not g.is_empty and 10<g.bounds[0]<g.bounds[2]<35 and 60<g.bounds[1]<g.bounds[3]<72,"RFC7946 lon/lat boundary")
    g=transform(Transformer.from_crs(4326,3006,always_xy=True).transform,g)
    xmin,ymin,xmax,ymax=g.bounds
    x0=math.floor(xmin/25)*25;y1=math.ceil(ymax/25)*25
    width=math.ceil((xmax-x0)/25);height=math.ceil((y1-ymin)/25)
    require(0<width*height<=40000000,"grid")
    target=from_origin(x0,y1,25,25)
    a.workdir.mkdir(parents=True,exist_ok=True)
    byclass=[Counter() for _ in old["classes"]]
    result=[Counter() for _ in range(3)]
    with ExitStack() as st:
        nmd=st.enter_context(rasterio.open(a.nmd))
        require(matches_expected_crs(nmd.crs,3006) and nmd.res==(10.,10.),"NMD CRS")
        ip=a.workdir/"nmd_native.tif";wp=a.workdir/"nmd_water.tif"
        make_indicators(nmd,ip,array_bounds(height,width,target))
        indicator=st.enter_context(rasterio.open(ip))
        make_water_indicators_263(nmd,indicator,wp)
        water=st.enter_context(rasterio.open(wp))
        def warp(ds,mode,indicator=False):
            kw={} if indicator else {"src_nodata":ds.nodata,"nodata":-9999}
            return st.enter_context(WarpedVRT(ds,crs="EPSG:3006",transform=target,width=width,height=height,
                resampling=mode,dtype="float32",**kw))
        fv=warp(indicator,Resampling.average,True);wv=warp(water,Resampling.average,True)
        rasters={}
        for k in ("age2000","vol2000")+SPECIES:
            f=a.sources/meta[k]["original_source_name"]
            require(sha(f)==meta[k]["sha256"],"source hash "+k)
            ds=st.enter_context(rasterio.open(f))
            require(matches_expected_crs(ds.crs,3021) and ds.count==1 and ds.nodata==-9999 and
                all(abs(abs(x)-25)<.05 for x in ds.res) and ds.scales[0]==1 and ds.offsets[0]==0,"source metadata "+k)
            rasters[k]=warp(ds,Resampling.nearest)
        for rr in range(0,height,256):
            for cc in range(0,width,256):
                w=Window(cc,rr,min(256,width-cc),min(256,height-rr))
                inside=geometry_mask([mapping(g)],out_shape=(int(w.height),int(w.width)),
                    transform=window_transform(w,target),invert=True,all_touched=False)
                if not inside.any():continue
                cat=categories(fv.read(window=w),wv.read(window=w))
                age=arr(rasters["age2000"],w);v=arr(rasters["vol2000"],w)
                ev=evidence(age,v)
                allvol=inside&valid(v)
                for i,q in enumerate(byclass):
                    m=inside&(cat==i);z=m&valid(v);e=m&ev
                    q["cells"]+=int(m.sum());q["valid_volume_cells"]+=int(z.sum())
                    q["positive_age_volume_cells"]+=int(e.sum())
                    q["raw_volume_density_sum"]+=float(v[z].sum(dtype="float64"))
                    q["evidence_raw_volume_density_sum"]+=float(v[e].sum(dtype="float64"))
                p=inside&(cat<=2);masks=(inside&(cat==0),p,p|(inside&(cat>=3)&(cat<=4)&ev))
                spp=np.stack([arr(rasters[k],w) for k in SPECIES]).astype("float64")
                summed=spp.sum(axis=0)
                closure=allvol&(v>0)&np.all(valid(spp),axis=0)&(summed>0)&(abs(summed-v)<=np.maximum(1.,.05*v))
                for m,q in zip(masks,result):
                    z=m&closure;t=m&allvol
                    q["valid_volume_cells"]+=int(t.sum())
                    q["total_volume"]+=float(v[t].sum(dtype="float64"))*AREA
                    q["closure_cells"]+=int(z.sum())
                    q["closure_volume"]+=float(v[z].sum(dtype="float64"))*AREA
                    # Allocate total only where species sum closes; no imputed species on other cells.
                    for k,s in zip(SPECIES,spp):
                        q[k+"_volume"]+=float((v[z]*s[z]/summed[z]).sum(dtype="float64"))*AREA
    for i,k in enumerate(old["classes"]):
        ref=next(r for r in old["vintage_by_class"] if r["year"]==2000 and r["class"]==k)
        for key in ("cells","valid_volume_cells","positive_age_volume_cells","raw_volume_density_sum","evidence_raw_volume_density_sum"):
            require(abs(byclass[i][key]-ref[key])<.001,"PR358 exact grid closure "+k+" "+key)
    out=[]
    for i,q in enumerate(result):
        known=[q[k+"_volume"] for k in SPECIES[:3]]
        require(abs(sum(q[k+"_volume"] for k in SPECIES)-q["closure_volume"])<.01,"species allocation closure")
        require(q["total_volume"]>0,"species scenario empty")
        # Other species, missing species and failed closure retain neutral index, never discard stock.
        delta=sum(v*(d/NEUTRAL-1) for v,d in zip(known,DENSITY))
        ratio=1+delta/q["total_volume"]
        out.append({"scenario":"S"+str(i),**dict(q),
            "species_closure_volume_fraction":q["closure_volume"]/q["total_volume"],
            "known_three_species_volume_fraction":sum(known)/q["total_volume"],
            "relative_wood_density_index":ratio,
            "conditional_density_adjusted_reference_tTS":{k:q["total_volume"]*f*ratio for k,f in FACTORS.items()}})
    return out

def main():
    p=argparse.ArgumentParser()
    for k in ("source358","source353","boundary","nmd","sources","workdir","output"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    old=json.loads(a.source358.read_text());j353=json.loads(a.source353.read_text())
    require(old["status"]=="REAL_HISTORIC_FOREST_SUPPORT_AND_VOLUME_BIOMASS_PRODUCT_SENSITIVITY_358_NOT_FIELD_STOCK"
            and old["analysis_crs"]=="EPSG:3006" and old["cell_size_m"]==25 and old["full_grid_warp"],"PR358 lineage")
    require(old["classes"]==list(BASE+EXTRA+("water_majority","unknown")),"category order")
    allrows=[];exclusions=[]
    for y in (2000,2005,2010):
        rows=[r for r in old["vintage_by_class"] if r["year"]==y]
        require(sum(r["cells"] for r in rows)==old["population"]["inside"],"municipal area closure")
        allrows.extend({"year":y,**r} for r in scenarios(rows))
        exclusions.extend({"year":y,"class":r["class"],"evidence_area_ha":r["evidence_area_ha"],
            "evidence_volume_m3sk":r["evidence_raw_volume_density_sum"]*AREA} for r in rows if r["class"] in ("water_majority","unknown"))
    species=species_overlay(a,old,j353["native_source_product_crs_resolution_sha256"])
    for r in species:
        ref=next(x for x in allrows if x["year"]==2000 and x["scenario"]==r["scenario"])
        require(abs(r["total_volume"]-ref["volume_m3sk_source_convention"])<.001 and r["valid_volume_cells"]==ref["valid_volume_cells"],"species scenario matches aggregate")
    out={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,"source_crs":"EPSG:3021",
        "full_grid_warp":True,"volume_source_convention":"m3sk/ha; official SLU source description 2000 and kNN 2005/2010, exact vintage encoding not independently proven",
        "reference_factors_tTS_per_m3sk":FACTORS,"reference_scope":"Sweden, living trees, all land except mountain and built land, protected included, 2006-2010; Skogsdata 2011 Tables 2.1 and 2.7",
        "neutral_wood_density_index_kg_m3":NEUTRAL,"wood_density_kg_m3":dict(zip(SPECIES[:3],DENSITY)),
        "scenarios":allrows,"water_unknown_exclusion_opportunity_cost":exclusions,
        "species_2000":species,"source_hashes":{k:j353["native_source_product_crs_resolution_sha256"][k]["sha256"] for k in ("age2000","vol2000")+SPECIES},
        "missing_volume_imputed":False,"historical_cover_verified":False,"physical_field_stock_verified":False,
        "density_adjustment_is_sensitivity_not_bark_or_crown_calibration":True,"physical_V4_authorized":False,"V2_V3_changed":False}
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_359",[(x["year"],x["scenario"],x["area_ha"],x["volume_m3sk_source_convention"]) for x in allrows])
if __name__=="__main__":main()
