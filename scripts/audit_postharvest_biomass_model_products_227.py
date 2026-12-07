#!/usr/bin/env python3
"""PR227: describe modelled biomass on sites of registered 2016-2018 harvest.

Never calls all SGD2 values post-harvest: 2.5km lidar scan metadata is only
a proxy, NOT the acquisition date of the SGD2 biomass raster itself.
All means are cell/area-weighted on the systematic 25m EPSG:3006 sample.
"""
from collections import defaultdict
import math
import numpy as np

YEARS=(2016,2017,2018)
TIMING=("missing_scan_metadata","scan_before_event_nominal",
        "scan_after_event_nominal","within_30d_or_mixed","no_matching_timing_flag")
CUTS={
  "spruce_fraction_2015":(0,.2,.4,.6,.8,float("inf")),
  "total_volume_2015_raw":(0,50,100,200,300,float("inf")),
  "basal_SGD2_raw":(0,10,20,30,float("inf")),
  "DGV_2015_raw":(0,10,15,20,25,float("inf")),
}
MIN_STRATUM_CELLS=20

def timing_classes(selected,known,flags):
    return {
     "missing_scan_metadata":selected & ~known,
     "scan_before_event_nominal":selected & known & (flags==2),
     "scan_after_event_nominal":selected & known & (flags==1),
     "within_30d_or_mixed":selected & known & (
         ((flags&4)!=0) | ((flags&3)==3) | ((flags&8)!=0)),
     "no_matching_timing_flag":selected & known & (flags==0)
    }

class PostHarvestProduct:
    def __init__(self):
        self.sum=defaultdict(lambda:{"n":0,"sum2015":0.0,"sumSGD2":0.0,"sumSpruce":0.0})
        self.count={}
        self.overlaps=set()
    def _add(self,key,selected,b15,sgd,spruce):
        n=int(np.count_nonzero(selected))
        if not n:return
        x=self.sum[key]
        x["n"]+=n
        x["sum2015"]+=float(np.sum(b15[selected],dtype=np.float64))
        x["sumSGD2"]+=float(np.sum(sgd[selected],dtype=np.float64))
        x["sumSpruce"]+=float(np.sum(spruce[selected],dtype=np.float64))
    def add(self,base,yearbits,harvest_group,scan_known,scan_flags,b15,sgd,spruce,volume,basal,dgv):
        arrays=(yearbits,harvest_group,scan_known,scan_flags,b15,sgd,spruce,volume,basal,dgv)
        if any(a.shape!=base.shape for a in arrays):raise ValueError("Nonaligned actual source grids")
        if np.any(base&(~np.isfinite(b15)|~np.isfinite(sgd)|~np.isfinite(spruce))):
            raise ValueError("NoData in paired biomass/species source mask")
        if np.any(base&((b15<0)|(sgd<0)|(spruce<0)|(spruce>1))):
            raise ValueError("Invalid source biomass/spruce range")
        for year in YEARS:
            bit=np.uint32(1<<(year-2003))
            sel=base&(harvest_group==2)&((yearbits&bit)!=0)
            if not np.any(sel):continue
            groups=timing_classes(sel,scan_known,scan_flags)
            if np.any(sum((v.astype(np.uint8) for v in groups.values()),np.zeros(sel.shape,dtype=np.uint8))!=sel.astype(np.uint8)):
                raise ValueError("Scan timing bins overlap or fail partition")
            self._add(("year",str(year),"all"),sel,b15,sgd,spruce)
            for timing,m in groups.items():
                self._add(("timing",str(year),timing),m,b15,sgd,spruce)
                for feature,vals in {
                    "spruce_fraction_2015":spruce,
                    "total_volume_2015_raw":volume,
                    "basal_SGD2_raw":basal,
                    "DGV_2015_raw":dgv
                }.items():
                    valid=m&np.isfinite(vals)&(vals>=0)
                    if feature=="spruce_fraction_2015" and np.any(m&~valid):
                        raise ValueError("Invalid spruce within matched source cohort")
                    if np.any(m&~valid):
                        self._add(("unclassified",str(year),timing,feature),m&~valid,b15,sgd,spruce)
                    bins=np.searchsorted(np.asarray(CUTS[feature][1:-1]),np.nan_to_num(vals,nan=-1),side="right")
                    for i in range(len(CUTS[feature])-1):
                        self._add(("strat",str(year),timing,feature,str(i)),
                                  valid&(bins==i),b15,sgd,spruce)
    def report(self):
        def row(x):
            n=x["n"]
            if not n:return None
            mu15=x["sum2015"]/n
            mu18=x["sumSGD2"]/n
            return {"cells":n,"area_ha":n*.0625,
                    "mean_model2015_source_density":mu15,
                    "mean_model_SGD2_source_density":mu18,
                    "mean_spruce_fraction2015":x["sumSpruce"]/n,
                    "SGD2_to_2015_product_mean_ratio_not_retention_fraction":mu18/mu15 if mu15>0 else None,
                    "model_products_are_not_field_weighed_postharvest_biomass":True}
        output={}
        for year in YEARS:
            y=str(year)
            total=self.sum[("year",y,"all")]
            t={k:self.sum[("timing",y,k)] for k in TIMING}
            if sum(v["n"] for v in t.values())!=total["n"]:
                raise ValueError("Year cells not partitioned by lidar timing")
            # Sum checks: retain only larger public stratum cells, but include
            # all observations in parent totals. Never hide denominator.
            bytiming={}
            for timing,x in t.items():
                if x["n"]==0:continue
                strata={}
                for feature in CUTS:
                    vals=[self.sum[("strat",y,timing,feature,str(i))] for i in range(len(CUTS[feature])-1)]
                    missing=self.sum[("unclassified",y,timing,feature)]
                    if sum(v["n"] for v in vals)+missing["n"]!=x["n"]:
                        raise ValueError("Feature bins do not cover timing cohort")
                    if not math.isclose(sum(v["sumSGD2"] for v in vals)+missing["sumSGD2"],x["sumSGD2"],abs_tol=.01):
                        raise ValueError("Feature bins do not reconcile product source sums")
                    rows=[]
                    for i,v in enumerate(vals):
                        lo=CUTS[feature][i];hi=CUTS[feature][i+1]
                        rows.append({"raw_bin":[lo,hi if math.isfinite(hi) else None],
                                     "cells":v["n"],
                                     "comparison":row(v) if v["n"]>=MIN_STRATUM_CELLS else None,
                                     "small_cohort_detail_suppressed":v["n"]<MIN_STRATUM_CELLS})
                    strata[feature]={"rows":rows,"unclassified_cells":missing["n"]}
                bytiming[timing]={"summary":row(x),"strata":strata,
                                  "post_event_SGD2_raster_timestamp_confirmed":False}
            output[y]={"registered_event_summary":row(total),"timing_groups":bytiming}
        return {
            "status":"REAL_SGD2_MODELLED_BIOMASS_AT_REGISTERED_HARVEST_SITES_STRATIFIED_BY_LIDAR_METADATA_NOT_VERIFIED_POSTHARVEST_MASS",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "source_products":"2015 SLU and SGD2 modelled above-stump biomass source products",
            "sampling_is_systematic_not_aggregate_for_whole_Lulea":True,
            "skanningsmetadata_are_2_5km_index_not_actual_raster_pixel_acquisition":True,
            "true_SGD2_raster_after_harvest_day_verified":False,
            "biomass_products_have_independent_comparable_physical_fractions_verified":False,
            "postharvest_residual_tTS_ha_physically_calibrated":False,
            "retained_fraction_or_removed_wood_mass_estimated":False,
            "single_harvest_event_per_cell_verified":False,
            "registered_harvest_absence_does_not_prove_no_event":True,
            "minimum_reportable_stratum_cells":MIN_STRATUM_CELLS,
            "years":output,"physical_biomass_backcast_v2_created":False
        }

def synthetic_test():
    from numpy import array
    x=PostHarvestProduct()
    bits=array([[1<<(2016-2003),1<<(2018-2003)],[1<<(2018-2003),0]],dtype="uint32")
    data=array([[4.,7.],[6.,5.]])
    x.add(array([[1,1],[1,1]],dtype=bool),bits,array([[2,2],[2,0]]),
          array([[1,1],[1,0]],dtype=bool),array([[1,4],[1,0]],dtype="uint8"),
          data,data*.25,array([[.1,.5],[.9,.2]]),data*10,data,data)
    result=x.report()
    assert result["years"]["2016"]["registered_event_summary"]["cells"]==1
    assert result["years"]["2018"]["registered_event_summary"]["cells"]==2
    assert result["years"]["2018"]["timing_groups"]["scan_after_event_nominal"]["summary"]["cells"]==1
    assert result["years"]["2018"]["timing_groups"]["within_30d_or_mixed"]["summary"]["cells"]==1
    print("PASS_SYNTHETIC_227_EVENT_TIMING_SPECIES_VOLUME_PARTITION")
if __name__=="__main__":synthetic_test()
