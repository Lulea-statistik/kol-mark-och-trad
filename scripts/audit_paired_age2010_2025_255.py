"""PR255: real source-product age agreement, purely retrospective.

The 2010 and 2025 rasters are modelled and may encode different age
semantics. No reconstructed 2015/2018 age or physical biomass is emitted.
"""
from collections import Counter
import numpy as np

from audit_real_age2010_on_248_cohort_254 import HistoricalAge254,AGE_EDGES

BINS=((0,20),(20,40),(40,60),(60,80),(80,100),(100,140),(140,200),(200,300))

class PairedAge255(HistoricalAge254):
    def __init__(self):
        super().__init__()
        self.diffs={species:{"sum":0.0,"sum_abs":0.0,"sum_sq":0.0,
                             "within_10":0,"within_20":0,
                             "lower_than_2010":0,"total":0} for species in ("pine","spruce")}
        self.by_age={species:{i:{"n":0,"sum":0.0,"sum_abs":0.0,"within_20":0}
                              for i in range(len(BINS))}
                     for species in ("pine","spruce")}
        self.valid_per_block=Counter()
        self.block_diff=Counter()
        self.block_abs=Counter()
        self.block_valid=Counter()

    def add(self,base,oldbits,joint,newbits,pine2025,spruce2025,
            biomass2025,indexday,age2010,transform,window):
        super().add(base,oldbits,joint,newbits,pine2025,spruce2025,
                    biomass2025,indexday,age2010,transform,window)
        first=20089  # 2025-01-01 UnixDay
        last=20454   # 2026-01-01 UnixDay
        # The exact prior #248 selection; no inferred inclusion based on totals.
        good25=np.isfinite(pine2025)&(pine2025>0)&(pine2025<300)&np.isfinite(spruce2025)&(spruce2025>0)&(spruce2025<300)
        selected=joint&(oldbits==0)&(newbits==0)&good25&np.isfinite(biomass2025)&(biomass2025>=0)&(indexday>=first)&(indexday<last)
        valid=selected&np.isfinite(age2010)&(age2010>0)&(age2010<300)
        if not valid.any():return
        for species,a25 in (("pine",pine2025),("spruce",spruce2025)):
            # Compare products only; +15 is a NO-disturbance arithmetic comparator,
            # not an asserted stand trajectory or growth model.
            diff=np.asarray(a25[valid]-age2010[valid]-15,dtype="float64")
            acc=self.diffs[species]
            acc["total"]+=len(diff)
            acc["sum"]+=float(diff.sum())
            acc["sum_abs"]+=float(np.abs(diff).sum())
            acc["sum_sq"]+=float(np.square(diff).sum())
            acc["within_10"]+=int(np.sum(np.abs(diff)<=10))
            acc["within_20"]+=int(np.sum(np.abs(diff)<=20))
            acc["lower_than_2010"]+=int(np.sum(a25[valid]<age2010[valid]))
            age=age2010[valid]
            bins=np.searchsorted(np.asarray(AGE_EDGES[1:]),age,side="right")
            for ix in range(len(BINS)):
                choice=bins==ix
                if not choice.any():continue
                q=self.by_age[species][ix]
                q["n"]+=int(choice.sum())
                q["sum"]+=float(diff[choice].sum())
                q["sum_abs"]+=float(np.abs(diff[choice]).sum())
                q["within_20"]+=int(np.sum(np.abs(diff[choice])<=20))
        rr,cc=np.nonzero(valid)
        e=transform.c+(window.col_off+cc+.5)*25
        n=transform.f-(window.row_off+rr+.5)*25
        blocks=np.column_stack((np.floor(e/20000).astype("int32"),np.floor(n/20000).astype("int32")))
        dp=pine2025[valid]-age2010[valid]-15
        ds=spruce2025[valid]-age2010[valid]-15
        for block in np.unique(blocks,axis=0):
            m=np.all(blocks==block,axis=1)
            key=tuple(map(int,block))
            self.block_valid[key]+=int(m.sum())
            for species,d in (("pine",dp),("spruce",ds)):
                self.block_diff[(key,species)]+=float(d[m].sum())
                self.block_abs[(key,species)]+=float(np.abs(d[m]).sum())

    def report(self,strict=True):
        prior=super().report(strict=strict)
        n=prior["age_valid_cells"]
        species={}
        for name,acc in self.diffs.items():
            if acc["total"]!=n:raise ValueError("Pairs not aligned with age 2010 validity")
            species[name]={
              "paired_valid_cells":acc["total"],
              "reference_arithmetic_only":"age2025 - age2010 - 15",
              "mean_deviation_from_15yr_age_shift":acc["sum"]/n if n else None,
              "mae_deviation_from_15yr_age_shift":acc["sum_abs"]/n if n else None,
              "rmse_deviation_from_15yr_age_shift":(acc["sum_sq"]/n)**.5 if n else None,
              "within_10yr_deviation":acc["within_10"],
              "within_20yr_deviation":acc["within_20"],
              "2025_model_age_lower_than_2010_model_age_cells":acc["lower_than_2010"],
              "age2010_strata":[{
                  "min_age2010":edges[0],"max_age2010_exclusive":edges[1],
                  "cells":self.by_age[name][ix]["n"],
                  "mean_2025_minus_2010_minus15":self.by_age[name][ix]["sum"]/self.by_age[name][ix]["n"] if self.by_age[name][ix]["n"] else None,
                  "mean_absolute_deviation":self.by_age[name][ix]["sum_abs"]/self.by_age[name][ix]["n"] if self.by_age[name][ix]["n"] else None,
                  "within_20yr":self.by_age[name][ix]["within_20"],
                } for ix,edges in enumerate(BINS)]
            }
            if sum(x["cells"] for x in species[name]["age2010_strata"])!=n:
                raise ValueError("Nonexhaustive age strata")
        blocks=[]
        for item in prior["blocks"]:
            k=item["east_20km"],item["north_20km"]
            count=item["valid_2010_age_cells"]
            if self.block_valid[k]!=count:raise ValueError("Block pair count discrepancy")
            blocks.append({
                **item,
                "pine_mean_deviation_from_15yr":self.block_diff[(k,"pine")]/count if count else None,
                "spruce_mean_deviation_from_15yr":self.block_diff[(k,"spruce")]/count if count else None
            })
        return {
            "status":"REAL_PAIRED_2010_2025_AGE_PRODUCT_DIAGNOSTIC_NOT_AGE_RECONSTRUCTION",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_age_crs":"EPSG:3021",
            "same_248_cohort_cells":prior["selected_cells"],
            "valid_2010_age_cells":n,
            "mean_2010_model_age":prior["mean_modelled_age2010_on_valid_cells"],
            "species_2025":species,
            "geographic_blocks":blocks,
            "2025_ages_are_retrospective_diagnostics_only":True,
            "simple_15year_shift_is_not_a_validated_stand_age_model":True,
            "2025_ages_may_be_species_specific_and_differ_from_2010_age_semantics":True,
            "no_recorded_harvest_does_not_prove_no_other_disturbance":True,
            "2010_age_coverage_selection_bias_possible":True,
            "independent_field_stand_age_validation_completed":False,
            "not_a_growth_or_biomass_prediction":True,
        }

def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    from datetime import date
    s=PairedAge255()
    a=np.ones((2,3),bool)
    z=np.zeros((2,3),dtype="uint32")
    age=np.array([[30.,40.,0.],[60.,70.,np.nan]])
    pine=np.array([[45.,60.,55.],[75.,70.,80.]])
    spruce=np.array([[42.,51.,58.],[80.,75.,81.]])
    dateval=(date(2025,9,1)-date(1970,1,1)).days
    s.add(a,z,a,z,pine,spruce,np.full((2,3),100.),np.full((2,3),dateval),
          age,from_origin(600000,7400000,25,25),Window(0,0,3,2))
    r=s.report(strict=False)
    assert r["same_248_cohort_cells"]==6
    assert r["valid_2010_age_cells"]==4
    assert r["species_2025"]["pine"]["paired_valid_cells"]==4
    assert r["species_2025"]["pine"]["2025_model_age_lower_than_2010_model_age_cells"]==0
    assert r["species_2025"]["pine"]["within_10yr_deviation"]==3
    print("PASS_SYNTHETIC_AGE2010_2025_PAIR_DIAGNOSTIC_255")
if __name__=="__main__":synthetic_test()
