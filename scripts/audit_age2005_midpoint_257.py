"""PR257: isolate 2005 mid-epoch product residual on SAME three-age cells.

No inference of biological growth, disturbance, independent field age, or true
age correction. Only a descriptive diagnostic of three modeled source products.
"""
from collections import Counter
import numpy as np
from audit_age2000_2005_2010_consistency_256 import HistoricalTripleAge256
from audit_real_age2010_on_248_cohort_254 import AGE_EDGES

class MidAge257(HistoricalTripleAge256):
    def __init__(self):
        super().__init__()
        self.stats={k:{"n":0,"sum":0.0,"abs":0.0,"sq":0.0}
                    for k in ("residual_2005","delta_2000_2005_minus_5","delta_2005_2010_minus_5","delta_2000_2010_minus_10")}
        self.midpoint_by_age=Counter()
        self.midpoint_by_age_sum=Counter()
        self.midpoint_by_block=Counter()
        self.midpoint_by_block_sum=Counter()
        self.negative_mid=0
    def add(self,base,oldbits,joint,newbits,pine2025,spruce2025,
            biomass2025,indexday,age2000,age2005,age2010,transform,window):
        super().add(base,oldbits,joint,newbits,pine2025,spruce2025,
                    biomass2025,indexday,age2000,age2005,age2010,transform,window)
        from datetime import date
        first=(date(2025,1,1)-date(1970,1,1)).days
        last=(date(2026,1,1)-date(1970,1,1)).days
        m=(joint&(oldbits==0)&(newbits==0)&
           np.isfinite(pine2025)&(pine2025>0)&(pine2025<300)&
           np.isfinite(spruce2025)&(spruce2025>0)&(spruce2025<300)&
           np.isfinite(biomass2025)&(biomass2025>=0)&
           (indexday>=first)&(indexday<last))
        for a in (age2000,age2005,age2010):
            m&=np.isfinite(a)&(a>0)&(a<300)
        if not m.any():return
        a,b,c=(np.asarray(x[m],dtype="float64") for x in (age2000,age2005,age2010))
        mid=b-(a+c)/2
        differences={
            "residual_2005":mid,
            "delta_2000_2005_minus_5":b-a-5,
            "delta_2005_2010_minus_5":c-b-5,
            "delta_2000_2010_minus_10":c-a-10
        }
        assert np.allclose(mid,(differences["delta_2000_2005_minus_5"]-differences["delta_2005_2010_minus_5"])/2)
        for key,d in differences.items():
            x=self.stats[key]
            x["n"]+=int(len(d));x["sum"]+=float(d.sum())
            x["abs"]+=float(np.abs(d).sum());x["sq"]+=float(np.square(d).sum())
        self.negative_mid+=int(np.sum(mid<0))
        bins=np.searchsorted(np.asarray(AGE_EDGES[1:]),c,side="right")
        for idx,cnt in enumerate(np.bincount(bins,minlength=len(AGE_EDGES))):
            self.midpoint_by_age[idx]+=int(cnt)
            self.midpoint_by_age_sum[idx]+=float(mid[bins==idx].sum())
        rr,cc=np.nonzero(m)
        bx=np.floor((transform.c+(window.col_off+cc+.5)*25)/20000).astype("int32")
        by=np.floor((transform.f-(window.row_off+rr+.5)*25)/20000).astype("int32")
        for k in np.unique(np.column_stack((bx,by)),axis=0):
            chosen=(bx==k[0])&(by==k[1])
            key=tuple(map(int,k))
            self.midpoint_by_block[key]+=int(chosen.sum())
            self.midpoint_by_block_sum[key]+=float(mid[chosen].sum())
    def report(self,strict=True):
        prior=super().report(strict=strict)
        n=prior["valid_all_three_age_products_cells"]
        if strict and n!=59224:raise ValueError("Measured #256 triple age population changed")
        if sum(self.midpoint_by_age.values())!=n or sum(self.midpoint_by_block.values())!=n:
            raise ValueError("Triple-only strata fail closure")
        stats={}
        for key,x in self.stats.items():
            if x["n"]!=n:raise ValueError("Non-comparable cross-period population")
            stats[key]={"cells":n,
                        "mean":x["sum"]/n if n else None,
                        "mean_absolute":x["abs"]/n if n else None,
                        "rmse":(x["sq"]/n)**.5 if n else None}
        assert abs(stats["residual_2005"]["mean"]-(stats["delta_2000_2005_minus_5"]["mean"]-stats["delta_2005_2010_minus_5"]["mean"])/2)<1e-8
        return {
            "status":"REAL_TRIPLE_COMMON_COHORT_2005_MIDPOINT_DIAGNOSTIC_NOT_CORRECTION",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_age_crs":"EPSG:3021",
            "exact_benchmark_cells":prior["same_M1_M3_cohort_cells"],
            "valid_all_three_cells":n,
            "midpoint_definition":"model_age2005 - (model_age2000 + model_age2010)/2",
            "negative_midpoint_residual_cells":self.negative_mid,
            "same_cell_period_statistics":stats,
            "by_age2010":[{"age_min":AGE_EDGES[i],
                           "age_max_exclusive":AGE_EDGES[i+1] if i+1<len(AGE_EDGES) else None,
                           "cells":int(self.midpoint_by_age[i]),
                           "mean_2005_midpoint_residual":self.midpoint_by_age_sum[i]/self.midpoint_by_age[i] if self.midpoint_by_age[i] else None}
                          for i in range(len(AGE_EDGES))],
            "by_20km_block":[{"east_block":k[0],"north_block":k[1],
                              "cells":v,"mean_2005_midpoint_residual":self.midpoint_by_block_sum[k]/v}
                             for k,v in sorted(self.midpoint_by_block.items())],
            "comparison_preceding_2003_harvests_missing":True,
            "source_products_are_not_field_observed_age":True,
            "low_midpoint_does_not_prove_2005_product_is_wrong":True,
            "retrospective_2025_selection_bias_possible":True,
            "no_physical_biomass_growth_or_age_correction":True
        }

def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    from datetime import date
    s=MidAge257()
    d=(date(2025,9,1)-date(1970,1,1)).days
    b=np.ones((2,2),dtype=bool)
    z=np.zeros((2,2),dtype="uint32")
    age00=np.array([[30.,40.],[50.,60.]])
    age05=np.array([[35.,42.],[45.,65.]])
    age10=np.array([[40.,50.],[60.,70.]])
    s.add(b,z,b,z,np.full((2,2),60.),np.full((2,2),60.),
          np.full((2,2),95.),np.full((2,2),d),
          age00,age05,age10,from_origin(600000,7400000,25,25),Window(0,0,2,2))
    r=s.report(strict=False)
    assert r["valid_all_three_cells"]==4
    assert r["negative_midpoint_residual_cells"]==2
    assert sum(x["cells"] for x in r["by_20km_block"])==4
    assert sum(x["cells"] for x in r["by_age2010"])==4
    assert abs(r["same_cell_period_statistics"]["residual_2005"]["mean"]+3.25)<1e-9
    print("PASS_SYNTHETIC_2005_MIDPOINT_257")

if __name__=="__main__":synthetic_test()
