"""PR256: independent source-product consistency 2000/2005/2010.

Real raster input comes from already archived SLU forest-age GeoTIFFs.
All three are EPSG:3021 25 m originals, reprojected in the parent pilot.
This measures model agreement, never true stand growth.
"""
from collections import Counter
import numpy as np
from audit_real_age2010_on_248_cohort_254 import HistoricalAge254,AGE_EDGES

PAIRS=(("2000_2005","2000","2005",5),
       ("2005_2010","2005","2010",5),
       ("2000_2010","2000","2010",10))

class HistoricalTripleAge256(HistoricalAge254):
    def __init__(self):
        super().__init__()
        self.valid=Counter()
        self.pair={p:{"n":0,"sum":0.0,"abs_sum":0.0,"squares":0.0,
                      "within_10":0,"negative_delta":0} for p,*_ in PAIRS}
        self.by_age={p:{i:{"n":0,"sum":0.0,"abs_sum":0.0}
                        for i in range(len(AGE_EDGES)-1)} for p,*_ in PAIRS}
        self.by_block=Counter()
        self.by_block_diff=Counter()
    def add(self,base,oldbits,joint,newbits,pine2025,spruce2025,
            biomass2025,indexday,age2000,age2005,age2010,transform,window):
        super().add(base,oldbits,joint,newbits,pine2025,spruce2025,
                    biomass2025,indexday,age2010,transform,window)
        if age2000.shape!=age2010.shape or age2005.shape!=age2010.shape:
            raise ValueError("All three age rasters must share exact 25m window")
        from datetime import date
        first=(date(2025,1,1)-date(1970,1,1)).days
        last=(date(2026,1,1)-date(1970,1,1)).days
        good25=(np.isfinite(pine2025)&(pine2025>0)&(pine2025<300)&
                np.isfinite(spruce2025)&(spruce2025>0)&(spruce2025<300))
        selected=(joint&(oldbits==0)&(newbits==0)&good25&
                  np.isfinite(biomass2025)&(biomass2025>=0)&
                  (indexday>=first)&(indexday<last))
        ages={"2000":age2000,"2005":age2005,"2010":age2010}
        valid={k:selected&np.isfinite(v)&(v>0)&(v<300) for k,v in ages.items()}
        for name,mask in valid.items():
            self.valid[name]+=int(mask.sum())
        allthree=valid["2000"]&valid["2005"]&valid["2010"]
        self.valid["all_three"]+=int(allthree.sum())
        self.valid["2010_and_2000"]+=int((valid["2010"]&valid["2000"]).sum())
        self.valid["2010_and_2005"]+=int((valid["2010"]&valid["2005"]).sum())
        self.valid["missing_2000_among_valid_2010"]+=int((valid["2010"]&~valid["2000"]).sum())
        self.valid["missing_2005_among_valid_2010"]+=int((valid["2010"]&~valid["2005"]).sum())
        for label,fromyear,toyear,elapsed in PAIRS:
            mask=valid[fromyear]&valid[toyear]
            if not mask.any():continue
            av=np.asarray(ages[fromyear][mask],dtype="float64")
            bv=np.asarray(ages[toyear][mask],dtype="float64")
            diff=bv-av-elapsed
            q=self.pair[label]
            q["n"]+=len(diff);q["sum"]+=float(diff.sum())
            q["abs_sum"]+=float(np.abs(diff).sum())
            q["squares"]+=float(np.square(diff).sum())
            q["within_10"]+=int(np.sum(np.abs(diff)<=10))
            q["negative_delta"]+=int(np.sum(bv<av))
            bins=np.searchsorted(np.asarray(AGE_EDGES[1:]),ages["2010"][mask],side="right")
            # Age-class reporting is only eligible if age2010 is valid.
            for i in range(len(AGE_EDGES)-1):
                chosen=(bins==i)&valid["2010"][mask]
                if not chosen.any():continue
                q2=self.by_age[label][i];q2["n"]+=int(chosen.sum())
                q2["sum"]+=float(diff[chosen].sum());q2["abs_sum"]+=float(np.abs(diff[chosen]).sum())
            rr,cc=np.nonzero(mask)
            e=transform.c+(window.col_off+cc+.5)*25
            n=transform.f-(window.row_off+rr+.5)*25
            blocks=np.column_stack((np.floor(e/20000).astype("int32"),np.floor(n/20000).astype("int32")))
            for block in np.unique(blocks,axis=0):
                m=np.all(blocks==block,axis=1)
                k=tuple(map(int,block))
                self.by_block[(label,k)]+=int(m.sum())
                self.by_block_diff[(label,k)]+=float(diff[m].sum())
    def report(self,strict=True):
        prior=super().report(strict=strict)
        n=prior["age_valid_cells"]
        if self.valid["2010"]!=n:raise ValueError("2010 age denominator mismatch")
        if self.valid["2010_and_2000"]+self.valid["missing_2000_among_valid_2010"]!=n:
            raise ValueError("2000/2010 coverage does not partition")
        if self.valid["2010_and_2005"]+self.valid["missing_2005_among_valid_2010"]!=n:
            raise ValueError("2005/2010 coverage does not partition")
        if self.valid["all_three"]>min(self.valid[k] for k in ("2000","2005","2010")):
            raise ValueError("Impossible triple count")
        pairs={}
        for label,start,stop,elapsed in PAIRS:
            q=self.pair[label];z=q["n"]
            pairs[label]={
                "calendar_nominal_years":elapsed,"paired_valid_cells":z,
                "reference_difference":f"age_{stop} - age_{start} - {elapsed}",
                "mean_deviation_from_elapsed_years":q["sum"]/z if z else None,
                "mean_absolute_deviation":q["abs_sum"]/z if z else None,
                "rmse_deviation":(q["squares"]/z)**.5 if z else None,
                "within_plus_minus_10_years_cells":q["within_10"],
                "later_modelled_age_below_earlier_cells":q["negative_delta"],
                "strata_by_valid_age2010":[{"age2010_min":AGE_EDGES[i],
                    "age2010_max_exclusive":AGE_EDGES[i+1],
                    "cells":self.by_age[label][i]["n"],
                    "mean_deviation":self.by_age[label][i]["sum"]/self.by_age[label][i]["n"] if self.by_age[label][i]["n"] else None}
                    for i in range(len(AGE_EDGES)-1)],
                "blocks":[{"east_20km":k[0],"north_20km":k[1],"cells":cnt,
                  "mean_deviation":self.by_block_diff[(label,k)]/cnt}
                  for (lab,k),cnt in sorted(self.by_block.items()) if lab==label]
            }
            if sum(x["cells"] for x in pairs[label]["blocks"])!=z:
                raise ValueError("Block count mismatch "+label)
            if sum(x["cells"] for x in pairs[label]["strata_by_valid_age2010"])>z:
                raise ValueError("Strata exceeds paired age count")
        return {
            "status":"REAL_SLU_2000_2005_2010_AGE_PRODUCT_CONSISTENCY_NOT_OBSERVED_GROWTH",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_age_crs":"EPSG:3021","original_age_cell_m":25,
            "same_M1_M3_cohort_cells":prior["selected_cells"],
            "valid_2010_age_cells":n,
            "valid_by_product":{y:int(self.valid[y]) for y in ("2000","2005","2010")},
            "pair_overlap_with_valid_2010":{
              "2000":int(self.valid["2010_and_2000"]),
              "2005":int(self.valid["2010_and_2005"])
            },
            "valid_all_three_age_products_cells":int(self.valid["all_three"]),
            "pairs":pairs,
            "ages_are_model_products_not_independent_plot_data":True,
            "2000_to_2002_harvests_not_excluded_by_2003_to_2025_mask":True,
            "age_products_may_differ_in_method_and_semantics":True,
            "M1_M3_retrospective_selection_uses_2025_age_availability":True,
            "simple_elapsed_years_is_only_a_diagnostic_comparator":True,
            "independent_field_age_validation_done":False,
            "biomass_growth_or_physical_v2_estimated":False
        }

def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    from datetime import date
    s=HistoricalTripleAge256()
    shape=(2,3)
    a=np.ones(shape,bool);z=np.zeros(shape,dtype="uint32")
    age10=np.array([[40.,50.,0.],[70.,80.,np.nan]])
    age05=np.array([[35.,45.,40.],[68.,70.,70.]])
    age00=np.array([[30.,40.,35.],[65.,np.nan,60.]])
    day=(date(2025,9,1)-date(1970,1,1)).days
    s.add(a,z,a,z,np.full(shape,70.),np.full(shape,70.),np.full(shape,90.),
          np.full(shape,day),age00,age05,age10,from_origin(600000,7400000,25,25),
          Window(0,0,3,2))
    r=s.report(strict=False)
    assert r["same_M1_M3_cohort_cells"]==6
    assert r["valid_2010_age_cells"]==4
    assert r["valid_all_three_age_products_cells"]==3
    assert r["pairs"]["2000_2005"]["paired_valid_cells"]==4
    assert r["pairs"]["2005_2010"]["paired_valid_cells"]==4
    print("PASS_SYNTHETIC_AGE_THREE_EPOCH_MASK_256")
if __name__=="__main__":synthetic_test()
