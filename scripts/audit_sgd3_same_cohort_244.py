#!/usr/bin/env python3
"""PR244: genuine third-generation biomass/laser-index overlap on *exact*
existing #237 and #239 masks. Descriptive paired source-product values,
NOT verified biological growth or independently measured 2025 biomass.
"""
from collections import Counter,defaultdict
import numpy as np

STATUS="REAL_SGD3_ARCHIVED_BIOMASS_AND_2025_SCAN_INDEX_ON_EXACT_FIXED_COHORT_NOT_VALIDATED_BIOMASS_GROWTH"
class SGD3Overlap244:
    def __init__(self):
        self.count=Counter()
        self.sums=defaultdict(float)
        self.sq=defaultdict(float)
    def add(self,base,oldbits,joint,newbits,pine_age,spruce_age,
            b2015,bsgd2,bsgd3,index_date):
        if len({x.shape for x in (base,oldbits,joint,newbits,pine_age,spruce_age,
                                  b2015,bsgd2,bsgd3,index_date)})!=1:
            raise ValueError("SGD3 and original cohorts must be sampled on SAME 25m grid")
        if np.any(joint&~base):
            raise ValueError("Exact #237 must reuse original source population")
        if np.any((newbits.astype("uint16") & ~np.uint16(127))!=0):
            raise ValueError("Unexpected post-2018 year bits")
        fixed=joint&(oldbits==0)
        bothage=np.isfinite(pine_age)&(pine_age>0)&(pine_age<300)&np.isfinite(spruce_age)&(spruce_age>0)&(spruce_age<300)
        selected=fixed&(newbits==0)&bothage
        biomass=np.isfinite(bsgd3)&(bsgd3>=0)
        # Some polygons have 2025 dating but biomass is NoData; keep separate.
        import datetime as dt
        start=(dt.date(2025,1,1)-dt.date(1970,1,1)).days
        end=(dt.date(2026,1,1)-dt.date(1970,1,1)).days
        date2025=(index_date>=start)&(index_date<end)
        dated=(index_date>0)
        if np.any(dated&~date2025):
            # For this analysis all currently dated #243 dates are from 2025;
            # do not silently relabel other scan years.
            raise ValueError("Unexpected scan year on #243 source: add explicit age-year strata first")
        self.count["base"]+=int(base.sum())
        self.count["fixed237"]+=int(fixed.sum())
        self.count["selected239"]+=int(selected.sum())
        for label,mask in (("fixed237",fixed),("selected239",selected)):
            a=mask&biomass&date2025
            parts={"both":a,"biomass_only":mask&biomass&~dated,
                   "date_only":mask&~biomass&date2025,
                   "neither":mask&~biomass&~dated}
            for cat,m in parts.items():self.count[label+"_"+cat]+=int(m.sum())
            self.count[label+"_biomass_any"]+=int((mask&biomass).sum())
            self.count[label+"_dated_any"]+=int((mask&date2025).sum())
            if a.any():
                for product,val in (("SLU2015",b2015),("SGD2",bsgd2),("SGD3",bsgd3)):
                    if not np.isfinite(val[a]).all() or np.any(val[a]<0):
                        raise ValueError("Original matched biomass product invalid in common cohort")
                    self.sums[label+"_"+product]+=float(val[a].sum(dtype="float64"))
                    self.sq[label+"_"+product]+=float(np.square(val[a].astype("float64")).sum())
        # Keep *full* #237 cohort, and fully valid #239 subset, separate.
    def report(self):
        c=self.count
        if c["fixed237"]!=130623 or c["selected239"]!=109651:
            raise ValueError(f"Original #237/#239 cohort changed: {c['fixed237']} vs {c['selected239']}")
        result={"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_2015_SGD2_source_products_modelled_not_measured":True,
            "SGD3_source":"Github Release biomass-sgd3-omdrev3-lulea-v1; official Norrbotten Omdrev3 ZIP derivative",
            "scan_dates_source":"Skogsstyrelsen Omdrev 3 2.5km vector tile index 2025; not pixel-level acquisition band8",
            "registered_event_absence_proves_no_harvest":False,
            "SGD3_band8_date_used":False,
            "index_scan_date_proves_exact_SGD3_pixel_provenance":False,
            "three_product_biomass_component_equivalence_verified":False,
            "2025_model_product_used_as_independent_ground_truth":False,
            "historical_2010_reference_used":False,
            "true_growth_rate_calibrated":False,"physical_v2_generated":False,
            "cohorts":{}}
        for label,n in (("fixed237",130623),("selected239",109651)):
            cats={k:int(c[label+"_"+k]) for k in ("both","biomass_only","date_only","neither")}
            if sum(cats.values())!=n:
                raise ValueError("SGD3/date cross-partition inconsistent")
            if cats["both"]+cats["biomass_only"]!=c[label+"_biomass_any"]:
                raise ValueError("Biomass coverage population inconsistent")
            if cats["both"]+cats["date_only"]!=c[label+"_dated_any"]:
                raise ValueError("Scan date coverage population inconsistent")
            both=cats["both"]
            result["cohorts"][label]={
                "original_cells":n,"total_area_ha":n*.0625,
                "matched_sgd3_and_2025_dated_index_cells":both,
                "matched_sgd3_and_2025_dated_index_area_ha":both*.0625,
                "SGD3_valid_but_no_dated_2025_index_cells":cats["biomass_only"],
                "dated_2025_index_but_SGD3_invalid_cells":cats["date_only"],
                "no_SGD3_and_no_dated_index_cells":cats["neither"],
                "SGD3_valid_total_cells":int(c[label+"_biomass_any"]),
                "2025_index_dated_total_cells":int(c[label+"_dated_any"]),
                "modelled_biomass_density_raw_means_on_identical_matched_cells":{
                    product:self.sums[label+"_"+product]/both if both else None
                    for product in ("SLU2015","SGD2","SGD3")},
                "source_raw_difference_SGD3_minus_SLU2015":{
                   "mean":(self.sums[label+"_SGD3"]-self.sums[label+"_SLU2015"])/both if both else None,
                   "interpretation":"Different model generations, NOT observed 10-year growth"},
                "source_raw_difference_SGD3_minus_SGD2":{
                   "mean":(self.sums[label+"_SGD3"]-self.sums[label+"_SGD2"])/both if both else None,
                   "interpretation":"Different model generations, NOT observed 7-year growth"}}
        if result["cohorts"]["selected239"]["matched_sgd3_and_2025_dated_index_cells"]>result["cohorts"]["fixed237"]["matched_sgd3_and_2025_dated_index_cells"]:
            raise ValueError("Selected cohort is not a subset of 237")
        return result

def synthetic_test():
    m=SGD3Overlap244()
    shape=(2,3)
    base=np.ones(shape,bool);joint=base.copy()
    old=np.zeros(shape,np.uint32);new=np.zeros(shape,np.uint16)
    age=np.full(shape,70.,dtype="float64")
    a=np.full(shape,100.,dtype="float64");b=np.full(shape,130.,dtype="float64")
    d=np.full(shape,140.,dtype="float64");d[0,1]=np.nan
    from datetime import date
    unix=(date(2025,9,1)-date(1970,1,1)).days
    t=np.full(shape,unix,dtype="int32");t[0,2]=0
    m.add(base,old,joint,new,age,age,a,b,d,t)
    assert m.count["fixed237_both"]==4
    assert m.count["fixed237_biomass_only"]==1
    assert m.count["fixed237_date_only"]==1
    print("PASS_SYNTHETIC_244_STRICT_SGD3_COHORT_INDEX_CROSS_CLASS")
if __name__=="__main__":synthetic_test()
