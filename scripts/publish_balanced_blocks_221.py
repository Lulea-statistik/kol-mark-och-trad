#!/usr/bin/env python3
"""PR221: publish only audited full raster based 20km spatial block diagnostics."""
import argparse,json,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args()
raw=json.loads(args.source.read_text(encoding="utf-8"))
r=raw["biomass_balanced_block_validation_221"]
assert r["status"]=="REAL_BALANCED_WHOLE_20KM_BLOCK_REGRESSION_DIAGNOSTIC",r
assert r["block_crs"]=="EPSG:3006" and r["cell_size_m"]==25
assert r["block_width_m"]==20000 and r["assignment_is_outcome_blind"]
assert r["all_blocks_held_whole"] and r["not_independent_field_validation"]
assert not r["model_v2_created"]
d=r["block_distribution"]
assert len(d["all_cells_per_fold"])==5 and len(d["distinct_whole_blocks_per_fold"])==5
assert all(x>0 for x in d["all_cells_per_fold"])
assert all(x>0 for x in d["control_cells_per_fold"])
assert all(x>0 for x in d["distinct_whole_blocks_per_fold"])
assert sum(d["distinct_whole_blocks_per_fold"])==r["distinct_blocks"]
for name,n in (("all_joint_cells",132527),("no_registered_2011_2018",131723)):
    result=r[name]
    assert result["cells"]==n and sum(result["fold_counts"])==n
    assert sum(result["blocks_per_fold"])<=r["distinct_blocks"]
    assert result["analysis_crs"]=="EPSG:3006"
    for target in ("biomass2015","biomass2018"):
        for candidate,model in result["outcomes"][target].items():
            if model["status"]=="OK":
                assert math.isfinite(model["cv_rmse"]) and model["cv_rmse"]>=0
                assert sum(f["test_cells"] for f in model["folds"])==n
            else:
                assert model["status"] in ("UNSTABLE_COLLINEARITY","INSUFFICIENT_FOLDS")
                assert "cv_rmse" not in model
r["full_model_validated_in_all_folds"]=all(
    r[name]["outcomes"][target]["all_variables"]["status"]=="OK"
    for name in ("all_joint_cells","no_registered_2011_2018")
    for target in ("biomass2015","biomass2018"))
r["status_is_diagnostic_not_independent_biomass_validation"]=True
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_BALANCED_20KM_BLOCK_DIAGNOSTIC",r["distinct_blocks"],
      "full_valid=",r["full_model_validated_in_all_folds"])
