#!/usr/bin/env python3
"""PR239: screen 2025 age sources against 2019-2025 SKS registered events
on EXACT #237 fixed no 2003-2018 event cohort. No historical age inferred.
"""
from __future__ import annotations
from collections import Counter
import numpy as np
class Post2018Age239:
    def __init__(self):
        self.c=Counter()
        self.by_year=Counter()
        self.age_by_year=Counter()
    def add(self,base,oldyearbits,joint,newyearbits,ages):
        if not (base.shape==oldyearbits.shape==joint.shape==newyearbits.shape==ages["pine2025"].shape==ages["spruce2025"].shape):
            raise ValueError("Different grid for existing and new event timeline")
        if np.any((newyearbits.astype("uint32") & ~np.uint32(127))!=0):
            raise ValueError("Unexpected event bits outside 2019-2025")
        if np.any(joint&~base):raise ValueError("Joint source outside existing baseline")
        fixed=joint&(oldyearbits==0)
        registered=fixed&(newyearbits!=0)
        unregistered=fixed&(newyearbits==0)
        valid={k:np.isfinite(v)&(v>0)&(v<300) for k,v in ages.items()}
        both=valid["pine2025"]&valid["spruce2025"]
        self.c["fixed_237"]+=int(fixed.sum())
        self.c["registered_any_post2018"]+=int(registered.sum())
        self.c["no_registered_post2018"]+=int(unregistered.sum())
        self.c["both2025_age_on_fixed"]+=int((fixed&both).sum())
        self.c["both2025_age_on_post2018_registered"]+=int((registered&both).sum())
        self.c["both2025_age_no_post2018_registered"]+=int((unregistered&both).sum())
        for species in ("pine2025","spruce2025"):
            self.c[species+"_valid_no_registered_2019_2025"]+=int((unregistered&valid[species]).sum())
            self.c[species+"_valid_with_registered_2019_2025"]+=int((registered&valid[species]).sum())
        for year in range(2019,2026):
            bit=np.uint16(1<<(year-2019))
            event=fixed & ((newyearbits & bit)!=0)
            self.by_year[str(year)]+=int(event.sum())
            self.age_by_year[str(year)]+=int((event&both).sum())
        self.c["repeated_event_year_cells"]+=int((fixed & (np.bitwise_and(newyearbits,newyearbits-1)!=0)&(newyearbits!=0)).sum())
    def report(self):
        c=self.c;n=int(c["fixed_237"])
        if n<100 or n!=c["registered_any_post2018"]+c["no_registered_post2018"]:
            raise ValueError("Original #237 cohort does not partition by post-2018 event")
        if c["both2025_age_on_fixed"]!=c["both2025_age_on_post2018_registered"]+c["both2025_age_no_post2018_registered"]:
            raise ValueError("Original #238 age support not partitioned")
        if sum(self.by_year.values()) < c["registered_any_post2018"]:
            raise ValueError("Post2018 per-year events less than distinct cells")
        return {"status":"REAL_SKS_2019_2025_REGISTERED_HARVEST_SCREEN_ON_2025_AGE_AND_FIXED_237_COHORT_NOT_HISTORIC_AGE",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_pilot_fixed_joint_cells":n,
            "registered_2019_2025_cells":int(c["registered_any_post2018"]),
            "no_registered_2019_2025_cells":int(c["no_registered_post2018"]),
            "registered_2019_2025_area_ha":c["registered_any_post2018"]*.0625,
            "no_registered_2019_2025_area_ha":c["no_registered_post2018"]*.0625,
            "both2025_age_on_fixed":int(c["both2025_age_on_fixed"]),
            "both2025_age_with_registered_2019_2025":int(c["both2025_age_on_post2018_registered"]),
            "both2025_age_without_registered_2019_2025":int(c["both2025_age_no_post2018_registered"]),
            "pine2025_valid_no_registered_2019_2025":int(c["pine2025_valid_no_registered_2019_2025"]),
            "spruce2025_valid_no_registered_2019_2025":int(c["spruce2025_valid_no_registered_2019_2025"]),
            "pine2025_valid_with_registered_2019_2025":int(c["pine2025_valid_with_registered_2019_2025"]),
            "spruce2025_valid_with_registered_2019_2025":int(c["spruce2025_valid_with_registered_2019_2025"]),
            "registered_event_cells_by_year_nonexclusive":{str(y):int(self.by_year[str(y)]) for y in range(2019,2026)},
            "registered_event_with_both_age_cells_by_year_nonexclusive":{str(y):int(self.age_by_year[str(y)]) for y in range(2019,2026)},
            "cells_with_multiple_registered_event_years":int(c["repeated_event_year_cells"]),
            "no_registered_event_means_proven_unharvested":False,
            "2019_2025_registry_completeness_certified":False,
            "2025_product_age_backdated_to_2015_or_2018":False,
            "2025_age_observed_at_SLU2015_or_SGD2_anchor":False,
            "age2025_source_model_annual_bias_certified":False,
            "independent_age_validation_completed":False,
            "biological_net_biomass_growth_estimated":False,
            "2010_reference_used":False,"physical_v2_generated":False}
def synthetic_test():
    m=Post2018Age239()
    base=np.ones((10,12),bool)
    bits=np.zeros((10,12),dtype="uint32");new=np.zeros((10,12),dtype="uint16")
    new[0,0]=1;new[0,1]=2;new[0,2]=3
    age=np.full((10,12),55.)
    age[0,1]=np.nan
    m.add(base,bits,base,new,{"pine2025":age,"spruce2025":age})
    r=m.report()
    assert r["original_pilot_fixed_joint_cells"]==120
    assert r["registered_2019_2025_cells"]==3
    assert r["both2025_age_with_registered_2019_2025"]==2
    assert r["cells_with_multiple_registered_event_years"]==1
    assert not r["2025_product_age_backdated_to_2015_or_2018"]
    print("PASS_SYNTHETIC_239_POST2018_HARVEST_AGE_MASK")
if __name__=="__main__":synthetic_test()
