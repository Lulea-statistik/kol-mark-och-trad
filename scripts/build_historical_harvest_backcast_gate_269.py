#!/usr/bin/env python3
"""PR269: historical event/anchor decision ledger for 2000-2018.

Reads *published real data* from PR194 and PR235. Never invents 2000-02
harvest coverage, removed biomass, or independent field-calibrated growth.
This is the decision gate before event-aware native-grid backcasting.
"""
import argparse,json,math
from pathlib import Path

START=2000
FIRST_RECORDED=2003
ANCHORS=(2015,2018)
CELL_HA=0.0625

def require(test,reason):
    if not test:raise ValueError(reason)

def run(events,backcast):
    require(events["status"]=="VERIFIED_REAL_ANNUAL_REGISTERED_HARVEST_ELIGIBILITY_NOT_BIOMASS",
            "Wrong original harvest evidence")
    require(backcast["status"]=="REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY",
            "Wrong original fixed-cohort evidence")
    require(events["analysis_crs"]=="EPSG:3006" and backcast["result"]["analysis_crs"]=="EPSG:3006",
            "Source coordinate systems mismatch")
    require(events["cell_size_m"]==25 and backcast["result"]["cell_size_m"]==25,
            "Source resolutions mismatch")
    n=events["source_cells"]
    result=backcast["result"]
    fixed=result["number_of_fixed_cells"]
    require(n==183407 and fixed==180126,"Pilot cohort has changed; recompute rather than force")
    require(result["excluded_registered_harvest_cells"]==n-fixed,"Fixed cohort harvest exclusion closure mismatch")
    require(result["no_2010_raster_used"],"2010 data leaked into model")
    require(not result["raw_modelled_anchor_sum_is_verified_physical_tTS"],"False physical unit claim")
    require(not events["registered_harvest_volume_calculated"],"No volume may be inferred from polygons")
    yearly=[]
    for year in range(START,2019):
        records=[]
        for anchor in ANCHORS:
            if year>anchor:continue
            entries=events["event_year_mask"][str(anchor)]
            matches=[x for x in entries if x["target_year"]==year]
            if year<FIRST_RECORDED:
                require(not matches,"2000-2002 registered-event source unexpectedly present")
                eligible=None
                blocked=None
                event_status="UNVERIFIED_PRE_2003_HARVEST_HISTORY"
            elif year==anchor:
                require(not matches,"No intervening-year mask should exist for anchor itself")
                eligible=n
                blocked=0
                event_status="AT_ANCHOR_NO_INTERVENING_INTERVAL"
            else:
                require(len(matches)==1,"Missing or duplicate year/anchor harvest eligibility")
                entry=matches[0]
                require(entry["anchor_year"]==anchor and entry["same_valid_source_cells"]==n,
                        "Event source and cohort disagree")
                eligible=entry["not_blocked_by_registered_event_cells"]
                blocked=entry["blocked_by_registered_event_cells"]
                require(eligible+blocked==n,"Yearly registered harvest partition mismatch")
                require(math.isclose(entry["not_blocked_area_ha"],eligible*CELL_HA,abs_tol=1e-9),
                        "Area/cell discrepancy")
                require(math.isclose(entry["blocked_area_ha"],blocked*CELL_HA,abs_tol=1e-9),
                        "Blocked area/cell discrepancy")
                event_status="RECORDED_EVENT_CLEARANCE_ONLY_NOT_STAND_VALIDATION"
            # Only published *fixed-cohort* uncut scenarios have indexes, and
            # those begin 2003; these must not be mistaken for all eligible cells.
            model_anchors=result["groups"]["all_fixed_cells"]["anchors"][str(anchor)]["scenarios"]
            index={}
            for scenario in ("low","central","high"):
                curve=model_anchors[scenario]
                if year<FIRST_RECORDED:
                    index[scenario]=None
                else:
                    require(year in curve["years"],"Missing year in published backcast")
                    val=curve["anchor_normalized_index"][curve["years"].index(year)]
                    require(val is not None and math.isfinite(val) and val>=0,
                            "Invalid published scenario index")
                    index[scenario]=val
            records.append({
                "anchor":anchor,"target":year,
                "same_original_pilot_cells":n,
                "not_blocked_by_registered_cut_cells":eligible,
                "blocked_by_registered_cut_cells":blocked,
                "event_status":event_status,
                "fixed_no_registered_cut_common_cohort_cells":fixed if year>=FIRST_RECORDED else None,
                "fixed_common_cohort_only_sensitivity_index_anchor100":index,
                "biomass_before_harvest_tonTSha":None,
                "removed_biomass_tonTS":None,
                "reconstructed_biomass_tonTSha":None,
                "physical_growth_verified":False
            })
        yearly.append({"year":year,"anchors":records,
                       "pre2003_gap_not_closed":year<FIRST_RECORDED})
    # Diagnostic: forward in time fewer intervening registered events.
    for anchor in ANCHORS:
        series=[next(x for x in year["anchors"] if x["anchor"]==anchor)
                for year in yearly if FIRST_RECORDED<=year["year"]<anchor]
        require(all(a["blocked_by_registered_cut_cells"]>=b["blocked_by_registered_cut_cells"]
                    for a,b in zip(series,series[1:])),
                "Registered cut clearance must be monotonic within each anchor")
    for anchor in ANCHORS:
        entry=next(x for x in yearly if x["year"]==anchor)["anchors"]
        match=next(v for v in entry if v["anchor"]==anchor)
        require(all(math.isclose(q,100,abs_tol=1e-8)
                    for q in match["fixed_common_cohort_only_sensitivity_index_anchor100"].values()),
                "Published anchor index should be 100")
    return {
       "status":"VERIFIED_EXISTING_REAL_2015_2018_HARVEST_EVENT_BACKCAST_READINESS_269_NO_PHYSICAL_2000_ESTIMATE",
       "evidence_files":["docs/data/biomass_annual_harvest_eligibility_194.json",
                         "docs/data/biomass_cellwise_fixed_noharvest_backcast_235.json"],
       "analysis_crs":"EPSG:3006","cell_size_m":25,
       "pilot_is_unbiased_municipal_sample":False,
       "pilot_source_cells":n,"pilot_source_area_ha":n*CELL_HA,
       "fixed_no_registered_2003_2018_cohort_cells":fixed,
       "fixed_area_ha":fixed*CELL_HA,
       "excluded_registered_2003_2018_cut_cells":n-fixed,
       "verified_registered_event_years_start":FIRST_RECORDED,
       "years_2000_2002_registered_events_verified":False,
       "anchor_source_biomass_components_equivalent":False,
       "2015_and_2018_products_treated_as_separate_anchors":True,
       "fixed_cohort_2003_2018_indexes_are_only_assumed_sensitivity":True,
       "harvest_polygons_measure_removed_biomass":False,
       "harvest_polygons_pre_event_standing_stock_observed":False,
       "harvest_clearance_proves_no_undocumented_cut":False,
       "no_2010_used_for_calibration":True,
       "no_2025_or_SGD3_used":True,
       "physical_2000_biomass_reconstructed":False,
       "annual_years":yearly,
       "decision":{
          "first_estimable_year_under_recorded_event_screen":2003,
          "year_2000":"INSUFFICIENT_2000_2002_HARVEST_EVIDENCE_AND_CALIBRATED_GROWTH",
          "uncut_candidate":"Use separately anchored 2015 and SGD2 fixed-cell sensitivity series; next test calibrated age/SIS/structure increments",
          "cut_candidate":"Need original event year and pre-event biomass / harvest intensity / residual biomass: event polygon alone insufficient",
          "next_real_pixel_operation":"Apply annual Avvdatum masks to whole EPSG3006 25m strict-NMD cohort; select pre-/post-event anchor by actual dates, keep pre-2003 UNKNOWN; never assume recorded presence equals removed biomass",
          "model_expansion_M4_M5":False
       }
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--events",type=Path,required=True)
    p.add_argument("--backcast",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=run(json.loads(a.events.read_text(encoding="utf-8")),
          json.loads(a.backcast.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_HISTORICAL_BACKCAST_GATE_269",o["pilot_source_cells"],
          o["fixed_no_registered_2003_2018_cohort_cells"])

if __name__=="__main__":main()
