#!/usr/bin/env python3
"""PR341: audit source robustness, NOT accuracy or a newly fitted biomass model.

Only consumes source-verified public numeric outputs from #225/#226/#231/
#275/#334/#339. All metrics are model-to-model or coverage diagnostics.
No field accuracy weights, no calibration, no raster interpolation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics

STATUS = "REAL_SOURCE_PRODUCT_BIOMASS_ROBUSTNESS_2010_2015_SGD2_341_NO_FIELD_GROUND_TRUTH"
SOURCE_FILES = {
    "joint_anchor_275": ("docs/data/biomass_full_forest_locked_anchor_backcast_275.json",
                         "REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH"),
    "a0a2_model_339": ("docs/data/biomass_a0_a2_locked_experiment_339.json",
                       "REAL_LOCKED_PIXEL_A0_A1_A2_AGE_VOLUME_SIS_SPATIAL_DIAGNOSTIC_339_NOT_VALIDATED_BIOMASS_GROWTH"),
    "2010_missingness_sample_226": ("docs/data/biomass2010_missingness_226.json",
                                    "REAL_SAME_FOREST_CELLS_2010_MISSINGNESS_STRATIFICATION_NOT_CAUSAL_OR_FIELD_VALIDATION"),
    "2010_pilot_originals_225": ("docs/data/biomass_historical_common_pixels_225.json",
                                 "REAL_ORIGINAL_2010_AND_2015_SGD2_PIXELWISE_VALIDITY_ON_SHARED_FOREST_SAMPLE_NOT_HISTORICAL_STOCK"),
    "sgd2_raster_scan_provenance_231": ("docs/data/biomass_original_sgd2_lineage_231.json",
                                       "REAL_ORIGINAL_SLU_SGD2_RASTER_HEADER_AND_SKS_VECTOR_DATES_NO_PIXEL_LINEAGE_PROOF"),
    "nfi_holdout_status_334": ("docs/data/heureka_nfi_independent_validation_gate_334.json",
                               "VERIFIED_NFI_PLOT_SAMPLE_AND_TRAINING_INDEPENDENCE_DECISION_334_NO_CALIBRATION"),
}
LOCKED=1_286_044
CELLS_HA=.0625
MODELS=("A0_constant","A1_age_volume","A2_pine_SIS","A2_spruce_SIS")
ANCHORS=(2015,2018)


def require(ok, message):
    if not ok:
        raise ValueError("Source-robustness source verification: "+message)


def load_sources(root):
    d={}
    provenance={}
    for key,(path,expected) in SOURCE_FILES.items():
        p=root/path
        raw=p.read_bytes()
        doc=json.loads(raw)
        require(doc.get("status")==expected,path+" real source status changed")
        d[key]=doc
        provenance[key]={"repository_path":path,"status":expected,
                         "actual_repository_file_sha256":hashlib.sha256(raw).hexdigest(),
                         "source_pr":int(key.split("_")[-1])}
    return d,provenance


def source_products():
    return [
        {
            "id":"SLU_SKOGSKARTA_2010",
            "exact_original_raster":"BIOMASS_XX_P_10.tif",
            "nominal_map_year":2010,
            "original_crs":"EPSG:3021",
            "native_cell_m":25,
            "estimator":"SLU kNN, Landsat and SPOT satellite inputs according to producer reply #233",
            "product_generational_group":"EARLIER_SATELLITE_ONLY_KNN",
            "unit":"ton TS/ha confirmed for exact raster by SLU producer communication 2026-11-25",
            "aboveground_inclusion":"stems branches tops and conifer needles; no broadleaf leaves; excludes stumps and roots (source confirmation for exact 2010 raster)",
            "exact_component_equivalence_with_both_new_products_confirmed":False,
            "exact_image_acquisition_dates_per_pixel_confirmed":False,
            "local_independently_field_validated_rmse_tTS_ha":None,
            "local_independently_field_validated_bias_tTS_ha":None,
            "known_quality_concerns":[
                "Historical water/nonforest misclassification and differing source pixel validity",
                "2010 absence is associated with different later-source forest structure in systematic pilot #226",
                "Model generation and training/reference field-data overlap not quantified",
                "Remote-sensing age and biomass are separate modeled, potentially dependent inputs"
            ],
            "permitted_role":"SECONDARY_CROSS_GENERATION_MODEL_DIAGNOSTIC_NOT_GROUND_TRUTH",
            "evidence":[
                "docs/rekonstruktion-referens2010-inte-facit-182.md",
                "docs/rekonstruktion-slu-metodskillnader-2010-2015-2018-233.md",
                "docs/biomassa-2010-exakt-kalla-skala-och-enheter.md",
                "docs/data/biomass2010_missingness_226.json"
            ]
        },
        {
            "id":"SLU_SKOGSKARTA_2015",
            "exact_original_raster":"Biomass_leaf.tif",
            "nominal_map_year":2015,
            "original_crs":"EPSG:3006",
            "native_cell_m":12.5,
            "estimator":"SLU kNN, Sentinel-2 and three-dimensional Lantmateriet surface data per producer reply #233",
            "product_generational_group":"SENTINEL2_3D_KNN",
            "unit":"ton TS/ha, above-stump biomass on original product",
            "aboveground_inclusion":"stems branches tops; detailed foliage/needle treatment for exact file not fully confirmed",
            "exact_component_equivalence_with_both_new_products_confirmed":False,
            "exact_image_acquisition_dates_per_pixel_confirmed":False,
            "local_independently_field_validated_rmse_tTS_ha":None,
            "local_independently_field_validated_bias_tTS_ha":None,
            "known_quality_concerns":[
                "kNN modeled training reference not proven independent of public NFI reference",
                "Threshold at approximately 3m height and component coding not harmonized at original pixel level",
                "Nominal map year is not independently exact scan year"
            ],
            "permitted_role":"SEPARATE_ANCHOR_MODEL_PRODUCT_NOT_INDEPENDENT_FIELD_TRUTH",
            "evidence":[
                "docs/rekonstruktion-slu-metodskillnader-2010-2015-2018-233.md",
                "docs/biomassa-komponenter-2015-sgd2-308.md",
                "docs/data/heureka_nfi_independent_validation_gate_334.json"
            ]
        },
        {
            "id":"SGD2_OMDREV2_BIOMASS",
            "exact_original_raster":"SGD2_BIO.tif",
            "nominal_map_year":2018,
            "original_crs":"EPSG:3006",
            "native_cell_m":10,
            "estimator":"laser-scanning based Skogliga grunddata omdrev 2; different product family from SLU Skogskarta 2018 species-fraction product",
            "product_generational_group":"LASER_OMDREV2_OTHER_ESTIMATOR",
            "unit":"ton TS/ha, above-stump biomass on original product",
            "aboveground_inclusion":"stems branches tops; detailed foliage/needle treatment for exact file not fully confirmed",
            "exact_component_equivalence_with_both_new_products_confirmed":False,
            "exact_image_acquisition_dates_per_pixel_confirmed":False,
            "local_independently_field_validated_rmse_tTS_ha":None,
            "local_independently_field_validated_bias_tTS_ha":None,
            "known_quality_concerns":[
                "Skogsstyrelsen omdrev2 regional date vector is 2.5km metadata, not proven exact BIO pixel scan time",
                "Raw single-band BIO is not same verified version as current ten-band ImageServer; service authorization blocked",
                "Separate training/product method and original zero/foliage rules not fully harmonized",
                "Later map year does not imply a proven independent lower model error"
            ],
            "permitted_role":"SEPARATE_ANCHOR_MODEL_PRODUCT_NOT_INDEPENDENT_FIELD_TRUTH",
            "evidence":[
                "docs/biomassa-komponenter-2015-sgd2-308.md",
                "docs/rekonstruktion-slu-metodskillnader-2010-2015-2018-233.md",
                "docs/data/biomass_original_sgd2_lineage_231.json"
            ]
        }
    ]


def quality_audit(source):
    a=source["joint_anchor_275"]
    m=source["a0a2_model_339"]
    missing=source["2010_missingness_sample_226"]
    p=source["2010_pilot_originals_225"]
    sg=source["sgd2_raster_scan_provenance_231"]
    nfi=source["nfi_holdout_status_334"]

    require(a["analysis_crs"]=="EPSG:3006" and a["cell_size_m"]==25
            and m["analysis_crs"]=="EPSG:3006" and m["cell_size_m"]==25
            and p["analysis_crs"]=="EPSG:3006" and p["cell_size_m"]==25,
            "Actual shared EPSG3006/25m raster grid changed")
    require(a["locked_2003_2018_no_registered_harvest_cells"]==LOCKED
            and m["locked_same_cell_population"]==LOCKED
            and m["all_source_rasters_correctly_warped_entire_grid_to_epsg3006_25m"] is True,
            "Original locked 1.286 million-cell cohort changed")
    require(math.isclose(a["locked_area_ha"],LOCKED*CELLS_HA,abs_tol=1e-8)
            and math.isclose(m["locked_area_ha"],LOCKED*CELLS_HA,abs_tol=1e-8),
            "Original equal-area pixel ha conversion changed")
    require(math.isclose(a["locked_2015_model_product_raw_sum"],
                         m["source_2015_original_biomass_sum_tTS_per_ha_raw"],
                         rel_tol=1e-12,abs_tol=.001),
            "Actual 2015 original anchor mean changed")
    require(math.isclose(a["locked_2018_model_product_raw_sum"],
                         m["source_2018_original_biomass_sum_tTS_per_ha_raw"],
                         rel_tol=1e-12,abs_tol=.001),
            "Actual SGD2 original anchor mean changed")
    require(a["2015_and_2018_biomass_product_components_harmonized"] is False
            and a["same_cell_raw_product_difference_is_observed_biological_growth"] is False,
            "Historical anchor models now incorrectly asserted comparable")
    require(sg["original_SLU_SGD2_BIO_contains_unixday_band"] is False
            and sg["SGD2_BIO_biomass_product_2018_date_is_exact_for_each_pixel"] is False,
            "Source scan-date provenance unexpectedly changed")
    require(nfi["Heureka_new_physical_biomass_V4_authorized"] is False
            and nfi["defensible_plot_age_model_error_estimates_computed"] is False,
            "Field independence status changed, reevaluate formal-quality guard")
    require(m["source_2010_is_NEVER_used_for_model_fit_or_rate_selection"] is True
            and m["source_2010_model_vs_model_can_test_true_biomass_accuracy"] is False
            and m["independent_field_validation_completed"] is False,
            "2010 was promoted to model selection or field truth unexpectedly")

    strict=a["strict_NMD2018_forest_cells"]
    both=a["joint_valid_biomass_product_cells"]
    bm15valid=m["source_age_and_volume_validity_counts"]["valid_2015"]
    bm18valid=m["source_age_and_volume_validity_counts"]["valid_2018"]
    require(strict==m["strict_nmd2018_source_forest_cells"]==1_425_058
            and both==m["both_biomass_source_products_valid_cells"]==1_298_054,
            "Original NMD2018 and both anchor overlap have changed")
    require(bm15valid==both and bm18valid==strict,
            "2015/SGD2 pixel coverage must not be extrapolated")
    require(a["geographic_20km_blocks"] and
            sum(z["cells"] for z in a["geographic_20km_blocks"])==LOCKED,
            "Original block denominators do not add to fixed population")
    quality_blocks=sorted(a["geographic_20km_blocks"],
                          key=lambda z:(z["east_block"],z["north_block"]))
    b1000=[x for x in quality_blocks if x["cells"]>=1000]
    require(len(quality_blocks)==17 and len(b1000)==15,
            "Geographic coverage structure differs from archived source")
    ratios=[100*(x["sum2018"]/x["sum2015"]-1) for x in b1000]
    require(all(math.isfinite(x) for x in ratios)
            and all(x>0 for x in ratios),
            "Real SGD2/2015 block differences must be data-driven")
    for x in quality_blocks:
        require(x["sum2015"]>0 and x["sum2018"]>0
                and math.isclose(x["sum2018"]-x["sum2015"],x["paired_delta"],
                                 rel_tol=1e-10,abs_tol=.02),
                "Original actual same-cell paired block sum inconsistent")

    comparable=m["blockwise_diagnostic_2010"]["2015"][
        "different_2010_model_reference_valid_comparison_cells"]
    require(comparable==m["blockwise_diagnostic_2010"]["2018"][
        "different_2010_model_reference_valid_comparison_cells"]
            and comparable==1_204_333 and comparable<LOCKED,
            "Actual cross-product 2010 coverage changed")
    eligible_2010_missing=LOCKED-comparable
    require(len(m["blocks_20km"])==34 and
            sum(x["same_valid_2010_model_reference_cells"]
                for x in m["blocks_20km"] if x["anchor"]==2015)==comparable,
            "2010 actual source comparison cells across blocks inconsistent")
    for anchor in ANCHORS:
        summary=m["blockwise_diagnostic_2010"][str(anchor)]
        require(summary["eligible_geographical_20km_blocks_min1000cells"]==15,
                "Block threshold count differs from source")
        for model in MODELS:
            metric=summary["model_summary"][model]
            require(math.isfinite(metric["MAE_tTS_ha_against_2010_model_product_not_field"])
                    and math.isfinite(metric["RMSE_tTS_ha_against_2010_model_product_not_field"])
                    and math.isfinite(metric["mean_signed_bias_tTS_ha"]),
                    "A0-A2 valid source-model metrics missing")
            require(metric["diagnostic_screen_5pct_and_60pct_blocks_not_physical"] is False,
                    "Unexpected 2010 diagnostic screen; need scientific reassessment")
        require(summary["model_summary"]["A0_constant"][
            "MAE_tTS_ha_against_2010_model_product_not_field"]<
            min(summary["model_summary"][name][
                "MAE_tTS_ha_against_2010_model_product_not_field"]
                for name in MODELS[1:]),
            "Current A0 better relative to 2010 claim changed")
    require(missing["pilot_cells"]==132_527 and
            missing["cohorts"]["2010_missing"]["cells"]==15_592 and
            missing["cohorts"]["2010_valid"]["cells"]==116_935,
            "Historical systematic selection pilot counts changed")
    require(missing["sampling_is_systematic_not_full_municipality"] is True
            and p["sampling_stride_not_municipal_full_population"] is True,
            "Source pilot must never be treated as representative Lulea forest")
    pilot={"cells":missing["pilot_cells"],
           "missing_2010_cells":missing["cohorts"]["2010_missing"]["cells"],
           "valid_2010_cells":missing["cohorts"]["2010_valid"]["cells"],
           "2010_missing_fraction_of_systematic_sample":missing["2010_missing_cell_fraction"],
           "sample_is_representative_population_estimate":False,
           "differences_in_later_modelled_biomass_when_2010_missing":{}}
    for model_key,product in (("biomass_2015_model","SLU_SKOGSKARTA_2015"),
                              ("biomass_2018_model","SGD2_OMDREV2_BIOMASS")):
        val=missing["cohorts"]["2010_valid"]["features"][model_key]["mean_source_raw"]
        absent=missing["cohorts"]["2010_missing"]["features"][model_key]["mean_source_raw"]
        delta=missing["raw_mean_comparison"][model_key]["missing_minus_valid_raw"]
        require(math.isclose(absent-val,delta,rel_tol=1e-11,abs_tol=1e-8),
                "Pilot group-conditional missingness evidence changed")
        pilot["differences_in_later_modelled_biomass_when_2010_missing"][product]={
            "mean_on_source2010_valid_cells_tTS_ha":val,
            "mean_on_source2010_missing_cells_tTS_ha":absent,
            "missing_minus_valid_tTS_ha_source_diagnostic":delta,
            "not_a_proof_of_missingness_mechanism":True}

    return {
        "original_strict_NMD2018_forest_cells":strict,
        "original_SLU2015_valid_cells_in_strict_NMD2018_forest":bm15valid,
        "original_SGD2_valid_cells_in_strict_NMD2018_forest":bm18valid,
        "2015_missing_from_original_strict_NMD2018_cells":strict-bm15valid,
        "2018_missing_from_original_strict_NMD2018_cells":strict-bm18valid,
        "two_anchor_common_source_valid_cells":both,
        "locked_same_cell_stand_without_registered_2003_2018_harvest":LOCKED,
        "locked_area_ha":LOCKED*CELLS_HA,
        "2010_model_product_reference_valid_on_locked_cells":comparable,
        "2010_model_product_reference_missing_on_locked_cells":eligible_2010_missing,
        "2010_model_product_reference_missing_fraction_of_locked":
            eligible_2010_missing/LOCKED,
        "2010_model_product_ref_is_not_independent_field_validation":True,
        "2010_model_product_vs_source2015_SGD2_reference_may_be_nonignorable_selection":True,
        "source2010_missingness_systematic_pilot_not_generalizable":pilot,
        "2015_vs_SGD2_same_locked_source_product_levels":{
            "mean_2015_tTS_ha":a["locked_2015_model_product_raw_mean"],
            "mean_SGD2_tTS_ha":a["locked_2018_model_product_raw_mean"],
            "SGD2_minus_2015_source_product_mean_tTS_ha":
                a["same_cells_2018_minus_2015_raw_product_mean_not_growth"],
            "SGD2_div_2015_minus_1_source_product_percent":
                100*(a["locked_2018_model_product_raw_sum"]/
                     a["locked_2015_model_product_raw_sum"]-1),
            "20km_blocks_total":len(quality_blocks),
            "20km_blocks_min1000cells":len(b1000),
            "20km_blocks_min1000_with_SGD2_higher_than_2015":
                sum(x["sum2018"]>x["sum2015"] for x in b1000),
            "min_block_level_product_difference_percent_min1000":min(ratios),
            "median_block_level_product_difference_percent_min1000":statistics.median(ratios),
            "max_block_level_product_difference_percent_min1000":max(ratios),
            "this_difference_cannot_be_labelled_2015_2018_observed_growth":True,
            "different_model_production_and_component_equivalence_not_confirmed":True
        }
    }


def model_consistency(source):
    m=source["a0a2_model_339"]
    summary={}
    for anchor in ANCHORS:
        data=m["blockwise_diagnostic_2010"][str(anchor)]
        n=data["different_2010_model_reference_valid_comparison_cells"]
        matched_blocks=[z for z in m["blocks_20km"]
                        if z["anchor"]==anchor and z["at_least_1000_comparable_cells"]]
        require(len(matched_blocks)==15,"2010 actual holdout blocks changed")
        metrics={}
        for model in MODELS:
            item=data["model_summary"][model]
            better=sum(row["model_metrics"][model][
                "mae_against_different_2010_model_tTS_ha"]<
                row["model_metrics"]["A0_constant"][
                    "mae_against_different_2010_model_tTS_ha"]
                for row in matched_blocks) if model!="A0_constant" else None
            if model!="A0_constant":
                require(better==item["blocks_with_better_MAE_than_A0"],
                        "Actual blockwise A0-vs-A1/A2 signs disagree")
            metrics[model]={
                "2010_cross_product_MAE_tTS_ha_not_true_error":
                    item["MAE_tTS_ha_against_2010_model_product_not_field"],
                "2010_cross_product_RMSE_tTS_ha_not_true_error":
                    item["RMSE_tTS_ha_against_2010_model_product_not_field"],
                "2010_cross_product_signed_bias_tTS_ha_not_field_bias":
                    item["mean_signed_bias_tTS_ha"],
                "relative_MAE_change_against_A0_in_2010_reference_percent":
                    (item["MAE_tTS_ha_against_2010_model_product_not_field"]/
                     data["model_summary"]["A0_constant"][
                         "MAE_tTS_ha_against_2010_model_product_not_field"]-1)*100,
                "20km_blocks_min1000_where_MAE_better_than_A0":better,
                "2010_MAE_screen_is_physical_accuracy_metric":False}
        summary[str(anchor)]={
            "fixed_common_2010_reference_cells":n,
            "2010_reference_geographic_20km_blocks_min1000":15,
            "2010_model_reference_lowest_MAE_code":"A0_constant",
            "2010_model_reference_winner_must_not_select_physical_model":True,
            "model_diagnostics":metrics}
    cross=[]
    for year in (2003,2010,2015):
        d15=next(z for z in m["annual"] if z["anchor"]==2015 and z["year"]==year)
        d18=next(z for z in m["annual"] if z["anchor"]==2018 and z["year"]==year)
        for model in MODELS:
            a=d15["models"][model]["central"]["scenario_tTS_assumed_source_biomass"]
            b=d18["models"][model]["central"]["scenario_tTS_assumed_source_biomass"]
            require(a>0 and b>0,"Actual source anchor model sums changed")
            cross.append({
                "target_year":year,"model":model,
                "2015_anchor_assumed_historical_tTS":a,
                "SGD2_anchor_assumed_historical_tTS":b,
                "relative_different_anchor_path_percent":100*(b/a-1),
                "not_independent_validation_or_observed_historical_change":True})
    return {"by_anchor_2010_cross_product_diagnostic":summary,
            "same_nominal_year_but_different_anchor_paths":cross,
            "same_nominal_year_anchor_path_disagreement_includes_source_and_assumption_differences":True,
            "lower_2010_MAE_cannot_rank_true_field_accuracy":True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--output",type=Path,required=True)
    arg=parser.parse_args()
    base=arg.root.resolve()
    data,provenance=load_sources(base)
    qa=quality_audit(data)
    cons=model_consistency(data)
    products=source_products()
    require(len(products)==3 and all(
        p["local_independently_field_validated_rmse_tTS_ha"] is None
        and p["local_independently_field_validated_bias_tTS_ha"] is None
        and p["exact_component_equivalence_with_both_new_products_confirmed"] is False
        for p in products),"No calibrated product error or invented weights allowed")
    report={
        "status":STATUS,
        "analysis_crs":"EPSG:3006",
        "raster_working_cell_m":25,
        "based_only_on_source_verified_public_original_numeric_records":True,
        "no_additional_raster_reprojection_claimed_in_this_aggregate_only_audit":True,
        "raster_full_warp_verified_in_source339":True,
        "source_input_provenance":provenance,
        "source_product_quality_evidence":products,
        "source_validity_and_cross_product_disagreement":qa,
        "a0a2_reference_dependence_diagnostics":cons,
        "assumed_source_quality_weights":None,
        "numeric_product_accuracy_weights_empirically_validated":False,
        "independent_spatial_field_validation_accuracy_available":False,
        "model_A0_selected_as_historically_most_accurate":False,
        "model_A1_A2_rejected_as_biologically_inaccurate":False,
        "selected_historical_growth_model":None,
        "selection_decision":"NO_PHYSICAL_MODEL_SELECTED_2010_IS_MODELED_CROSS_GENERATION_REFERENCE_WITH_NONRANDOM_PILOT_MISSINGNESS_AND_NO_INDEPENDENT_FIELD_TRUTH",
        "2010_reference_can_be_sole_model_selection_criterion":False,
        "cross_product_differences_can_be_corrected_as_biological_growth":False,
        "future_validation_requires":[
            "Independent dated plot or stand biomass references with original above-stump component definitions",
            "Explicit SLU2010/SLU2015 training overlap and comparable local per-product bias/variance",
            "Exact SGD2 product-producer component and acquisition-time lineage",
            "Coverage- and structure-stratified original-raster comparisons on identical real cells",
            "Spatially held-out field or genuinely independent reference: no selected model from raster-to-raster alone"
        ],
        "V2_V3_changed":False,
        "new_physical_V4_authorized":False,
        "source_status_is_not_a_ordinal_quality_ranking":True,
        "decision":"Preserve source-specific known facts, measured coverage and within-product model-to-model comparisons. A0 remains reference; A1/A2 remain unvalidated alternatives. No ranking by arbitrary source quality weights, no V4 and no calibrated confidence interval."
    }
    arg.output.parent.mkdir(exist_ok=True,parents=True)
    arg.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,
                                     allow_nan=False)+"\n",encoding="utf-8")
    print("PR341_REAL_SOURCE_ROBUSTNESS_NO_MODEL_SELECTION",json.dumps({
        "locked":LOCKED,
        "2010_valid":qa["2010_model_product_reference_valid_on_locked_cells"],
        "2010_missing":qa["2010_model_product_reference_missing_on_locked_cells"],
        "pilot_missing_fraction":qa["source2010_missingness_systematic_pilot_not_generalizable"]["2010_missing_fraction_of_systematic_sample"],
        "source_difference_percent":qa["2015_vs_SGD2_same_locked_source_product_levels"]["SGD2_div_2015_minus_1_source_product_percent"],
        "selected_physical_model":None,
        "source_quality_weights":None
    },ensure_ascii=False))


if __name__=="__main__":
    main()
