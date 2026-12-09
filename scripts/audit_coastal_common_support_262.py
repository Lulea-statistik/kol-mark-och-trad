"""PR262: predeclared within-block, within-forest-profile coast comparisons.

This is conditional STANDARDIZATION OF RASTER-PRODUCT CONTRASTS, not causal
growth estimation. Uses only 2015 baseline biomass, 2015 species fraction,
raw pine site index and 20km blocks in a fixed retrospective #248 cohort.
2025 ages are never used as adjustment covariates.
"""
from collections import defaultdict
import numpy as np
from audit_real_marine_distance_261 import MarineCoast261,LABELS

COMP=("SGD2_minus_SLU2015","SGD3_minus_SGD2")
REGIONS=("1-3km","3-10km")
MIN_PER_ARM_STRATUM=20
MIN_SEPARATE_BLOCKS=3

class AdjustedCoast262(MarineCoast261):
    def __init__(self,shapefile):
        super().__init__(shapefile)
        self.strata=defaultdict(lambda:{"n":0,"sum_1518":0.0,"sum_1825":0.0})
        self.adjusted_cells=0
    def stratify_add(self,zone,bx,by,fields):
        """Called by verified #261 add() on exact included real cell pixels."""
        zone=np.asarray(zone)
        values=np.column_stack((
            bx.astype(int),by.astype(int),
            np.searchsorted([75.0,125.0],fields["SLU2015"],side="right"),
            np.searchsorted([1/3,2/3],fields["spruce_share_2015"],side="right"),
            np.searchsorted([18.0,24.0],fields["SI_pine"],side="right"),
            zone))
        d1518=fields["SGD2"]-fields["SLU2015"]
        d1825=fields["SGD3"]-fields["SGD2"]
        for key in np.unique(values,axis=0):
            included=np.all(values==key,axis=1)
            k=tuple(int(x) for x in key)
            a=self.strata[k]
            a["n"]+=int(included.sum())
            a["sum_1518"]+=float(np.sum(d1518[included]))
            a["sum_1825"]+=float(np.sum(d1825[included]))
        self.adjusted_cells+=len(zone)
    def matched_report(self,strict=True):
        if strict and self.adjusted_cells!=75423:
            raise ValueError(f"PR262 adjusted cell count {self.adjusted_cells}")
        if sum(q["n"] for q in self.strata.values())!=self.adjusted_cells:
            raise ValueError("Stratification does not close")
        comparisons=[]
        for comparison_zone in REGIONS:
            contrast_index=LABELS.index(comparison_zone)
            eligible=[]
            for key,near in self.strata.items():
                if key[-1]!=0 or near["n"]<MIN_PER_ARM_STRATUM:continue
                comparison=self.strata.get(key[:-1]+(contrast_index,))
                if not comparison or comparison["n"]<MIN_PER_ARM_STRATUM:continue
                eligible.append((key,near,comparison))
            blocks=set(key[:2] for key,_,_ in eligible)
            count_near=sum(near["n"] for _,near,_ in eligible)
            count_far=sum(far["n"] for _,_,far in eligible)
            weight=sum(min(near["n"],far["n"]) for _,near,far in eligible)
            results={}
            for statistic,field in (("SGD2_minus_SLU2015","sum_1518"),("SGD3_minus_SGD2","sum_1825")):
                estimate=(sum(min(near["n"],far["n"])*(near[field]/near["n"]-far[field]/far["n"]) for _,near,far in eligible)/weight) if weight else None
                results[statistic]=estimate
            comparisons.append({
              "near_zone":"0-1km","comparison_zone":comparison_zone,
              "common_support_strata":len(eligible),
              "common_support_20km_blocks":len(blocks),
              "near_cells_in_common_support":count_near,
              "comparison_cells_in_common_support":count_far,
              "matched_min_count_weights_total":weight,
              "zone_difference_near_minus_comparison":results,
              "sufficient_for_spatial_inference":weight>0 and len(blocks)>=MIN_SEPARATE_BLOCKS,
              "definition":"Weighted mean of within-exact-stratum differences; weight=min(n_near,n_comparison), NOT annual growth",
              "calibrated_biological_growth":False
            })
        return {
          "status":"REAL_COMMON_SUPPORT_COAST_PRODUCT_DIFFERENCES_NOT_GROWTH",
          "same_fixed_pilot_cells":self.adjusted_cells,
          "analysis_crs":"EPSG:3006","cell_size_m":25,
          "coastal_comparison_strata":{
            "20km_geographic_block":"east/north integer grid EPSG3006",
            "SLU2015_biomass_tonTSha_bins":"<75, 75-125, >=125",
            "2015_spruce_fraction_bins":"<1/3, 1/3-2/3, >=2/3",
            "raw_SIS_pine_bins":"<18, 18-24, >=24 (units not producer-certified)",
            "min_cells_per_zone_in_each_matched_stratum":MIN_PER_ARM_STRATUM
          },
          "comparisons":comparisons,
          "zones_10km_plus_excluded_due_to_single_block_and_no_25km_plus_sample":True,
          "2025_model_ages_not_used_as_adjustment_features":True,
          "source_years_and_biomass_component_equivalence_verified":False,
          "observational_common_support_not_causal_effect":True,
          "independent_field_growth_validation":False,
          "physical_v2_approved":False
        }
    def report(self,strict=True):
        original=super().report(strict=strict)
        original["common_support_diagnostic_262"]=self.matched_report(strict=strict)
        return original

def synthetic_test():
    item=AdjustedCoast262.__new__(AdjustedCoast262)
    item.strata=defaultdict(lambda:{"n":0,"sum_1518":0.0,"sum_1825":0.0})
    item.adjusted_cells=0
    n=50
    for z,b18,b25 in ((0,100,112),(1,100,102),(2,100,98)):
        fields={
          "SLU2015":np.full(n,90.),
          "SGD2":np.full(n,float(b18)),
          "SGD3":np.full(n,float(b25)),
          "spruce_share_2015":np.full(n,.4),
          "SI_pine":np.full(n,20.)
        }
        item.stratify_add(np.full(n,z),np.full(n,40),np.full(n,364),fields)
    r=item.matched_report(strict=False)
    assert r["same_fixed_pilot_cells"]==150
    assert len(r["comparisons"])==2
    assert abs(r["comparisons"][0]["zone_difference_near_minus_comparison"]["SGD3_minus_SGD2"]-10)<1e-10
    assert r["comparisons"][0]["common_support_20km_blocks"]==1
    assert r["comparisons"][0]["sufficient_for_spatial_inference"] is False
    print("PASS_SYNTHETIC_262_COMMON_SUPPORT_NO_CAUSAL_CLAIM")
if __name__=="__main__":synthetic_test()
