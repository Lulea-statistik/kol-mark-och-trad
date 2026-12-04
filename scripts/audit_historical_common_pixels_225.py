#!/usr/bin/env python3
"""PR225: genuine pixelwise validity intersections on a common EPSG:3006 25m pilot grid.

Counts only: original 2010 modelled biomass presence, 2015 height, SGD2 volume
and height, alongside 2015 species, both biomass products, age-free basal/SIS.
None of these represent 2003 observations or reliable true stand age.
"""
from collections import Counter
import numpy as np
NAMES=("biomass2010","height2015","volume_sgd2","height_sgd2")
class CountOverlap:
    def __init__(self):
        self.by_cohort={k:Counter() for k in ("nmd2018_forest","paired_biomass_species","five_structural_variables")}
    def add(self,cohort,mask,values):
        if cohort not in self.by_cohort:raise ValueError("Unexpected cohort")
        n=int(np.count_nonzero(mask))
        c=self.by_cohort[cohort]
        c["cells"]+=n
        if not n:return
        valid={}
        for name in NAMES:
            if name not in values:raise ValueError("Missing real source raster "+name)
            arr=values[name]
            if arr.shape!=mask.shape:raise ValueError("Misaligned source grid "+name)
            valid[name]=np.isfinite(arr)&(arr>=0)
            c[name+"_valid"]+=int(np.count_nonzero(mask&valid[name]))
            c[name+"_positive"]+=int(np.count_nonzero(mask&valid[name]&(arr>0)))
            c[name+"_zero"]+=int(np.count_nonzero(mask&valid[name]&(arr==0)))
        v10=valid["biomass2010"]
        v15=valid["height2015"]
        v2=valid["volume_sgd2"]&valid["height_sgd2"]
        c["2010_and_2015_height"]+=int(np.count_nonzero(mask&v10&v15))
        c["2010_and_SGD2_volume_height"]+=int(np.count_nonzero(mask&v10&v2))
        c["2015_height_and_SGD2_volume_height"]+=int(np.count_nonzero(mask&v15&v2))
        c["all_four_new_layers"]+=int(np.count_nonzero(mask&v10&v15&v2))
    def report(self,source):
        out={}
        for group,c in self.by_cohort.items():
            n=int(c["cells"])
            for name in NAMES:
                if c[name+"_valid"]!=c[name+"_positive"]+c[name+"_zero"]:
                    raise ValueError("Zero and positive raster valid categories do not reconcile")
                if c[name+"_valid"]>n:raise ValueError("Source validity exceeds cohort")
            if c["all_four_new_layers"]>min((c[name+"_valid"] for name in NAMES),default=0):
                raise ValueError("Joint validity exceeds its marginals")
            out[group]={"cells":n,"area_ha":n*.0625,"counts":dict(c),
                        "sampled_25m_cells_not_municipal_total":True}
        if out["five_structural_variables"]["cells"]>out["paired_biomass_species"]["cells"]:
            raise ValueError("Five-structure cohort is not a subset of base")
        return {
            "status":"REAL_ORIGINAL_2010_AND_2015_SGD2_PIXELWISE_VALIDITY_ON_SHARED_FOREST_SAMPLE_NOT_HISTORICAL_STOCK",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "source2010_native_crs":"EPSG:3021","source2010_native_cell_m":25,
            "new_layer_native_crs":"EPSG:3006",
            "new_layer_native_cell_m":{"height2015":12.5,"volume_sgd2":10,"height_sgd2":10},
            "source2010_pixels_fully_reprojected_to_actual_analysis_grid":True,
            "nmd2018_forest_mask_derived_in_native_10m_before_25m_warp":True,
            "source_validity_is_not_positive_forest_or_synchronized_age":True,
            "zero_and_nodata_counted_separately":True,
            "additional_original_sources":source,
            "cohorts":out,
            "sampling_stride_not_municipal_full_population":True,
            "all_layers_not_acquired_same_calendar_year":True,
            "2010_reference_biomass_unit_or_components_verified":False,
            "no_2003_predictor_source_joined":True,
            "2025_stand_age_used":False,
            "annual_2003_2018_biomass_generated":False,
            "new_physical_model_v2_generated":False
        }
def synthetic_test():
    from numpy import array
    o=CountOverlap()
    d={"biomass2010":array([[0,1],[np.nan,2.]]),
       "height2015":array([[2,2],[2,2]]),
       "volume_sgd2":array([[0.,2.],[3.,np.nan]]),
       "height_sgd2":array([[0.,4.],[5.,6.]])}
    mask=array([[1,1],[1,1]],dtype=bool)
    o.add("nmd2018_forest",mask,d)
    o.add("paired_biomass_species",mask,d)
    o.add("five_structural_variables",mask,d)
    z=o.report({"synthetic":True})
    x=z["cohorts"]["paired_biomass_species"]["counts"]
    assert x["biomass2010_valid"]==3
    assert x["all_four_new_layers"]==2
    assert x["volume_sgd2_zero"]==1
    print("PASS_SYNTHETIC_225_COUNT_MASK_CLOSURE")
if __name__=="__main__":synthetic_test()
