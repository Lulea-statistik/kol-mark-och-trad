#!/usr/bin/env python3
"""Publish real same-cell raw basal/biomass bin profiles; no implied growth."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from pilot_same_cells_2015_species_biomass_189 import HARVEST_CLASSES

def publish(p):
    q=p.get("basal_biomass_five_product_profile")
    j=p.get("joint_sis_basal_dgv_cohort")
    if not q or not j:raise ValueError("Missing real source masks")
    assert q["status"]=="REAL_SAME_FIVE_PRODUCT_CELLS_BASAL_BIOMASS_MODEL_PRODUCT_ASSOCIATION_NOT_GROWTH"
    assert q["analysis_crs"]=="EPSG:3006" and q["cell_size_m"]==25
    assert q["matched_cells"]==j["joint_all_five_valid_cells"]==132527
    assert q["matched_area_ha"]==q["matched_cells"]*.0625
    assert q["basal_values_are_raw_model_pixels_not_certified_m2_per_ha"] is True
    assert q["biomass_2015_and_2018_are_separate_model_products_not_independent_growth"] is True
    assert q["new_model_v2_created"] is False
    assert len(q["rows"])==32
    assert sum(x["cells"] for x in q["rows"])==q["matched_cells"]
    for h in HARVEST_CLASSES:
        assert sum(x["cells"] for x in q["rows"] if x["harvest_class"]==h)==j["joint_by_harvest_group"][h]
    for x in q["rows"]:
        assert x["cells"]>=0
        if x["cells"]:
            for name in ("mean_G_raw","mean_biomass2015_source_density",
                         "mean_biomass2018_source_density",
                         "mean_2018_minus_2015_model_product_difference_density"):
                assert isinstance(x[name],(int,float)) and math.isfinite(x[name])
        else:
            assert x["mean_G_raw"] is None
    return q

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--source",type=Path,required=True)
    a.add_argument("--output",type=Path,required=True)
    p=a.parse_args()
    o=publish(json.loads(p.source.read_text()))
    p.output.parent.mkdir(parents=True,exist_ok=True)
    p.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("PASS_REAL_FIVE_SOURCE_BASAL_BIOMASS_PROFILE",o["matched_cells"])
if __name__=="__main__":main()
