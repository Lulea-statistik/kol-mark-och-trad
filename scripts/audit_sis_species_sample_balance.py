#!/usr/bin/env python3
"""Interpret paired SIS/species diagnostic without overclaiming representativeness.

Input is the real JSON produced by pilot_sis_2015_species_volume_pairs.py.
Fails on inconsistent counts, clearly flags imbalance and does not infer growth.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path

GROUPS=("dominant_pine","dominant_spruce","other")
def interpret(report):
    if report.get("status")!="PAIRED_REAL_SIS_2015_SPECIES_VOLUME_DIAGNOSTIC":
        raise ValueError("Unexpected upstream source status")
    n=report.get("paired_valid_cells")
    if not isinstance(n,int) or n<=0:raise ValueError("No verified paired cells")
    strata=report.get("strata")
    if not isinstance(strata,dict) or set(strata)!={"pine","spruce"}:
        raise ValueError("Missing or duplicated SI species")
    counts={}
    for species,groups in strata.items():
        if set(groups)!=set(GROUPS):raise ValueError("Missing forest volume strata")
        sums={key:groups[key]["cells"] for key in GROUPS}
        if any(not isinstance(x,int) or x<0 for x in sums.values()):
            raise ValueError("Invalid group counts")
        if sum(sums.values())!=n:raise ValueError("Unequal group total "+species)
        counts[species]=sums
    if counts["pine"]!=counts["spruce"]:
        raise ValueError("Pine/spruce are not paired on the same geographic cells")
    by_group=counts["pine"]
    shares={k:by_group[k]/n for k in GROUPS}
    spruce=by_group["dominant_spruce"]
    diagnostics={
       "status":"PAIRED_SIS_SAMPLE_REPRESENTATIVENESS_CAUTION",
       "paired_cells":n,"strata_counts":by_group,"strata_shares":shares,
       "spruce_dominant_below_5_percent":shares["dominant_spruce"]<0.05,
       "pine_dominant_above_75_percent":shares["dominant_pine"]>0.75,
       "spruce_dominant_below_1000_cells":spruce<1000,
       "unstratified_effect_must_not_be_generalized":True,
       "working_municipal_boundary_not_official":True,
       "spatial_dependence_not_accounted_for":True,
       "independent_validation_available":False,
       "source_SIS_physical_units_verified":False,
       "source_SIS_temporal_relevance_verified":False,
       "historical_2003_2010_stock_estimated":False,
       "historical_growth_derived":False,
       "next_step":"Stratify geographic sampling by pine/spruce volume dominance and spatial blocks, validate SI source semantics first"}
    return diagnostics

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    o=interpret(json.loads(a.input.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SIS_STRATA_INTERPRETATION",json.dumps({
      "paired":o["paired_cells"],"shares":o["strata_shares"],
      "spruce_underrepresented":o["spruce_dominant_below_5_percent"]}))
if __name__=="__main__":main()
