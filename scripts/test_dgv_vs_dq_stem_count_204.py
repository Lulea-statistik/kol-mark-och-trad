#!/usr/bin/env python3
"""Scientific gate for G, Dgv versus Dq and inferred stem counts.

Source definitions: Skogsstyrelsen and SLU describe DGV/Dgv as
grundytevägd medeldiameter. Dq / Dg is quadratically weighted
mean stem diameter, not the same moment of the DBH distribution.

All values in this file are synthetic demonstration ONLY. We neither
validate nor convert physical units of actual downloaded GIS raster data.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path

def theoretical_values_individual_stems(dbh_cm):
    d=[float(v) for v in dbh_cm]
    if not d or any(not math.isfinite(x) or x<=0 for x in d):
        raise ValueError("Synthetic DBHs must be finite >0")
    n=len(d)
    m2=sum(x*x for x in d)
    m3=sum(x*x*x for x in d)
    dq=math.sqrt(m2/n)
    dgv=m3/m2
    basal_m2_ha=sum(math.pi*(x/100)**2/4 for x in d)
    stems_from_true_dq=4*basal_m2_ha/(math.pi*(dq/100)**2)
    stems_from_incorrect_dgv=4*basal_m2_ha/(math.pi*(dgv/100)**2)
    if not math.isclose(stems_from_true_dq,n,rel_tol=1e-12):
        raise AssertionError("Quadratic diameter identity broken")
    if dgv+1e-10<dq:
        raise AssertionError("Ground area weighted mean should be >= quadratic mean")
    return {"synthetic_dbh_cm":d,"stem_count_exact_synthetic":n,
        "true_quadratic_diameter_Dq_cm":dq,
        "basal_area_weighted_diameter_Dgv_cm":dgv,
        "hypothetical_basal_area_m2_per_ha":basal_m2_ha,
        "stems_per_ha_if_using_true_Dq":stems_from_true_dq,
        "incorrect_stems_per_ha_if_substituting_Dgv":stems_from_incorrect_dgv,
        "synthetic_bias_fraction":stems_from_incorrect_dgv/n-1}
def audit():
    heterogeneous=theoretical_values_individual_stems([10,30])
    uniform=theoretical_values_individual_stems([20,20])
    assert heterogeneous["basal_area_weighted_diameter_Dgv_cm"]>heterogeneous[
       "true_quadratic_diameter_Dq_cm"]
    assert heterogeneous["incorrect_stems_per_ha_if_substituting_Dgv"]<2
    assert math.isclose(uniform["basal_area_weighted_diameter_Dgv_cm"],20.)
    assert math.isclose(uniform["true_quadratic_diameter_Dq_cm"],20.)
    assert math.isclose(uniform["incorrect_stems_per_ha_if_substituting_Dgv"],2.)
    return {
     "status":"SYNTHETIC_GROUND_AREA_WEIGHTED_DGV_NOT_QUADRATIC_DQ",
     "sources":[
       "https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/",
       "https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogliga-grunddata/",
       "https://www.skogsstyrelsen.se/globalassets/mer-om-skog/skogsskotselserien/skogsskotsel-serien-7-gallring.pdf"
     ],
     "diameter_definitions":{
       "Dgv":"sum(dbh_cm^3)/sum(dbh_cm^2) – grundytevägd medeldiameter",
       "Dq_or_Dg":"sqrt(sum(dbh_cm^2)/N) – grundytemedelstammens diameter",
       "N":"4*G/(pi*Dq_m^2) under correct population, area, and physical units"},
     "synthetic_examples_not_lulea_measurements":True,
     "heterogeneous_two_trees":heterogeneous,
     "uniform_two_trees":uniform,
     "direct_stem_count_from_basal_and_DGV_permitted":False,
     "actual_raster_basal_area_units_and_date_verified":False,
     "actual_raster_DGV_tree_species_composition_distribution_known":False,
     "corrected_real_world_stem_counts_calculated":False,
     "historic_biomass_function_tree_stocks_computed":False,
     "new_v2_model_created":False,
    }
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    o=audit()
    assert o["direct_stem_count_from_basal_and_DGV_permitted"] is False
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("PASS_DGV_NOT_DQ_SYNTHETIC_MOMENT_AND_STEM_COUNT_GUARD",
      o["heterogeneous_two_trees"]["synthetic_bias_fraction"])
