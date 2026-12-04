#!/usr/bin/env python3
"""PR225: release real per-cell cross-vintage counts only after source gates."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
r=json.loads(a.source.read_text(encoding="utf-8"))
x=r.get("historical_pixelwise_coverage_225")
assert x is not None
assert x["status"]=="REAL_ORIGINAL_2010_AND_2015_SGD2_PIXELWISE_VALIDITY_ON_SHARED_FOREST_SAMPLE_NOT_HISTORICAL_STOCK"
assert x["analysis_crs"]=="EPSG:3006" and x["source2010_native_crs"]=="EPSG:3021"
assert x["source2010_pixels_fully_reprojected_to_actual_analysis_grid"]
assert x["nmd2018_forest_mask_derived_in_native_10m_before_25m_warp"]
assert x["zero_and_nodata_counted_separately"]
assert x["no_2003_predictor_source_joined"] and not x["annual_2003_2018_biomass_generated"]
assert not x["2010_reference_biomass_unit_or_components_verified"]
assert not x["new_physical_model_v2_generated"]
assert set(x["additional_original_sources"])=={"biomass2010","height2015","height_sgd2","volume_sgd2"}
n=r["joint_sis_basal_dgv_cohort"]["joint_all_five_valid_cells"]
assert n==132527
assert x["cohorts"]["five_structural_variables"]["cells"]==n
assert x["cohorts"]["paired_biomass_species"]["cells"]==r["counts"]["sample_paired_forest_biomass_and_species_cells"]
for cohort in x["cohorts"].values():
    counts=cohort["counts"]
    assert counts["cells"]==cohort["cells"]
    for k in ("biomass2010","height2015","volume_sgd2","height_sgd2"):
        assert counts.get(k+"_valid",0)==counts.get(k+"_positive",0)+counts.get(k+"_zero",0)
        assert 0<=counts.get(k+"_valid",0)<=cohort["cells"]
    assert counts.get("all_four_new_layers",0)<=min(counts.get(k+"_valid",0) for k in ("biomass2010","height2015","volume_sgd2","height_sgd2"))
assert x["cohorts"]["five_structural_variables"]["cells"]<=x["cohorts"]["paired_biomass_species"]["cells"]<=x["cohorts"]["nmd2018_forest"]["cells"]
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_ORIGINAL_2010_2015_SGD2_JOINT_PIXEL_COUNT_225",n)
