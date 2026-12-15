#!/usr/bin/env python3
"""PR341 QA of published source robustness: no fabricated source accuracy."""
import argparse
import json
import math
from pathlib import Path
from audit_biomass_source_robustness_341 import STATUS,LOCKED,MODELS,ANCHORS

def verify(p):
    d=json.loads(Path(p).read_text(encoding="utf-8"))
    assert d["status"]==STATUS
    assert d["analysis_crs"]=="EPSG:3006" and d["raster_working_cell_m"]==25
    assert d["based_only_on_source_verified_public_original_numeric_records"] is True
    assert d["no_additional_raster_reprojection_claimed_in_this_aggregate_only_audit"] is True
    assert d["raster_full_warp_verified_in_source339"] is True
    assert len(d["source_input_provenance"])==6
    for v in d["source_input_provenance"].values():
        assert len(v["actual_repository_file_sha256"])==64
        assert v["repository_path"].startswith("docs/data/")
    pds=d["source_product_quality_evidence"]
    assert len(pds)==3 and {p["id"] for p in pds}=={
        "SLU_SKOGSKARTA_2010","SLU_SKOGSKARTA_2015",
        "SGD2_OMDREV2_BIOMASS"}
    for x in pds:
        assert x["local_independently_field_validated_rmse_tTS_ha"] is None
        assert x["local_independently_field_validated_bias_tTS_ha"] is None
        assert x["exact_component_equivalence_with_both_new_products_confirmed"] is False
        assert x["exact_image_acquisition_dates_per_pixel_confirmed"] is False
        assert x["original_crs"] in ("EPSG:3021","EPSG:3006")
        assert x["native_cell_m"] in (10,12.5,25)
        assert len(x["known_quality_concerns"])>=3
    a=d["source_validity_and_cross_product_disagreement"]
    assert a["original_strict_NMD2018_forest_cells"]==1425058
    assert a["original_SLU2015_valid_cells_in_strict_NMD2018_forest"]==1298054
    assert a["original_SGD2_valid_cells_in_strict_NMD2018_forest"]==1425058
    assert a["2015_missing_from_original_strict_NMD2018_cells"]==127004
    assert a["two_anchor_common_source_valid_cells"]==1298054
    assert a["locked_same_cell_stand_without_registered_2003_2018_harvest"]==LOCKED
    assert math.isclose(a["locked_area_ha"],80377.75,abs_tol=1e-10)
    assert a["2010_model_product_reference_valid_on_locked_cells"]==1204333
    assert a["2010_model_product_reference_missing_on_locked_cells"]==81711
    assert math.isclose(a["2010_model_product_reference_missing_fraction_of_locked"],
                        81711/LOCKED,abs_tol=1e-12)
    sample=a["source2010_missingness_systematic_pilot_not_generalizable"]
    assert sample["cells"]==132527 and sample["missing_2010_cells"]==15592
    assert sample["valid_2010_cells"]==116935
    assert sample["sample_is_representative_population_estimate"] is False
    assert math.isclose(sample["2010_missing_fraction_of_systematic_sample"],
                        15592/132527,rel_tol=1e-10)
    assert all(v["missing_minus_valid_tTS_ha_source_diagnostic"]<0
               for v in sample["differences_in_later_modelled_biomass_when_2010_missing"].values())
    cross=a["2015_vs_SGD2_same_locked_source_product_levels"]
    assert math.isclose(cross["mean_2015_tTS_ha"],92.0598200113395,rel_tol=1e-10)
    assert math.isclose(cross["mean_SGD2_tTS_ha"],100.09222896670319,rel_tol=1e-10)
    assert math.isclose(cross["SGD2_minus_2015_source_product_mean_tTS_ha"],8.032408955363666,rel_tol=1e-10)
    assert cross["20km_blocks_total"]==17
    assert cross["20km_blocks_min1000cells"]==15
    assert cross["20km_blocks_min1000_with_SGD2_higher_than_2015"]==15
    assert cross["this_difference_cannot_be_labelled_2015_2018_observed_growth"] is True
    assert cross["different_model_production_and_component_equivalence_not_confirmed"] is True
    compare=d["a0a2_reference_dependence_diagnostics"]
    for anchor in ANCHORS:
        x=compare["by_anchor_2010_cross_product_diagnostic"][str(anchor)]
        assert x["fixed_common_2010_reference_cells"]==1204333
        assert x["2010_reference_geographic_20km_blocks_min1000"]==15
        assert x["2010_model_reference_lowest_MAE_code"]=="A0_constant"
        assert x["2010_model_reference_winner_must_not_select_physical_model"] is True
        assert set(x["model_diagnostics"])==set(MODELS)
        ref=x["model_diagnostics"]["A0_constant"]["2010_cross_product_MAE_tTS_ha_not_true_error"]
        for model in MODELS:
            metric=x["model_diagnostics"][model]
            assert metric["2010_cross_product_MAE_tTS_ha_not_true_error"]>=ref-1e-9
            assert metric["2010_MAE_screen_is_physical_accuracy_metric"] is False
            if model!="A0_constant":
                assert metric["20km_blocks_min1000_where_MAE_better_than_A0"]==0
    assert len(compare["same_nominal_year_but_different_anchor_paths"])==12
    assert compare["same_nominal_year_anchor_path_disagreement_includes_source_and_assumption_differences"] is True
    assert d["assumed_source_quality_weights"] is None
    assert d["numeric_product_accuracy_weights_empirically_validated"] is False
    assert d["independent_spatial_field_validation_accuracy_available"] is False
    assert d["model_A0_selected_as_historically_most_accurate"] is False
    assert d["model_A1_A2_rejected_as_biologically_inaccurate"] is False
    assert d["selected_historical_growth_model"] is None
    assert d["2010_reference_can_be_sole_model_selection_criterion"] is False
    assert d["cross_product_differences_can_be_corrected_as_biological_growth"] is False
    assert d["V2_V3_changed"] is False
    assert d["new_physical_V4_authorized"] is False
    assert d["source_status_is_not_a_ordinal_quality_ranking"] is True
    print("PASS_REAL_SOURCE_2010_2015_SGD2_QUALITY_BIAS_COVERAGE_NOT_FIELD_PROOF_341")
    print("SOURCE2010_MODEL_VALID_CELLS",a["2010_model_product_reference_valid_on_locked_cells"])
    print("PRODUCT_GENERATION_DIFFERENCE",cross["SGD2_div_2015_minus_1_source_product_percent"])
    print("NO_SELECTED_MODEL",d["selected_historical_growth_model"])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",required=True,type=Path)
    verify(p.parse_args().report)
