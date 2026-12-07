#!/usr/bin/env python3
"""PR237: publish only the REAL exact same-cell overlap with provenance gates."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
KEY="fixed_noharvest_joint_sis_structure_overlap_237"
STATUS="REAL_EXACT_2003_2018_NO_RECORDED_HARVEST_AND_JOINT_SIS_STRUCTURE_SAME_CELL_OVERLAP_NOT_GROWTH"
def validate(pilot,prior):
    if pilot.get("status")!="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT":
        raise ValueError("Not original real 2015/SGD2 workflow")
    if pilot.get("analysis_crs")!="EPSG:3006" or pilot.get("cell_size_m")!=25:
        raise ValueError("Not exact EPSG3006/25m common grid")
    x=pilot.get(KEY);fixed=pilot.get("cellwise_fixed_noharvest_backcast_235")
    joint=pilot.get("joint_sis_basal_dgv_cohort")
    if not all(isinstance(v,dict) for v in (x,fixed,joint)):
        raise ValueError("Missing exact real mask or previously verified source reports")
    if x.get("status")!=STATUS:raise ValueError("Wrong result status")
    if x["base_cells"]!=joint["base_cells"] or x["base_cells"]!=183407:
        raise ValueError("Different base populations")
    if x["fixed235_cells"]!=fixed["number_of_fixed_cells"] or x["fixed235_cells"]!=180126:
        raise ValueError("Not original fixed #235 cohort")
    if x["joint214_cells"]!=joint["joint_all_five_valid_cells"] or x["joint214_cells"]!=132527:
        raise ValueError("Not the original #214 source masks")
    if prior.get("status")!="VERIFIED_EXISTING_SOURCE_ELIGIBILITY_RECONCILIATION_NO_NEW_GROWTH_MODEL":
        raise ValueError("No previous #236 evidence register")
    for a,b in (
        ("shared_base_source_cells","base_cells"),
        ("fixed_no_registered_2003_2018_cells","fixed235_cells"),
        ("SIS_basal_DGV_all_valid_cells","joint214_cells")):
        if prior[a]!=x[b]:raise ValueError("Previously documented population differs: "+a)
    lo=prior["intersection_lower_bound_cells"]
    hi=prior["intersection_upper_bound_cells"]
    if not lo<=x["exact_joint_fixed_overlap_cells"]<=hi:
        raise ValueError("Original report outside conservative #236 bounds")
    # #237 derives a tighter generic bound for two masks using all 132527
    # joint cells. #236 used the 131723 no-recent-event subset and a
    # conservative universe bound, so the two lower bounds need not match.
    if x["previous_mathematical_lower_bound"]<lo:
        raise ValueError("Current calculated lower bound weaker than verified #236")
    if x["previous_mathematical_upper_bound"]<hi:
        raise ValueError("Current generic intersection upper bound cannot undercut #236")
    if x["exact_joint_fixed_overlap_cells"]+x["fixed235_missing_joint_sources_cells"]!=x["fixed235_cells"]:
        raise ValueError("Fixed population not partitioned")
    if x["exact_joint_fixed_overlap_cells"]+x["joint214_with_registered_event_2003_2018_cells"]!=x["joint214_cells"]:
        raise ValueError("Joint source population not partitioned")
    if sum(z["cells"] for z in x["spruce_share_2015_bins"])!=x["exact_joint_fixed_overlap_cells"]:
        raise ValueError("Spruce strata not exhaustive")
    if sum(x["geographic_20km_block_cell_counts_sorted"])!=x["exact_joint_fixed_overlap_cells"]:
        raise ValueError("Block strata not exhaustive")
    if any(not x.get(k) for k in ("same_cell_measured_not_inferred_bounds",
       "source_grids_already_fully_warped_to_same_target","no_2010_biomass_or_species_used")):
        raise ValueError("Raster grid/provenance invalid")
    if any(x.get(k) for k in ("verified_age_2015_or_SGD2_observation_used",
        "SIS_physical_units_or_observation_year_certified",
        "biological_growth_2003_2018_estimated","model_v2_created")):
        raise ValueError("Unsupported biological inference")
    def finite(o):
        if isinstance(o,float) and not math.isfinite(o):raise ValueError("Nonfinite source")
        if isinstance(o,dict):
            for v in o.values():finite(v)
        if isinstance(o,list):
            for v in o:finite(v)
    finite(x)
    return {
     "status":STATUS,
     "previous_evidence":"docs/data/biomass_backcast_evidence_reconciliation_236.json",
     "prior_bounds_are_not_measured":True,
     "result":x,
     "synthetic_data_used":False,
     "no_new_growth_function_or_historical_biomass_reconstructed":True
    }
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--prior",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=validate(json.loads(a.source.read_text(encoding="utf-8")),
               json.loads(a.prior.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_EXACT_FIXED_JOINT_OVERLAP_237",o["result"]["exact_joint_fixed_overlap_cells"])
if __name__=="__main__":main()
