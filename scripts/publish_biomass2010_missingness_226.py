#!/usr/bin/env python3
"""PR226 real-data publication gate; no invented results or cell-level output."""
import argparse,json,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
r=json.loads(a.source.read_text(encoding="utf-8"))
x=r.get("biomass2010_missingness_226")
h=r.get("historical_pixelwise_coverage_225")
if not x or not h:raise ValueError("Both original real-data reports required")
assert x["status"]=="REAL_SAME_FOREST_CELLS_2010_MISSINGNESS_STRATIFICATION_NOT_CAUSAL_OR_FIELD_VALIDATION"
assert x["analysis_crs"]=="EPSG:3006" and x["cell_size_m"]==25
assert x["pilot_cells"]==h["cohorts"]["five_structural_variables"]["cells"]==132527
assert x["cohorts"]["2010_valid"]["cells"]==h["cohorts"]["five_structural_variables"]["counts"]["biomass2010_valid"]==116935
assert x["cohorts"]["2010_missing"]["cells"]==15592
assert x["source_2010_is_modelled_and_has_unverified_physical_unit"]
assert x["registered_harvest_absence_not_proof_no_harvest"]
assert x["sampling_is_systematic_not_full_municipality"]
assert not x["physical_2003_2018_biomass_generated"]
assert not x["model_v2_created"]
for key,cohort in x["cohorts"].items():
    assert sum(cohort["registered_harvest_group_counts"].values())==cohort["cells"]
    for field,v in cohort["features"].items():
        assert v["valid_cells"]+v["missing_cells"]==cohort["cells"]
        if v["mean_source_raw"] is not None:
            assert math.isfinite(v["mean_source_raw"]) and math.isfinite(v["sd_source_raw"])
        if "raw_bin_counts" in v:
            assert sum(v["raw_bin_counts"])==v["valid_cells"]
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_ORIGINAL_2010_MISSINGNESS_226",x["pilot_cells"])
