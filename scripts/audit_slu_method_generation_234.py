#!/usr/bin/env python3
"""PR234: ordinal SLU Skogskarta 2010 vs 2015 model-generation sensitivity.

Real original raster pixels are read by existing PR189 native-CRS WarpedVRT,
after its verified NMD2018 and five-structure forest intersection. Avoid all
comparisons in tonnes until historical biomass units/components are certified.
"""
from __future__ import annotations
from collections import defaultdict
import numpy as np

SPR=(0,.2,.4,.6,.8,1.00001)
VOLUME=(0,50,100,200,300,float("inf"))
HARVEST=("no_registered_2011_2018","registered_2011_2015_only",
         "registered_2016_2018_only","registered_both_2011_2015_and_2016_2018")
def percentrank(a):
    # Midranks for tied raw values: no fake precision from stable sorting.
    order=np.argsort(a,kind="stable")
    x=a[order]
    first=np.r_[0,np.flatnonzero(x[1:]!=x[:-1])+1]
    ends=np.r_[first[1:],x.size]
    vals=np.empty(len(a),dtype="float64")
    vals[order]=np.repeat(((first+ends-1)*.5)/(len(a)-1) if len(a)>1
                    else np.full(len(first),.5),ends-first)
    return vals
def describe(a,b):
    if len(a)==0:return {"cells":0}
    out={"cells":int(len(a)),"rank_shift_mean":float(np.mean(b-a)),
         "rank_shift_median":float(np.median(b-a)),
         "rank_shift_abs_mean":float(np.mean(np.abs(b-a))),
         "rank_shift_p10_p50_p90":[float(v) for v in np.percentile(b-a,[10,50,90])],
         "2010_rank_p10_p50_p90":[float(v) for v in np.percentile(a,[10,50,90])],
         "2015_rank_p10_p50_p90":[float(v) for v in np.percentile(b,[10,50,90])]}
    if np.std(a)>0 and np.std(b)>0:
        out["spearman_midrank_r"]=float(np.corrcoef(a,b)[0,1])
    else:out["spearman_midrank_r"]=None
    return out
class GenerationRanks234:
    def __init__(self):
        self.buffers=[[] for _ in range(8)]
    def add(self,mask,b10,b15,spr,volume,harvest,transform,window):
        if not mask.any():return
        for v in (b10,b15,spr,volume,harvest):
            if v.shape!=mask.shape:raise ValueError("Non-aligned native-source reprojected 25m arrays")
        if abs(transform.a-25)>1e-8 or abs(transform.e+25)>1e-8:
            raise ValueError("Not a north-up 25m EPSG3006 grid")
        m=mask & np.isfinite(b10)&(b10>=0) & np.isfinite(b15)&(b15>=0)
        m&=np.isfinite(spr)&(spr>=0)&(spr<=1)
        m&=np.isfinite(volume)&(volume>=0)
        if not m.any():return
        r,c=np.nonzero(m)
        x=transform.c+(window.col_off+c+.5)*25
        y=transform.f-(window.row_off+r+.5)*25
        dat=(b10[m],b15[m],spr[m],volume[m],harvest[m],
             np.floor(x/20000).astype("int32"),np.floor(y/20000).astype("int32"),
             np.stack((np.floor(x/50).astype("int64"),
                       np.floor(y/50).astype("int64")),axis=1))
        for store,item in zip(self.buffers,dat):store.append(np.array(item,copy=True))
    def report(self):
        if not self.buffers[0]:raise ValueError("No valid paired 2010 and 2015 model cells")
        b10,b15,spr,volume,harvest,bx,by,fifty=[np.concatenate(v) for v in self.buffers]
        if len(b10)<100:raise ValueError("Too few genuine same-cell pixels")
        if np.any((harvest<0)|(harvest>3)):raise ValueError("Invalid registered-harvest group")
        r10=percentrank(b10);r15=percentrank(b15)
        rank2010=describe(r10,r15)
        def one(mask):return describe(r10[mask],r15[mask])
        strat={}
        for name,bin_data,edges in (("spruce_share_2015",spr,SPR),
                                    ("volume_2015_source_raw",volume,VOLUME)):
            strat[name]=[
              {"interval_lower":float(edges[i]),"interval_upper":
                 float(edges[i+1]) if np.isfinite(edges[i+1]) else None,
               **one((bin_data>=edges[i])&(bin_data<edges[i+1]))}
              for i in range(len(edges)-1)]
        strat["registered_harvest_group"]=[
            {"group":name,**one(harvest==i)} for i,name in enumerate(HARVEST)]
        blocks={}
        for x,y in sorted(set(zip(bx.tolist(),by.tolist()))):
            select=(bx==x)&(by==y)
            if np.count_nonzero(select)>=20:
                # Geographical identifiers deliberately suppressed in publishable report.
                blocks[str(len(blocks)+1)]={"block_identifier_published":False,**one(select)}
        if not blocks:raise ValueError("No 20km blocks with sufficient pairs")
        # A strict 2x2 original 25m analysis-grid support; incomplete 50m
        # squares cannot enter the aggregation sensitivity check.
        unique,inverse,counts=np.unique(fifty,axis=0,return_inverse=True,return_counts=True)
        allowed=counts==4
        sums10=np.bincount(inverse,weights=b10,minlength=len(unique))
        sums15=np.bincount(inverse,weights=b15,minlength=len(unique))
        a50=sums10[allowed]/4
        b50=sums15[allowed]/4
        if not len(a50):raise ValueError("No complete four-cell 50m windows")
        rank50=describe(percentrank(a50),percentrank(b50))
        return {
         "status":"REAL_SLU_2010_VS_2015_WITHIN_PRODUCT_ORDINAL_SENSITIVITY_NOT_BIOMASS_GROWTH",
         "analysis_crs":"EPSG:3006","cell_size_m":25,
         "source_2010_original_crs":"EPSG:3021",
         "source_2010_native_m":25,
         "source_2015_original_crs":"EPSG:3006",
         "source_2015_native_m":12.5,
         "both_sources_fully_reprojected_to_real_25m_analysis_grid":True,
         "nmd2018_mask_and_2015_structure_cohort_used":True,
         "analysis_cohort":"PR225 five_structural_variables with original 2010 valid, 2015 modelled biomass valid",
         "same_cell_pairs":int(len(b10)),
         "sample_area_ha":float(len(b10)*.0625),
         "source_values_not_physically_compared":True,
         "source_2010_and_2015_biomass_units_components_certified_comparable":False,
         "ordinal_statistic":"rank each model independently across exactly the same sample; midrank ties; delta = rank2015 minus rank2010",
         "global_25m":rank2010,
         "strata_25m":strat,
         "20km_geographic_blocks_25m":blocks,
         "complete_50m_four_cell_patches":int(len(a50)),
         "excluded_incomplete_50m_patches":int(np.count_nonzero(~allowed)),
         "global_complete_50m":rank50,
         "true_kNN_generation_bias_isolated":False,
         "registered_harvest_absence_means_no_harvest":False,
         "2015_species_or_volume_is_2010_observation":False,
         "2010_2015_raw_tTS_ha_difference_computed":False,
         "2010_2015_physical_increment_computed":False,
         "historical_2003_2018_model_v2_generated":False
        }
def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    g=GenerationRanks234()
    # 2 complete 50m patches, reversed relative ordering.
    x=np.arange(8).reshape((2,4)).astype("float64")+1
    y=x[::-1,::-1].copy()
    g.add(np.ones((2,4),bool),x,y,np.full((2,4),.6),
          np.full((2,4),80.),np.zeros((2,4),dtype="uint8"),
          from_origin(600000,7400000,25,25),Window(0,0,4,2))
    try:g.report()
    except ValueError as exc:
        assert "Too few genuine" in str(exc)
    else:raise AssertionError("Expected bounded sample-size validation")
    a=np.array([1.,1.,2.,3.])
    r=percentrank(a)
    assert r[0]==r[1] and r[2]>r[1]
    assert abs(r.mean()-.5)<1e-12
    assert describe(r,r)["rank_shift_abs_mean"]==0
    print("PASS_SYNTHETIC_234_TIED_RANKS_AND_SOURCE_SAMPLE_GATE")
if __name__=="__main__":synthetic_test()
