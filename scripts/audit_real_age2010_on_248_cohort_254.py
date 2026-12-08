"""PR254 actual pixelwise 2010 age overlap on EXACT PR248 forest cohort.

The 2010 age input is independent of the 2010 biomass raster.
This is only historical predictor coverage, NOT biomass growth.
"""
from collections import Counter
import numpy as np

AGE_EDGES=(0,20,40,60,80,100,140,200,300)
class HistoricalAge254:
    def __init__(self):
        self.counts=Counter()
        self.blocks=Counter()
        self.hist=Counter()
        self.sum_age=0.0
    def add(self,base,oldbits,joint,newbits,pine2025,spruce2025,
            biomass2025,indexday,age2010,transform,window):
        vals=(base,oldbits,joint,newbits,pine2025,spruce2025,biomass2025,indexday,age2010)
        if len({v.shape for v in vals})!=1:
            raise ValueError("Age and model mask windows must be identical")
        if transform.a!=25 or transform.e!=-25 or abs(transform.b)>1e-10 or abs(transform.d)>1e-10:
            raise ValueError("Expected north-up EPSG:3006 25m grid")
        if np.any(joint & ~base):
            raise ValueError("Joint mask is not subset of paired source cells")
        # EXACT equivalent eligibility predicate to Decision248.add, same inputs and windows.
        valid2025=(np.isfinite(pine2025)&(pine2025>0)&(pine2025<300)&
                   np.isfinite(spruce2025)&(spruce2025>0)&(spruce2025<300))
        from datetime import date
        first=(date(2025,1,1)-date(1970,1,1)).days
        last=(date(2026,1,1)-date(1970,1,1)).days
        selected=(joint&(oldbits==0)&(newbits==0)&valid2025&
                  np.isfinite(biomass2025)&(biomass2025>=0)&
                  (indexday>=first)&(indexday<last))
        if not selected.any():return
        valid=np.isfinite(age2010)&(age2010>0)&(age2010<300)
        zero=selected&np.isfinite(age2010)&(age2010==0)
        negative=selected&np.isfinite(age2010)&(age2010<0)
        invalid=selected&~valid
        okay=selected&valid
        self.counts["selected"]+=int(selected.sum())
        self.counts["valid"]+=int(okay.sum())
        self.counts["zero"]+=int(zero.sum())
        self.counts["negative"]+=int(negative.sum())
        self.counts["nodata_or_nonfinite"]+=int((selected&~np.isfinite(age2010)).sum())
        self.counts["above_or_equal_300"]+=int((selected&np.isfinite(age2010)&(age2010>=300)).sum())
        self.sum_age+=float(np.sum(age2010[okay],dtype="float64"))
        bins=np.searchsorted(np.asarray(AGE_EDGES[1:]),age2010[okay],side="right")
        for idx,cnt in enumerate(np.bincount(bins,minlength=len(AGE_EDGES))):
            self.hist[str(idx)]+=int(cnt)
        rr,cc=np.nonzero(selected)
        east=transform.c+(window.col_off+cc+.5)*25
        north=transform.f-(window.row_off+rr+.5)*25
        good=valid[rr,cc]
        block=np.stack((np.floor(east/20000).astype("int32"),np.floor(north/20000).astype("int32")),axis=1)
        for coordinates in np.unique(block,axis=0):
            q=np.all(block==coordinates,axis=1)
            key=tuple(map(int,coordinates))
            self.blocks[(key,"total")]+=int(q.sum())
            self.blocks[(key,"valid")]+=int(np.count_nonzero(q&good))
    def report(self,strict=True):
        c=self.counts
        if strict and c["selected"]!=75423:
            raise ValueError(f"Exact #248 population not reproduced: {c['selected']}")
        if c["valid"]+c["zero"]+c["negative"]+c["nodata_or_nonfinite"]+c["above_or_equal_300"]!=c["selected"]:
            raise ValueError("Age status partition not exhaustive")
        if sum(self.hist.values())!=c["valid"]:
            raise ValueError("Age histogram does not close")
        names=sorted({x for x,t in self.blocks})
        blocks=[{"east_20km":k[0],"north_20km":k[1],
                 "selected_cells":int(self.blocks[(k,"total")]),
                 "valid_2010_age_cells":int(self.blocks[(k,"valid")])} for k in names]
        if sum(b["selected_cells"] for b in blocks)!=c["selected"]:
            raise ValueError("Spatial blocks do not close")
        return {
          "status":"REAL_SLU_2010_MODELED_AGE_ON_EXACT_248_CELLS_NOT_GROWTH",
          "cohort":"Exactly same #248 selection using #189 real cell masks",
          "analysis_crs":"EPSG:3006","cell_size_m":25,
          "source_age2010_native_crs":"EPSG:3021","source_age2010_native_cell_m":25,
          "full_raster_grid_reprojected_to_actual_25m_analysis_grid":True,
          "age_resampling":"nearest",
          "selected_cells":int(c["selected"]),
          "age_valid_cells":int(c["valid"]),
          "age_zero_cells":int(c["zero"]),
          "age_negative_cells":int(c["negative"]),
          "age_nodata_or_nonfinite_cells":int(c["nodata_or_nonfinite"]),
          "age_above_or_equal_300_cells":int(c["above_or_equal_300"]),
          "age_histogram_bins":[{"min_inclusive":AGE_EDGES[i],
                                 "max_exclusive":AGE_EDGES[i+1] if i+1<len(AGE_EDGES) else None,
                                 "cells":int(self.hist[str(i)])}
                                for i in range(len(AGE_EDGES))],
          "mean_modelled_age2010_on_valid_cells":float(self.sum_age/c["valid"]) if c["valid"] else None,
          "blocks":blocks,
          "age_2010_observed_field_age":False,
          "age_2010_is_2015_age":False,
          "2025_age_used_only_to_define_existing_benchmark_mask":True,
          "2025_age_admissible_as_2018_growth_predictor":False,
          "independent_field_validation":False,
          "physical_biomass_growth_model_created":False,
          "not_full_municipality":True
        }

def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    s=HistoricalAge254()
    t=from_origin(600000,7400000,25,25)
    a=np.ones((3,4),dtype=bool)
    z=np.zeros((3,4),dtype="uint32")
    age=np.array([[10,0,45,77],[np.nan,25,150,299],[80,90,200,-1]],dtype=float)
    from datetime import date
    scan=np.full((3,4),(date(2025,8,1)-date(1970,1,1)).days,dtype="int32")
    s.add(a,z,a,z,np.full((3,4),65.0),np.full((3,4),66.0),
          np.full((3,4),95.0),scan,age,t,Window(0,0,4,3))
    r=s.report(strict=False)
    assert r["selected_cells"]==12
    assert r["age_valid_cells"]==9
    assert r["age_zero_cells"]==1
    assert r["age_negative_cells"]==1
    assert r["age_nodata_or_nonfinite_cells"]==1
    assert sum(q["cells"] for q in r["age_histogram_bins"])==9
    print("PASS_SYNTHETIC_AGE2010_SAME_COHORT_254")
if __name__=="__main__":synthetic_test()
