#!/usr/bin/env python3
"""#294: stand-age hypothesis on dated harvests; NEVER measured pre-cut biomass.

V3 overlays a felling-age prior on #293's V2 reference, using actual
registered harvest-year timing inferred from cumulative dated event masks.
It does not misread post-cut forest ages as pre-cut stand ages.
"""
from __future__ import annotations
import argparse,json,math
from collections import defaultdict
from pathlib import Path
from versioned_harvest_backcast_293 import compute as compute293,load,CELL_HA

AGES=(65,80,100)
POWER=1.0 # Explicit illustrative monotone biomass-vs-age factor, not fitted
MIN_CONTROLS=1000

def require(test,msg):
    if not test:raise ValueError(msg)

def compute():
    prev=compute293()
    hist=load("biomass_full_city_historic_sensitivity_274.json")
    stock=load("biomass_full_forest_numeric_anchor_stock_271.json")
    age=load("biomass_full_forest_historic_age_272.json")
    require(age["analysis_crs"]=="EPSG:3006" and age["age_native_crs"]=="EPSG:3021","Historic age CRS")
    require(age["source_age_grids_fully_reprojected_to_actual_analysis_grid"],"Historic age reprojection")
    require(age["age_products_are_model_estimates_not_observed_growth"] and not age["physical_historical_growth_model_approved"],"Age provenance")
    sblocks=defaultdict(dict)
    for x in stock["geographic_20km_blocks"]:
        sblocks[(x["anchor"],x["target_year"])][(x["east_block"],x["north_block"])]=x
    srows={(x["anchor"],x["target_year"]):x for x in stock["annual"]}
    hrows={(x["anchor"],x["target_year"]):x for x in hist["annual"]}
    results=[]
    for base in prev["rows"]:
        anchor=base["anchor"];year=base["target_year"]
        key=(anchor,year)
        cur=sblocks[key]
        total_cut=base["later_registered_harvest_cells_for_target"]
        contributions={a:{c:0. for c in ("low","central","high")} for a in AGES}
        event_cells_by_harvest_year=defaultdict(int)
        fallback_by_harvest_year=defaultdict(int)
        for block,current in cur.items():
            ncut=int(current["registered_cut_between"])
            if not ncut:continue
            last_cum=ncut
            for harvestyear in range(year+1,anchor+1):
                later=sblocks[(anchor,harvestyear)].get(block)
                require(later is not None,"Missing same geographic block in target-date slices")
                delta=last_cum-int(later["registered_cut_between"])
                require(delta>=0,"Cut event masks are not monotonically nested")
                last_cum=int(later["registered_cut_between"])
                if not delta:continue
                event_cells_by_harvest_year[harvestyear]+=delta
                # A non-harvested reference stand at its harvest-year h, not target-year y.
                denom=int(later["no_registered_intervening_cut"])
                total_uncut=float(later["raw_anchor_density_sum_no_registered_intervening_cut"])
                blockmean=(float(later["raw_anchor_density_sum_no_registered_intervening_cut"])/denom
                           if denom>=MIN_CONTROLS and later["raw_anchor_density_sum_no_registered_intervening_cut"]>0
                           else float(srows[anchor,harvestyear]["raw_anchor_density_sum_no_registered_intervening_cut"])/srows[anchor,harvestyear]["no_registered_intervening_cut"])
                if denom<MIN_CONTROLS:
                    fallback_by_harvest_year[harvestyear]+=delta
                source_h=hrows[(anchor,harvestyear)]
                src_h=srows[(anchor,harvestyear)]
                require(src_h["no_registered_intervening_cut"]>0 and total_uncut>0,"No temporal control source")
                for scenario in ("low","central","high"):
                    vals=source_h["scenarios"][scenario]
                    midpoint=(vals["model_raw_source_density_sum_lower"]+vals["model_raw_source_density_sum_upper"])/2
                    hratio=midpoint/float(src_h["raw_anchor_density_sum_no_registered_intervening_cut"])
                    ref_at_h=blockmean*hratio
                    for age_at_cut in AGES:
                        age_at_target=max(1.,age_at_cut-(harvestyear-year))
                        factor=(age_at_target/age_at_cut)**POWER
                        contributions[age_at_cut][scenario]+=delta*ref_at_h*factor
            require(last_cum==0,"Cumulative event count at own anchor not zero")
        require(sum(event_cells_by_harvest_year.values())==total_cut,"Event years do not sum to later cut cohort")
        scenarios={}
        for scenario in ("low","central","high"):
            v2=base["scenarios"][scenario]["V2_20km_mean_preharvest_proxy_tTS_assumed"]
            v0=base["scenarios"][scenario]["V0_no_later_harvest_cells_only_tTS_assumed"]
            v3={}
            for age_at_cut in AGES:
                addition=CELL_HA*contributions[age_at_cut][scenario]
                value=v0+addition
                v3[str(age_at_cut)]={
                   "age_assumption_at_harvest_year":age_at_cut,
                   "cut_component_proxy_tTS":addition,
                   "overall_scenario_tTS":value,
                   "relative_revision_vs_V2":abs(value-v2)/v2 if v2 else 0
                }
            require(all(v["overall_scenario_tTS"]>=v0 for v in v3.values()),"Negative harvest component")
            # A larger assumed age at harvest implies less percentage-age difference to target year.
            require(v3["65"]["cut_component_proxy_tTS"]<=v3["80"]["cut_component_proxy_tTS"]<=v3["100"]["cut_component_proxy_tTS"]+1e-8,"Prior age effect wrong")
            scenarios[scenario]={
              "V0_tTS_assumed":v0,
              "V2_tTS_assumed":v2,
              "V3_felling_age_sensitivity":v3,
              "V3_65_to_100_total_spread_fraction_of_V3_80":
                (v3["100"]["overall_scenario_tTS"]-v3["65"]["overall_scenario_tTS"])/v3["80"]["overall_scenario_tTS"] if v3["80"]["overall_scenario_tTS"] else 0
            }
        results.append({
            "anchor":anchor,"target_year":year,
            "later_cut_cells":total_cut,"later_cut_area_ha":CELL_HA*total_cut,
            "distinct_dated_cut_years":len(event_cells_by_harvest_year),
            "event_cells_by_harvest_year":{str(k):v for k,v in sorted(event_cells_by_harvest_year.items())},
            "fallback_cut_cells_by_year":{str(k):v for k,v in sorted(fallback_by_harvest_year.items())},
            "scenarios":scenarios
        })
    summary={}
    for anchor in (2015,2018):
        rows=[x for x in results if x["anchor"]==anchor and x["later_cut_cells"]>0]
        spreads=[x["scenarios"]["central"]["V3_65_to_100_total_spread_fraction_of_V3_80"] for x in rows]
        revisions=[x["scenarios"]["central"]["V3_felling_age_sensitivity"]["80"]["relative_revision_vs_V2"] for x in rows]
        summary[str(anchor)]={
          "years_with_cut":len(rows),
          "max_65_to_100_sensitivity_of_total":max(spreads),
          "max_V3_80_revision_from_V2":max(revisions),
          "pragmatic_total_2pct_stability_screen":max(spreads)<.02 and max(revisions)<.02,
          "biological_accuracy_accepted":False
        }
    return {
       "status":"DATED_FELLING_AGE_65_80_100_V3_SENSITIVITY_294_NOT_FIELD_VALIDATED",
       "biomass_source_anchors":[2015,2018],
       "analysis_crs":"EPSG:3006","cell_size_m":25,
       "age_prior_years":list(AGES),"central_age_prior_years":80,
       "age_at_harvest_is_observed":False,
       "age_2015_from_SLU_forest_map_available":False,
       "actual_historic_age_rasters":[2000,2005,2010],
       "historical_age_used_as_numeric_calibration":False,
       "year_of_harvest_derived_from_actual_Avvdatum_timeline":True,
       "multiple_harvest_and_actual_post_cut_regrowth_resolved":False,
       "biomass_age_power_assumption":POWER,
       "age_curve_empirically_validated":False,
       "full_municipal_biomass_2003_2018_verified":False,
       "cross_product_harmonized":False,
       "numeric_version_stability_is_predictive_accuracy":False,
       "V3_is_exploratory_not_model_approval":True,
       "rows":results,"marginal_summary":summary,
       "decision":"Keep V2 reference and age 65/80/100 overlay as uncertainty scenario, not an accepted pre-harvest biomass estimate. Next: use actual age 2000/2005/2010 before each harvest and historical volume 2000/2005/2010 only as independent controls. Never infer age in 2015 from SLU Skogskarta 2015."
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    result=compute()
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_DATED_HARVEST_EVENT_YEAR_ALLOCATION_294",len(result["rows"]))
    for anchor,s in result["marginal_summary"].items():
        print("FELLING_AGE_V3_SENSITIVITY_294",anchor,json.dumps(s))
    print("PASS_NO_FABRICATED_2015_AGE_OR_BIOMASS_294")

if __name__=="__main__":main()
