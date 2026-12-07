#!/usr/bin/env python3
"""PR238: 2025 SLU age product VALIDITY on the exact #237 forest cohort.

2025 age is never an observed 2015/SGD2 stand age. No 2019-2025
registered harvest data were joined, so backdating is prohibited.
"""
from __future__ import annotations
from collections import Counter
import numpy as np
BINS=(0,10,20,40,60,80,100,120,160,250,float("inf"))
class Age2025Support238:
    def __init__(self):
        self.rows={k:{"counts":Counter(),"hist":Counter(),"sum":0.0,"sum2":0.0}
                   for k in ("pine2025","spruce2025")}
        self.support=Counter()
        self.by_spruce={k:Counter() for k in ("pine2025","spruce2025","both")}
    def add(self,base,yearbits,joint,spruce,ages):
        if any(x.shape!=base.shape for x in (yearbits,joint,spruce,*ages.values())):
            raise ValueError("Mismatch in 25m EPSG3006 raster geometry")
        if set(ages)!={"pine2025","spruce2025"}:raise ValueError("Age source mismatch")
        if np.any(joint&~base):raise ValueError("Joint #237 mask not subset of source")
        target=joint&(yearbits==0)
        self.support["#237"]+=int(target.sum())
        valid={}
        for name,arr in ages.items():
            vals=arr[target]
            ok=np.isfinite(vals)&(vals>0)&(vals<300)
            zeros=int(np.count_nonzero(np.isfinite(vals)&(vals==0)))
            invalid=int(np.count_nonzero(~ok))-zeros
            row=self.rows[name]
            row["counts"]["valid"]+=int(ok.sum())
            row["counts"]["zero"]+=zeros
            row["counts"]["nodata_or_out_of_range"]+=invalid
            if ok.any():
                v=vals[ok]
                row["sum"]+=float(v.sum(dtype="float64"))
                row["sum2"]+=float(np.square(v,dtype="float64").sum(dtype="float64"))
                bins=np.searchsorted(np.asarray(BINS[1:-1]),v,side="right")
                for i,n in enumerate(np.bincount(bins,minlength=len(BINS)-1)):
                    row["hist"][str(i)]+=int(n)
            valid[name]=np.isfinite(arr)&(arr>0)&(arr<300)
        both=target&valid["pine2025"]&valid["spruce2025"]
        self.support["both"]+=int(both.sum())
        self.support["neither"]+=int((target&~valid["pine2025"]&~valid["spruce2025"]).sum())
        self.support["pine_only"]+=int((target&valid["pine2025"]&~valid["spruce2025"]).sum())
        self.support["spruce_only"]+=int((target&~valid["pine2025"]&valid["spruce2025"]).sum())
        sbin=np.searchsorted(np.array([.2,.4,.6,.8]),spruce,side="right")
        for key,m in (("pine2025",target&valid["pine2025"]),
                      ("spruce2025",target&valid["spruce2025"]),("both",both)):
            for idx,n in enumerate(np.bincount(sbin[m],minlength=5)):
                self.by_spruce[key][str(idx)]+=int(n)
    def report(self):
        n=int(self.support["#237"])
        if n<100:raise ValueError("No substantial existing #237 real source intersection")
        if (self.support["both"]+self.support["neither"]+
            self.support["pine_only"]+self.support["spruce_only"])!=n:
            raise ValueError("Overlap mask partition failed")
        out={}
        for name,row in self.rows.items():
            c=row["counts"]
            if sum(c.values())!=n:raise ValueError("Age 2025 source classes do not sum")
            if sum(row["hist"].values())!=c["valid"]:raise ValueError("Age source histogram is incomplete")
            mean=row["sum"]/c["valid"] if c["valid"] else None
            variance=max(0.,row["sum2"]/c["valid"]-mean*mean) if mean is not None else None
            out[name]={"valid_cells":int(c["valid"]),"zeros":int(c["zero"]),
                "missing_or_out_of_range":int(c["nodata_or_out_of_range"]),
                "source_raw_mean":mean,"source_raw_sd":variance**.5 if variance is not None else None,
                "hist_edges_2025_age_product_raw":[float(a) if np.isfinite(a) else None for a in BINS],
                "hist_cells":[int(row["hist"][str(i)]) for i in range(len(BINS)-1)],
                "valid_by_2015_spruce_share_bin":[int(self.by_spruce[name][str(i)]) for i in range(5)]}
            if sum(out[name]["valid_by_2015_spruce_share_bin"])!=c["valid"]:
                raise ValueError("Age 2025 source cells missing spruce strata")
        if sum(int(self.by_spruce["both"][str(i)]) for i in range(5))!=self.support["both"]:
            raise ValueError("Both-age group strata incomplete")
        return {"status":"REAL_2025_AGE_PRODUCT_PIXEL_COVERAGE_ON_FIXED_2003_2018_NO_RECORDED_HARVEST_AND_SIS_COHORT_NOT_HISTORIC_AGE",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_age_products":"SLU skogsålder 2025 PINE_AGE_2025.tif and SPRUCE_AGE_2025.tif; separate from SGD2 age",
            "native_age_crs":"EPSG:3006","native_age_cell_m":10,
            "age_grid_fully_warped_to_actual_25m_analysis_grid":True,
            "source_2025_is_2015_or_SGD2_observed_age":False,
            "fixed_without_registered_2003_2018_event_2025_undisturbed":False,
            "registered_2019_2025_harvests_checked":False,
            "single_year_age_backcast_2015_or_2018_computed":False,
            "age_model_units_and_semantics_verified_for_growth":False,
            "source_nominal_year":2025,
            "matched_fixed_joint_237_cells":n,
            "pine_and_spruce_valid_cells":int(self.support["both"]),
            "pine_only_cells":int(self.support["pine_only"]),
            "spruce_only_cells":int(self.support["spruce_only"]),
            "neither_valid_cells":int(self.support["neither"]),
            "both_by_2015_spruce_share_bin":[int(self.by_spruce["both"][str(i)]) for i in range(5)],
            "sources":out,"no_2010_biomass_used":True,
            "true_annual_biomass_growth_estimated":False,"physical_v2_generated":False}
def synthetic_test():
    m=Age2025Support238()
    v=np.full((10,12),60.,dtype="float64")
    v[0,0]=0
    m.add(np.ones(v.shape,bool),np.zeros(v.shape,dtype="uint32"),
          np.ones(v.shape,bool),np.full(v.shape,.4),{"pine2025":v,"spruce2025":v+1})
    r=m.report()
    assert r["matched_fixed_joint_237_cells"]==120
    assert r["sources"]["pine2025"]["zeros"]==1
    assert r["sources"]["spruce2025"]["valid_cells"]==120
    assert r["pine_and_spruce_valid_cells"]==119
    assert not r["registered_2019_2025_harvests_checked"]
    print("PASS_SYNTHETIC_238_2025_AGE_PRODUCTS_NOT_HISTORIC_AGE")
if __name__=="__main__":synthetic_test()
