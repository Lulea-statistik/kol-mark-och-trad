#!/usr/bin/env python3
"""PR236: reconcile existing, independently published source populations.

Does not fetch source rasters or invent missing pixelwise joins. Produces
mathematically valid *bounds*, never claims measured intersection.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

STATUS="VERIFIED_EXISTING_SOURCE_ELIGIBILITY_RECONCILIATION_NO_NEW_GROWTH_MODEL"
def build(fixed,sis,joint,age,nfi,reg,harvest):
    r=fixed["result"]
    universe=harvest["source_cells"]
    fixed_n=r["number_of_fixed_cells"]
    removed=r["excluded_registered_harvest_cells"]
    missing=r["excluded_invalid_or_missing_source_cells"]
    if fixed["status"]!="REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY":
        raise ValueError("Unexpected 235 report")
    if universe!=183407 or fixed_n+removed+missing!=universe:
        raise ValueError("235 forest population doesn't reconcile with published #194")
    if sis["status"]!="VERIFIED_NORRBOTTEN_SIS_RAW_PIXELS_ON_EXACT_BIOMASS_COHORT_NOT_GROWTH":
        raise ValueError("Unexpected official SIS source")
    if joint["status"]!="REAL_SIS_PINE_SPRUCE_BASAL_DGV2015_DGVSGD2_JOINT_25M_COVERAGE_NOT_GROWTH":
        raise ValueError("Unexpected combined SIS/structure source")
    if sis["base_cells"]!=universe or joint["base_cells"]!=universe:
        raise ValueError("SIS vs 2015/SGD2 base mismatch")
    joint_n=joint["joint_all_five_valid_cells"]
    if joint_n!=sis["joint_valid_cells"] or joint_n!=132527:
        raise ValueError("Joint SIS/structure population mismatch")
    no_recent=joint["joint_by_harvest_group"]["no_registered_2011_2018"]
    if no_recent!=sis["joint_valid_by_harvest_class"]["no_registered_2011_2018"] or no_recent!=131723:
        raise ValueError("SIS no 2011-2018 population mismatch")
    if sum(joint["joint_by_harvest_group"].values())!=joint_n:
        raise ValueError("SIS registered harvest classes do not sum")
    # Set theoretic overlap: both cohorts are subsets of the same original
    # universe; the fixed cohort also has no 2011-2018 registered harvest.
    low=max(0,fixed_n+no_recent-universe)
    high=min(fixed_n,no_recent)
    if low>high:raise ValueError("Invalid intersection bounds")
    if any(v.get("physical_units_verified",False) or v.get("observation_year_verified",False)
           for v in sis["source"].values()):
        raise ValueError("SIS source assumptions changed; review first")
    if sis["unit_and_source_year_verified"] or joint["SIS_physical_scale_and_source_year_verified"]:
        raise ValueError("SIS already verified; evidence register must be reviewed")
    if age["historic_forest_age_model_calibrated_with_field_plots"] or age["SI_product_vintage_and_unit_independently_validated"]:
        raise ValueError("Age/SI evidence status changed; review first")
    if nfi["real_historical_growth_function_estimated"] or nfi["model_transfer_validated_for_lulea_25m_cells"]:
        raise ValueError("NFI model transfer status changed; review first")
    if reg["annual_2003_2018_biomass_generated"] or reg["physical_model_v2_generated"]:
        raise ValueError("Growth model already deployed; review")
    def no_physical(o):
        return o["no_2010_biomass_or_parameters_used"] and (
           not r["biological_growth_calibrated_with_field_plots"]) and (
           not r["new_physical_backcast_v2_released"])
    if not no_physical(fixed):raise ValueError("235 unexpected physical calibration")
    eligible=int(fixed_n)
    out={
      "status":STATUS,
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "source_files":[
        "docs/data/biomass_cellwise_fixed_noharvest_backcast_235.json",
        "docs/data/biomass_sis_same_cohort_201.json",
        "docs/data/biomass_sis_basal_dgv_joint_214.json",
        "docs/data/biomass_age_si_readiness_199.json",
        "docs/data/biomass_nfi_marklund_grouped_benchmark_210.json",
        "docs/data/biomass_historical_regression_readiness_223.json",
        "docs/data/biomass_annual_harvest_eligibility_194.json"],
      "shared_base_source_cells":universe,
      "fixed_no_registered_2003_2018_cells":fixed_n,
      "fixed_no_registered_2003_2018_area_ha":fixed_n*.0625,
      "registered_harvest_2003_2018_excluded_cells":removed,
      "missing_biomass_or_species_excluded_cells":missing,
      "SIS_basal_DGV_all_valid_cells":joint_n,
      "SIS_basal_DGV_no_registered_2011_2018_cells":no_recent,
      "different_harvest_windows_not_equivalent":True,
      "fixed_2003_2018_and_SIS_structure_intersection_measured":False,
      "intersection_lower_bound_cells":low,
      "intersection_upper_bound_cells":high,
      "intersection_lower_bound_ha":low*.0625,
      "intersection_upper_bound_ha":high*.0625,
      "bound_method":"Fréchet inclusion-exclusion for 2 subsets of same 183407-cell pilot; conservative and not observed intersection",
      "next_new_pixel_operation":"Find exact overlap of fixed no-registered 2003-2018 cohort and existing SIS+basal+DGV valid cohort on same 25m EPSG3006 grid; no new native metadata audit needed",
      "source_SIS_original_10m_EPSG3006_already_reprojected_to_25m_EPSG3006":True,
      "historical_stand_age_dated_to_2015_or_SGD2_observation_verified":False,
      "SIS_physical_units_and_product_year_verified":False,
      "age_SIS_to_net_biomass_growth_function_calibrated":False,
      "biological_growth_validated_on_independent_plots":False,
      "new_annual_physical_biomass_2003_2018_series_produced":False,
      "new_backcast_model_v2_created":False,
      "2010_model_data_used":False
    }
    return out

def self_test():
    class D(dict):
        pass
    fixed={"status":"REAL_SAME_CELL_2015_AND_SGD2_FIXED_NO_RECORDED_HARVEST_BACKCAST_ASSUMPTIONS_ONLY",
           "result":{"number_of_fixed_cells":180126,
              "excluded_registered_harvest_cells":3281,
              "excluded_invalid_or_missing_source_cells":0,
              "biological_growth_calibrated_with_field_plots":False,
              "new_physical_backcast_v2_released":False},
            "no_2010_biomass_or_parameters_used":True}
    sis={"status":"VERIFIED_NORRBOTTEN_SIS_RAW_PIXELS_ON_EXACT_BIOMASS_COHORT_NOT_GROWTH",
         "base_cells":183407,"joint_valid_cells":132527,
         "joint_valid_by_harvest_class":{"no_registered_2011_2018":131723},
         "unit_and_source_year_verified":False,
         "source":{"pine":{"physical_units_verified":False},"spruce":{"physical_units_verified":False}}}
    joint={"status":"REAL_SIS_PINE_SPRUCE_BASAL_DGV2015_DGVSGD2_JOINT_25M_COVERAGE_NOT_GROWTH",
           "base_cells":183407,"joint_all_five_valid_cells":132527,
           "joint_by_harvest_group":{"no_registered_2011_2018":131723,"other":804},
           "SIS_physical_scale_and_source_year_verified":False}
    age={"historic_forest_age_model_calibrated_with_field_plots":False,
         "SI_product_vintage_and_unit_independently_validated":False}
    nfi={"real_historical_growth_function_estimated":False,
         "model_transfer_validated_for_lulea_25m_cells":False}
    reg={"annual_2003_2018_biomass_generated":False,"physical_model_v2_generated":False}
    harv={"source_cells":183407}
    out=build(fixed,sis,joint,age,nfi,reg,harv)
    assert (out["intersection_lower_bound_cells"],out["intersection_upper_bound_cells"])==(128442,131723)
    assert out["fixed_2003_2018_and_SIS_structure_intersection_measured"] is False
    print("PASS_SYNTHETIC_236_SET_THEORETIC_OVERLAP_NOT_MEASURED_CROSSMASK")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",type=Path,default=Path("docs/data"))
    p.add_argument("--output",type=Path)
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.output:raise ValueError("--output required for actual published source reconciliation")
    names=("biomass_cellwise_fixed_noharvest_backcast_235.json",
           "biomass_sis_same_cohort_201.json",
           "biomass_sis_basal_dgv_joint_214.json",
           "biomass_age_si_readiness_199.json",
           "biomass_nfi_marklund_grouped_benchmark_210.json",
           "biomass_historical_regression_readiness_223.json",
           "biomass_annual_harvest_eligibility_194.json")
    inputs=[json.loads((args.data_dir/name).read_text(encoding="utf-8")) for name in names]
    out=build(*inputs)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_EXISTING_SOURCES_COHORT_RECONCILIATION_236",out["intersection_lower_bound_cells"],out["intersection_upper_bound_cells"])
if __name__=="__main__":main()
