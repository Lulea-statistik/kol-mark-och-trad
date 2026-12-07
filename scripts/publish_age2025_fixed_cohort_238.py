#!/usr/bin/env python3
"""PR238: publish only genuine 2025 original age-product pixel QA, never historical ages."""
import argparse,json,math
from pathlib import Path
KEY="age2025_fixed_joint_support_238"
STATUS="REAL_2025_AGE_PRODUCT_PIXEL_COVERAGE_ON_FIXED_2003_2018_NO_RECORDED_HARVEST_AND_SIS_COHORT_NOT_HISTORIC_AGE"
def validate(pilot,prior,age199):
    x=pilot.get(KEY);mask=pilot.get("fixed_noharvest_joint_sis_structure_overlap_237")
    if pilot.get("analysis_crs")!="EPSG:3006" or pilot.get("cell_size_m")!=25:
        raise ValueError("Unexpected analysis grid")
    if not isinstance(x,dict) or not isinstance(mask,dict) or x.get("status")!=STATUS:
        raise ValueError("Missing real source 2025 age result")
    if prior.get("status")!="REAL_EXACT_2003_2018_NO_RECORDED_HARVEST_AND_JOINT_SIS_STRUCTURE_SAME_CELL_OVERLAP_NOT_GROWTH":
        raise ValueError("Missing original verified #237 report")
    if x["matched_fixed_joint_237_cells"]!=prior["result"]["exact_joint_fixed_overlap_cells"] or x["matched_fixed_joint_237_cells"]!=130623:
        raise ValueError("Unexpected or non-identical #237 mask")
    if not (x["native_age_crs"]=="EPSG:3006" and x["native_age_cell_m"]==10
            and x["age_grid_fully_warped_to_actual_25m_analysis_grid"]):
        raise ValueError("Original age2025 raster geometry unverified")
    n=x["matched_fixed_joint_237_cells"]
    for name,key in (("pine2025","age2025_independent_pine"),("spruce2025","age2025_independent_spruce")):
        v=age199["sources"][key]
        if v["geometry_and_nodata_probe"]!="VERIFIED_GEOMETRY_AND_NODATA" or v["source_nominal_year"]!=2025:
            raise ValueError("Reused source #199 never verified native original age2025")
        if v["historical_age_observation_verified"] or v["source_year_verified_for_2015_or_2018_model"]:
            raise ValueError("Source provenance has changed; review before reuse")
        row=x["sources"][name]
        if row["valid_cells"]+row["zeros"]+row["missing_or_out_of_range"]!=n:
            raise ValueError("Age2025 validity doesn't reconcile")
        if sum(row["hist_cells"])!=row["valid_cells"] or sum(row["valid_by_2015_spruce_share_bin"])!=row["valid_cells"]:
            raise ValueError("Age2025 distribution not exhaustive")
    if sum(x["both_by_2015_spruce_share_bin"])!=x["pine_and_spruce_valid_cells"]:
        raise ValueError("Age2025 dual-source joint strata mismatch")
    if sum(x[k] for k in ("pine_and_spruce_valid_cells","pine_only_cells","spruce_only_cells","neither_valid_cells"))!=n:
        raise ValueError("Age2025 source support partition broken")
    for flag in ("source_2025_is_2015_or_SGD2_observed_age","fixed_without_registered_2003_2018_event_2025_undisturbed",
                 "registered_2019_2025_harvests_checked","single_year_age_backcast_2015_or_2018_computed",
                 "age_model_units_and_semantics_verified_for_growth","true_annual_biomass_growth_estimated","physical_v2_generated"):
        if x[flag] is not False:raise ValueError("False retrospective age or growth claim: "+flag)
    if x["no_2010_biomass_used"] is not True:raise ValueError("2010 reintroduced")
    def finite(a):
        if isinstance(a,float) and not math.isfinite(a):raise ValueError("Nonfinite value")
        if isinstance(a,dict):
            for v in a.values():finite(v)
        if isinstance(a,list):
            for v in a:finite(v)
    finite(x)
    return {"status":STATUS,"source_pr_237":"docs/data/biomass_fixed_joint_growth_sources_237.json",
            "source_pr_199":"docs/data/biomass_age_si_readiness_199.json",
            "synthetic_data_used":False,"age_observed_at_model_anchors":False,
            "result":x}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--prior",type=Path,required=True)
    p.add_argument("--age-evidence",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=validate(json.loads(a.source.read_text(encoding="utf-8")),
       json.loads(a.prior.read_text(encoding="utf-8")),
       json.loads(a.age_evidence.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_2025_AGE_COVERAGE_ON_237_COHORT_238",{
        "fixed":o["result"]["matched_fixed_joint_237_cells"],
        "both":o["result"]["pine_and_spruce_valid_cells"]})
if __name__=="__main__":main()
