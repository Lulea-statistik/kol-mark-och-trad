#!/usr/bin/env python3
"""Publish exact 2018 basal plus 2015/2018 DGV support on biomass cells.
No stem count, forestry units, annual growth, allometric forest estimate.
"""
import argparse,json,math
from pathlib import Path
KEYS=("basal_omdrev2","DGV_2015","DGV_SGD2")
GROUPS=("no_registered_2011_2018","registered_2011_2015_only",
        "registered_2016_2018_only","registered_both_2011_2015_and_2016_2018")
def verify(d):
    assert d["status"]=="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT"
    assert d["analysis_crs"]=="EPSG:3006" and d["cell_size_m"]==25
    assert d["new_versioned_biomass_v2_created"] is False
    r=d["basal_diameter_same_biomass_cohort"]
    assert r["status"]=="REAL_BASAL_DGV_SOURCE_COVERAGE_ON_SAME_BIOMASS_COHORT_NO_STEM_COUNT"
    assert r["base_cells"]==d["counts"]["sample_paired_forest_biomass_and_species_cells"]==183407
    assert r["same_cells_as_PR189_biomass_pilot"]
    assert r["raster_grids_fully_warped_to_target"]
    assert r["nmd_classes_native_before_warp"]
    assert set(r["sources"])==set(KEYS)==set(r["per_variable"])
    for key in ("mean_DGV_is_quadratic_mean_DBH_verified",
                "tree_stem_count_or_diameter_distribution_observed",
                "basal_area_physical_units_verified","growth_or_felled_biomass_estimated",
                "historic_tree_biomass_functions_applied","new_versioned_v2_created"):
        assert r[key] is False,key
    n=r["base_cells"]
    for key in KEYS:
        v=r["per_variable"][key]
        assert v["valid_cells"]+v["invalid_or_missing_cells"]==n
        assert set(v["valid_by_harvest_group"])==set(GROUPS)
        assert sum(v["valid_by_harvest_group"].values())==v["valid_cells"]
        for h in GROUPS:
            assert v["valid_by_harvest_group"][h]<=d["counts"]["sample_"+h]
        if v["valid_cells"]:
            assert math.isfinite(v["mean_raw"]) and math.isfinite(v["std_raw"])
        src=r["sources"][key]
        assert src["target_crs"]=="EPSG:3006" and src["target_cell_m"]==25
        assert src["native_crs"]=="EPSG:3006"
    assert 0<=r["joint_all_three_cells"]<=r["joint_basal_and_2018_dgv_cells"]<=min(
        r["per_variable"]["basal_omdrev2"]["valid_cells"],
        r["per_variable"]["DGV_SGD2"]["valid_cells"])
    assert sum(r["joint_all_three_by_harvest_group"].values())==r["joint_all_three_cells"]
    return {
        "status":"VERIFIED_MODEL_BASAL_AND_DGV_ON_EXACT_BIOMASS_COHORT_NO_STEMS",
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "base_cells":n,"base_ha":n*.0625,
        "source":r["sources"],"per_variable":r["per_variable"],
        "joint_basal_and_2018_dgv_cells":r["joint_basal_and_2018_dgv_cells"],
        "joint_all_three_cells":r["joint_all_three_cells"],
        "joint_all_three_by_harvest_group":r["joint_all_three_by_harvest_group"],
        "actual_stem_count_derived":False,
        "mean_DGV_equivalent_to_quadratic_mean_DBH_verified":False,
        "basal_area_unit_and_date_verified":False,
        "tree_function_tTS_applied":False,
        "historical_growth_or_harvest_tonnes_estimated":False,
        "new_versioned_biomass_v2_created":False,
        "pilot_is_representative_municipal_sample":False,
    }
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=verify(json.loads(a.source.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_BASAL_DGV_SAME_BIOMASS_CELLS_NO_STEM_COUNT",o["joint_all_three_cells"])
