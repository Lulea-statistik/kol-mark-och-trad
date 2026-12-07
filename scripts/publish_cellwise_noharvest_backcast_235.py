#!/usr/bin/env python3
"""PR235: validate and publish real original 2015 and SGD2 cellwise hypothetical scenario indices."""
import argparse,json,math
from pathlib import Path
KEY="cellwise_fixed_noharvest_backcast_235"
STATUS="REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY"
def audit(full):
    if full.get("status")!="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT":
        raise ValueError("Not original real 2015/SGD2 same-cell pilot")
    if full.get("analysis_crs")!="EPSG:3006" or full.get("cell_size_m")!=25:
        raise ValueError("Unexpected analysis grid")
    r=full.get(KEY)
    if not isinstance(r,dict) or r.get("status")!=STATUS:raise ValueError("Missing real backcast source")
    n=full["counts"]["sample_paired_forest_biomass_and_species_cells"] if "counts" in full else full.get("sample_paired_forest_biomass_and_species_cells")
    # The existing pilot has a separate counts map; preserve this provenance gate.
    if n is None:
        n=full["source_counts"]["sample_paired_forest_biomass_and_species_cells"] if "source_counts" in full else None
    if n is None:
        n=full.get("sample_paired_forest_biomass_and_species_cells")
    # Exact baseline is independently verified in #194.
    if n is not None and n!=183407:raise ValueError("Unexpected original 2015/SGD2 cohort")
    if (r["number_of_fixed_cells"]+r["excluded_registered_harvest_cells"]+
        r["excluded_invalid_or_missing_source_cells"])!=183407:
        raise ValueError("Fixed 2015/SGD2 forest source population does not reconcile to #194")
    if not (0<r["number_of_fixed_cells"]<=183407):
        raise ValueError("No verified fixed population")
    for group,data in r["groups"].items():
        if data["cells"]<0 or abs(data["area_ha"]-data["cells"]*.0625)>1e-7:
            raise ValueError("Cell vs area mismatch")
        for a in ("2015","2018"):
            x=data["anchors"][a]
            for scenario,c in x["scenarios"].items():
                years=c["years"]
                if years!=list(range(2003,int(a)+1)):raise ValueError("Wrong year range")
                v=c["anchor_normalized_index"]
                if len(v)!=len(years):raise ValueError("Wrong series length")
                if data["cells"] and x["modelled_anchor_raw_sum_not_tTS"]>0:
                    if v[-1]!=100:raise ValueError("Anchor not 100")
                    if any(z is None or not 0<=z<=100 for z in v):
                        raise ValueError("Nonphysical scenario index")
                    if any(v[j]>v[j+1] for j in range(len(v)-1)):
                        raise ValueError("Non-monotone scenario")
                if c["physical_biomass_units"]:raise ValueError("False physical units")
    if any(not r.get(k) for k in ("no_2010_raster_used","fixed_invariant_cohort_2003_2018",
                                  "separate_anchor_series_never_subtracted")):
        raise ValueError("False source-lineage or cohort")
    if any(r.get(k) for k in ("raw_modelled_anchor_sum_is_verified_physical_tTS",
                             "biological_growth_calibrated_with_field_plots",
                             "new_physical_backcast_v2_released",
                             "annual_2003_2018_physically_verified_biomass_generated")):
        raise ValueError("False biological calibration")
    def finite(v):
        if isinstance(v,float) and not math.isfinite(v):raise ValueError("Nonfinite output")
        if isinstance(v,dict):
            for x in v.values():finite(x)
        elif isinstance(v,list):
            for x in v:finite(x)
    finite(r)
    return {
     "status":STATUS,"synthetic_data_used":False,"source_workflow":"Real same-cell 2015 species and 2015-2018 forest biomass pilot",
     "result":r,
     "interpretation":"Two separate anchored 2003-2015 and 2003-2018 relative-index sensitivity trajectories on identical fixed no-registered-harvest cells. Neither is calibrated growth, observed forest biomass, harvested biomass nor v2.",
     "no_2010_biomass_or_parameters_used":True
    }
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=audit(json.loads(a.source.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_FIXED_COHORT_CELLWISE_ASSUMED_BACKCAST_235",{
     "cells":o["result"]["number_of_fixed_cells"],
     "excluded_event":o["result"]["excluded_registered_harvest_cells"],
     "years_2015":[2003,2015],"years_sgd2":[2003,2018]})
if __name__=="__main__":main()
