#!/usr/bin/env python3
"""PR306: quantify relative scenario sensitivity in already verified V0-V3.

These are re-computations from source-anchored scenario model assumptions,
NOT observed forest stock, statistically calibrated uncertainty or new V4.
"""
import argparse,json,math
from pathlib import Path
from versioned_harvest_backcast_293 import compute as compute293
from audit_felling_age_294 import compute as compute294

def ratio(x,y):
    return float(x)/float(y) if y else None

def compute():
    v2=compute293()
    v3=compute294()
    assert v2["status"]=="VERSIONED_HARVEST_SENSITIVITY_V0_V1_V2_293_NOT_VALIDATED_TOTAL_BIOMASS"
    assert v3["status"]=="DATED_FELLING_AGE_65_80_100_V3_SENSITIVITY_294_NOT_FIELD_VALIDATED"
    assert v2["analysis_crs"]==v3["analysis_crs"]=="EPSG:3006"
    assert v2["cell_size_m"]==v3["cell_size_m"]==25
    assert not v2["valid_full_municipality_historical_stock"]
    assert not v3["full_municipal_biomass_2003_2018_verified"]
    assert v2["strict_nmd2018_forest_cells"]==1425058
    rows2={(r["anchor"],r["target_year"]):r for r in v2["rows"]}
    rows3={(r["anchor"],r["target_year"]):r for r in v3["rows"]}
    assert set(rows2)==set(rows3) and len(rows2)==29
    annual=[]
    for (anchor,year),r in sorted(rows2.items()):
        s=rows3[(anchor,year)]
        assert s["later_cut_cells"]==r["later_registered_harvest_cells_for_target"]
        scen={}
        for scenario in ("low","central","high"):
            from2=r["scenarios"][scenario]
            from3=s["scenarios"][scenario]
            v0=from2["V0_no_later_harvest_cells_only_tTS_assumed"]
            v1=from2["V1_city_mean_preharvest_proxy_tTS_assumed"]
            v2value=from2["V2_20km_mean_preharvest_proxy_tTS_assumed"]
            ages=from3["V3_felling_age_sensitivity"]
            aged={int(k):x["overall_scenario_tTS"] for k,x in ages.items()}
            assert set(aged)=={65,80,100}
            assert v0<=v1+1e-8 and v0<=v2value+1e-8
            assert aged[65]<=aged[80]+1e-8 and aged[80]<=aged[100]+1e-8
            scen[scenario]={
              "V0_event_clear_only_tTS_assumed":v0,
              "V1_city_proxy_tTS_assumed":v1,
              "V2_20km_proxy_tTS_assumed":v2value,
              "V3_65_tTS_assumed":aged[65],
              "V3_80_tTS_assumed":aged[80],
              "V3_100_tTS_assumed":aged[100],
              "cut_proxy_share_of_V2":ratio(v2value-v0,v2value),
              "V2_versus_V1_absolute_fraction_V1":ratio(abs(v2value-v1),v1),
              "V3_age_65_to_100_spread_fraction_of_V3_80":ratio(aged[100]-aged[65],aged[80]),
              "V3_80_versus_V2_absolute_fraction_V2":ratio(abs(aged[80]-v2value),v2value),
            }
        low=scen["low"]["V3_80_tTS_assumed"]
        high=scen["high"]["V3_80_tTS_assumed"]
        mid=scen["central"]["V3_80_tTS_assumed"]
        scenario_band_width=abs(high-low)/mid if mid else None
        age_spread=scen["central"]["V3_age_65_to_100_spread_fraction_of_V3_80"]
        proxy_fraction=scen["central"]["cut_proxy_share_of_V2"]
        annual.append({
          "anchor":anchor,"target_year":year,
          "source_anchor":str(anchor),
          "later_cut_cells":r["later_registered_harvest_cells_for_target"],
          "later_cut_area_ha":r["later_registered_harvest_area_ha"],
          "source_valid_cells_at_anchor":r["source_valid_cells_at_anchor"],
          "source_missing_biomass_cells_unmodelled":r["source_missing_biomass_cells_unmodelled"],
          "undated_harvest_cells_unmodelled":r["undated_harvest_cells_unmodelled"],
          "event_clear_cells_for_target":r["event_clear_cells_for_target"],
          "relative_scenario_corridor_V3_80_high_minus_low_abs":scenario_band_width,
          "relative_age_prior_effect_V3_65_to_100":age_spread,
          "relative_preharvest_proxy_component_in_V2":proxy_fraction,
          "relative_V2_vs_V1_change":scen["central"]["V2_versus_V1_absolute_fraction_V1"],
          "relative_V3_80_vs_V2_change":scen["central"]["V3_80_versus_V2_absolute_fraction_V2"],
          "scenario_contribution_is_model_assumption_not_statistical_variance":True,
          "all_year_scenarios":scen
        })
    # Equal nominal target years from 2015 and 2018 anchor are NOT same cell sample.
    # This comparison is descriptive source/model anchor divergence, not time change.
    targets={}
    for year in range(2003,2016):
        x=next(z for z in annual if z["anchor"]==2015 and z["target_year"]==year)
        y=next(z for z in annual if z["anchor"]==2018 and z["target_year"]==year)
        xv=x["all_year_scenarios"]["central"]["V3_80_tTS_assumed"]
        yv=y["all_year_scenarios"]["central"]["V3_80_tTS_assumed"]
        targets[str(year)]={
          "from_2015_anchor_V3_80_tTS_assumed":xv,
          "from_2018_anchor_V3_80_tTS_assumed":yv,
          "absolute_fraction_of_2015_value":abs(yv-xv)/xv if xv else None,
          "signed_fraction_2018_minus_2015_of_2015":(yv-xv)/xv if xv else None,
          "same_pixel_cohort_cross_anchor_proven":False,
          "source_product_harmonized":False,
          "difference_interpretable_as_true_forest_change":False
        }
    focus={}
    for anchor in (2015,2018):
        rows=[r for r in annual if r["anchor"]==anchor]
        for year in (2003,2005,2010,2015,2018):
            if year>anchor:continue
            rec=next(r for r in rows if r["target_year"]==year)
            focus[f"{anchor}:{year}"]={
              "cut_area_ha":rec["later_cut_area_ha"],
              "cut_component_fraction_of_V2_central":rec["relative_preharvest_proxy_component_in_V2"],
              "low_high_assumption_width_fraction_of_V3_80_central":rec["relative_scenario_corridor_V3_80_high_minus_low_abs"],
              "65_100_age_assumption_width_fraction_of_V3_80_central":rec["relative_age_prior_effect_V3_65_to_100"],
              "2015_vs_2018_anchor_difference_fraction":targets[str(year)]["absolute_fraction_of_2015_value"] if year<=2015 else None,
            }
    summary={}
    for anchor in (2015,2018):
        q=[r for r in annual if r["anchor"]==anchor]
        summary[str(anchor)]={
          "target_year_count":len(q),
          "largest_preharvest_proxy_share_of_V2":max(r["relative_preharvest_proxy_component_in_V2"] for r in q),
          "largest_growth_scenario_corridor_V3_80":max(r["relative_scenario_corridor_V3_80_high_minus_low_abs"] for r in q),
          "largest_age_sensitivity_V3_65_to_100":max(r["relative_age_prior_effect_V3_65_to_100"] for r in q),
          "largest_geographic_proxy_change_V1_to_V2":max(r["relative_V2_vs_V1_change"] for r in q),
          "largest_V3_80_change_from_V2":max(r["relative_V3_80_vs_V2_change"] for r in q),
          "maximum_source_missing_cells":max(r["source_missing_biomass_cells_unmodelled"] for r in q),
          "any_independently_validated_total":False
        }
    return {
     "status":"SOURCE_DERIVED_HISTORIC_2003_2018_ASSUMPTION_PRIORITY_306_NOT_ACCURACY",
     "source_models":["#274","#293","#294"],
     "analysis_crs":"EPSG:3006","cell_size_m":25,
     "strict_nmd2018_forest_cells":1425058,
     "anchors":[2015,2018],
     "target_period":[2003,2018],
     "source_years_2000_2002_without_verified_cut_history":True,
     "source_product_2015_2018_harmonized":False,
     "cross_anchor_year_comparisons_are_same_pixels":False,
     "scenarios_are_statistical_confidence_intervals":False,
     "observed_historical_biomass_estimated":False,
     "physical_v4_approved":False,
     "older_2010_age_assumption_calibrated_with_2015_2025_average_age_95_7":False,
     "source_missing_and_undated_events_are_not_imputed":True,
     "annual":annual,"focus":focus,"by_anchor":summary,
     "overlapping_year_anchor_contrast":targets,
     "decision":"Use within-anchor yearly uncertainty ranking to select next data validation. Source anchor contrast is not a measured model error: cohorts and product components differ. Age assumptions 65/80/100 are already sensitivity tested and 95.7 is only a provisional later-felling mean, not a historically calibrated felling prior. Keep V2 reference and V3 overlay without V4."
    }
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    opt=parser.parse_args()
    o=compute()
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_HISTORIC_BIOMASS_ASSUMPTION_BUDGET_306",json.dumps(o["by_anchor"],ensure_ascii=False))
    for k,v in o["focus"].items():
        print("PR306_PRIORITY_YEAR",k,json.dumps(v,ensure_ascii=False))
    print("PASS_NO_FABRICATED_HISTORICAL_STOCK_OR_V4_306")
if __name__=="__main__":
    main()
