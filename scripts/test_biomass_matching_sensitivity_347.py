#!/usr/bin/env python3
"""PR347: arithmetic/coverage/regression QA against *published* real PR346.

Synthetic miniatures are used only in preflight tests, NEVER as results.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from audit_biomass_matching_sensitivity_347 import (
    STATUS,THRESHOLDS,TOTAL,evaluate,run,
)


def preflight():
    raw={s:[100,100*(s+2)] for s in range(4)}
    # Two synthetic strata, common support at threshold 10 only.
    groups={(0,0,0):{s:(40,float(s+1)) for s in range(4)},
            (1,0,0):{s:(15,float(s+2)) for s in range(4)}}
    t10=evaluate(groups,raw,10)
    t30=evaluate(groups,raw,30)
    t50=evaluate(groups,raw,50)
    assert t10["matched_cells"]==220 and t10["matched_strata"]==2
    assert t30["matched_cells"]==160 and t30["matched_strata"]==1
    assert not t50["estimable"]
    assert t10["species"][0]["unadjusted_common_support_tTS_ha"]==1+15/55
    assert math.isclose(t10["species"][0]["standardized_common_support_tTS_ha"],1+15/55)
    assert evaluate(groups,raw,10,excluded_block=0)["matched_cells"]==60
    assert evaluate(groups,raw,30,excluded_block=0)["estimable"] is False
    print("PASS_ONLY_SYNTHETIC_347_THRESHOLD_AND_COMMON_WEIGHT_TEST")


def verify(report,pr346,pr345):
    assert report["status"]==STATUS
    assert report["source_status"]==pr346["status"]
    assert report["source_345_status"]==pr345["status"]
    assert report["original_raster_grid_crs"]=="EPSG:3006"
    assert report["original_raster_grid_cell_size_m"]==25
    assert report["original_20km_blocks"]==17
    assert report["locked_population_cells"]==TOTAL
    assert report["source_full_joint_strata"]==1284
    assert report["thresholds"]==list(THRESHOLDS)
    for k in ("input_is_verified_real_pixel_aggregate_not_new_raster_run",
              "all_four_species_required_in_each_stratum",
              "standardization_uses_identical_pooled_stratum_weights",
              "unknown_species_excluded_only_from_matching_not_total",
              "selection_and_standardization_are_descriptive_not_causal",
              "LOBO_range_is_not_confidence_interval"):
        assert report[k] is True,k
    for k in ("original_2010_age_is_field_age",
              "original_HGV_raw_values_proven_metres",
              "field_error_accuracy_estimated","true_growth_inferred",
              "A0_A1_A2_physical_ranking_authorized","V4_authorized",
              "V2_V3_changed"):
        assert report[k] is False,k
    assert report["decision"]=="NO_FIELD_VALIDATION_NO_CAUSAL_SOURCE_CORRECTION_NO_V4"
    source_groups=pr346["matching_source"]["joint_full_cells"]
    assert len(source_groups)==1284
    assert sum(x["metric"]["n"] for x in source_groups)==TOTAL
    values=report["sensitivity"]
    assert [v["threshold"] for v in values]==list(THRESHOLDS)
    assert len(values)==4
    for i,group in enumerate(values):
        assert group["estimable"] is True
        assert group["matched_cells"]<=TOTAL
        assert math.isclose(group["matched_fraction_full"],
                            group["matched_cells"]/TOTAL,abs_tol=1e-12)
        assert group["matched_20km_blocks"]<=17
        assert len(group["species"])==4
        assert len(group["contrasts_to_pine"])==3
        assert all(g["common_support_species_cells"]>=group["threshold"]*group["matched_strata"]
                   for g in group["species"])
        assert sum(g["common_support_species_cells"] for g in group["species"])==group["matched_cells"]
        for s in group["species"]:
            assert math.isclose(
                s["unadjusted_full_tTS_ha"]
                +s["selection_contrast_common_minus_full_tTS_ha"]
                +s["standardization_contrast_standardized_minus_common_raw_tTS_ha"],
                s["standardized_common_support_tTS_ha"],abs_tol=1e-9)
        if i:
            assert group["matched_cells"]<=values[i-1]["matched_cells"]
            assert group["matched_strata"]<=values[i-1]["matched_strata"]
        loo=group["leave_one_20km_block_out"]
        assert loo["evaluated_blocks"]==17
        assert loo["estimable_exclusions"]==len(loo["results"])
        assert loo["range_is_statistical_confidence_interval"] is False
        for b in loo["results"]:
            assert b["matched_cells"]<=group["matched_cells"]
            assert b["matched_strata"]<=group["matched_strata"]
            assert math.isclose(b["blandad_minus_tall_tTS_ha"],
                                b["standardized_tTS_ha_by_species"][3]
                                -b["standardized_tTS_ha_by_species"][0],
                                abs_tol=1e-9)
    old=pr346["matched_species"]
    at30=values[1]
    assert old["eligible_matched_strata"]==at30["matched_strata"]==32
    assert old["eligible_source_cells"]==at30["matched_cells"]==541413
    for new,oldsp in zip(at30["species"],old["species_standardized"]):
        assert new["common_support_species_cells"]==oldsp["cells_of_species_within_common_support"]
        assert math.isclose(new["standardized_common_support_tTS_ha"],
                            oldsp["standardized_mean_product_delta_tTS_ha"],abs_tol=1e-8)
    # Strictly derived counts and values from PR346's published real metadata,
    # never from a synthetic example or hard-coded alternative dataset.
    exact=run(pr346,pr345)
    assert exact==report,"Published sensitivity is not reproducible from current PR346"
    print("PASS_347_REAL_AGGREGATE_RECOMPUTE_AND_ALL_COHORT_GATES")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--preflight",action="store_true")
    p.add_argument("--report",type=Path)
    p.add_argument("--prior346",type=Path,default=Path("docs/data/matched_biomass_species_height_346.json"))
    p.add_argument("--prior345",type=Path,default=Path("docs/data/paired_biomass_species_height_345.json"))
    args=p.parse_args()
    preflight()
    if not args.preflight:
        assert args.report is not None
        verify(json.loads(args.report.read_text(encoding="utf-8")),
               json.loads(args.prior346.read_text(encoding="utf-8")),
               json.loads(args.prior345.read_text(encoding="utf-8")))
