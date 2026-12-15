#!/usr/bin/env python3
"""PR339 exact source and numeric mass/CRS/LOBO/verifierad-evidens QA."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from audit_biomass_age_sis_a0_a2_339 import (
    ANCHORS,MODELS,SCENARIOS,STATUS,AGE_CODES,AGE_STRATA,synthetic_unit_test)

OFFICIAL_STATUS="PINNED_OFFICIAL_SLU_PXWEB_NORRBOTTEN_AGE_VOLUME_INCREMENT_339_SHAPE_REFERENCE_NOT_BIOMASS"
OFFICIAL_SOURCE_STATUS="VERIFIED_LIVE_SLU_PXWEB_NORRBOTTEN_COUNTY_AGE_VOLUME_INCREMENT_VS_PR318_BIOMASS_319_NOT_GROWTH"
SOURCE_SHA="4c1ad6008ec5bf1d36310486416d222a118c5fe8fc54f95bebfb7c58ff760575"


def pinned_ref():
    p=Path("docs/data/biomass_official_norrbotten_age_increment_339.json")
    x=json.loads(p.read_text(encoding="utf-8"))
    assert x["status"]==OFFICIAL_STATUS
    assert x["original_json_sha256"]==SOURCE_SHA
    assert x["unit"]=="m3sk/ha/year"
    assert x["age_class_order"]==list(AGE_CODES)
    assert x["mean_2010_is_rolling_nine_years_2006_2014"] is True
    assert x["true_stock_biomass_observed"] is False
    return x


def test_source319(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE_SHA, "Original SLU PxWeb artifact changed"
    source=json.loads(raw)
    assert source["status"]==OFFICIAL_SOURCE_STATUS
    assert source["source"]["unit"]=="m3sk/ha/year"
    assert source["source"]["increment_of_felled_trees_included"] is True
    assert source["Norrbotten_local_to_Lulea_transfer_verified"] is False
    ref=pinned_ref()
    for year in (2010,2015,2018):
        found=[row for row in source["selected_profiles"]
            if row["average_growth_year"]==year and
            row["geography"]=="norrbotten" and row["protection"]=="excl"]
        assert len(found)==1
        z=found[0]; p=ref["profiles"][str(year)]
        assert p["growth_year_start"]==z["growth_year_start"]
        assert p["growth_year_end"]==z["growth_year_end"]
        assert z["is_annual_one_year_growth"] is False
        for key in (*AGE_CODES,"all"):
            assert p[key]==z["age_values_m3sk_ha_year"][key]
    print("PASS_REAL_PR319_OFFICIAL_AGE_INCREMENT_EXACT_PROVENANCE_339")


def test_actual_result(path):
    d=json.loads(Path(path).read_text(encoding="utf-8"))
    assert d["status"]==STATUS
    assert d["analysis_crs"]=="EPSG:3006" and d["cell_size_m"]==25
    assert d["locked_same_cell_population"]==1286044
    assert d["strict_nmd2018_source_forest_cells"]==1425058
    assert d["both_biomass_source_products_valid_cells"]>=1286044
    assert math.isclose(d["locked_area_ha"],80377.75,abs_tol=1e-9)
    assert d["all_source_rasters_correctly_warped_entire_grid_to_epsg3006_25m"] is True
    assert d["each_20km_block_left_out_of_age_shape_source_only_normalization"] is True
    assert d["source_2010_biomass_never_calibrates_any_model_parameter"] is True
    for key in ("official_age_volume_increment_is_NET_biomass_growth",
                "age_volume_proxy_model_is_independent_field_growth",
                "annual_net_rate_source_is_empirical_growth",
                "source_2010_model_vs_model_can_test_true_biomass_accuracy",
                "historical_forest_mask_2003_independently_validated",
                "independent_field_validation_completed",
                "confidence_intervals_statistically_calibrated",
                "physical_historical_growth_V4_authorized",
                "V2_V3_changed"):
        assert d[key] is False,key
    assert d["original_biomass_anchors_not_harmonized"] is True
    assert d["source_2010_is_NEVER_used_for_model_fit_or_rate_selection"] is True
    assert len(d["annual"])==29
    assert d["age_groups_2010_are_remote_sensing_model_proxies_not_field_stand_ages"] is True
    assert d["age_groups_modelled_source_2010"]==list(AGE_STRATA)
    assert len(d["annual_by_2010_modelled_age_group"])==29*len(AGE_STRATA)
    assert math.isclose(d["base_assumed_annual_relative_rate_by_scenario"]["central"],
                        .013,abs_tol=1e-12)
    assert d["age_shape_factor_limits"]==[.5,2.]
    assert d["site_sensitivity_factor_limits"]==[.8,1.2]
    ages=d["source_age_and_volume_validity_counts"]
    for anchor in ANCHORS:
        assert ages[f"eligible_A1_{anchor}"]>=0.65*1286044
    # All real data cell and annual mass checks; do not infer confident limits.
    for anchor in ANCHORS:
        rows=[r for r in d["annual"] if r["anchor"]==anchor]
        assert [r["year"] for r in rows]==list(range(2003,anchor+1))
        baseline=rows[-1]["source_anchor_mass_tTS_from_raw_model_product"]
        assert baseline>0
        for row in rows:
            group_rows=[x for x in d["annual_by_2010_modelled_age_group"]
                        if x["anchor"]==anchor and x["year"]==row["year"]]
            assert len(group_rows)==len(AGE_STRATA)
            assert {x["model_age2010_group"] for x in group_rows}==set(AGE_STRATA)
            assert sum(x["same_locked_original_group_cells"] for x in group_rows)==1286044
            for m in MODELS:
                for s in SCENARIOS:
                    full=row["models"][m][s]["scenario_tTS_assumed_source_biomass"]
                    grouped=sum(x["models"][m][s]["scenario_tTS_assumed_source_biomass"]
                                for x in group_rows)
                    assert math.isclose(full,grouped,abs_tol=.2,rel_tol=1e-10)
            assert row["locked_same_source_cells"]==1286044
            assert math.isclose(row["source_anchor_mass_tTS_from_raw_model_product"],
                                baseline,abs_tol=.001)
            for model in MODELS:
                sm=row["models"][model]
                assert set(sm)==set(SCENARIOS)
                lo=sm["low"]["scenario_tTS_assumed_source_biomass"]
                mid=sm["central"]["scenario_tTS_assumed_source_biomass"]
                hi=sm["high"]["scenario_tTS_assumed_source_biomass"]
                assert all(math.isfinite(x) and x>=0 for x in (lo,mid,hi))
                assert hi<=mid+1e-3 and mid<=lo+1e-3,(anchor,row["year"],model)
                if row["year"]==anchor:
                    for sc in SCENARIOS:
                        assert abs(sm[sc]["index_to_own_anchor_100"]-100)<1e-7
        metrics=d["blockwise_diagnostic_2010"][str(anchor)] \
            if str(anchor) in d["blockwise_diagnostic_2010"] \
            else d["blockwise_diagnostic_2010"][anchor]
        assert metrics["different_2010_model_reference_valid_comparison_cells"]>=100000
        assert metrics["eligible_geographical_20km_blocks_min1000cells"]>=10
        assert set(metrics["model_summary"])==set(MODELS)
        n=metrics["different_2010_model_reference_valid_comparison_cells"]
        bs=[x for x in d["blocks_20km"] if x["anchor"]==anchor]
        assert sum(x["same_valid_2010_model_reference_cells"] for x in bs)==n
        for row in bs:
            assert set(row["model_metrics"])==set(MODELS)
            for m in MODELS:
                x=row["model_metrics"][m]
                assert x["mae_against_different_2010_model_tTS_ha"]>=0
                assert x["rmse_against_different_2010_model_tTS_ha"]>=0
    # There are 29 published anchor-year biomass stocks (13 + 16), but
    # only 27 annual BACKWARD growth transitions (12 + 15). The two
    # anchor years have index 100 and need no age-shape normalization.
    normalizers=d["age_shape_normalizations_by_anchor_and_year_NOT_calibrated_with_2010"]
    expected={(anchor,year) for anchor in ANCHORS for year in range(2003,anchor)}
    actual={(row["anchor"],row["year"]) for row in normalizers}
    assert len(normalizers)==len(expected)==27
    assert actual==expected, "Duplicate or missing year-specific anchor normalizer"
    for x in normalizers:
        assert 0<x["biomass_weighted_age_volume_increment_over_source_volume"]<0.3
    hr=d["registered_harvest_separate_reference"]
    assert hr["status"]=="VERSIONED_HARVEST_SENSITIVITY_V0_V1_V2_293_NOT_VALIDATED_TOTAL_BIOMASS"
    assert hr["cohort_is_NOT_identical_to_fixed_1286044_A0_A2"] is True
    assert hr["A0_A2_annual_and_V2_harvest_mass_CAN_BE_ADDED"] is False
    assert hr["harvest_imputation_is_independently_field_validated"] is False
    assert len(hr["annual"])==29
    for row in hr["annual"]:
        assert row["later_registered_harvest_cells"]>=0
        assert row["source_missing_biomass_cell_count_not_imputed"]>=0
        for sc in SCENARIOS:
            x=row["scenarios"][sc]
            assert x["imputed_cut_cells_component_tTS_not_observed"]>=0
            assert x["not_directly_comparable_to_fixed_A0_A2_population"] is True
    print("PASS_REAL_1286044_CELL_2ANCHOR_A0_A1_A2_AGE_SIS_29Y_20KM_NO_PHYSICAL_GROWTH_339")
    for anchor in ANCHORS:
        m=d["blockwise_diagnostic_2010"].get(str(anchor),
             d["blockwise_diagnostic_2010"].get(anchor))
        print("SOURCE2010_MODEL_VS_MODEL_DIAGNOSTIC",anchor,
              {k:round(v["MAE_tTS_ha_against_2010_model_product_not_field"],3)
               for k,v in m["model_summary"].items()})


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--preflight",action="store_true")
    p.add_argument("--source319",type=Path)
    p.add_argument("--model",type=Path)
    x=p.parse_args()
    if x.preflight:
        synthetic_unit_test()
        pinned_ref()
    elif x.source319:
        test_source319(x.source319)
    elif x.model:
        test_actual_result(x.model)
    else:
        p.error("Supply --preflight, --source319 or --model")
