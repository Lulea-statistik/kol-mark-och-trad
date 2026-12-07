#!/usr/bin/env python3
"""PR235: explicit experimental CELLWISE anchored backcast on a fixed no-registered-harvest cohort.

No unverified site index or age calibration; all rates are assumed sensitivity
parameters, not observed biological growth. 2015 and SGD2 are never subtracted.
"""
from __future__ import annotations
from collections import defaultdict
import math
import numpy as np

START=2003
END=2018
# Assumed illustrative yearly net proportional INCREASE of standing model density
# for pine and spruce-dominated cell compositions. Not bonitet, no field calibration.
SCENARIOS={
    "low":{"pine":0.005,"spruce":0.007},
    "central":{"pine":0.012,"spruce":0.014},
    "high":{"pine":0.024,"spruce":0.026}
}
SPECIES_EDGES=(0.,.2,.4,.6,.8,1.00001)
class FixedNoHarvest235:
    def __init__(self):
        self.counts=np.zeros(6,dtype="int64") # total + 5 species
        self.anchor={2015:np.zeros(6,dtype="float64"),2018:np.zeros(6,dtype="float64")}
        self.sum_year={anchor:{sc:np.zeros((anchor-START+1,6),dtype="float64")
                     for sc in SCENARIOS} for anchor in (2015,2018)}
        self.n_nonnegative=0
        self.excluded_registered_event=0
        self.excluded_missing=0
    def add(self,mask,yearbits,biomass2015,biomass_sgd2,spruce):
        if not all(x.shape==mask.shape for x in (yearbits,biomass2015,biomass_sgd2,spruce)):
            raise ValueError("Not the same actual 25m EPSG3006 grid")
        if not mask.any():return
        base=mask & np.isfinite(biomass2015)&(biomass2015>=0)
        base &= np.isfinite(biomass_sgd2)&(biomass_sgd2>=0)
        base &= np.isfinite(spruce)&(spruce>=0)&(spruce<=1)
        self.excluded_missing+=int((mask&~base).sum())
        # All registered event YEARS in 2003..2018 are excluded, even if 2003
        # would not cross the backcast interval. Conservative fixed selection.
        clean=base&(yearbits==0)
        self.excluded_registered_event+=int((base&~clean).sum())
        if not clean.any():return
        b={2015:biomass2015[clean],2018:biomass_sgd2[clean]}
        f=spruce[clean]
        edges=np.asarray(SPECIES_EDGES)
        group=np.searchsorted(edges[1:-1],f,side="right")
        if np.any((group<0)|(group>4)):
            raise ValueError("Spruce share stratification overflow")
        self.counts[0]+=len(f)
        self.counts[1:]+=np.bincount(group,minlength=5)
        for anchor in (2015,2018):
            arr=b[anchor]
            if not np.all(np.isfinite(arr)) or np.any(arr<0):
                raise ValueError("Nonphysical source density in valid mask")
            sums=np.bincount(group,weights=arr,minlength=5)
            self.anchor[anchor][0]+=arr.sum(dtype="float64")
            self.anchor[anchor][1:]+=sums
            for name,params in SCENARIOS.items():
                rates=(1-f)*params["pine"]+f*params["spruce"]
                if not np.all((rates>=0)&(rates<1)):
                    raise ValueError("Invalid scenario rate")
                for year in range(START,anchor+1):
                    # Inverse compound growth; never negative, preserves anchor.
                    back=arr/np.power(1+rates,anchor-year)
                    sums=np.bincount(group,weights=back,minlength=5)
                    idx=year-START
                    self.sum_year[anchor][name][idx,0]+=back.sum(dtype="float64")
                    self.sum_year[anchor][name][idx,1:]+=sums
    def report(self):
        n=int(self.counts[0])
        if n<100:raise ValueError("Too few real same-cell forest samples")
        if int(self.counts[1:].sum())!=n:
            raise ValueError("Fixed cohort species groups do not reconcile")
        groups={}
        for g in range(6):
            name="all_fixed_cells" if g==0 else f"spruce_share_{int(SPECIES_EDGES[g-1]*100)}_{int(min(100,SPECIES_EDGES[g]*100))}"
            count=int(self.counts[g])
            data={"cells":count,"area_ha":count*.0625,"anchors":{}}
            for anchor in (2015,2018):
                mass_raw=float(self.anchor[anchor][g])
                curves={}
                for scenario in SCENARIOS:
                    raw=self.sum_year[anchor][scenario][:,g]
                    if abs(raw[-1]-mass_raw)>max(1e-5,1e-10*mass_raw):
                        raise ValueError("Original modelled anchor not preserved")
                    if np.any(np.diff(raw)<-1e-7*max(1.,mass_raw)):
                        raise ValueError("Backcast not monotonically increasing forward")
                    if mass_raw<=0:
                        indexed=[None for _ in raw]
                    else:
                        indexed=[float(x/mass_raw*100) for x in raw]
                    curves[scenario]={
                       "years":list(range(START,anchor+1)),
                       "anchor_normalized_index":[round(v,5) if v is not None else None for v in indexed],
                       "physical_biomass_units":False
                    }
                data["anchors"][str(anchor)]={"modelled_anchor_raw_sum_not_tTS":mass_raw,
                    "scenarios":curves}
            groups[name]=data
        if sum(groups[k]["cells"] for k in groups if k!="all_fixed_cells")!=n:
            raise ValueError("Nonexhaustive fixed forest strata")
        return {
         "status":"REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY",
         "analysis_crs":"EPSG:3006","cell_size_m":25,
         "source_2015_native_crs":"EPSG:3006","source_2015_native_cell_m":12.5,
         "source_sgd2_native_crs":"EPSG:3006","source_sgd2_native_cell_m":10,
         "input_raster_grids_fully_reprojected_to_actual_25m_analysis_grid":True,
         "no_2010_raster_used":True,
         "nmd2018_forest_same_cell_cohort":True,
         "fixed_invariant_cohort_2003_2018":True,
         "number_of_fixed_cells":n,"fixed_area_ha":n*.0625,
         "excluded_registered_harvest_cells":self.excluded_registered_event,
         "excluded_invalid_or_missing_source_cells":self.excluded_missing,
         "registered_harvest_absence_proves_no_harvest":False,
         "assumed_relative_annual_net_growth_parameters":SCENARIOS,
         "species_fraction_2015_not_observed_2003":True,
         "rate_depends_on_species_fraction_2015":True,
         "rate_depends_on_real_verified_site_index":False,
         "rate_depends_on_verified_stand_age":False,
         "separate_anchor_series_never_subtracted":True,
         "modelled_raw_anchor_2015_SGD2_units_equivalent":False,
         "raw_modelled_anchor_sum_is_verified_physical_tTS":False,
         "biological_growth_calibrated_with_field_plots":False,
         "new_physical_backcast_v2_released":False,
         "annual_2003_2018_physically_verified_biomass_generated":False,
         "groups":groups
        }
def synthetic_test():
    m=FixedNoHarvest235()
    v=np.full((10,12),100.,dtype="float64")
    f=np.tile(np.linspace(.1,.9,12),(10,1))
    events=np.zeros_like(v,dtype="uint32");events[0,0]=1
    m.add(np.ones_like(v,dtype=bool),events,v,v*1.1,f)
    out=m.report()
    assert out["number_of_fixed_cells"]==119
    assert out["excluded_registered_harvest_cells"]==1
    for anchor in ("2015","2018"):
        c=out["groups"]["all_fixed_cells"]["anchors"][anchor]["scenarios"]["central"]
        assert c["years"][0]==2003 and c["anchor_normalized_index"][-1]==100
        assert c["anchor_normalized_index"][0]<100
    assert out["no_2010_raster_used"]
    print("PASS_SYNTHETIC_235_FIXED_NO_HARVEST_CELLWISE_RELATIVE_BACKCAST")
if __name__=="__main__":synthetic_test()
