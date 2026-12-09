"""PR264: diagnose stability of PR263 matched north-minus-south raster product contrasts.

Uses EXACT same real 263 cellwise stratification and strict native NMD land
mask; no new model, no annual biological growth inference.
"""
from collections import defaultdict,Counter
import math
from audit_nmd_land_north_south_263 import LandNorthSouth263,MIN_ARM

CONTRASTS=(("SGD2_minus_SLU2015","sum_1518"),
           ("SGD3_minus_SGD2","sum_1825"))

def matched(data):
    out=[]
    for key,south in data.items():
        if key[-1]!=0 or south["n"]<MIN_ARM:continue
        north=data.get(key[:-1]+(1,))
        if north is None or north["n"]<MIN_ARM:continue
        if not (math.isfinite(south["sum_1518"]) and math.isfinite(north["sum_1518"])
                and math.isfinite(south["sum_1825"]) and math.isfinite(north["sum_1825"])):
            raise ValueError("Nonfinite matched sums")
        out.append((key,south,north))
    return out

def summarize(rows):
    weight=sum(min(s["n"],n["n"]) for _,s,n in rows)
    d={}
    for title,field in CONTRASTS:
        d[title]=(sum(min(s["n"],n["n"])*
                  (n[field]/n["n"]-s[field]/s["n"]) for _,s,n in rows)/weight) if weight else None
    return {
       "common_support_strata":len(rows),
       "south_cells":sum(s["n"] for _,s,n in rows),
       "north_cells":sum(n["n"] for _,s,n in rows),
       "matched_weight":weight,
       "east_20km_bands":len({k[0] for k,_,_ in rows}),
       "coast_zones":len({k[1] for k,_,_ in rows}),
       "north_minus_south_product_contrasts_ton_TS_ha":d
    }

def audit_264(ns,prior,strict=True):
    rows=matched(ns)
    overall=summarize(rows)
    existing=prior["north_south"]
    if overall["common_support_strata"]!=existing["matched_strata"]:
        raise ValueError("Previously reported matched strata have changed")
    if overall["south_cells"]!=existing["south_cells_in_matches"] or overall["north_cells"]!=existing["north_cells_in_matches"]:
        raise ValueError("PR263 matched count closure changed")
    if overall["matched_weight"]!=existing["weighted_matched_count"]:
        raise ValueError("PR263 matched weight closure changed")
    for title,_ in CONTRASTS:
        actual=overall["north_minus_south_product_contrasts_ton_TS_ha"][title]
        reported=existing["north_minus_south_product_contrasts_ton_TS_ha"][title]
        if actual is None and reported is None:continue
        if not math.isclose(actual,reported,abs_tol=1e-8,rel_tol=1e-9):
            raise ValueError("PR263 result does not reproduce")
    if strict and prior["fixed_sample_cells"]!=75423:
        raise ValueError("PR264 requires exact original #263 cohort")
    east=sorted({k[0] for k,_,_ in rows})
    coast=sorted({k[1] for k,_,_ in rows})
    by_east=[{"east_20km":e,**summarize([row for row in rows if row[0][0]==e])} for e in east]
    by_coast=[{"coast_zone":("0-1km","1-3km","3-10km")[c],
               **summarize([row for row in rows if row[0][1]==c])} for c in coast]
    leave_one_east=[
        {"omitted_east_20km":e,**summarize([row for row in rows if row[0][0]!=e])}
        for e in east
    ]
    n_valid_1825=sum(x["matched_weight"]>0 for x in by_east)
    sign_stable=(overall["north_minus_south_product_contrasts_ton_TS_ha"]["SGD3_minus_SGD2"] is not None
       and all(x["north_minus_south_product_contrasts_ton_TS_ha"]["SGD3_minus_SGD2"] is not None
        and x["north_minus_south_product_contrasts_ton_TS_ha"]["SGD3_minus_SGD2"]*
        overall["north_minus_south_product_contrasts_ton_TS_ha"]["SGD3_minus_SGD2"]>0
        for x in by_east))
    geographic_replication=overall["east_20km_bands"]>=3
    return {
        "status":"REAL_PR263_NORTH_SOUTH_SPATIAL_SUPPORT_ROBUSTNESS_NOT_BIOLOGICAL_GROWTH",
        "fixed_same_cohort_cells":prior["fixed_sample_cells"],
        "strict_land_cells":prior["strict_land_cells"],
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "same_NMD2018_strict_land_mask":True,
        "same_263_northing_split_m":prior["north_south"]["split_northing_m"],
        "same_263_matching_strata":prior["north_south"]["strata"],
        "overall_reproduces_263":overall,
        "per_east_20km_band":by_east,
        "per_coast_zone":by_coast,
        "leave_one_east_band_out":leave_one_east,
        "all_observed_east_bands_same_sign_2018_2025":bool(sign_stable) if n_valid_1825 else None,
        "geographic_replication_min_3_east_bands_met":geographic_replication,
        "do_not_infer_p_value_or_95pct_CI_from_25m_cells":True,
        "leave_one_east_band_out_is_not_independent_out_of_sample_validation":True,
        "no_registered_harvest_does_not_prove_undisturbed":True,
        "product_generation_bias_not_controlled":True,
        "2025_modelled_age_is_not_historical_predictor":True,
        "geographical_restriction_excludes_real_northern_inland":True,
        "cannot_establish_physical_biomass_growth":True,
        "physical_v2_approved":False,
        "decision":"NO_GENERAL_NORTH_SOUTH_GROWTH_CLAIM_IF_FEWER_THAN_3_EAST_BANDS"
    }

class NorthSouth264(LandNorthSouth263):
    def report_land_north_south(self,strict=True):
        prior=super().report_land_north_south(strict=strict)
        prior["north_south_robustness_264"]=audit_264(self.ns,prior,strict=strict)
        return prior

def synthetic_test():
    from collections import defaultdict
    store=defaultdict(lambda:{"n":0,"sum_1518":0.0,"sum_1825":0.0})
    for e in (40,41):
        for c in (0,1):
            for north,v in ((0,0.),(1,-10.)):
                store[(e,c,1,1,1,north)]={"n":30,"sum_1518":0.,"sum_1825":30*v}
    prior={"fixed_sample_cells":240,"strict_land_cells":240,
           "north_south":{"matched_strata":4,"south_cells_in_matches":120,
           "north_cells_in_matches":120,"weighted_matched_count":120,
           "north_minus_south_product_contrasts_ton_TS_ha":{
              "SGD2_minus_SLU2015":0.,"SGD3_minus_SGD2":-10.},
           "split_northing_m":7300000,"strata":"synthetic"}}
    q=audit_264(store,prior,strict=False)
    assert q["overall_reproduces_263"]["common_support_strata"]==4
    assert len(q["per_east_20km_band"])==2 and len(q["leave_one_east_band_out"])==2
    assert q["all_observed_east_bands_same_sign_2018_2025"]
    assert not q["geographic_replication_min_3_east_bands_met"]
    print("PASS_SYNTHETIC_264_SPATIAL_BLOCK_REPRODUCTION_AND_STOP")
if __name__=="__main__":synthetic_test()
