#!/usr/bin/env python3
"""PR350: auditable 2003-2018 forest-cover IDENTIFIABILITY and harvest year events.

All forest hectares are 2018 NMD forest, never inferred 2003 cover.
Annual "Utförd avverkning" event hectares are rasterized source footprints in
municipal grid, NOT forest hectares, carbon removals, or annual forest loss.
No causal reforestation/land-use attribution without independent historic maps.
No new physical biomass/growth model and no original-source raster download.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

STATUS="SOURCE_VERIFIED_2003_2018_FOREST_MASK_IDENTIFIABILITY_HARVEST_EVENT_CONTEXT_350_NOT_FOREST_CHANGE"
SOURCES={
 "harvest":"REGISTERED_HARVEST_EVENT_TIMELINE_NOT_GROUND_TRUTH",
 "nmd2018":"REAL_FULL_25M_LULEA_GRID_STRICT_NMD_FOREST_COVERAGE_NOT_GROWTH",
 "historic":"REAL_REMOTE_HISTORICAL_RASTER_HEADER_AUDIT_NOT_SAME_CELL_COMPLETENESS",
 "strata":"REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS",
 "prior349":"SOURCE_VERIFIED_ANNUAL_HARVEST_EVENT_AND_PROXY_RECONCILIATION_2003_2018_349_NOT_OBSERVED_STOCK",
 "stop348":"SOURCE_VERIFIED_BIOMASS_MODEL_DECISION_AND_STOP_GATE_348_NOT_FIELD_VALIDATION",
}

def require(ok,msg):
 if not ok:raise ValueError(msg)

def run(source):
 for k,status in SOURCES.items():
  require(source[k].get("status")==status,"Missing/changed verified source: "+k)
 h=source["harvest"];n=source["nmd2018"];historic=source["historic"]
 s=source["strata"];p=source["prior349"];g=source["stop348"]
 require(h["crs"]=="EPSG:3006" and h["cell_size_m"]==25
         and h["first_year"]==2003 and h["last_year"]==2018
         and h["source_layer"]=="Harvest" and h["date_field"]=="Avvdatum"
         and h["not_a_date_field"]=="Arendear", "Harvest source/year/CRS changed")
 require(n["analysis_crs"]=="EPSG:3006" and n["cell_size_m"]==25
         and n["nmd_original_crs"]=="EPSG:3006"
         and n["nmd_original_cell_m"]==10
         and n["all_target_windows_processed_without_stride"] is True
         and n["forest_2018_not_proof_of_forest_in_2003_2015_2025"] is True,
         "Original NMD2018 forest mask no longer verified")
 require(s["analysis_crs"]=="EPSG:3006" and s["cell_size_m"]==25
         and p["analysis_crs"]=="EPSG:3006" and p["cell_size_m"]==25
         and g["analysis_crs"]=="EPSG:3006" and g["cell_size_m"]==25,
         "Paired 25m source grid changed")
 require(h["inside_boundary_cells"]==n["in_city_grid_cells"]==7926380,
         "Event grid and full municipality grid do not reconcile")
 require(n["strict_NMD2018_forest_cells"]==s["full_strict_NMD2018_forest_cells"]
         ==p["full_NMD2018_strict_forest_cells"]==1425058,
         "NMD2018 strict forest extent mismatch")
 require(s["joint_valid_original_cells"]==p["joint_2015_2018_valid_cells"]==1298054,
         "Original paired forest anchor population mismatch")
 require(p["fixed_unharvested_2003_2018_A0_A2_cells"]==g["locked_cells"]==1286044,
         "Locked non-cut cohort mismatch")
 require(historic["historical_2003_full_predictor_set_found"] is False
         and historic["historical_2010_full_predictor_set_found"] is False
         and historic["pixelwise_reprojection_or_mask_undertaken"] is False,
         "Historical source status changed: do not interpret as forest cover")
 require(p["historical_2003_forest_mask_not_independently_verified"] is True
         and p["total_Lulea_historical_biomass_verified"] is False
         and g["decision_gates"]["permit_new_V4"] is False,
         "PR348/349 stop gate has changed")
 require(h["cells_with_recorded_harvest"]==236775
         and h["cells_in_more_than_one_recorded_year"]==812
         and h["cells_in_undated_harvest_polygon"]==659,
         "Registered event spatial union changed")
 years=set(range(2003,2019))
 areas={int(k):float(v) for k,v in h["rasterized_area_ha_by_year"].items()}
 require(set(areas)==years,"Missing registered harvest year 2003-2018")
 annual=[]
 summed_event_ha=0.
 for y in sorted(years):
  area=areas[y]; require(area>0 and math.isclose(area/.0625,round(area/.0625),abs_tol=1e-8),
                         "Original event area not aligned to 25m grid")
  summed_event_ha+=area
  annual.append({"year":y,"dated_registered_harvest_raster_cells":int(round(area/.0625)),
                 "dated_registered_harvest_raster_ha":area,
                 "event_source":"Skogsstyrelsen Utförd avverkning; Avvdatum",
                 "year_is_exact_cut_date_verified":False,
                 "event_area_equals_annual_forest_loss_ha":False,
                 "event_area_equals_lulea_2003_forest_area_ha":False})
 require(summed_event_ha>=h["cells_with_recorded_harvest"]*.0625,
         "Impossible sum of dated events below unique source event cell footprint")
 meta=[]
 for key,item in historic["sources"].items():
  meta.append({
   "source_id":key,
   "kind":item["kind"],"nominal_year":item.get("nominal_year"),
   "original_url":item["source_url"],
   "header_status":item["remote_raster_metadata_status"],
   "is_independently_verified_2003_forest_vegetation_mask":False,
   "is_historic_2003_land_cover_validation":False,
  })
 require(any(x["source_id"]=="2010_biomass_original" for x in meta)
         and all(not x["is_independently_verified_2003_forest_vegetation_mask"] for x in meta),
         "An alternative modeled source cannot be silently promoted to 2003 observed land cover")
 year2003={a["year"]:a for a in annual}[2003]
 return {
  "status":STATUS,"analysis_start_year":2003,"analysis_end_year":2018,
  "analysis_crs":"EPSG:3006","cell_size_m":25,
  "original_NMD2018_source_res_m":10,
  "full_Lulea_target_grid_cells":n["in_city_grid_cells"],
  "NMD2018_strict_forest_cells":n["strict_NMD2018_forest_cells"],
  "NMD2018_strict_forest_ha":n["strict_NMD2018_forest_cells"]*.0625,
  "NMD2018_forest_is_2003_forest":False,
  "anchor_2015_and_SGD2_joint_forest_valid_cells":s["joint_valid_original_cells"],
  "fixed_A0_A2_without_registered_harvest_cells":p["fixed_unharvested_2003_2018_A0_A2_cells"],
  "dated_harvest_spatial_union_cells_whole_municipal_grid":h["cells_with_recorded_harvest"],
  "dated_harvest_spatial_union_ha_whole_municipal_grid":h["cells_with_recorded_harvest"]*.0625,
  "dated_harvest_events_in_multiple_years_cells":h["cells_in_more_than_one_recorded_year"],
  "undated_harvest_event_cells_whole_municipal_grid":h["cells_in_undated_harvest_polygon"],
  "annual_event_hectares_sum_with_possible_repeat_events":summed_event_ha,
  "registered_harvest_2003_event_ha":year2003["dated_registered_harvest_raster_ha"],
  "registered_harvest_2018_event_ha":annual[-1]["dated_registered_harvest_raster_ha"],
  "annually_observed_forest_loss_or_gain_ha":None,
  "confirmed_2003_forest_ha":None,
  "confirmed_2003_to_2018_forest_area_change_ha":None,
  "forest_reforested_from_2003_ha":None,
  "forest_converted_to_other_land_use_ha":None,
  "replanting_regeneration_event_cannot_be_proven_from_harvest_polygon":True,
  "can_infer_2003_forest_from_2010_kNN_biomass_presence":False,
  "historical_forest_2003_mask_source_verified":False,
  "year_2000_2002_harvest_history_in_scope":False,
  "original_raster_reprojection_claimed_in_this_aggregate_only_audit":False,
  "original_NMD2018_10m_to_25m_reprojection_verified_in_upstream":True,
  "dated_event_source_is_census_of_all_legal_and_unreported_cuts":False,
  "source_modelled_biomass_is_measured_forest_cover":False,
  "no_original_new_raster_pixels_emitted":True,
  "physical_V4_authorized":False,"V2_V3_changed":False,
  "historical_source_inventory":meta,
  "annual_registered_event_areas":annual,
  "historical_mask_gate":{
   "decision":"NOT_IDENTIFIABLE_FROM_CURRENT_NMD2018_AND_HARVEST_DATA_ALONE",
   "needed_before_area_change":[
    "Official or independently validated 2003-era forest land-cover raster/polygons with known acquisition dates",
    "Verified historical land-cover category semantics and classification accuracy for Norrbotten",
    "Actual CRS of BOTH historic source and NMD2018, full rastergrid reprojection to EPSG:3006/25m",
    "Same boundary and spatial frame; account for forest regeneration after harvesting, not inferred from event polygons",
    "Change matrix with spatial block QA, explicit nodata/unknown, and source-era uncertainty"
   ],
   "not_a_zero_change_estimate":True,
   "next_step":"Retrieve and validate original early-2000s land-cover evidence before computing a forest transition matrix."
  },
  "sources":{
   "registered_harvest":"docs/data/avverkning_rutnatsanalys_2003_2018.json",
   "NMD2018_strict_forest":"docs/data/biomass_full_city_forest_inland_265.json",
   "historic_raster_catalog":"docs/data/biomass_historical_raster_sources_224.json",
   "paired_harvest_strata":"docs/data/biomass_full_forest_historical_harvest_270.json",
   "harvest_biomass_sensitivity":"docs/data/biomass_harvest_2003_2018_349.json",
   "model_stop":"docs/data/biomass_model_decision_stop_348.json"
  },
  "decision":"2003_2018_REGISTERED_HARVEST_CONTEXT_ONLY_HISTORICAL_FOREST_AREA_CHANGE_NOT_ESTIMATED"
 }

def main():
 p=argparse.ArgumentParser()
 for k in SOURCES:p.add_argument("--"+k,required=True,type=Path)
 p.add_argument("--output",required=True,type=Path)
 opt=p.parse_args()
 doc=run({k:json.loads(getattr(opt,k).read_text(encoding="utf-8")) for k in SOURCES})
 opt.output.parent.mkdir(exist_ok=True,parents=True)
 opt.output.write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
 print("PASS_HISTORIC_FOREST_MASK_IDENTIFIABILITY_350",json.dumps({
 "from":doc["analysis_start_year"],"to":doc["analysis_end_year"],
 "years":len(doc["annual_registered_event_areas"]),
 "NMD2018_forest_ha":doc["NMD2018_strict_forest_ha"],
 "forest_change_2003_2018":doc["confirmed_2003_to_2018_forest_area_change_ha"]}))
if __name__=="__main__":main()
