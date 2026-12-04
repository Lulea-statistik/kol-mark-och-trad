#!/usr/bin/env python3
"""PR220: check genuine multi-scale spatial model comparison from raster source."""
import argparse,json,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
raw=json.loads(a.source.read_text(encoding="utf-8"))
s=raw["biomass_spatial_stability_220"]
assert s["status"]=="REAL_GEOGRAPHIC_BLOCK_SENSITIVITY_OF_MODELED_BIOMASS"
assert s["EPSG"]=="EPSG:3006" and s["cell_size_m"]==25
assert s["same_joint_cells_as_214_218_219"] and s["no_independent_field_reference"] and not s["model_v2_created"]
assert set(s["block_variants"])=={"10000","20000"}
for size,v in s["block_variants"].items():
  for cohort,n in (("all_joint_cells",132527),("no_registered_2011_2018",131723)):
    result=v[cohort]
    assert result["cells"]==n and sum(result["fold_counts"])==n
    assert result["analysis_crs"]=="EPSG:3006"
    assert result["geographic_block_m"]==int(size)
    assert result["all_folds_nonempty"]==all(x>0 for x in result["fold_counts"])
    assert result["exploratory_robustness_not_certified_when_incomplete"]
    assert result["status"]=="REAL_EXPLORATORY_MODEL_PRODUCT_VARIABLE_SCREEN_NOT_FIELD_CALIBRATION"
    for outcome in ("biomass2015","biomass2018"):
      a0=result["outcomes"][outcome]
      assert a0["all_variables"]["status"]==result["full_model_fit_status_by_outcome"][outcome]
      for key in ("volume_species_diameter","basal_only","all_variables"):
        q=a0[key]
        if q["status"]=="OK":
          assert math.isfinite(q["cv_rmse"]) and q["cv_rmse"]>=0
          assert sum(f["test_cells"] for f in q["folds"])==n
        else:
          assert q["status"] in ("UNSTABLE_COLLINEARITY","INSUFFICIENT_FOLDS")
          assert "cv_rmse" not in q and "folds" not in q
s["full_models_estimable_at_both_block_scales"]=all(
    v[cohort]["fully_validated_full_model"]
    for v in s["block_variants"].values()
    for cohort in ("all_joint_cells","no_registered_2011_2018"))
s["result_is_diagnostic_not_proof_of_geographic_robustness"]=True
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(s,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_SPATIAL_REGRESSION_DIAGNOSTICS_220", "full_fit_all_scales=",s["full_models_estimable_at_both_block_scales"])
