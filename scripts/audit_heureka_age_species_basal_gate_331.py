#!/usr/bin/env python3
"""PR331: real-source stand age + species-basal-area availability decision.

Use true 932539-cell SLU2015 x NMD2018 x SLU2010 x model-age joints
from the completed original-raster job #329. Compare source-age historical
consistency and 2025 beta retrospective diagnostics on DIFFERENT populations
without extrapolating their error distribution to the Heureka candidates.

Heureka's StandRegisterFileSpecification requires MeanAge and species G
proportions, not simply 2010 modeled age or 2015 modeled species V.
No Heureka stand rows, physical growth, or new biomass V4 are generated.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

LOCKED = 1286044
CANDIDATES = 932539
OLD_AGE_CLASSES = frozenset({"age2010_80_119", "age2010_120plus"})
SPRUCE = "NMD2018_spruce_cover_majority"
MIXED = "SLU2015_no_single_ge60pct_volume_species"
SLU2015_SPRUCE = "SLU2015_spruce_dominant_ge60pct_total_modelled_volume"
STATUS330 = "VERIFIED_REAL_SOURCE_2015_2018_SPECIES_PROXY_DISAGREEMENT_330_NOT_FIELD_ACCURACY"
STATUS328 = ("REAL_SLU2015_SPECIES_VOLUME_VS_NMD2018_2010_ON_EXACT_LOCKED_"
             "HEUREKA_CANDIDATES_328_NOT_GROWTH")
STATUS255 = "REAL_PAIRED_2010_2025_AGE_PRODUCT_DIAGNOSTIC_NOT_AGE_RECONSTRUCTION"
STATUS272 = "REAL_FULL_FOREST_2015_2018_ANCHOR_HISTORIC_AGE2000_2005_2010_COVERAGE_NOT_GROWTH_272"
STATUS240 = "SOURCE_DISTINCTION_SLU_AGE_2025_BETA_VS_2026_NATIONAL_UNVERIFIED_EQUIVALENCE_NOT_BACKCAST"
STATUS325 = "OFFICIAL_PRODUCT_UNIT_AND_HEUREKA_G_DGV_FEASIBILITY_325_NOT_PHYSICAL_GROWTH"
SOURCE_HEUREKA="https://www.heurekaslu.se/wiki/StandRegisterFileSpecification"


def require(condition,reason):
    if not condition:raise ValueError(reason)


def read(path):
    d=json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(d,dict),"Invalid JSON source "+str(path))
    return d


def pct(n,den):
    return round(100*n/den,5) if den else None


def analyze(s328,s330,age255,age272,beta240,g325):
    require(s328["status"]==STATUS328 and s330["status"]==STATUS330
            and age255["status"]==STATUS255
            and age272["status"]==STATUS272
            and beta240["status"]==STATUS240
            and g325["status"]==STATUS325,
            "At least one original real-source status differs")
    require(s328["locked_forest_cells"]==LOCKED
            and s330["locked_source_cells"]==LOCKED
            and s328["candidate_count"]==s330["candidate_cells"]==CANDIDATES,
            "Same locked forest candidates are not recovered")
    require(s328["analysis_crs"]=="EPSG:3006"
            and s330["analysis_crs"]=="EPSG:3006"
            and s328["cell_size_m"]==25
            and s328["all_source_rasters_fully_reprojected_to_real_25m_target_grid"]
            and s328["native_NMD_classes_binarized_before_full_raster_reprojection"],
            "Previously verified original full-grid GIS join not confirmed")
    require(s328["source_real_pr317_run"]==49233725641
            and s328["source_real_pr326_run"]==49307979898
            and s330["original_actual_2015_raster_17_block_qa_actions_run"]==49511505489,
            "Not the genuine 2010/2015/2018 source-generation runs")
    require(s328["SLU2015_modelled_source_closed_on_candidate_cells"]==CANDIDATES
            and s328["SLU2015_volume_is_not_species_basal_area_share"]
            and s328["stand_species_basal_area_fractions_verified"] is False
            and not s330["model_V4_authorized"]
            and not s330["V2_V3_changed"],
            "Product volume closure or original physical model gate changed")
    require(g325["locked_forest_cells"]==LOCKED
            and g325["numeric_G_original_same_cell_counts"]["G_positive"]==1259534
            and g325["G_positive_with_both_anchor_source_masks_upper_bound_cells"]==934864
            and g325["heureka_register_actual_requirement"]["G_plus_DGV_is_structurally_permitted_without_direct_N"]
            and g325["heureka_register_actual_requirement"]["full_Heureka_import_eligibility_count"] is None,
            "Original registered total G source gate is not accepted")

    # This is the TRUE PR329 original-raster four-dimensional same-cell matrix.
    # No marginal products, inferred forest-cell ages, or redistributions.
    joint=s328["joint_NMD2018_x_SLU2015vol_x_SLU2010vol_x_SLU2010age"]
    require(isinstance(joint,list) and joint,
            "Real 2010-age by 2015-volume source-cell matrix missing")
    age=Counter()
    age_and_2015=defaultdict(Counter)
    old=Counter()
    byblock=defaultdict(Counter)
    for row in joint:
        n=row["candidate_cells"]
        require(type(n) is int and n>0,
                "Noninteger or zero source joint cell count")
        agekey=row["SLU2010_age_class"]
        species2015=row["SLU2015_vol_species_class"]
        nmd=row["NMD2018_forest_cover"]
        age[agekey]+=n
        age_and_2015[agekey][species2015]+=n
        if agekey in OLD_AGE_CLASSES:
            old["model2010_ge80"]+=n
            if species2015==MIXED:old["model2010_ge80_SLU2015_no_60pct_species"]+=n
            if nmd==SPRUCE:
                old["model2010_ge80_NMD2018_spruce"]+=n
                if species2015!=SLU2015_SPRUCE:
                    old["model2010_ge80_NMD2018_spruce_not_SLU2015_spruce"]+=n
    require(dict(age)=={
        k:v for k,v in s328["SLU2010_modelled_age_counts"].items() if v
    },"Actual age × volume model mask failed")
    require(sum(age.values())==CANDIDATES,"Age model not on exact 932539 candidate cells")

    source_blocks=s328["20km_blocks"]
    require(len(source_blocks)==17,"Wrong real 20km source block inventory")
    for record in s328["20km_joint_NMD2018_x_SLU2015vol_x_SLU2010vol_x_SLU2010age"]:
        key=(int(record["east_block"]),int(record["north_block"]))
        n=record["candidate_cells"]
        require(type(n) is int and n>0,"Invalid source geo/age/species cell count")
        byblock[key]["all"]+=n
        if record["SLU2010_age_class"] in OLD_AGE_CLASSES:
            byblock[key]["old_ge80"]+=n
            if record["SLU2015_vol_species_class"]==MIXED:
                byblock[key]["old_ge80_no_dominant_species"]+=n
    block_rows=[]
    for src in source_blocks:
        key=(src["east_block"],src["north_block"])
        expected=src["candidate_cells"]
        require(byblock[key]["all"]==expected,
                "Real age/species source block not closed: "+str(key))
        block_rows.append({
            "east_block":key[0],"north_block":key[1],
            "candidate_cells":expected,
            "modelled_age2010_ge80_cells":byblock[key]["old_ge80"],
            "modelled_age2010_ge80_percent_of_block":pct(byblock[key]["old_ge80"],expected),
            "modelled_age2010_ge80_and_no_2015_volume_dominance":
                byblock[key]["old_ge80_no_dominant_species"],
        })
    require(sum(x["candidate_cells"] for x in block_rows)==CANDIDATES
            and sum(x["candidate_cells"]==0 for x in block_rows)==2,
            "Original 17 geographic 20km blocks incl two zero cells not closed")
    require(sum(x["modelled_age2010_ge80_cells"] for x in block_rows)==old["model2010_ge80"]
            and sum(x["modelled_age2010_ge80_and_no_2015_volume_dominance"] for x in block_rows)
            ==old["model2010_ge80_SLU2015_no_60pct_species"],
            "Original geographic age-species matrix differs from full source")
    require(old["model2010_ge80"]==392432
            and old["model2010_ge80_SLU2015_no_60pct_species"]==174502
            and old["model2010_ge80_NMD2018_spruce"]==124913
            and old["model2010_ge80_NMD2018_spruce_not_SLU2015_spruce"]==111238,
            "Previously original-cell-verified 2010-age risk margins changed")

    require(age255["same_248_cohort_cells"]==75423
            and age255["valid_2010_age_cells"]==61721
            and age255["analysis_crs"]=="EPSG:3006"
            and age255["original_age_crs"]=="EPSG:3021"
            and age255["2025_ages_are_retrospective_diagnostics_only"]
            and age255["simple_15year_shift_is_not_a_validated_stand_age_model"]
            and not age255["independent_field_stand_age_validation_completed"],
            "Smaller 75k age-pair diagnostic no longer a distinct source sample")
    smaller={}
    for spp in ("pine","spruce"):
        v=age255["species_2025"][spp]
        require(v["paired_valid_cells"]==61721
                and v["reference_arithmetic_only"]=="age2025 - age2010 - 15"
                and sum(z["cells"] for z in v["age2010_strata"])==61721,
                "Age2025 product/model age pair counts not closed")
        smaller[spp]={
            "different_modelled_2025_comparison_cohort_valid_cells":61721,
            "modelled2025_minus2010_minus15_mean_years":
                v["mean_deviation_from_15yr_age_shift"],
            "mean_absolute_difference_to_arithmetic_15yr_shift_years":
                v["mae_deviation_from_15yr_age_shift"],
            "rmse_to_arithmetic_15yr_shift_years":
                v["rmse_deviation_from_15yr_age_shift"],
            "modelled2025_lower_than_modelled2010_cells":
                v["2025_model_age_lower_than_2010_model_age_cells"],
            "not_forest_stand_age_error_against_field_plots":True,
            "not_a_calibration_factor_for_the_932539_candidates":True,
        }
    require(beta240["data_gate"]["unconditional_age_backdating_allowed"] is False
            and beta240["source"]["project_beta_2025_age_products"]
                        ["exact_age_definition_independently_verified"] is False
            and beta240["source"]["different_national_age_product_2026"]
                        ["2026_national_map_proven_identical_to_beta2025_rasters"] is False,
            "Product 2025 beta vs 2026 national age model identity or vintage gate changed")

    age_diag=next((x for x in age272["by_anchor_and_harvest_cohort"]
                   if x["anchor"]==2018 and x["group"]=="clean_after_2003"),None)
    require(age_diag and age272["analysis_crs"]=="EPSG:3006"
            and age272["age_native_crs"]=="EPSG:3021"
            and age_diag["eligible_anchor_cells"]==1413272
            and age_diag["age_2010_valid"]==1259172
            and age_diag["age_2005_2010_pairs"]==1247309
            and age_diag["age_2005_2010_mae_from_elapsed_years"]>20
            and not age272["physical_historical_growth_model_approved"],
            "Separate original 2000/2005/2010 model age temporal uncertainty unavailable")
    age2005_2010={
        "separate_clean_2018_anchor_population_cells":age_diag["eligible_anchor_cells"],
        "true_modelled_age2005_age2010_pairs":age_diag["age_2005_2010_pairs"],
        "mean_absolute_difference_from_arithmetic_5year_shift_years":
            age_diag["age_2005_2010_mae_from_elapsed_years"],
        "not_same_932539_candidate_mask":True,
        "not_an_estimate_of_historical_field_age_error":True,
    }
    # Heureka official stand schema: Date, SIS, SiteIndexSpecies,
    # TotalArea, ProdArea, MeanAge (basal-area weighted), PropPine/
    # PropSpruce etc. H>=7m: >=2 of DGV DG N G, so total G + DGV can suffice
    # as a structure pair, WITHOUT creating fake N or substituting DGV for DG.
    fields={
        "Date_or_InventoryDate":{
            "needed":True,"observed_on_same_individual_stand":False,
            "available_only_geographic_scan_index_2018":True,
        },
        "MeanAge_basal_weighted_total_age_years":{
            "needed":True,"independently_measured_2015_or_2018":False,
            "modelled_SLU2010_value_is_not_this_field":True,
            "2025_beta_age_not_historical_2018_field_observation":True,
        },
        "SiteIndexSpecies_for_SIS":{
            "needed":True,"selected_from_observed_stand_species":False,
            "both_site_index_model_surfaces_available":True,
        },
        "G_total_m2_per_ha":{
            "needed_as_one_of_structural_pair":True,
            "true_same_cell_positive_G_counts":1259534,
            "physical_product_unit_documented_not_original_zip_pixel_equivalence":True,
        },
        "DGV_basal_weighted_mean_diameter_cm":{
            "needed_as_possible_second_structural_input":True,
            "physically_same_inventory_date_as_G_independently_verified":False,
            "is_not_DG_quadratic_mean":True,
        },
        "PropPine_PropSpruce_PropDeciduous":{
            "needed_to_generate_tree_species_composition":True,
            "current_species_specific_basal_area_shares_measured":False,
            "SLU2015_modelled_volume_fractions_are_not_G_shares":True,
            "NMD2018_cover_majority_is_not_G_shares":True,
        },
        "TotalArea_ProdArea":{
            "needed":True,"real_stand_boundaries_and_productive_area_verified":False,
            "25m_grid_cells_not_assumed_actual_stands":True,
        },
    }
    require(not any(item.get("observed_on_same_individual_stand",False)
                    for item in fields.values()),
            "Unexpected claim of observed field inventory date")
    return {
        "status":"VERIFIED_REAL_HEUREKA_AGE_SPECIES_BASAL_REQUIREMENTS_331_NO_PHYSICAL_GROWTH",
        "original_real_raster_source_runs":{
            "2010_age_SLU2015_NMD2018_G_328":49511505489,
            "2025_age_pair_255":"published separate 75423-cell #248 cohort",
        },
        "reference_Heureka_register_schema":SOURCE_HEUREKA,
        "full_native_raster_reprojection_to_exact_25m_grid_verified_upstream":True,
        "target_crs":"EPSG:3006","cell_size_m":25,
        "locked_forest_cells":LOCKED,
        "candidate_cells":CANDIDATES,
        "candidate_area_ha":CANDIDATES*0.0625,
        "modelled_age2010_class_counts_on_candidate":dict(
            s328["SLU2010_modelled_age_counts"]),
        "age2010_ge80_cells_on_candidate":old["model2010_ge80"],
        "age2010_ge80_percent_on_candidate":pct(old["model2010_ge80"],CANDIDATES),
        "age2010_ge80_and_SLU2015_no_60pct_species_cells":
            old["model2010_ge80_SLU2015_no_60pct_species"],
        "age2010_ge80_and_NMD2018_spruce_cells":
            old["model2010_ge80_NMD2018_spruce"],
        "age2010_ge80_NMD2018_spruce_not_SLU2015_spruce_volume_dominant_cells":
            old["model2010_ge80_NMD2018_spruce_not_SLU2015_spruce"],
        "by_real_geographic_20km_block":block_rows,
        "different_cohort_modelled_age2010_to2025_diagnostics":smaller,
        "different_cohort_historical_age2005_to2010_diagnostics":age2005_2010,
        "different_cohorts_not_exchangeable_and_no_marginal_product_join":True,
        "not_valid_to_add_5_or_8_years_to_SLU2010_as_observed_MeanAge":True,
        "not_valid_to_subtract_7_or_10_years_from_2025_beta_as_observed_MeanAge":True,
        "2010_age_modelled_and_2025_beta_models_not_same_field_age_semantics":True,
        "field_inventory_independence_or_dated_stand_ages_verified":False,
        "species_specific_basal_area_shares_on_candidate_cells_verified":False,
        "Heureka_registered_forest_stand_eligibility_count":None,
        "structural_G_plus_DGV_sufficient_without_direct_N_if_other_requirements_met":True,
        "Heureka_required_input_availability":fields,
        "new_physical_annual_growth_model_authorized":False,
        "biomass_V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"STOP_PHYSICAL_HEUREKA_2015_2018_GROWTH_WITHOUT_DATED_BASAL_WEIGHTED_MEANAGE_AND_SPECIES_G_FRACTIONS",
        "next_stage_requirements":[
            "Obtain site-index species, stand boundaries/area and dated field/register MeanAge on a defensible Lulea sample",
            "Find tree species-specific basal-area fractions measured or calibrated to field stand data at matching year; do not equate modeled volume/cover with G share",
            "Check completeness and representativeness for 2015 vs omdrev2/2018 and harvesting/thinning history",
            "Only then run a limited Heureka sensitivity experiment and independently validate predicted annual volume increments, no automatic biomass V4",
        ],
    }


def main():
    parser=argparse.ArgumentParser()
    argspec={
        "source328":"2015 modelled source original fully measured same-cell aggregate",
        "source330":"species proxy original matrix validated",
        "age255":"separate 2025 modeled paired-age cohort",
        "age272":"separate historic original age source consistency",
        "beta240":"source identity of age beta 2025",
        "g325":"actual basal area and import logic",
        "output":"new small report",
    }
    for k in argspec:parser.add_argument("--"+k,type=Path,required=True)
    opt=parser.parse_args()
    res=analyze(*(read(getattr(opt,k)) for k in argspec if k!="output"))
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(res,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                          encoding="utf-8")
    print("PR331_REAL_SOURCE_GATE",json.dumps({
        "candidates":res["candidate_cells"],
        "modeled_age2010_ge80":res["age2010_ge80_cells_on_candidate"],
        "same_cell_old_no_60pct_species":res["age2010_ge80_and_SLU2015_no_60pct_species_cells"],
        "paired_2025_cohort_size":res["different_cohort_modelled_age2010_to2025_diagnostics"]["pine"]["different_modelled_2025_comparison_cohort_valid_cells"],
        "actual_stand_MeanAge_verified":False,
        "species_G_prop_verified":False,
        "V4":False
    },ensure_ascii=False))


if __name__=="__main__":
    main()
