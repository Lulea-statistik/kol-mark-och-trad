#!/usr/bin/env python3
"""PR334: evidence-based NFI independence and historical-pixel feasibility gate.

This program reads previously *real verified* aggregate source artifacts,
NOT private NFI plot records. It cannot itself establish the identity of
the training observations of SLU Skogskarta 2010/2015 or estimate old
GPS navigation errors. It therefore fails closed on physical Heureka
growth V4, field bias adjustment, and independent validation claims.

Use this as an auditable acquisition/specification decision, not a model.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

NFI332="REAL_SLU_TEMP_NFI_LULEA_AGE_AND_SPECIES_BASAL_OBSERVATION_AVAILABILITY_332_NOT_HEUREKA_GROWTH"
NFI333="REAL_NFI_TEMP_PLOT_NOMINAL_EXACT_25M_HEUREKA_MASK_OVERLAP_333_NOT_FIELD_VALIDATION"
HEU331="VERIFIED_REAL_HEUREKA_AGE_SPECIES_BASAL_REQUIREMENTS_331_NO_PHYSICAL_GROWTH"

SLU_FOREST_MAP="https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/"
SLU_NFI_PLOTS="https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/riksskogstaxeringens-ytdata/"
SLU_NFI_METHOD="https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf"
SLU_NFI_DATA="https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/"
EPSG="EPSG:3006"

def require(condition,message):
    if not condition:raise ValueError(message)

def read_json(path):
    item=json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(item,dict),"Original source report is not an object")
    return item

def percentage(n,den):
    return round(100*n/den,2) if den else None

def assess(source332,source333,source331):
    """Fail closed if provenance or any prior exact-source source gate changed."""
    require(source332["status"]==NFI332 and source333["status"]==NFI333
            and source331["status"]==HEU331,
            "An original source status is missing or not verified")
    require(source332["NFI_source_fields_directly_documented_epsg"]==3006
            and source332["working_boundary_source_crs"]=="EPSG:4326"
            and source332["working_boundary_fully_reprojected_to"]==EPSG
            and source333["original_plot_coordinate_crs"]==EPSG
            and source333["working_boundary_native_crs"]=="EPSG:4326"
            and source333["working_boundary_full_geometry_reprojected_to"]==EPSG
            and source333["whole_source_raster_grids_resampled_to_actual_EPSG3006_25m"]
            and source333["NMD_native_categorical_codes_to_indicators_before_resampling"],
            "Original EPSG and actual full-grid GIS source conditions changed")
    require(source333["real_locked_full_population_cells"]==1286044
            and source333["real_Heureka_candidate_cells"]==932539
            and source333["real_both_2015_2018_height_ge7m_candidate_cells"]==927942
            and source333["all_17_real_20km_candidate_blocks_closed_including_2_zero"],
            "Original locked forest source or true candidate count changed")
    require(source331["candidate_cells"]==932539
            and not source331["biomass_V4_authorized"]
            and not source331["species_specific_basal_area_shares_on_candidate_cells_verified"]
            and not source331["field_inventory_independence_or_dated_stand_ages_verified"],
            "Prior Heureka stand age and G fraction gate changed")
    require(source332["Lulea_working_area_plot_rows_if_at_least10"]==241
            and source333["original_NFI_Lulea_working_area_plot_rows"]==241
            and source333["plot_centers_within_analysis_grid_if_at_least10"]==241,
            "Actual NFI 241 source plots no longer match the Lulea study grid")
    require(not source332["source_training_overlap_with_SLU2010_and_SLU2015_models_verified_absent"]
            and not source332["source_plot_coordinate_accuracy_for_2015_2018_verified"]
            and not source332["sampling_or_training_independent_validation_completed"]
            and not source333["NFI_temporary_plot_training_independence_from_SLU_kNN_maps_proven"]
            and source333["actual_pre2024_ground_position_accuracy_2015_2018_not_proven"]
            and not source333["independent_field_validation_completed"]
            and not source333["annual_volume_growth_estimated"]
            and not source333["new_biomass_V4_authorized"]
            and not source333["V2_V3_changed"],
            "A source limitation was changed; require fresh independent verification")
    require(source332["source_readme_claims"]["native_field_coordinate_crs"]==EPSG
            and source332["source_readme_claims"]["StandAge_basal_weighted_if_MeanHeight_ge7m"]
            and source332["source_readme_claims"]["StandAge_value_101_means_over100_not_exact_years"]
            and source332["source_readme_claims"]["species_basal_field_unit"]=="m2/ha",
            "Actual NFI field definition/units changed")
    originals={r["nominal_map_year"]:r for r in source332["inventory_windows"]}
    overlaps={r["map_anchor_year"]:r for r in source333["inventory_windows"]}
    require(set(originals)==set(overlaps)=={2015,2018},
            "Real 2015/2018 field reference period inventory changed")
    expectations={
        2015:{"all":101,"forest":58,"locked":47,"candidate":31,
              "complete":29,"precise_age":21,"original_complete":66,"original_precise":51},
        2018:{"all":70,"forest":39,"locked":34,"candidate":18,
              "complete":15,"precise_age":11,"original_complete":48,"original_precise":39},
    }
    diagnostics=[]
    for year,ref in sorted(expectations.items()):
        s=originals[year]; z=overlaps[year]
        actual={
            "all":z["NFI_working_area_rows"],
            "forest":z["plot_centers_strict_NMD_forest_if_at_least10"],
            "locked":z["plot_centers_locked_forest_if_at_least10"],
            "candidate":z["plot_centers_on_exact_932539_candidate_mask_if_at_least10"],
            "complete":z["plot_centers_on_candidate_with_all_field_Heureka_inputs_if_at_least10"],
            "precise_age":z["plot_centers_on_candidate_with_non_topcoded_NFI_age_if_at_least10"],
            "original_complete":s["field_age_basal_G_and_SIS_same_plot_if_at_least10"],
            "original_precise":s["field_non_topcoded_age_basal_G_SIS_same_plot_if_at_least10"],
        }
        require(actual==ref,"Actual PR333 nominal 25m plot overlap changed for "+str(year))
        require(z["NFI_same_plot_age_speciesG_SIS_Dbh"]==ref["original_complete"]
                and z["NFI_same_plot_non_topcoded_age_and_speciesG"]==ref["original_precise"],
                "PR332 NFI true field completeness disagrees with PR333")
        require(ref["all"]>=ref["forest"]>=ref["locked"]>=ref["candidate"]
                >=ref["complete"]>=ref["precise_age"],
                "Actual NFI same-cell source attrition is not nested")
        require(z["candidate_and_non_topcoded_age_and_nominal_circle_fits_cell_if_at_least10"] is None
                and z["candidate_centers_with_exact_inventory_year_if_at_least10"] is None
                and z["never_equate_nominal_cell_overlap_with_proven_exact_GNSS_plot_location"],
                "Previously suppressed historical sub-ten plot sources now require separate QA")
        diagnostics.append({
            "map_anchor_year":year,
            "NFI_field_inventory_years":z["NFI_field_years"],
            "original_working_area_plot_rows":ref["all"],
            "strict_NMD_forest_nominal_centers":ref["forest"],
            "locked_forest_nominal_centers":ref["locked"],
            "exact_932539_mask_nominal_centers":ref["candidate"],
            "candidate_centers_with_all_reference_fields":ref["complete"],
            "candidate_centers_with_all_fields_and_age_not_topcoded":ref["precise_age"],
            "candidate_center_coverage_percent_of_all_NFI":percentage(ref["candidate"],ref["all"]),
            "non_topcoded_field_age_on_candidate_percent_of_all_NFI":
                percentage(ref["precise_age"],ref["all"]),
            "complete_reference_percent_of_candidate_centers":
                percentage(ref["complete"],ref["candidate"]),
            "non_topcoded_age_percent_of_candidate_centers":
                percentage(ref["precise_age"],ref["candidate"]),
            "strict_full_7m_circle_and_non_topcoded_age_count_publicly_suppressed_below10":True,
            "same_exact_inventory_year_candidate_count_suppressed_below10":True,
            "cannot_infer_held_out_independent_validation_from_nominal_overlap":True,
        })
    require(source333["full_plot_center_nominal_7m_circle_fits_25m_grid_cell_if_at_least10"]==42,
            "Original 7m radius versus 25m cell circle-fit source changed")
    require(source332["source_2007_2025_windows_overlap_in_2016_2017"]
            and source333["NFI_temporary_plot_training_independence_from_SLU_kNN_maps_proven"] is False
            and source333["2024plus_RTK_navigation_2_5cm_not_applicable_to_2015_2018"],
            "Historical windows or GNSS temporal limitations changed")
    return {
        "status":"VERIFIED_NFI_PLOT_SAMPLE_AND_TRAINING_INDEPENDENCE_DECISION_334_NO_CALIBRATION",
        "original_real_NFI_333_source_workflow_run":49537275003,
        "original_2015_source_sluskogskarta_method_documentation":SLU_FOREST_MAP,
        "original_field_NFI_validation_dataset_documentation":SLU_NFI_PLOTS,
        "original_NFI_PDF_Garmin_GNSS_reference":SLU_NFI_METHOD,
        "SLU_NFI_data_support":SLU_NFI_DATA,
        "source_NFI_241_original_rows":241,
        "original_native_NFI_crs":EPSG,
        "original_target_grid_crs":EPSG,
        "original_25m_candidate_cells":932539,
        "actual_locked_25m_source_cells":1286044,
        "original_raster_reprojection_already_verified_in_PR333":True,
        "actual_NFI_7m_circle_within_single25m_pixel_nominal_all_years":42,
        "nominal_7m_circle_count_does_not_certify_2015_2018_GPS_accuracy":True,
        "same_NFI_inventories_can_be_in_2015_and_2018_windows":True,
        "age101_topcoded_not_exact_101yrs":True,
        "SLU_forest_map_uses_NFI_field_data_as_model_input":True,
        "this_public_subset_SLU2010_SLU2015_training_overlap_unknown":True,
        "NFI_public_data_intended_for_remote_sensing_validation":True,
        "NFI_public_data_not_design_representative_for_Lulea_means":True,
        "historical_2015_2018_Garmin_GPS_theoretical_position_uncertainty_unquantified":True,
        "recent_RTK_accuracy_not_valid_for_pre2024_plots":True,
        "historical_pixel_vs_plot_surface_and_acquisition_date_not_harmonized":True,
        "original_dataset_geocoordinates_plotIDs_not_exported":True,
        "source_NFI_7m_radius_not_equivalent_to_25m_pixel":True,
        "published_minimum_group_count":10,
        "source_window_attrition_and_nonrepresentativeness":diagnostics,
        "formal_holdout_identifiers_available_to_this_project":False,
        "defensible_plot_age_model_error_estimates_computed":False,
        "defensible_species_specific_G_model_bias_estimates_computed":False,
        "Heureka_stand_register_importable_records_generated":False,
        "Heureka_new_physical_biomass_V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"STOP_DIRECT_NFI_PLOT_TO_2015_2018_PIXEL_MODEL_CALIBRATION_BEFORE_HOLDOUT_ID_AND_POSITION_DATE_EVIDENCE",
        "producer_questions":[
            {
                "code":"TRAINING_LEAKAGE",
                "ask":"Were any public 2007-2025 temporary NFI plots or their ancestor plot/tract records used as training or tuning observations for SLU Forest Map 2010 and/or 2015? Can a privacy-preserving in-training/holdout flag be provided for our inventory plot-year pairs?",
                "status":"NOT_VERIFIED",
                "needed_before_independent_accuracy_claim":True
            },
            {
                "code":"GARMIN_POSITION_PRECISION",
                "ask":"Does public SWEREF99 TM refer to theoretical plot positions or observed plot center coordinates? What error quantiles or documented GNSS navigation error apply to temporary NFI plots observed 2013-2020 with handheld Garmin GPS? Is error metadata available without releasing individual positions?",
                "status":"NOT_VERIFIED",
                "needed_before_independent_accuracy_claim":True
            },
            {
                "code":"YEAR_AND_SENSOR",
                "ask":"What field reference inventory dates, remote-sensing image dates and laser observation dates underlie SLU Forest Map 2015, SLU Forest Map 2010 and SGD2 omdrev2 in this geography? How should mismatch and 2019-2020 harvests be treated?",
                "status":"NOT_VERIFIED",
                "needed_before_independent_accuracy_claim":True
            },
            {
                "code":"SPATIAL_SUPPORT",
                "ask":"Do you recommend averaging the source rasters over entire 7m plot circles and what buffer/shift/sensitivity is appropriate for 2013-2020 temporary NFI location uncertainty? Can a plot-safe, training-independent aggregated extraction be supplied?",
                "status":"NOT_VERIFIED",
                "needed_before_independent_accuracy_claim":True
            },
            {
                "code":"INDEPENDENT_REFERENCE",
                "ask":"Is a larger dated, spatially defensible, producer-confirmed independent stand inventory or protected holdout NFI sample with basal-weighted MeanAge and pine/spruce/deciduous basal area available in the Lulea region for 2013-2020?",
                "status":"NOT_VERIFIED",
                "needed_before_physical_growth_V4":True
            },
        ],
        "next_stage":"Obtain written source-producer confirmation of overlap and positional/date definitions; only then design privacy-preserving, spatial-support-aware, date-matched independent comparisons. Otherwise retain observational source availability and stop before calibration.",
    }


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source332",type=Path,required=True)
    parser.add_argument("--source333",type=Path,required=True)
    parser.add_argument("--source331",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    data=assess(read_json(opt.source332),read_json(opt.source333),read_json(opt.source331))
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(data,ensure_ascii=False,indent=2,
                                      allow_nan=False)+"\n",encoding="utf-8")
    print("PR334_ACTUAL_NFI_SAMPLE_SOURCE_DECISION",json.dumps({
        "2015_n":data["source_window_attrition_and_nonrepresentativeness"][0]["candidate_centers_with_all_fields_and_age_not_topcoded"],
        "2018_n":data["source_window_attrition_and_nonrepresentativeness"][1]["candidate_centers_with_all_fields_and_age_not_topcoded"],
        "training_holdout_verified":False,
        "gps_uncertainty_model":False,
        "independent_validation":False,
        "physical_V4":False
    },ensure_ascii=False))
    print("PASS_REAL_SOURCE_334_INDEPENDENT_NFI_FIELD_CALIBRATION_STOP_GATE")


if __name__=="__main__":
    main()
