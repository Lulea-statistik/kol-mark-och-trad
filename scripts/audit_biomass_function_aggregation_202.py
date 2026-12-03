#!/usr/bin/env python3
"""A gated, synthetic ONLY Marklund (1988) stem-biomass demonstration.

Purpose: expose the nonlinear aggregation error when attempting to turn a
modelled raster mean diameter into tonnes/ha. No observed Lulea tree counts,
no tree-list reconstruction, no historical biomass. This is one stem-with-bark
function ONLY, NOT whole above-stump biomass, no roots, no foliage, no growth.
Formula: Marklund T1 pine stem with bark as cited in SLU/Swedish forestry
literature (see docs/rekonstruktion-biomassafunktioner-202.md).
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

COEFFICIENTS={"intercept":-2.3388,"slope":11.3264,"dbh_denominator_cm":13.0}
def marklund_1988_t1_stem_with_bark_kg(dbh_cm:float)->float:
    """Pine individual-tree stem including bark, kg dry mass (not whole tree)."""
    dbh=float(dbh_cm)
    if not math.isfinite(dbh) or dbh<=0:
        raise ValueError("A valid single-tree DBH (cm) is required")
    x=COEFFICIENTS["intercept"]+COEFFICIENTS["slope"]*dbh/(dbh+COEFFICIENTS["dbh_denominator_cm"])
    return math.exp(x)

def audit_synthetic():
    # Synthetic individual trees (not field or raster measurements from Lulea).
    trees=[10.0,30.0]
    m=sum(trees)/len(trees)
    actual_sum=sum(marklund_1988_t1_stem_with_bark_kg(d) for d in trees)
    mean_based=len(trees)*marklund_1988_t1_stem_with_bark_kg(m)
    if math.isclose(actual_sum,mean_based,rel_tol=1e-4):
        raise AssertionError("Synthetic example no longer demonstrates nonlinear aggregation bias")
    equal=[20.,20.]
    equal_total=sum(marklund_1988_t1_stem_with_bark_kg(d) for d in equal)
    assert math.isclose(len(equal)*marklund_1988_t1_stem_with_bark_kg(m),equal_total)
    # Both samples have equal stem count and arithmetic mean DBH; different
    # per-tree dry mass. Pixels normally lack even the stem count.
    return {
     "status":"SYNTHETIC_TREE_LEVEL_MARKLUND_T1_NONLINEARITY_NOT_FOREST_ESTIMATE",
     "formula":"exp(-2.3388 + 11.3264*DBHcm/(DBHcm+13))",
     "source":"Marklund 1988, T1 Pinus sylvestris stem incl. bark; not whole tree",
     "input_dbh_unit":"cm","output_component":"stem_with_bark_only",
     "output_unit":"kg_dry_matter_per_individual_tree",
     "example_not_a_Lulea_observation":True,
     "synthetic_tree_sets":{
         "two_different_sizes":{"dbh_cm":trees,"mean_dbh_cm":m,
             "sum_individual_t1_kg":actual_sum},
         "two_equal_sizes":{"dbh_cm":equal,"mean_dbh_cm":m,
             "sum_individual_t1_kg":equal_total}
       },
     "same_stem_count_and_mean_dbh_give_different_totals":True,
     "per_tree_counts_available_in_Lulea_rasters":False,
     "raster_mean_diameter_is_treated_as_an_individual_tree":False,
     "height_age_site_growth_rate_calibrated":False,
     "2015_2018_raster_product_function_identity_verified":False,
     "2010_used_as_model_calibration_truth":False,
     "historic_biomass_2003_2018_calculated":False,
     "new_v2_model_created":False,
    }
def validate(out):
    assert out["status"]=="SYNTHETIC_TREE_LEVEL_MARKLUND_T1_NONLINEARITY_NOT_FOREST_ESTIMATE"
    assert out["example_not_a_Lulea_observation"] is True
    assert out["same_stem_count_and_mean_dbh_give_different_totals"] is True
    assert out["per_tree_counts_available_in_Lulea_rasters"] is False
    assert all(out[k] is False for k in (
      "raster_mean_diameter_is_treated_as_an_individual_tree",
      "height_age_site_growth_rate_calibrated",
      "2015_2018_raster_product_function_identity_verified",
      "2010_used_as_model_calibration_truth","historic_biomass_2003_2018_calculated",
      "new_v2_model_created"))
    sets=out["synthetic_tree_sets"]
    a=sets["two_different_sizes"];b=sets["two_equal_sizes"]
    assert a["mean_dbh_cm"]==b["mean_dbh_cm"]
    assert len(a["dbh_cm"])==len(b["dbh_cm"])==2
    assert not math.isclose(a["sum_individual_t1_kg"],b["sum_individual_t1_kg"],rel_tol=1e-4)
    assert marklund_1988_t1_stem_with_bark_kg(20.)>0
    return True

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    o=audit_synthetic()
    validate(o)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                        encoding="utf-8")
    print("PASS_MARKLUND_T1_SYNTHETIC_NONLINEAR_RASTER_MEAN_WARNING",
          {"two_different_dbh_kg":o["synthetic_tree_sets"]["two_different_sizes"]["sum_individual_t1_kg"],
           "two_equal_dbh_kg":o["synthetic_tree_sets"]["two_equal_sizes"]["sum_individual_t1_kg"]})
if __name__=="__main__":main()
