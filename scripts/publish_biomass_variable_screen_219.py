#!/usr/bin/env python3
"""Publish source-only PR219 model comparisons after real raster gates."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
source=json.loads(a.source.read_text(encoding="utf-8"))
o=source["biomass_variable_screen_219"]
assert o["matching_PR214_PR218"] and not o["model_v2_created"]
for cohort,n in (("all_joint_cells",132527),("no_registered_2011_2018",131723)):
    t=o[cohort]
    assert t["status"]=="REAL_EXPLORATORY_MODEL_PRODUCT_VARIABLE_SCREEN_NOT_FIELD_CALIBRATION"
    assert t["cells"]==n and t["analysis_crs"]=="EPSG:3006"
    assert sum(t["fold_counts"])==n
    assert t["target_is_modelled_not_field_biomass"] and not t["fitted_model_deployed"]
    assert t["multiple_model_comparisons_exploratory"]
    for outcome in ("biomass2015","biomass2018"):
        v=t["outcomes"][outcome]
        assert len(v)>=15 and v["all_variables"]["status"]=="OK"
        for row in v.values():
            if row["status"]=="OK":
                assert row["cv_rmse"]>=0 and sum(f["test_cells"] for f in row["folds"])==n
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_VARIABLE_SCREEN_219_MATCHED_CELLS")
