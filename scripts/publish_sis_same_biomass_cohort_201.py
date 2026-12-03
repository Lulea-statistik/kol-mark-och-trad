#!/usr/bin/env python3
"""Publish only genuine SIS raw summary on exact pre-existing biomass cells."""
import argparse,json,math
from pathlib import Path
KEYS=("pine","spruce")
CLASSES=("no_registered_2011_2018","registered_2011_2015_only",
         "registered_2016_2018_only","registered_both_2011_2015_and_2016_2018")
def verify(d):
    assert d["status"]=="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT"
    assert d["analysis_crs"]=="EPSG:3006" and d["cell_size_m"]==25
    assert d["nmd_binary_classes_before_reprojection"] is True
    assert d["new_versioned_biomass_v2_created"] is False
    s=d["sis_raw_values_same_biomass_cohort"]
    assert s["status"]=="REAL_SAME_183407_BIOMASS_COHORT_COUNTY_SIS_RAW_VALUES_NOT_GROWTH"
    assert s["same_cells_as_2015_species_biomass_and_harvest_pilot"] is True
    assert s["base_cells"]==d["counts"]["sample_paired_forest_biomass_and_species_cells"]==183407
    assert s["analysis_crs"]=="EPSG:3006" and s["cell_size_m"]==25
    for key in ("source_physical_units_and_observation_year_verified",
                "source_SIS_age_site_product_equivalence_verified",
                "historical_2003_2018_biomass_growth_estimated",
                "new_versioned_biomass_v2_created"):
        assert s[key] is False,key
    assert s["no_2025_age_used"] is True
    assert set(s["source"])==set(KEYS)==set(s["raw_values"])
    n=s["base_cells"]
    for sp in KEYS:
        provenance=s["source"][sp]
        assert provenance["verified_native_epsg"]==3006 and provenance["verified_native_resolution_m"]==10
        assert provenance["target_epsg"]==3006 and provenance["target_resolution_m"]==25
        assert provenance["full_source_grid_warped_to_target"] is True
        assert provenance["source_physical_units_verified"] is False
        assert provenance["source_observation_year_verified"] is False
        r=s["raw_values"][sp]
        assert r["valid_cells"]+r["missing_or_invalid_cells"]==n
        assert r["raw_bin_edges"]==[0,5,10,15,20,25,30,40,None]
        assert len(r["raw_bin_counts"])==8 and sum(r["raw_bin_counts"])==r["valid_cells"]
        assert set(r["harvest_classes"])==set(CLASSES)
        assert sum(v["valid_cells"] for v in r["harvest_classes"].values())==r["valid_cells"]
        for key in CLASSES:
            assert r["harvest_classes"][key]["valid_cells"]<=d["counts"]["sample_"+key]
        if r["valid_cells"]:
            assert math.isfinite(r["mean_raw_value"]) and math.isfinite(r["std_raw_value"])
    assert s["joint_valid_cells"]+s["joint_missing_or_invalid_cells"]==n
    assert sum(s["joint_valid_by_harvest_class"].values())==s["joint_valid_cells"]
    assert all(0<=s["joint_valid_by_harvest_class"][k]<=d["counts"]["sample_"+k] for k in CLASSES)
    assert s["joint_valid_cells"]<=min(s["raw_values"][sp]["valid_cells"] for sp in KEYS)
    return {
     "status":"VERIFIED_NORRBOTTEN_SIS_RAW_PIXELS_ON_EXACT_BIOMASS_COHORT_NOT_GROWTH",
     "analysis_crs":"EPSG:3006","cell_size_m":25,
     "same_original_paired_population_as_PR189":True,
     "base_cells":n,"base_ha":n*.0625,
     "joint_valid_cells":s["joint_valid_cells"],
     "joint_missing_or_invalid_cells":s["joint_missing_or_invalid_cells"],
     "joint_valid_by_harvest_class":s["joint_valid_by_harvest_class"],
     "source":s["source"],"raw_values":s["raw_values"],
     "unit_and_source_year_verified":False,
     "age_site_index_relationship_calibrated":False,
     "modelled_SIS_is_realized_growth":False,
     "raster_value_samples_are_a_municipal_total":False,
     "v2_created":False,
     "future_step":"Verify SI definition and vintage, then independently calibrate 2015/2018 stand age and growth; never convert raw SIS to ton TS per year without calibration."
    }
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=verify(json.loads(a.source.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_SAME_COHORT_SIS_RAW_VALUES",o["base_cells"],o["joint_valid_cells"])
