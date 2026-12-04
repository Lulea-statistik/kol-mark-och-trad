#!/usr/bin/env python3
"""PR222: auditable comparative evidence register from previously verified aggregates.

The public NFI target is Marklund-modelled, NOT field-weighed biomass.
GIS targets are also model products. Cross-dataset errors are NOT pooled.
No plot records, raster cell values or fit parameters are read or exported.
"""
import argparse,json,math
from pathlib import Path

def read(root,name):
    return json.loads((root/name).read_text(encoding="utf-8"))

def positive(x):
    return isinstance(x,(int,float)) and math.isfinite(x) and x>=0

def compare(root):
    d=root
    nfi=read(d,"biomass_nfi_total_basal_comparison_212.json")
    raster=read(d,"biomass_variable_screen_219.json")
    spatial=read(d,"biomass_balanced_blocks_221.json")
    assert nfi["real_model_run_verified"] and nfi["accepted_plot_rows"]==36518
    assert nfi["target_is_marklund_modelled_not_independently_weighed_biomass"]
    assert nfi["independent_of_GIS_training_plots_verified"] is False
    assert nfi["basal_area_source_units_gis_zip_equivalence_verified"] is False
    assert raster["matching_PR214_PR218"] and not raster["model_v2_created"]
    assert spatial["status"]=="REAL_BALANCED_WHOLE_20KM_BLOCK_REGRESSION_DIAGNOSTIC"
    assert spatial["block_crs"]=="EPSG:3006" and spatial["cell_size_m"]==25
    assert spatial["distinct_blocks"]==9 and sum(spatial["block_distribution"]["distinct_whole_blocks_per_fold"])==9
    assert spatial["full_model_validated_in_all_folds"]
    assert not spatial["model_v2_created"] and spatial["not_independent_field_validation"]
    grouped=nfi["tests"]["grouped"]
    assert grouped["shared_tracts"]==0 and grouped["test_plots"]==6519
    gmodels=grouped["models"]
    base=gmodels["baseline_volume_height_Dgv"]
    basal=gmodels["baseline_plus_total_basal_area"]
    species=gmodels["baseline_plus_species_basal_area"]
    for row in (base,basal,species):
        assert positive(row["rmse_tTS_per_ha"]) and positive(row["mae_tTS_per_ha"])
        assert row["validation_plots"]==6519
    assert base["rmse_tTS_per_ha"]>basal["rmse_tTS_per_ha"]
    nfi_results={
        "held_out_tracts":grouped["test_tracts"],
        "held_out_plots":grouped["test_plots"],
        "target":"Marklund-modelled DwStem plus DwBranch, above stump, tTS/ha",
        "target_is_independent_field_weighed_biomass":False,
        "baseline_RMSE":base["rmse_tTS_per_ha"],
        "plus_total_basal_RMSE":basal["rmse_tTS_per_ha"],
        "plus_species_basal_RMSE":species["rmse_tTS_per_ha"],
        "total_basal_RMSE_reduction_percent":round(100*(base["rmse_tTS_per_ha"]-basal["rmse_tTS_per_ha"])/base["rmse_tTS_per_ha"],3),
        "total_basal_is_sum_of_species_basal":nfi["total_basal_area_derived_from_sum_of_five_source_species_basal_areas"],
        "not_comparable_as_same_prediction_target_to_GIS_RMSE":True
    }
    cohort="all_joint_cells"
    ras=raster[cohort]
    spa=spatial[cohort]
    assert ras["cells"]==132527 and spa["cells"]==132527
    assert sum(spa["blocks_per_fold"])==9
    comparison={}
    for target in ("biomass2015","biomass2018"):
        v=ras["outcomes"][target]
        z=spa["outcomes"][target]
        for m in ("all_variables","all_except_basal","basal_only","all_except_volume","all_except_diameter"):
            assert v[m]["status"]=="OK" and z[m]["status"]=="OK"
            assert positive(v[m]["cv_rmse"]) and positive(z[m]["cv_rmse"])
        comparison[target]={
            "target_is_GIS_model_product":True,
            "5km_cv_RMSE_full":v["all_variables"]["cv_rmse"],
            "balanced20km_cv_RMSE_full":z["all_variables"]["cv_rmse"],
            "balanced20km_cv_RMSE_without_basal":z["all_except_basal"]["cv_rmse"],
            "balanced20km_cv_RMSE_basal_only":z["basal_only"]["cv_rmse"],
            "balanced20km_cv_RMSE_without_volume":z["all_except_volume"]["cv_rmse"],
            "balanced20km_cv_RMSE_without_diameter":z["all_except_diameter"]["cv_rmse"],
            "same_cells_within_each_comparison":True,
            "not_independent_field_validation":True
        }
    return {
        "status":"VERIFIED_EXISTING_NFI_AND_RASTER_MODEL_PRODUCT_EVIDENCE_REGISTER_NOT_EXTERNAL_CALIBRATION",
        "source_references":{
            "nfi_212":"docs/data/biomass_nfi_total_basal_comparison_212.json",
            "raster_219":"docs/data/biomass_variable_screen_219.json",
            "spatial_221":"docs/data/biomass_balanced_blocks_221.json",
            "official_sks":"https://www.skogsstyrelsen.se/skogligagrunddata",
            "official_slu":"https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/omraden/skoglig-fjarranalys/skogliga-kartproduktion/skogliga-grunddata/"
        },
        "official_provenance_conclusion":{
            "general_laser_and_NFI_input_family_shared":True,
            "exact_basal_and_biomass_regression_equation_shared_verified":False,
            "exact_training_plot_identity_between_layers_verified":False,
            "exact_model_versions_and_acquisition_dates_jointly_verified":False,
            "evidence_does_not_prove_algebraic_basal_to_biomass_conversion":True
        },
        "nfi":nfi_results,
        "GIS_model_products":comparison,
        "GIS_spatial_blocks":9,
        "GIS_grid_crs":"EPSG:3006","GIS_grid_cell_m":25,
        "biomass_definition_cross_source_equivalence_verified":False,
        "raster_G_raw_equivalent_to_official_m2_ha_verified":False,
        "stand_age_temporally_matched_2015_2018_verified":False,
        "nfi_training_independent_of_GIS_sources_verified":False,
        "model_transfer_validated_to_Lulea":False,
        "annual_backcast_created":False,"physical_model_v2_created":False,
        "decision":"Continue separate product emulation diagnostics; block physical biomass calibration until comparable source definitions, field-level external evidence, units and model lineage are verified."
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--data-dir",type=Path,default=Path("docs/data"))
    parser.add_argument("--output",type=Path,default=Path("docs/data/biomass_provenance_evidence_222.json"))
    a=parser.parse_args()
    o=compare(a.data_dir)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_EXISTING_AGGREGATE_EVIDENCE_222",o["GIS_spatial_blocks"])
if __name__=="__main__":main()
