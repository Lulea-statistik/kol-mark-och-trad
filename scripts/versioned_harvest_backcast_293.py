#!/usr/bin/env python3
"""#293: versioned harvest-backcast sensitivity over existing historical series.

V0: no-later-cut series as in #274.
V1: add later-cut cells via citywide source-anchor uncut mean, growth scenario.
V2: add later-cut cells via 20km block-specific uncut source-anchor mean,
    scaled with the same scenario's relative change.
These assumptions are NOT measured preharvest biomass, and V1/V2 are not
validated full-city biomass. Source years and comparisons are not harmonized.
"""
from __future__ import annotations
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CELL_HA=0.0625
MIN_LOCAL_CONTROLS=1000
SCENARIOS=("low","central","high")
ANCHORS=(2015,2018)

def load(filename):
    return json.loads((ROOT/"docs/data"/filename).read_text(encoding="utf-8"))

def require(ok, message):
    if not ok: raise ValueError(message)

def compute():
    hist=load("biomass_full_city_historic_sensitivity_274.json")
    stock=load("biomass_full_forest_numeric_anchor_stock_271.json")
    events=load("biomass_full_forest_historical_harvest_270.json")
    require(hist["status"]=="REAL_FULL_CITY_2015_2018_SOURCE_ANCHORED_NUMERIC_SENSITIVITY_274_NOT_CALIBRATED_GROWTH","Historical scenario identity")
    require(stock["status"]=="REAL_FULL_CITY_2015_2018_NUMERIC_ANCHOR_STOCK_BY_HARVEST_271_NOT_HISTORICAL_GROWTH","Numerical stock identity")
    require(events["status"]=="REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS","Recorded event identity")
    require(all(x["analysis_crs"]=="EPSG:3006" and x["cell_size_m"]==25 for x in (hist,stock,events)),"Working grid mismatch")
    require(stock["full_strict_NMD2018_forest_cells"]==1425058,"Changed NMD forest population")
    require(not hist["source_biomass_product_2015_2018_components_harmonized"],"Products unexpectedly harmonized")
    require(not stock["no_felled_mass_from_harvest_polygons"] and not events["no_felled_mass_from_harvest_polygons"] is False,
            "Harvest mass must remain unobserved")
    require(events["2000_2002_harvest_history_unknown"] and stock["2000_2002_harvest_history_unknown"],
            "Historical harvest availability changed")
    hrows={(x["anchor"],x["target_year"]):x for x in hist["annual"]}
    srows={(x["anchor"],x["target_year"]):x for x in stock["annual"]}
    erows={(x["anchor"],x["target_year"]):x for x in events["annual"]}
    blocks=defaultdict(list)
    for x in stock["geographic_20km_blocks"]:
        blocks[(x["anchor"],x["target_year"])].append(x)
    require(set(hrows)==set(srows)==set(erows)==set(blocks),"Mismatch in available source years")
    result=[]
    for (anchor,year),h in sorted(hrows.items()):
        s=srows[anchor,year]
        e=erows[anchor,year]
        require(anchor in ANCHORS and 2003<=year<=anchor,"Unexpected years")
        require(s["anchor_valid"]==s["no_registered_intervening_cut"]+s["registered_cut_between"]+s["undated_unknown"],"Source class closure")
        require(s["no_registered_intervening_cut"]==h["only_registered_event_clear_anchor_cells"]==e["no_registered_intervening_cut"],"Event-free cohort mismatch")
        require(s["registered_cut_between"]==h["recorded_cut_cells_excluded"]==e["registered_cut_between"],"Harvested cohort mismatch")
        require(s["undated_unknown"]==e["undated_unknown"],"Undated event mismatch")
        b=blocks[anchor,year]
        for field in ("anchor_valid","no_registered_intervening_cut","registered_cut_between","undated_unknown"):
            require(sum(z[field] for z in b)==s[field],"Geographic block total mismatch "+field)
        validcut=s["registered_cut_between"]
        safe=s["no_registered_intervening_cut"]
        require(safe>0,"No uncut reference pixels")
        raw_uncut=s["raw_anchor_density_sum_no_registered_intervening_cut"]
        require(raw_uncut>0,"No positive uncut reference density")
        scenarios={}
        for scenario in SCENARIOS:
            source=h["scenarios"][scenario]
            lo=float(source["model_raw_source_density_sum_lower"])
            hi=float(source["model_raw_source_density_sum_upper"])
            if lo>hi: lo,hi=hi,lo
            # Scenario temporal factor within one source product only.
            mid=(lo+hi)/2
            factor=mid/raw_uncut
            citymean=mid/safe
            version1_cut=validcut*citymean
            version2_cut=0.
            small_control_cut=0
            block_rows=[]
            for z in b:
                n=int(z["registered_cut_between"])
                controls=int(z["no_registered_intervening_cut"])
                if n==0: continue
                local=(controls>=MIN_LOCAL_CONTROLS and z["raw_anchor_density_sum_no_registered_intervening_cut"]>0)
                baseline=(float(z["raw_anchor_density_sum_no_registered_intervening_cut"])/controls if local else raw_uncut/safe)
                contribution=n*baseline*factor
                version2_cut+=contribution
                if not local: small_control_cut+=n
                block_rows.append({"east_20km":z["east_block"],"north_20km":z["north_block"],
                                   "cut_cells":n,"control_cells":controls,
                                   "local_mean_used":local,
                                   "modelled_cut_source_density_sum":contribution})
            require(sum(z["cut_cells"] for z in block_rows)==validcut,"Cut cells not accounted for")
            v0=mid*CELL_HA
            v1=(mid+version1_cut)*CELL_HA
            v2=(mid+version2_cut)*CELL_HA
            gain1=(v1-v0)/v1 if v1 else 0
            diff_total=abs(v2-v1)/v1 if v1 else 0
            diff_cut=abs(version2_cut-version1_cut)/version1_cut if version1_cut else 0
            scenarios[scenario]={
              "V0_no_later_harvest_cells_only_tTS_assumed":v0,
              "V1_city_mean_preharvest_proxy_tTS_assumed":v1,
              "V2_20km_mean_preharvest_proxy_tTS_assumed":v2,
              "V1_cut_proxy_component_tTS_assumed":version1_cut*CELL_HA,
              "V2_cut_proxy_component_tTS_assumed":version2_cut*CELL_HA,
              "V0_missing_later_harvest_area_share_of_V1":gain1,
              "V2_vs_V1_relative_total_revision":diff_total,
              "V2_vs_V1_relative_cut_component_revision":diff_cut,
              "V2_control_fallback_cut_cells":small_control_cut,
              "V2_control_fallback_cut_area_ha":small_control_cut*CELL_HA,
              "V2_cut_block_proxies":block_rows,
              "V2_marginal_change_below_2pct_total_and_5pct_cut_proxy":bool(diff_total<.02 and diff_cut<.05)
            }
        result.append({"anchor":anchor,"target_year":year,
              "source_valid_cells_at_anchor":s["anchor_valid"],
              "event_clear_cells_for_target":safe,
              "later_registered_harvest_cells_for_target":validcut,
              "later_registered_harvest_area_ha":validcut*CELL_HA,
              "undated_harvest_cells_unmodelled":s["undated_unknown"],
              "source_missing_biomass_cells_unmodelled":1425058-s["anchor_valid"],
              "scenarios":scenarios})
    require(len(result)==29 and {x["anchor"] for x in result}==set(ANCHORS),"Expected all annual comparisons")
    for anchor in ANCHORS:
        a=next(x for x in result if x["anchor"]==anchor and x["target_year"]==anchor)
        require(a["later_registered_harvest_cells_for_target"]==0,"Anchor year should have no later cut")
        ss=srows[anchor,anchor]
        observed=(ss["raw_anchor_density_sum_no_registered_intervening_cut"]+
                  ss["raw_anchor_density_sum_registered_cut_between"]+
                  ss["raw_anchor_density_sum_undated_unknown"])*CELL_HA
        require(observed>0,"Missing observed original product stock")
        # No physical comparison of source product levels across anchor years.
    considered=[x for x in result if x["later_registered_harvest_cells_for_target"]>0]
    by_anchor={}
    for anchor in ANCHORS:
        rows=[x for x in considered if x["anchor"]==anchor]
        max_total=max(x["scenarios"]["central"]["V2_vs_V1_relative_total_revision"] for x in rows)
        max_cut=max(x["scenarios"]["central"]["V2_vs_V1_relative_cut_component_revision"] for x in rows)
        below=sum(x["scenarios"]["central"]["V2_marginal_change_below_2pct_total_and_5pct_cut_proxy"] for x in rows)
        by_anchor[str(anchor)]={
            "years_with_later_registered_cut":len(rows),
            "central_max_relative_total_revision":max_total,
            "central_max_relative_cut_component_revision":max_cut,
            "central_years_below_joint_pragmatic_change_threshold":below,
            "refinement_decision":"STOP_IF_NO_INDEPENDENT_PREHARVEST_VALIDATION"
        }
    return {
      "status":"VERSIONED_HARVEST_SENSITIVITY_V0_V1_V2_293_NOT_VALIDATED_TOTAL_BIOMASS",
      "analysis_crs":"EPSG:3006","cell_size_m":25,"cell_area_ha":CELL_HA,
      "strict_nmd2018_forest_cells":1425058,
      "biomass_source_anchors":[2015,2018],
      "versions":{
        "V0":"Existing #274, modeled cells without recorded cuts after target before anchor; incomplete stock",
        "V1":"V0 plus assumed earlier cut-cell biomass from citywide uncut model-product mean, with target-year scenario factor; no measured preharvest mass",
        "V2":"V0 plus assumed earlier cut-cell biomass from same 20km block uncut mean, with citywide fallback for blocks with fewer than 1000 uncut cells; no measured preharvest mass",
        "V3":"GATED: only if date-safe preharvest stand structure, species or volume, independent reference and proper spatial validation become available"
      },
      "marginal_change_thresholds_not_accuracy_validation":{"relative_total_revision":.02,"relative_harvest_component_revision":.05,
        "require_both_and_independent_reference_for_accepted_model":True},
      "version_gain_definition":"Only sensitivity to assumptions, not reduction in true error",
      "cross_product_component_comparability_verified":False,
      "actual_preharvest_biomass_observed":False,
      "multiple_harvests_and_postharvest_regrowth_independently_reconstructed":False,
      "historical_forest_state_2003_independently_verified":False,
      "uncertainty_factors_are_statistical_confidence_intervals":False,
      "biological_growth_2003_2018_verified":False,
      "valid_full_municipality_historical_stock":False,
      "rows":result,"marginal_summary":by_anchor,
      "decision":"V1/V2 are explicit hypothesis generators; do not approve physical totals, infer measured harvested biomass, or add V3 for marginal numerical change alone. First obtain independent preharvest/reference data and evaluate out-of-block errors on common validation stands."
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    o=compute()
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_REGISTERED_HARVEST_VERSION_COHORTS_293",len(o["rows"]))
    for anchor,item in o["marginal_summary"].items():
        print("HARVEST_VERSION_MARGINAL_293",anchor,json.dumps(item))
    print("PASS_NO_FABRICATED_PREHARVEST_OBSERVATIONS_293")

if __name__=="__main__":
    main()
