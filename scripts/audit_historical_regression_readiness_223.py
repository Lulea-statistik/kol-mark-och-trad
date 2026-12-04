#!/usr/bin/env python3
"""PR223: audited historical regression readiness; no predicted biomass created.

Uses real validated aggregate results from PR210, 219, 221, 222.
Records candidate feature requirements, block CV, year-by-year availability
uncertainty and explicit no-go on deployment until dates/units are validated.
"""
import argparse,json,math
from pathlib import Path

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",type=Path,default=Path("docs/data"))
    p.add_argument("--output",type=Path,default=Path("docs/data/biomass_historical_regression_readiness_223.json"))
    a=p.parse_args()
    evidence=read(a.data_dir/"biomass_provenance_evidence_222.json")
    raster=read(a.data_dir/"biomass_variable_screen_219.json")
    spatial=read(a.data_dir/"biomass_balanced_blocks_221.json")
    nfi=read(a.data_dir/"biomass_nfi_marklund_grouped_benchmark_210.json")
    assert evidence["status"]=="VERIFIED_EXISTING_NFI_AND_RASTER_MODEL_PRODUCT_EVIDENCE_REGISTER_NOT_EXTERNAL_CALIBRATION"
    assert not evidence["raster_G_raw_equivalent_to_official_m2_ha_verified"]
    assert not evidence["stand_age_temporally_matched_2015_2018_verified"]
    assert not evidence["biomass_definition_cross_source_equivalence_verified"]
    assert not evidence["nfi_training_independent_of_GIS_sources_verified"]
    assert not nfi["training_plots_independent_from_source_GIS_training_verified"]
    assert spatial["status"]=="REAL_BALANCED_WHOLE_20KM_BLOCK_REGRESSION_DIAGNOSTIC"
    assert spatial["distinct_blocks"]==9 and spatial["full_model_validated_in_all_folds"]
    assert spatial["block_crs"]=="EPSG:3006"
    assert raster["all_joint_cells"]["cells"]==132527
    assert spatial["all_joint_cells"]["cells"]==132527
    assert spatial["no_registered_2011_2018"]["cells"]==131723
    assert not spatial["not_independent_field_validation"] is False
    # Evidence is about observed inputs/pilot test, not full historical per-year coverage.
    inventory={
      "total_volume":{"source":"SLU Forest Map modelled total stem volume","pilot_input_year":2015,"pilot_joint_coverage_verified":True,
                      "annual_2003_2018_series_verified":False,"physical_units_cross_product_verified":False,
                      "historical_2003_status":"NOT_VERIFIED"},
      "spruce_fraction":{"source":"Derived from SLU Forest Map 2015 modelled species volume","pilot_input_year":2015,
                         "pilot_joint_coverage_verified":True,"annual_2003_2018_series_verified":False,
                         "historical_2003_status":"NOT_VERIFIED","composition_not_independent_measurement":True},
      "DGV":{"source":"SLU Forest Map DGV2015 model","pilot_input_year":2015,"pilot_joint_coverage_verified":True,
             "annual_2003_2018_series_verified":False,"historical_2003_status":"NOT_VERIFIED",
             "DGV_not_equal_to_Dq_verified":False},
      "basal":{"source":"Skogsstyrelsen omdrev2 basal raw raster","pilot_input_year":"omdrev2_not_uniform_2018",
               "pilot_joint_coverage_verified":True,"annual_2003_2018_series_verified":False,
               "raw_raster_to_official_m2_per_ha_equivalence_verified":False,
               "historical_2003_status":"NOT_VERIFIED"},
      "SIS":{"source":"Skogsstyrelsen pine/spruce modelled raw rasters","pilot_input_year":"product_unknown",
             "pilot_joint_coverage_verified":True,"annual_2003_2018_series_verified":False,
             "physical_scale_and_observation_date_verified":False,"historical_2003_status":"NOT_VERIFIED"},
      "stand_age":{"source":"Not available as temporally matched verified GIS covariate on all pilot cells",
                   "pilot_joint_coverage_verified":False,"annual_2003_2018_series_verified":False,
                   "historical_2003_status":"NOT_VERIFIED"},
      "registered_harvest":{"source":"Recorded harvest event geography used for stratification",
                            "pilot_stratification_available":True,
                            "no_registered_event_means_no_harvest":False,
                            "annual_biomass_loss_validated":False}
    }
    # Pre-registered candidate families: same features transformed as PR219.
    families={
      "A_volume_species_diameter_2015":{"outcome":"biomass2015","candidate_key":"volume_species_diameter",
             "required":["total_volume","spruce_fraction","DGV"],
             "purpose":"Emulate 2015 model product; future temporally matched physical model requires separate validation"},
      "A_full_2015":{"outcome":"biomass2015","candidate_key":"all_variables",
             "required":["total_volume","spruce_fraction","DGV","basal","SIS"],
             "purpose":"Full GIS product emulator diagnostic, NOT historical physical calibration"},
      "B_basal_only_SGD2":{"outcome":"biomass2018","candidate_key":"basal_only","required":["basal"],
             "purpose":"Minimal 2018 SGD2 model product emulator; sharing of model training inputs unresolved"},
      "B_full_SGD2":{"outcome":"biomass2018","candidate_key":"all_variables",
             "required":["total_volume","spruce_fraction","DGV","basal","SIS"],
             "purpose":"Full 2018 SGD2 model product emulator; temporally mismatched 2015 covariates"}
    }
    for key,spec in families.items():
        key219=spec["candidate_key"];outcome=spec["outcome"]
        v5=raster["all_joint_cells"]["outcomes"][outcome][key219]
        v20=spatial["all_joint_cells"]["outcomes"][outcome][key219]
        assert v5["status"]=="OK" and v20["status"]=="OK",(key,v5,v20)
        assert math.isfinite(v5["cv_rmse"]) and math.isfinite(v20["cv_rmse"])
        spec["pilot_5km_cv_rmse_against_model_product"]=v5["cv_rmse"]
        spec["pilot_balanced_20km_cv_rmse_against_model_product"]=v20["cv_rmse"]
        spec["distinct_20km_blocks"]=spatial["distinct_blocks"]
        spec["full_historical_predictor_coverage_verified"]=False
        spec["physical_biomass_calibration_verified"]=False
        spec["fit_coefficients_prepared_for_deployment"]=False
        spec["qualified_for_2003_2018_reconstruction"]=False
        spec["feature_availability_for_all_years"]="NOT_VERIFIED"
    results={
      "status":"VERIFIED_HISTORICAL_REGRESSION_FEASIBILITY_AUDIT_NOT_A_BIOMASS_MODEL",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "pilot_cells":132527,"no_registered_2011_2018_cells":131723,
      "distinct_balanced_20km_blocks":9,
      "input_evidence_sources":[
        "docs/data/biomass_provenance_evidence_222.json",
        "docs/data/biomass_variable_screen_219.json",
        "docs/data/biomass_balanced_blocks_221.json",
        "docs/data/biomass_nfi_marklund_grouped_benchmark_210.json"],
      "candidate_families":families,"predictor_inventory":inventory,
      "years_in_scope":[2003,2010,2015,2018],
      "temporal_coverage_state":{
        "2003":"NO_COMPLETE_VALIDATED_PREDICTOR_SET",
        "2010":"NO_COMPLETE_VALIDATED_PREDICTOR_SET",
        "2015":"PILOT_MODELLED_COVARIATES_NOT_INDEPENDENT_BIOMASS_CALIBRATION",
        "2018":"MIXED_MODEL_YEARS_NOT_FULL_TEMPORAL_ALIGNMENT"
      },
      "physical_units_validation_sufficient":False,
      "GIS_target_independent_biomass_reference":False,
      "nfi_target_independent_field_weighed_biomass":False,
      "training_plot_overlap_with_GIS_excluded":False,
      "same_biomass_fraction_definition_verified_across_products":False,
      "historical_growth_rate_estimated":False,
      "annual_2003_2018_biomass_generated":False,
      "physical_model_v2_generated":False,
      "recommendation":"Prioritize time-stamped co-observed 2003/2010/2015/2018 variables, units, source model lineage and independent biomass calibration before coefficients or backcast."
    }
    assert not any(v["qualified_for_2003_2018_reconstruction"] for v in families.values())
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(results,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_EXISTING_AGGREGATE_HISTORICAL_READINESS_223",len(families))
if __name__=="__main__":main()
