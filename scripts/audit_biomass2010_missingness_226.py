#!/usr/bin/env python3
"""PR226: investigate non-random 2010 model raster availability.

All analyses use identical 25m EPSG:3006 forest pilot pixels already checked
in PR225. Raw 2010 values are used ONLY for validity, never compared in tonnes.
"""
from collections import Counter,defaultdict
import math
import numpy as np

FEATURES={
"total_volume_2015":{"name":"SLU modelled total stem volume 2015","units_certified":False},
"spruce_fraction_2015":{"name":"2015 modelled spruce volume fraction","units_certified":True},
"DGV_2015":{"name":"SLU modelled basal-area-weighted mean diameter 2015","units_certified":False},
"HGV_2015":{"name":"SLU modelled height 2015","units_certified":False},
"volume_SGD2":{"name":"SGD2 modelled volume, omdrev2, no uniform 2018 date","units_certified":False},
"HGV_SGD2":{"name":"SGD2 modelled height, omdrev2","units_certified":False},
"DGV_SGD2":{"name":"SGD2 modelled diameter, omdrev2","units_certified":False},
"basal_SGD2_raw":{"name":"SKS original raw basal omdrev2","units_certified":False},
"SIS_pine_raw":{"name":"SKS original raw pine site index","units_certified":False},
"SIS_spruce_raw":{"name":"SKS original raw spruce site index","units_certified":False},
"biomass_2015_model":{"name":"SLU 2015 modelled biomass reference","units_certified":False},
"biomass_2018_model":{"name":"SGD2 modelled biomass reference","units_certified":False},
}
GROUPS=("2010_valid","2010_missing")
HARVEST=("no_registered_2011_2018","registered_2011_2015_only",
         "registered_2016_2018_only","registered_both_2011_2015_and_2016_2018")
# Only source RAW thresholds; not yet physical m3sk/ha or m2/ha units.
RAW_BINS={
"total_volume_2015":(0,50,100,200,300,float("inf")),
"basal_SGD2_raw":(0,5,10,15,20,25,30,40,float("inf")),
"HGV_2015":(0,5,10,15,20,30,float("inf")),
"spruce_fraction_2015":(0,.1,.3,.5,.7,.9,1.00001)
}
class Missing2010:
    def __init__(self):
        self.pop=Counter()
        self.harvest={g:Counter() for g in GROUPS}
        self.features={g:{f:{"n":0,"sum":0.,"sum2":0.,"missing":0} for f in FEATURES} for g in GROUPS}
        self.bins={g:{f:Counter() for f in RAW_BINS} for g in GROUPS}
        self.blocks={g:Counter() for g in GROUPS}
    def add(self,mask,biomass2010,features,harvest,transform,window):
        if not mask.any():return
        if biomass2010.shape!=mask.shape or harvest.shape!=mask.shape:
            raise ValueError("Different per-cell raster grid dimensions")
        if any(f not in features or features[f].shape!=mask.shape for f in FEATURES):
            raise ValueError("Missing or nonaligned real covariates")
        valid=np.isfinite(biomass2010)&(biomass2010>=0)
        if transform.a!=25. or transform.e!=-25.:
            raise ValueError("Expected north-up 25m EPSG3006 analysis grid")
        for group,select in (
           ("2010_valid",mask&valid),
           ("2010_missing",mask&~valid)):
            n=int(select.sum())
            if not n:continue
            self.pop[group]+=n
            self.pop["all"]+=n
            h=harvest[select].astype(int)
            if np.any((h<0)|(h>3)):raise ValueError("Invalid source harvest class")
            for idx,name in enumerate(HARVEST):
                self.harvest[group][name]+=int(np.count_nonzero(h==idx))
            rr,cc=np.nonzero(select)
            bx=np.floor((transform.c+(window.col_off+cc+.5)*25)/20000).astype(int)
            by=np.floor((transform.f-(window.row_off+rr+.5)*25)/20000).astype(int)
            blocks=np.unique(np.stack((bx,by),axis=1),axis=0,return_counts=True)
            for pair,count in zip(*blocks):
                self.blocks[group][tuple(int(x) for x in pair)]+=int(count)
            for name,array in features.items():
                sample=array[select]
                ok=np.isfinite(sample)&(sample>=0)
                v=sample[ok]
                row=self.features[group][name]
                row["missing"]+=int(sample.size-v.size)
                row["n"]+=int(v.size)
                if v.size:
                    row["sum"]+=float(v.sum(dtype="float64"))
                    row["sum2"]+=float(np.square(v,dtype="float64").sum(dtype="float64"))
                if name in RAW_BINS and v.size:
                    edges=np.asarray(RAW_BINS[name])
                    b=np.searchsorted(edges[1:-1],v,side="right")
                    for j in range(len(edges)-1):
                        self.bins[group][name][str(j)]+=int(np.count_nonzero(b==j))
    def report(self):
        if self.pop["2010_valid"]==0 or self.pop["2010_missing"]==0:
            raise ValueError("Cannot compare 2010 missing/present when either absent")
        output={}
        for g in GROUPS:
            n=self.pop[g]
            if sum(self.harvest[g].values())!=n:raise ValueError("Harvest classes do not reconcile")
            data={}
            for f,m in self.features[g].items():
                if m["n"]+m["missing"]!=n:raise ValueError("Feature mask mismatch "+f)
                mu=m["sum"]/m["n"] if m["n"] else None
                var=max(0.,m["sum2"]/m["n"]-mu*mu) if mu is not None else None
                data[f]={"valid_cells":m["n"],"missing_cells":m["missing"],
                    "mean_source_raw":mu,
                    "sd_source_raw":math.sqrt(var) if var is not None else None,
                    "physical_units_certified":FEATURES[f]["units_certified"]}
                if f in RAW_BINS:
                    b=self.bins[g][f]
                    if sum(b.values())!=m["n"]:raise ValueError("Source histogram count mismatch "+f)
                    data[f]["raw_bin_edges"]=list(RAW_BINS[f][:-1])+[None]
                    data[f]["raw_bin_counts"]=[b[str(i)] for i in range(len(RAW_BINS[f])-1)]
            output[g]={"cells":n,"area_ha":n*.0625,"features":data,
                       "registered_harvest_group_counts":dict(self.harvest[g]),
                       "distinct_20km_blocks_with_cells":len(self.blocks[g])}
        v=self.pop["2010_valid"];miss=self.pop["2010_missing"];total=v+miss
        means={}
        for f in FEATURES:
            a=output["2010_valid"]["features"][f]["mean_source_raw"]
            b=output["2010_missing"]["features"][f]["mean_source_raw"]
            means[f]={"missing_minus_valid_raw":b-a if a is not None and b is not None else None,
                      "is_2010_missing_group_lower":(b<a) if a is not None and b is not None else None}
        # Only aggregated 20km spatial concentration. No locations or coordinates exported.
        return {
            "status":"REAL_SAME_FOREST_CELLS_2010_MISSINGNESS_STRATIFICATION_NOT_CAUSAL_OR_FIELD_VALIDATION",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "pilot_cells":total,"pilot_area_ha":total*.0625,
            "2010_missing_cell_fraction":miss/total,
            "cohorts":output,
            "raw_mean_comparison":means,
            "forest_mask_source":"NMD2018 10m native classes, majority and known fraction, as PR225",
            "2010_validity_is_geometric_raster_support_not_2010_forest_observation":True,
            "source_2010_is_modelled_and_has_unverified_physical_unit":True,
            "source_2010_valid_pixel_zeros_in_valid_group":True,
            "registered_harvest_absence_not_proof_no_harvest":True,
            "all_predictors_modelled_or_derived_not_independent_plot_data":True,
            "20km_block_counts_are_descriptive_not_spatial_cv":True,
            "sampling_is_systematic_not_full_municipality":True,
            "separate_year_source_models_not_direct_observed_growth":True,
            "model_v2_created":False,"physical_2003_2018_biomass_generated":False
        }
def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    o=Missing2010()
    shape=(2,3)
    features={f:np.array([[1.,2.,3.],[4.,5.,6.]]) for f in FEATURES}
    o.add(np.ones(shape,dtype=bool),np.array([[1.,np.nan,0.],[2.,-9999.,np.nan]]),
          features,np.array([[0,1,2],[3,0,1]]),
          from_origin(600000,7400000,25,25),Window(0,0,3,2))
    r=o.report()
    assert r["pilot_cells"]==6
    assert r["cohorts"]["2010_missing"]["cells"]==3
    assert r["cohorts"]["2010_valid"]["cells"]==3
    assert r["cohorts"]["2010_missing"]["registered_harvest_group_counts"]["registered_2011_2015_only"]==2
    print("PASS_SYNTHETIC_226_VALID_MISSING_FOREST_COHORT")
if __name__=="__main__":synthetic_test()
