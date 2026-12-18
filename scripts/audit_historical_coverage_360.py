#!/usr/bin/env python3
"""PR360: historical volume coverage, common-cell trends and missingness sensitivity.
No new physical stock model or imputed official figure. Existing #358 aggregate only.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

AREA = .0625
YEARS = (2000, 2005, 2010)
BASE = ("strict_forest", "other_tree_cover", "temporary_treeless")
EXTRA = ("other_land", "mixed")
STATUS = "VERIFIED_HISTORICAL_VOLUME_COVERAGE_AND_COMMON_SUPPORT_SENSITIVITY_360"
FRACTIONS = (0., .5, 1.)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def compute(source):
    require(source["status"] == "REAL_HISTORIC_FOREST_SUPPORT_AND_VOLUME_BIOMASS_PRODUCT_SENSITIVITY_358_NOT_FIELD_STOCK", "PR358 lineage")
    require(source["analysis_crs"]=="EPSG:3006" and source["cell_size_m"]==25 and source["full_grid_warp"], "grid")
    native={(r["year"],r["class"]):r for r in source["vintage_by_class"]}
    common={(r["year"],r["class"]):r for r in source["common_vintage_by_class"]}
    require(len(native)==len(common)==21, "21 vintage/class combinations")
    classes=[]
    for y in YEARS:
        for k in BASE+EXTRA:
            a,b=native[y,k],common[y,k]
            n,v,z=a["cells"],a["valid_volume_cells"],a["zero_volume_cells"]
            nc=b["cells"]
            require(n==source["NMD2018_class_counts"][k], "fixed class area")
            require(nc==common[2000,k]["cells"] and nc==b["valid_volume_cells"], "fixed common area")
            require(0<=nc<=v<=n and 0<=z<=v and 0<=b["zero_volume_cells"]<=nc, "cell closure")
            t=a["raw_volume_density_sum"]*AREA; c=b["raw_volume_density_sum"]*AREA
            require(0<=c<=t, "volume closure")
            missing=n-v
            mean=t/(v*AREA) if v else None
            require(mean is not None, "no valid data for class")
            # Mean includes real zero values. Only missing cells enter hypothetical fill.
            full_add=mean*missing*AREA
            classes.append(dict(year=y,land_class=k,area_ha=n*AREA,valid_area_ha=v*AREA,zero_area_ha=z*AREA,
                missing_area_ha=missing*AREA,common_area_ha=nc*AREA,common_zero_area_ha=b["zero_volume_cells"]*AREA,
                volume_available=t,volume_common=c,volume_noncommon=t-c,mean_valid_m3sk_ha=mean,
                volume_sensitivity={str(f):t+f*full_add for f in FRACTIONS}))
    rows=[]
    for y in YEARS:
        for name,keys in (("S0",BASE[:1]),("S1",BASE)):
            sel=[x for x in classes if x["year"]==y and x["land_class"] in keys]
            sums={key:sum(x[key] for x in sel) for key in ("area_ha","valid_area_ha","zero_area_ha","missing_area_ha","common_area_ha","common_zero_area_ha","volume_available","volume_common","volume_noncommon")}
            sums["volume_coverage_fraction"]=sums["valid_area_ha"]/sums["area_ha"]
            sums["common_coverage_fraction"]=sums["common_area_ha"]/sums["area_ha"]
            require(math.isclose(sums["valid_area_ha"]+sums["missing_area_ha"],sums["area_ha"]), "area closure")
            rows.append(dict(year=y,scenario=name,**sums,
                volume_sensitivity={str(f):sum(x["volume_sensitivity"][str(f)] for x in sel) for f in FRACTIONS}))
    def delta(a,b):
        obs=b["volume_available"]-a["volume_available"]
        same=b["volume_common"]-a["volume_common"]
        residual=b["volume_noncommon"]-a["volume_noncommon"]
        require(math.isclose(obs,same+residual,abs_tol=1e-6),"change closure")
        return {"available_change":obs,"common_change":same,"noncommon_change":residual,
            "available_change_pct":100*obs/a["volume_available"] if a["volume_available"] else None,
            "common_change_pct":100*same/a["volume_common"] if a["volume_common"] else None,
            "zero_area_change_ha":b["zero_area_ha"]-a["zero_area_ha"],
            "common_zero_area_change_ha":b["common_zero_area_ha"]-a["common_zero_area_ha"],
            "sensitivity_change_pct":{str(f):100*(b["volume_sensitivity"][str(f)]/a["volume_sensitivity"][str(f)]-1) for f in FRACTIONS}}
    changes=[]
    for s in ("S0","S1"):
        for y1,y2 in ((2000,2005),(2005,2010),(2000,2010)):
            a,b=[next(x for x in rows if x["year"]==y and x["scenario"]==s) for y in (y1,y2)]
            d=delta(a,b)
            parts=[dict(land_class=k,**delta(*[next(x for x in classes if x["year"]==y and x["land_class"]==k) for y in (y1,y2)])) for k in (BASE if s=="S1" else BASE[:1])]
            for key in ("available_change","common_change","noncommon_change"):
                require(math.isclose(sum(p[key] for p in parts),d[key],abs_tol=1e-6),"class change closure")
            changes.append(dict(scenario=s,from_year=y1,to_year=y2,**d,by_class=parts))
    dynamic=[]
    for y in YEARS:
        s1=next(x for x in rows if x["scenario"]=="S1" and x["year"]==y)
        x=[native[y,k] for k in EXTRA]
        e=sum(r["evidence_raw_volume_density_sum"]*AREA for r in x)
        ea=sum(r["positive_age_volume_cells"]*AREA for r in x)
        dynamic.append(dict(year=y,additional_evidence_area_ha=ea,additional_evidence_volume=e,
            S2_available_volume=s1["volume_available"]+e,additional_vs_S1_pct=100*e/s1["volume_available"]))
    # The figures remain independent of PR359's merge; exact same S0/S1/S2 definitions.
    for y,vals in zip(YEARS,((8602190.8125,13307759.25,13744626.3125),(8785442.8125,12798725.5625,13333521.6875),(11340065.0625,16002720.5,16764967.75))):
        require(tuple(x["volume_available"] for x in rows if x["year"]==y)+(next(x["S2_available_volume"] for x in dynamic if x["year"]==y),)==vals,"PR359 scenario numeric closure")
    return {"status":STATUS,"source":"historic_forest_population_358.json",
        "source_canonical_json_sha256":hashlib.sha256(json.dumps(source,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest(),
        "analysis_crs":"EPSG:3006","cell_size_m":25,"full_grid_warp_in_source":True,
        "volume_unit":"source convention m3sk, conditional on vintage encoding","missing_fill_fractions":list(FRACTIONS),
        "rows":rows,"classes":classes,"changes":changes,"dynamic_S2":dynamic,
        "missing_filled_in_primary":False,"class_mean_scenarios_are_not_estimates_or_confidence_intervals":True,
        "noncommon_change_is_not_causal_coverage_effect":True,"common_cells_are_not_representative_by_default":True,
        "physical_V4_authorized":False,"V2_V3_changed":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=compute(json.loads(a.source.read_text()))
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_HISTORICAL_COVERAGE_360",[(x["scenario"],x["from_year"],x["to_year"],round(x["available_change_pct"],2),round(x["common_change_pct"],2)) for x in result["changes"]])
if __name__=="__main__":
    main()
