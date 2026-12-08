#!/usr/bin/env python3
"""PR245: matched model-biomass differences by age availability and registered
2019-2025 harvesting, on identical existing #237/#244 Omdrev3 2025 cells.
Not a causal harvest effect or measured biological growth.
"""
from collections import Counter, defaultdict
from datetime import date
import numpy as np
DATE0=(date(2025,1,1)-date(1970,1,1)).days
DATE1=(date(2026,1,1)-date(1970,1,1)).days
LABELS=("age_valid_no_event","age_valid_event","age_missing_no_event","age_missing_event")
PRODUCTS=("SLU2015","SGD2","SGD3")
AGE_EDGES=(0,20,40,60,80,100,140,300)
SPR_EDGES=(0,.2,.4,.6,.8,1.00001)
STATUS="REAL_SGD3_AGE_AVAILABILITY_AND_REGISTERED_HARVEST_STRATIFIED_2025_NOT_CAUSAL_GROWTH"
class Decompose245:
    def __init__(self):
        self.n=Counter();self.s=defaultdict(float)
    def add(self,base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,spruce_share):
        vv=(base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,spruce_share)
        if len({v.shape for v in vv})!=1:raise ValueError("Grid mismatch")
        if np.any(joint&~base):raise ValueError("Invalid inherited joint cohort")
        if np.any((newbits.astype("uint16") & ~np.uint16(127))!=0):raise ValueError("Unexpected event bits")
        fixed=joint&(oldbits==0)
        age=np.isfinite(pine)&(pine>0)&(pine<300)&np.isfinite(spruce)&(spruce>0)&(spruce<300)
        scan=(indexday>=DATE0)&(indexday<DATE1)
        if np.any((indexday>0)&~scan):raise ValueError("Unrecognized scan year")
        matched=fixed&np.isfinite(b25)&(b25>=0)&scan
        self.n["fixed237"]+=int(fixed.sum())
        self.n["matched237"]+=int(matched.sum())
        self.n["selected239"]+=int((matched&age&(newbits==0)).sum())
        if np.any(matched&(~np.isfinite(b15)|~np.isfinite(b18)|(b15<0)|(b18<0))):
            raise ValueError("Invalid historical matched source biomass")
        if np.any(matched&(~np.isfinite(spruce_share)|(spruce_share<0)|(spruce_share>1))):
            raise ValueError("Invalid spruce share")
        d={"SLU2015":b15,"SGD2":b18,"SGD3":b25}
        groups={
            "age_valid_no_event":matched&age&(newbits==0),
            "age_valid_event":matched&age&(newbits!=0),
            "age_missing_no_event":matched&~age&(newbits==0),
            "age_missing_event":matched&~age&(newbits!=0)}
        for name,mask in {"all_matched":matched,**groups}.items():
            self.n[name]+=int(mask.sum())
            for p,a in d.items():self.s[(name,p)]+=float(a[mask].sum(dtype="float64"))
        for lbl in ("age_valid_no_event","age_valid_event"):
            m=groups[lbl]
            for field,values,edges in (("pine_age_2025",pine,AGE_EDGES),
                                       ("spruce_age_2025",spruce,AGE_EDGES),
                                       ("spruce_share_2015",spruce_share,SPR_EDGES)):
                for k,(lo,hi) in enumerate(zip(edges[:-1],edges[1:])):
                    sub=m&(values>=lo)&(values<hi)
                    key=(lbl,field,k)
                    self.n[key]+=int(sub.sum())
                    for p,a in d.items():self.s[(key,p)]+=float(a[sub].sum(dtype="float64"))
        for year in range(2019,2026):
            bit=np.uint16(1<<(year-2019))
            self.n[("registered_event_year",str(year))]+=int((matched&((newbits&bit)!=0)).sum())
    def group(self,key):
        n=int(self.n[key])
        means={p:self.s[(key,p)]/n if n else None for p in PRODUCTS}
        return {"cells":n,"area_ha":n*.0625,"raw_mean_biomass":means,
                "paired_source_product_differences":{
                    "SGD2_minus_SLU2015":means["SGD2"]-means["SLU2015"] if n else None,
                    "SGD3_minus_SGD2":means["SGD3"]-means["SGD2"] if n else None,
                    "SGD3_minus_SLU2015":means["SGD3"]-means["SLU2015"] if n else None}}
    def report(self,strict=True):
        if strict and (self.n["fixed237"]!=130623 or self.n["matched237"]!=89068 or self.n["selected239"]!=75423):
            raise ValueError("Inherited #237/#239/#244 real pixel cohort changed")
        if sum(self.n[g] for g in LABELS)!=self.n["matched237"]:
            raise ValueError("Age + harvest population does not partition")
        out={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
             "original_fixed237_cells":int(self.n["fixed237"]),
             "original_matched237_cells":int(self.n["matched237"]),
             "original_selected239_matched_cells":int(self.n["selected239"]),
             "cohorts":{g:self.group(g) for g in ("all_matched",*LABELS)},
             "strata":{},"matched_event_year_counts_nonexclusive":{
                str(y):int(self.n[("registered_event_year",str(y))]) for y in range(2019,2026)},
             "model_products_are_independent_field_measurements":False,
             "model_components_and_epoch_equivalence_verified":False,
             "laser_index_date_proves_raster_pixel_date":False,
             "no_registered_event_proves_unharvested":False,
             "age_2025_model_independently_validated":False,
             "raw_differences_are_measured_growth":False,
             "group_contrasts_are_causal_harvest_effect":False,
             "biological_model_calibrated":False,
             "2010_used_for_calibration":False}
        for field,edges in (("pine_age_2025",AGE_EDGES),("spruce_age_2025",AGE_EDGES),
                            ("spruce_share_2015",SPR_EDGES)):
            out["strata"][field]={}
            for lbl in ("age_valid_no_event","age_valid_event"):
                bins=[{"min":lo,"max_exclusive":hi,**self.group((lbl,field,k))}
                      for k,(lo,hi) in enumerate(zip(edges[:-1],edges[1:]))]
                if sum(t["cells"] for t in bins)!=self.n[lbl]:
                    raise ValueError("Age/forest composition strata not exhaustive")
                out["strata"][field][lbl]=bins
        return out
def synthetic_test():
    x=Decompose245()
    b=np.ones((2,4),bool);old=np.zeros(b.shape,dtype="uint32");new=np.zeros(b.shape,dtype="uint16")
    new[0,0]=1;new[0,2]=2
    age=np.full(b.shape,75.,dtype=float);age[0,2]=np.nan
    a=np.full(b.shape,90.);c=np.full(b.shape,110.);d=np.full(b.shape,120.);d[1,3]=np.nan
    t=np.full(b.shape,DATE0+50,dtype="int32");t[1,2]=0
    x.add(b,old,b,new,age,age,a,c,d,t,np.full(b.shape,.65))
    o=x.report(strict=False)
    assert o["cohorts"]["all_matched"]["cells"]==6
    assert o["cohorts"]["age_valid_event"]["cells"]==1
    assert o["cohorts"]["age_missing_event"]["cells"]==1
    assert o["cohorts"]["age_valid_no_event"]["cells"]==4
    print("PASS_SYNTHETIC_245_DECOMPOSITION")
if __name__=="__main__":synthetic_test()
