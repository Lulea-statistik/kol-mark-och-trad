#!/usr/bin/env python3
"""Publish source-audited incremental basal spatial CV, not synthetic tests."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
s=json.loads(a.source.read_text(encoding="utf-8"))
o=s["basal_incremental_spatial_cv_218"]
assert o["matched_with_PR214"] and o["no_model_v2"] and o["stand_age_not_controlled"]
assert s["analysis_crs"]=="EPSG:3006"
for label,count in (("all_joint_cells",132527),("no_registered_2011_2018",131723)):
    result=o[label]
    assert result["status"]=="REAL_SAME_CELL_SPATIAL_BLOCK_CV_NOT_PHYSICAL_VALIDATION",result
    assert result["cells"]==count
    assert sum(result["fold_cells"])==count
    assert not result["stand_age_control_available"] and not result["basal_raw_m2_per_ha_verified"]
    assert not result["new_model_v2_created"]
    for outcome in ("biomass2015","biomass2018"):
        v=result["outcomes"][outcome]
        for kind in ("without_basal","plus_basal"):
            assert v[kind]["cv_rmse"]>=0
            assert sum(x["test_cells"] for x in v[kind]["folds"])==count
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_INCREMENTAL_BASAL_BLOCK_CV",o["all_joint_cells"]["cells"])
