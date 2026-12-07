#!/usr/bin/env python3
"""PR237: measure an ACTUAL same-pixel overlap of #235 fixed no-event cohort
and #214 five-source SIS/basal/DGV joint validity.

This is NOT a model of net biomass growth or a source reread from scratch.
"""
from collections import Counter
import numpy as np

SPR_EDGES=(0,.2,.4,.6,.8,1.00001)
class FixedJoint237:
    def __init__(self):
        self.n=Counter()
        self.spruce=Counter()
        self.blocks=Counter()
    def add(self,base,yearbits,joint,spruce,transform,window):
        if not (base.shape==yearbits.shape==joint.shape==spruce.shape):
            raise ValueError("Invalid source geometry: masks are not same size")
        if abs(transform.a-25)>1e-8 or abs(transform.e+25)>1e-8:
            raise ValueError("Require validated EPSG3006 north-up 25m target grid")
        if np.any(joint&~base):
            raise ValueError("Joint #214 cells must be subset of original #189 population")
        if np.any(base&(~np.isfinite(spruce)|(spruce<0)|(spruce>1))):
            raise ValueError("2015 species fractions invalid on baseline cells")
        # EXACTLY the historical #235 fixed cohort selection
        fixed=base&(yearbits==0)
        overlap=fixed&joint
        self.n["base"]+=int(base.sum())
        self.n["fixed235"]+=int(fixed.sum())
        self.n["joint214"]+=int(joint.sum())
        self.n["overlap"]+=int(overlap.sum())
        self.n["fixed_no_joint"]+=int((fixed&~joint).sum())
        self.n["joint_with_event_2003_2018"]+=int((joint&~fixed).sum())
        self.n["baseline_event_2003_2018"]+=int((base&~fixed).sum())
        self.n["no_event_and_no_joint"]+=int((base&~joint&fixed).sum())
        if overlap.any():
            g=np.searchsorted(np.asarray(SPR_EDGES[1:-1]),spruce[overlap],side="right")
            for idx,cnt in enumerate(np.bincount(g,minlength=5)):
                self.spruce[str(idx)]+=int(cnt)
            rr,cc=np.nonzero(overlap)
            x=transform.c+(window.col_off+cc+.5)*25
            y=transform.f-(window.row_off+rr+.5)*25
            bx=np.floor(x/20000).astype("int32")
            by=np.floor(y/20000).astype("int32")
            pairs,counts=np.unique(np.stack((bx,by),axis=1),axis=0,return_counts=True)
            for pair,count in zip(pairs,counts):
                self.blocks[tuple(int(v) for v in pair)]+=int(count)
    def report(self):
        c=self.n
        if not c["base"] or not c["overlap"]:raise ValueError("No real overlapping cells")
        if c["fixed235"]+c["baseline_event_2003_2018"]!=c["base"]:
            raise ValueError("Fixed cohort and registered harvest don't partition source")
        if c["overlap"]+c["fixed_no_joint"]!=c["fixed235"]:
            raise ValueError("Overlap and missing covariates don't partition fixed cohort")
        if c["overlap"]+c["joint_with_event_2003_2018"]!=c["joint214"]:
            raise ValueError("Overlap and earlier events don't partition joint source")
        if sum(self.spruce.values())!=c["overlap"]:
            raise ValueError("Spruce grouping not exhaustive")
        if sum(self.blocks.values())!=c["overlap"]:
            raise ValueError("20km grouping not exhaustive")
        low=max(0,c["fixed235"]+c["joint214"]-c["base"])
        upper=min(c["fixed235"],c["joint214"])
        if not low<=c["overlap"]<=upper:
            raise ValueError("Measured intersection is outside inclusion-exclusion bounds")
        return {
         "status":"REAL_EXACT_2003_2018_NO_RECORDED_HARVEST_AND_JOINT_SIS_STRUCTURE_SAME_CELL_OVERLAP_NOT_GROWTH",
         "analysis_crs":"EPSG:3006","cell_size_m":25,
         "source_2015_native_crs":"EPSG:3006","source_2015_cell_size_m":12.5,
         "source_SGD2_native_crs":"EPSG:3006","source_SGD2_cell_size_m":10,
         "source_SIS_native_crs":"EPSG:3006","source_SIS_cell_size_m":10,
         "source_grids_already_fully_warped_to_same_target":True,
         "joint_sources":"SIS_pine, SIS_spruce, basal_area_omdrev2, DGV_2015, DGV_SGD2",
         "cohort_rule_fixed235":"same existing original valid paired biomass and species forest cells AND zero registered harvest yearbits 2003-2018",
         "same_cell_measured_not_inferred_bounds":True,
         "base_cells":int(c["base"]),"fixed235_cells":int(c["fixed235"]),
         "joint214_cells":int(c["joint214"]),
         "exact_joint_fixed_overlap_cells":int(c["overlap"]),
         "exact_joint_fixed_overlap_ha":c["overlap"]*.0625,
         "fixed235_missing_joint_sources_cells":int(c["fixed_no_joint"]),
         "joint214_with_registered_event_2003_2018_cells":int(c["joint_with_event_2003_2018"]),
         "registered_event_excluded_from_original_baseline_cells":int(c["baseline_event_2003_2018"]),
         "previous_mathematical_lower_bound":int(low),
         "previous_mathematical_upper_bound":int(upper),
         "spruce_share_2015_bins":[
            {"min":SPR_EDGES[i],"max":min(1.,SPR_EDGES[i+1]),
             "cells":int(self.spruce[str(i)])}
             for i in range(5)],
         "geographic_20km_block_cell_counts_sorted":sorted(
             [int(v) for v in self.blocks.values()],reverse=True),
         "spatial_block_positions_published":False,
         "no_recorded_event_means_proven_unharvested":False,
         "verified_age_2015_or_SGD2_observation_used":False,
         "SIS_physical_units_or_observation_year_certified":False,
         "biological_growth_2003_2018_estimated":False,
         "no_2010_biomass_or_species_used":True,
         "model_v2_created":False
        }
def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    g=FixedJoint237()
    base=np.ones((5,5),bool)
    joint=base.copy();joint[0,0]=False;joint[1,2]=False
    bits=np.zeros((5,5),dtype="uint32");bits[0,1]=1;bits[2,2]=2
    spr=np.linspace(0,1,25).reshape(5,5)
    g.add(base,bits,joint,spr,from_origin(600000,7400000,25,25),Window(0,0,5,5))
    r=g.report()
    assert r["base_cells"]==25
    assert r["fixed235_cells"]==23
    assert r["joint214_cells"]==23
    assert r["exact_joint_fixed_overlap_cells"]==21
    assert r["joint214_with_registered_event_2003_2018_cells"]==2
    assert r["fixed235_missing_joint_sources_cells"]==2
    assert r["same_cell_measured_not_inferred_bounds"] is True
    print("PASS_SYNTHETIC_237_TRUE_PIXEL_INTERSECTION")
if __name__=="__main__":synthetic_test()
