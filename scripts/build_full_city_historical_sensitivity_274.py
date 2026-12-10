#!/usr/bin/env python3
"""PR274: first actual numeric, assumption-bound full-city historical backcast.

Only registered-event-clear anchor cells for each target year (t,A].
2015 and SGD2 2018 are separate *unharmonized* source products.
Uses pre-existing PR235 relative net growth assumptions as bounds, never
invented observations, site-index rates, species maps, or true harvested mass.
"""
import argparse,json,math
from pathlib import Path

ANCHORS=(2015,2018)
SCENARIOS=("low","central","high")
STATUS="REAL_FULL_CITY_2015_2018_NUMERIC_ANCHOR_STOCK_BY_HARVEST_271_NOT_HISTORICAL_GROWTH"
AGE_STATUS="REAL_FULL_CITY_HISTORIC_AGE_SOURCE_SELECTION_DECISION_273_NO_PHYSICAL_BACKCAST"

def require(cond,why):
    if not cond: raise ValueError(why)

def build(source,age,previous):
    require(source["status"]==STATUS,"Full original-product anchor data missing")
    require(age["status"]==AGE_STATUS,"PR273 source-selection decision missing")
    require(previous["status"]=="REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY",
            "Previously documented growth sensitivity missing")
    params=previous["result"]["assumed_relative_annual_net_growth_parameters"]
    require(source["analysis_crs"]=="EPSG:3006" and source["cell_size_m"]==25,
            "Target CRS/size mismatch")
    require(source["full_strict_NMD2018_forest_cells"]==1425058,"Not exact PR270 population")
    require(source["anchor_products_are_separate_not_component_harmonized"],"Products provenance mismatch")
    require(source["no_2025_or_SGD3_inputs"],"Unexpected future data")
    require(not age["independent_field_calibration_completed"],"Unexpected field validation")
    rows=[]
    for anchor in ANCHORS:
        arow=next(a for a in age["anchor_results"] if a["anchor"]==anchor)
        require(not arow["all_three_pair_consistency_gates_pass"],"Age increments changed")
        annual=sorted((r for r in source["annual"] if r["anchor"]==anchor),
                      key=lambda x:x["target_year"])
        require(len(annual)==anchor-2003+1,"Missing source annual target year")
        for r in annual:
            target=r["target_year"]
            n=r["no_registered_intervening_cut"]
            anchor_raw=r["raw_anchor_density_sum_no_registered_intervening_cut"]
            require(n>0 and math.isfinite(anchor_raw) and anchor_raw>=0,"No valid real source product sum")
            require(n+r["registered_cut_between"]+r["undated_unknown"]==r["anchor_valid"],
                    "Source harvest partition fails")
            require(r["anchor_valid"]+r["anchor_invalid"]==1425058,
                    "Forest cell source partition fails")
            dt=anchor-target
            scenario_rows={}
            for name in SCENARIOS:
                rates=params[name]
                low=float(min(rates["pine"],rates["spruce"]))
                high=float(max(rates["pine"],rates["spruce"]))
                require(0<=low<=high<.1,"Unsupported assumed relative growth")
                # 100% anchored, no negative biomass; ratio is NOT a real
                # growth estimate. We do not know species shares on exact cells.
                estimate_lower=anchor_raw/(1+high)**dt
                estimate_upper=anchor_raw/(1+low)**dt
                estimate_mid=(estimate_lower+estimate_upper)/2
                require(0<=estimate_lower<=estimate_mid<=estimate_upper<=anchor_raw+1e-8,
                        "Backcast scenario invalid")
                scenario_rows[name]={
                   "relative_net_growth_assumption_per_year_low":low,
                   "relative_net_growth_assumption_per_year_high":high,
                   "model_raw_source_density_sum_lower":estimate_lower,
                   "model_raw_source_density_sum_upper":estimate_upper,
                   "model_raw_source_density_sum_midpoint_not_species_weighted":estimate_mid,
                   "model_raw_density_mean_lower":estimate_lower/n,
                   "model_raw_density_mean_upper":estimate_upper/n,
                   "anchor_normalized_index_range_low":100*estimate_lower/anchor_raw,
                   "anchor_normalized_index_range_high":100*estimate_upper/anchor_raw
                }
            rows.append({
              "anchor":anchor,"target_year":target,
              "only_registered_event_clear_anchor_cells":n,
              "eligible_area_ha":n*.0625,
              "recorded_cut_cells_excluded":r["registered_cut_between"],
              "undated_harvest_polygon_cells_excluded":r["undated_unknown"],
              "source_anchor_raw_density_sum_on_this_exact_target_cohort":anchor_raw,
              "source_anchor_raw_density_mean_on_this_exact_target_cohort":anchor_raw/n,
              "same_pixels_only_within_this_anchor_and_target":True,
              "scenarios":scenario_rows
            })
    require(len(rows)==29,"Expect thirteen 2015 and sixteen 2018 target years")
    for anchor in ANCHORS:
        anchorrow=next(r for r in rows if r["anchor"]==anchor and r["target_year"]==anchor)
        for obj in anchorrow["scenarios"].values():
            require(math.isclose(obj["model_raw_source_density_sum_lower"],
                                 anchorrow["source_anchor_raw_density_sum_on_this_exact_target_cohort"],rel_tol=1e-12),
                    "Index must be 100 at anchor")
        order=[x for x in rows if x["anchor"]==anchor]
        require(all(a["only_registered_event_clear_anchor_cells"]<=b["only_registered_event_clear_anchor_cells"]
                    for a,b in zip(order,order[1:])),"Event-clear cohort not monotone")
    return {
     "status":"REAL_FULL_CITY_2015_2018_SOURCE_ANCHORED_NUMERIC_SENSITIVITY_274_NOT_CALIBRATED_GROWTH",
     "analysis_crs":"EPSG:3006","cell_size_m":25,
     "full_strict_NMD2018_forest_cells":1425058,
     "underlying_published_sources":[
       "docs/data/biomass_full_forest_numeric_anchor_stock_271.json",
       "docs/data/biomass_historical_growth_model_decision_273.json",
       "docs/data/biomass_cellwise_fixed_noharvest_backcast_235.json"],
     "growth_parameter_provenance":"Assumed PR235 pine/spruce relative net annual growth rates only; NOT calibrated to Lulea and NOT species-weighted at cell level",
     "assumption_name":"constant compounded relative net biomass change on registered-event-clear stands",
     "species_fraction_on_full_city_eligible_cells_verified":False,
     "scenario_bound_interpretation":"Pine/spruce growth-rate extrema bound each sensitivity scenario, midpoint is arithmetic corridor midpoint NOT an independently fit growth estimate",
     "source_biomass_product_2015_2018_components_harmonized":False,
     "source_units_physically_verified_tonTS_ha":False,
     "event_clear_proves_no_harvest":False,
     "age2000_2005_2010_differences_used_as_growth":False,
     "year2000_2002_harvest_history_verified":False,
     "results_for_years_2000_2002":None,
     "year2003_biomass_physical_validation_done":False,
     "independent_field_plot_validation_done":False,
     "same_pixels_across_different_targets":False,
     "no_harvested_stand_pre_cut_biomass_invented":True,
     "2025_data_used":False,
     "physical_v2_approved":False,
     "annual":rows,
     "decision":"First whole-city annual numerical *sensitivity* for 2003-2018 is now available; do not call historical trend or compare anchor levels until historical growth function validated and product component units harmonized. Next: cellwise temporal structure/site-index estimation and spatial held-out validation."
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--anchor271",type=Path,required=True)
    p.add_argument("--model273",type=Path,required=True)
    p.add_argument("--assumptions235",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    x=build(json.loads(a.anchor271.read_text(encoding="utf-8")),
            json.loads(a.model273.read_text(encoding="utf-8")),
            json.loads(a.assumptions235.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_FULL_CITY_HISTORIC_SENSITIVITY_274",len(x["annual"]))
if __name__=="__main__":main()
