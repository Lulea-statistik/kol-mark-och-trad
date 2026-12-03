#!/usr/bin/env python3
"""Publish exact 5-variable SIS+basal+DGV joint pixel coverage from real same-cell QA."""
from __future__ import annotations
import argparse,json
from pathlib import Path

CLASSES=("no_registered_2011_2018","registered_2011_2015_only",
         "registered_2016_2018_only","registered_both_2011_2015_and_2016_2018")

def publish(data):
    j=data.get("joint_sis_basal_dgv_cohort")
    sis=data.get("sis_raw_values_same_biomass_cohort")
    basal=data.get("basal_diameter_same_biomass_cohort")
    if not j or not sis or not basal:
        raise ValueError("Missing simultaneous real source pixel masks; no inferred overlap permitted")
    base=data["counts"]["sample_paired_forest_biomass_and_species_cells"]
    n=j["joint_all_five_valid_cells"]
    assert base==183407
    assert j["base_cells"]==base==sis["base_cells"]==basal["base_cells"]
    assert j["status"]=="REAL_SIS_PINE_SPRUCE_BASAL_DGV2015_DGVSGD2_JOINT_25M_COVERAGE_NOT_GROWTH"
    assert j["joint_all_five_valid_ha"]==n*0.0625
    assert 0<=n<=min(sis["joint_valid_cells"],basal["joint_all_three_cells"])
    assert j["sis_pine_spruce_joint_cells"]==sis["joint_valid_cells"]
    assert j["basal_and_DGV2015_and_DGVSGD2_joint_cells"]==basal["joint_all_three_cells"]
    assert j["missing_at_least_one_cells"]+n==base
    assert set(j["joint_by_harvest_group"])==set(CLASSES)
    assert sum(j["joint_by_harvest_group"].values())==n
    for cls in CLASSES:
        assert j["joint_by_harvest_group"][cls]<=min(
          sis["joint_valid_by_harvest_class"][cls],
          basal["joint_all_three_by_harvest_group"][cls])
    assert j["raster_masks_evaluated_on_exact_same_pixels"] is True
    assert j["raster_grids_fully_reprojected_to_25m_EPSG3006"] is True
    return dict(j)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=publish(json.loads(a.source.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_JOINT_SIS_BASAL_DGV_COHORT",o["joint_all_five_valid_cells"])
