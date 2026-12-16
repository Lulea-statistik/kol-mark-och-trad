#!/usr/bin/env python3
"""PR346: identity/mass-closure and no causal or field truth tests."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
import numpy as np
from audit_biomass_matched_species_height_346 import (
    STATUS,LOCKED,encode,decode,standardize,corr_result,
)

def preflight():
    keys=encode(np.array([39_364,40_365,39_364]),np.array([0,4,2]),
                np.array([3,5,0]),np.array([1,4,3]))
    assert [decode(code) for code in keys]==[
        (39364,0,3,1),(40365,4,5,4),(39364,2,0,3)]
    def mk(n,delta):
        return [n,80*n,(80+delta)*n,delta*n,abs(delta)*n,delta*delta*n,n if delta>0 else 0,n if delta<0 else 0]
    group={}
    for sp in range(4):
        group[int(encode(39364,1,2,sp))]=mk(40,2+sp)
        group[int(encode(39364,2,2,sp))]=mk(70,3+sp)
    extra=standardize(group)
    assert extra["eligible_matched_strata"]==2
    assert extra["eligible_source_cells"]==440
    assert all(abs(v["standardized_mean_product_delta_tTS_ha"]-(2+v["species_code"]+70/110))<1e-8
               for v in extra["species_standardized"])
    assert corr_result([3,6,6,14,14,14])==1
    print("PASS_ONLY_SYNTHETIC_346_MATCHING_AND_CORRELATION_PREFLIGHT")


def verify(doc):
    assert doc["status"]==STATUS
    assert doc["analysis_crs"]=="EPSG:3006" and doc["cell_size_m"]==25
    assert doc["locked_population_cells"]==LOCKED
    for field in ("source_pairing_mass_conserved",
                  "all_original_rasters_fully_reprojected_to_actual_working_grid",
                  "species_model_not_field_ground_truth",
                  "age2010_model_not_field_ground_truth",
                  "height_raw_to_metres_not_independently_verified",
                  "no_independent_field_accuracy_estimated"):
        assert doc[field] is True,field
    for field in ("same_HGV_raw_scale_across_producers_verified",
                  "correlation_is_causal_attribution","V4_authorized","V2_V3_changed"):
        assert doc[field] is False,field
    parent345=json.loads(Path("docs/data/paired_biomass_species_height_345.json").read_text())
    parent344=json.loads(Path("docs/data/paired_biomass_product_strata_344.json").read_text())
    for baseline in (parent344["overall"],parent345["overall"]):
        for f in ("n","mean_SLU2015_tTS_ha","mean_SGD2_tTS_ha",
                  "mean_absolute_product_difference_tTS_ha_not_field_MAE",
                  "root_mean_square_product_difference_tTS_ha_not_field_RMSE"):
            assert math.isclose(doc["overall"][f],baseline[f],rel_tol=1e-10,abs_tol=1e-8),f
    rows=doc["matching_source"]["joint_full_cells"]
    assert rows and sum(r["metric"]["n"] for r in rows)==LOCKED
    assert len(rows)==doc["matching_source"]["total_classes"]
    assert doc["matching_source"]["all_unknown_labels_retained_in_full_source_totals"]
    for field in ("mean_SLU2015_tTS_ha","mean_SGD2_tTS_ha"):
        assert math.isclose(
          sum(r["metric"][field]*r["metric"]["n"] for r in rows),
          doc["overall"][field]*LOCKED,rel_tol=1e-9,abs_tol=.2),field
    assert sum(r["metric"]["n"] for r in doc["height_pair_raw_classes"])==LOCKED
    assert sum(r["metric"]["n"] for r in doc["unadjusted_species"])==LOCKED
    common=doc["matched_species"]
    assert common["eligible_source_cells"]<=LOCKED
    assert common["fraction_of_locked_cells_eligible"]<=1 if not common["comparison_not_estimated"] else True
    assert all(x["identical_stratum_weights_for_all_species"] for x in common["species_standardized"])
    assert common["comparison_not_estimated"] or len(common["species_standardized"])==4
    assoc=doc["conditional_height_raw_difference_association"]
    assert 0<assoc["n_valid_both_raw_HGV"]<=LOCKED
    assert assoc["not_a_slope_in_physical_metres"] and assoc["not_a_causal_fraction_explained"]
    if assoc["pearson_r_between_raw_SGD2_minus_SLU_HGV_and_biomass_product_difference"] is not None:
        assert abs(assoc["pearson_r_between_raw_SGD2_minus_SLU_HGV_and_biomass_product_difference"])<=1
    assert doc["decision"]=="NO_MATCHED_CAUSAL_EFFECT_NO_FIELD_RMSE_NO_QUALITY_WEIGHT_NO_V4"
    print("PASS_REAL_MATCHED_SPECIES_HEIGHT_346_VERIFIED",common["eligible_source_cells"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--preflight",action="store_true")
    p.add_argument("--report",type=Path)
    opt=p.parse_args()
    preflight()
    if not opt.preflight:
        assert opt.report is not None
        verify(json.loads(opt.report.read_text()))
