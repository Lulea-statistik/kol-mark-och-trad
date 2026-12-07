#!/usr/bin/env python3
"""PR239 only publish real post-2018 recorded SKS Avvdatum intersection on #237/#238."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
KEY="post2018_registered_harvest_age_screen_239"
STATUS="REAL_SKS_2019_2025_REGISTERED_HARVEST_SCREEN_ON_2025_AGE_AND_FIXED_237_COHORT_NOT_HISTORIC_AGE"
def validate(pilot,original,age,source):
    o=pilot.get(KEY)
    if not isinstance(o,dict) or o.get("status")!=STATUS:raise ValueError("Missing real source")
    if pilot.get("analysis_crs")!="EPSG:3006" or pilot.get("cell_size_m")!=25:
        raise ValueError("Wrong pilot CRS")
    if source.get("status")!="REAL_SKS_POST2018_REGISTERED_HARVEST_TIMELINE_NOT_COMPLETE_HISTORY" or source.get("date_field")!="Avvdatum":
        raise ValueError("Missing genuine recent SKS source")
    if source["first_year"]!=2019 or source["last_year"]!=2025:
        raise ValueError("Wrong calendar range")
    if original["result"]["exact_joint_fixed_overlap_cells"]!=o["original_pilot_fixed_joint_cells"] or o["original_pilot_fixed_joint_cells"]!=130623:
        raise ValueError("Changed fixed joint population")
    if age["result"]["pine_and_spruce_valid_cells"]!=o["both2025_age_on_fixed"] or o["both2025_age_on_fixed"]!=120344:
        raise ValueError("Changed original 2025 age source cohort")
    if o["registered_2019_2025_cells"]+o["no_registered_2019_2025_cells"]!=130623:
        raise ValueError("Not exhaustive actual post-2018 event screen")
    if o["both2025_age_with_registered_2019_2025"]+o["both2025_age_without_registered_2019_2025"]!=120344:
        raise ValueError("2025-age event screen incomplete")
    if sum(o["registered_event_cells_by_year_nonexclusive"].values())<o["registered_2019_2025_cells"]:
        raise ValueError("Annual event counts disagree")
    for flag in ("no_registered_event_means_proven_unharvested","2019_2025_registry_completeness_certified",
                 "2025_product_age_backdated_to_2015_or_2018",
                 "2025_age_observed_at_SLU2015_or_SGD2_anchor",
                 "age2025_source_model_annual_bias_certified",
                 "independent_age_validation_completed","biological_net_biomass_growth_estimated",
                 "2010_reference_used","physical_v2_generated"):
        if o[flag] is not False:raise ValueError("Unsupported scientific claim: "+flag)
    def finite(a):
        if isinstance(a,float) and not math.isfinite(a):raise ValueError("Nonfinite")
        if isinstance(a,dict):
            for v in a.values():finite(v)
        if isinstance(a,list):
            for v in a:finite(v)
    finite(o)
    return {"status":STATUS,"synthetic_data_used":False,"source_report":source,
            "result":o,"post2018_registry_is_not_full_proof_of_stand_continuity":True,
            "historical_age_or_biomass_reconstructed":False}
def main():
    p=argparse.ArgumentParser()
    for x in ("source","original","age","harvest-source","output"):
        p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    o=validate(json.loads(a.source.read_text(encoding="utf-8")),
       json.loads(a.original.read_text(encoding="utf-8")),
       json.loads(a.age.read_text(encoding="utf-8")),
       json.loads(a.harvest_source.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_SKOGSSTYRELSEN_2019_2025_AGE_CONTEXT_239",o["result"]["registered_2019_2025_cells"])
if __name__=="__main__":main()
