#!/usr/bin/env python3
"""PR354 verify exact annually partitioned actual registered harvest years."""
import argparse,json,math
from pathlib import Path
import numpy as np
from audit_preharvest_age_2003_2018_354 import (
 STATUS,AGES,YEAR0,YEAR1,anchor_for,first_event,prior_event_mask,BUCKETS
)

def synthetic():
 assert [anchor_for(y) for y in range(2003,2019)]==[2000]*3+[2005]*5+[2010]*8
 bits=np.array([[1<<(2003-YEAR0),(1<<(2003-YEAR0))|(1<<(2008-YEAR0)),
                 1<<(2018-YEAR0),0]],dtype="uint32")
 y=first_event(bits)
 assert y.tolist()==[[2003,2003,2018,9999]]
 assert prior_event_mask(bits,2000,2008).tolist()==[[True,True,False,False]]
 assert prior_event_mask(bits,2010,2018).tolist()==[[False,False,False,False]]
 assert 50+(2003-2000)==53
 print("PASS_SYNTHETIC_AGE_PREHARVEST_CUT_YEAR_354")

def report(path):
 j=json.loads(path.read_text(encoding="utf-8"))
 assert j["status"]==STATUS
 assert j["analysis_crs"]=="EPSG:3006" and j["cell_size_m"]==25
 assert j["forest_age_original_epsg"]=="EPSG:3021"
 assert j["all_source_raster_grids_reprojected_to_actual_event_grid"] is True
 assert set(j["historic_age_source_SHA256"])==set(map(str,AGES))
 a=j["annual"]
 assert [x["year"] for x in a]==list(range(YEAR0,YEAR1+1))
 assert all(x["source_age_anchor"]==anchor_for(x["year"]) for x in a)
 assert all(x["first_registered_event_cells"]>=x["modelled_pre_event_age_usable_cells"]>=0 for x in a)
 assert sum(x["first_registered_event_cells"] for x in a)==j["total_first_event_cells"]>0
 assert sum(x["modelled_pre_event_age_usable_cells"] for x in a)==j["total_usable_modelled_age_at_first_cut_cells"]>0
 assert math.isclose(sum(x["modelled_pre_event_age_usable_area_ha"] for x in a),
                     j["total_usable_modelled_age_at_first_cut_area_ha"])
 assert all(x["first_registered_event_cells"]==
    x["undated_harvest_overlap_excluded"]+
    x["known_intervening_harvest_excluded"]+
    x["missing_or_invalid_source_age_cells"]+
    x["modelled_pre_event_age_usable_cells"] for x in a)
 for x in a:
  assert sum(x["modelled_age_buckets"].values())==x["modelled_pre_event_age_usable_cells"]
  assert x["mean_modelled_age_at_first_registered_cut_years"] is None or (
   0<x["mean_modelled_age_at_first_registered_cut_years"]<330)
 assert sum(b["usable_cut_cells"] for b in j["20km_blocks"])==j["total_usable_modelled_age_at_first_cut_cells"]
 for key in ("harvest_registrations_are_complete_census",
             "historic_2000_to_2002_harvest_event_history_known",
             "model_reference_year_equals_actual_imagery_date_verified",
             "model_age_2000_2005_2010_field_accuracy_verified",
             "model_age_unit_and_scale_certified_by_independent_SLUMetadata",
             "height_indirect_age_regression_used",
             "model_age_at_harvest_equals_measured_harvest_age",
             "actual_forestry_felling_decision_or_management_age_known",
             "NMD2018_forest_mask_used_as_2003_truth",
             "all_municipal_first_cuts_known",
             "2025_model_age_used","physical_V4_authorized","V2_V3_changed"):
  assert j[key] is False,key
 assert j["overlapping_dated_years_first_event_only"]
 assert j["undated_harvest_polygons_excluded"]
 assert j["2003_first_events_can_have_earlier_2000_2002_cut_unseen"]
 print("PASS_VERIFIED_HISTORICAL_AGE_AT_REGISTERED_CUTS_2003_2018_354",
       j["total_usable_modelled_age_at_first_cut_cells"])

if __name__=="__main__":
 parser=argparse.ArgumentParser()
 parser.add_argument("--report",type=Path)
 parser.add_argument("--synthetic",action="store_true")
 args=parser.parse_args()
 synthetic()
 if not args.synthetic:
  assert args.report is not None
  report(args.report)
