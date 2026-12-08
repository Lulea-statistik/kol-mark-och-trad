#!/usr/bin/env python3
"""PR246: On the SAME existing #237/#239/#244/#245 cells, interpret
registered Avvdatum timing versus real Omdrev3 2.5km 2025 scan index.
Differentiate pre/post scan, +/-30d/mixed and no/missing flags.
"""
from collections import Counter, defaultdict
from datetime import date
import numpy as np
DATE0=(date(2025,1,1)-date(1970,1,1)).days
DATE1=(date(2026,1,1)-date(1970,1,1)).days
STATUS="REAL_SGD3_REGISTERED_HARVEST_TIMING_VS_2025_VECTOR_SCAN_INDEX_ON_EXACT_EXISTING_COHORT_NOT_CAUSAL"
PRODUCTS=("SLU2015","SGD2","SGD3")
CATS=("no_registered_2019_2025","before_scan_nominal_only","after_scan_nominal_only",
      "within_30d_or_mixed","undated_polygon_or_no_matching_timing_flag")
class ScanEvent246:
    def __init__(self):
        self.n=Counter()
        self.s=defaultdict(float)
    def add(self,base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,flags):
        v=(base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,flags)
        if len({x.shape for x in v})!=1:raise ValueError("Wrong per-pixel grid alignment")
        if np.any(joint&~base):raise ValueError("Original joint mask invalid")
        if np.any((newbits.astype("uint16")&~np.uint16(127))!=0):raise ValueError("Wrong registered event year range")
        fixed=joint&(oldbits==0)
        age=np.isfinite(pine)&(pine>0)&(pine<300)&np.isfinite(spruce)&(spruce>0)&(spruce<300)
        scan=(indexday>=DATE0)&(indexday<DATE1)
        if np.any((indexday>0)&~scan):raise ValueError("Expected real 2025 Omdrev3 index")
        matched=fixed&np.isfinite(b25)&(b25>=0)&scan
        self.n["matched237"]+=int(matched.sum())
        self.n["matched239"]+=int((matched&age&(newbits==0)).sum())
        if np.any(matched&(flags.astype("uint16")&~15)!=0):
            raise ValueError("Unexpected scan timing flag")
        groups={
          "no_registered_2019_2025":matched&(newbits==0),
          "before_scan_nominal_only":matched&(newbits!=0)&(flags==1),
          "after_scan_nominal_only":matched&(newbits!=0)&(flags==2),
          "within_30d_or_mixed":matched&(newbits!=0)&(((flags&4)!=0)|((flags&3)==3))
        }
        # Explicit parentheses: numpy bitwise boolean precedence must not be implicit.
        groups["within_30d_or_mixed"]=matched&(newbits!=0)&(((flags&4)!=0)|((flags&3)==3))
        assigned=groups["before_scan_nominal_only"]|groups["after_scan_nominal_only"]|groups["within_30d_or_mixed"]
        groups["undated_polygon_or_no_matching_timing_flag"]=matched&(newbits!=0)&~assigned
        if sum(int(m.sum()) for m in groups.values())!=int(matched.sum()):
            raise ValueError("Temporal groups not exclusive and exhaustive")
        for eligibility,m in (("all_matched",matched),("age_valid_matched",matched&age)):
            self.n[eligibility]+=int(m.sum())
            for cat,part in groups.items():
                selected=part&m
                name=(eligibility,cat)
                self.n[name]+=int(selected.sum())
                for p,values in zip(PRODUCTS,(b15,b18,b25)):
                    x=np.asarray(values,dtype="float64")
                    if np.any(selected&(~np.isfinite(x)|(x<0))):
                        raise ValueError("Bad original matched biomass source values")
                    self.s[(name,p)]+=float(x[selected].sum(dtype="float64"))
        for flag in range(16):
            self.n[("real_timing_flags",str(flag))]+=int((matched&(flags==flag)).sum())
        self.n["known_event_before_any"]+=int((matched&(newbits!=0)&((flags&1)!=0)).sum())
        self.n["known_event_after_any"]+=int((matched&(newbits!=0)&((flags&2)!=0)).sum())
        self.n["known_event_uncertain_any"]+=int((matched&(newbits!=0)&((flags&4)!=0)).sum())
        self.n["undated_polygon_any"]+=int((matched&((flags&8)!=0)).sum())
    def report(self,strict=True):
        if strict and (self.n["matched237"]!=89068 or self.n["matched239"]!=75423):
            raise ValueError("Original 244/245 population changed")
        out={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_2025_scan_matched_cells":int(self.n["matched237"]),
            "original_selected239_no_event_age_valid_cells":int(self.n["matched239"]),
            "margin_days":30,
            "scan_dates_from_vector_2_5km_index_not_verified_SGD3_raster_pixel":True,
            "harvest_event_years":"2019–2025 actual SKS Avvdatum",
            "absence_of_registered_event_proves_stand_unchanged":False,
            "events_in_2025_after_scan_can_exist":True,
            "temporal_mixed_class_contains_undated_ambiguous_events":True,
            "raw_product_differences_not_measured_growth":True,
            "model_bias_components_harmonized":False,
            "independent_field_validation_completed":False,
            "biological_growth_2003_2025_calibrated":False,
            "groups":{},"nonexclusive_flag_counts":{
                k:int(self.n[k]) for k in ("known_event_before_any","known_event_after_any",
                "known_event_uncertain_any","undated_polygon_any")},
            "exact_flag_distribution_on_matched_cells":{
                str(i):int(self.n[("real_timing_flags",str(i))]) for i in range(16)}}
        for eligibility in ("all_matched","age_valid_matched"):
            out["groups"][eligibility]={}
            total=0
            for cat in CATS:
                key=(eligibility,cat)
                n=int(self.n[key]);total+=n
                means={p:self.s[(key,p)]/n if n else None for p in PRODUCTS}
                out["groups"][eligibility][cat]={
                    "cells":n,"area_ha":n*.0625,"raw_mean_biomass":means,
                    "SGD3_minus_SGD2_raw_mean":means["SGD3"]-means["SGD2"] if n else None,
                    "SGD2_minus_SLU2015_raw_mean":means["SGD2"]-means["SLU2015"] if n else None}
            if total!=self.n[eligibility]:
                raise ValueError("Exhaustive timing split must reconcile on same original cohort")
        if out["groups"]["age_valid_matched"]["no_registered_2019_2025"]["cells"]!=self.n["matched239"]:
            raise ValueError("Selected239 changed when adding true date screening")
        return out
def synthetic_test():
    x=ScanEvent246()
    shape=(1,5);b=np.ones(shape,bool)
    old=np.zeros(shape,np.uint32);new=np.array([[0,1,2,4,8]],dtype="uint16")
    a=np.full(shape,75.);v15=np.full(shape,100.);v18=np.full(shape,110.);v25=np.full(shape,90.)
    scan=np.full(shape,DATE0+200,dtype="int32")
    flags=np.array([[0,1,2,4,0]],dtype="uint8")
    x.add(b,old,b,new,a,a,v15,v18,v25,scan,flags)
    o=x.report(strict=False)
    assert o["groups"]["all_matched"]["before_scan_nominal_only"]["cells"]==1
    assert o["groups"]["all_matched"]["after_scan_nominal_only"]["cells"]==1
    assert o["groups"]["all_matched"]["within_30d_or_mixed"]["cells"]==1
    assert o["groups"]["all_matched"]["undated_polygon_or_no_matching_timing_flag"]["cells"]==1
    print("PASS_SYNTHETIC_246_DATE_PRE_POST_MIXED_AND_UNMATCHED")
if __name__=="__main__":synthetic_test()
