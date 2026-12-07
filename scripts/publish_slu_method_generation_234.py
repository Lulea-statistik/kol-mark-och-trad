#!/usr/bin/env python3
"""PR234: publish only actual same-cell ordinal SLU generation sensitivity."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
KEY="slu_model_generation_ordinal_234"

def validate(source):
    if source.get("status")!="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT":
        raise ValueError("Unexpected source pilot")
    if source.get("analysis_crs")!="EPSG:3006" or source.get("cell_size_m")!=25:
        raise ValueError("Unexpected target CRS/grid")
    historical=source["historical_pixelwise_coverage_225"]["cohorts"]["five_structural_variables"]["counts"]
    rank=source.get(KEY)
    if not isinstance(rank,dict) or rank.get("status")!="REAL_SLU_2010_VS_2015_WITHIN_PRODUCT_ORDINAL_SENSITIVITY_NOT_BIOMASS_GROWTH":
        raise ValueError("No genuine ordinal sensitivity result")
    n=rank.get("same_cell_pairs")
    if n!=historical["biomass2010_valid"] or n!=116935:
        raise ValueError("2010 valid cohort differs from PR225 source")
    if rank["global_25m"]["cells"]!=n:
        raise ValueError("Incomplete paired ordinal statistics")
    for group,rows in rank["strata_25m"].items():
        if sum(row["cells"] for row in rows)!=n:
            raise ValueError("Non-exhaustive source grouping "+group)
    blocks=rank["20km_geographic_blocks_25m"]
    if sum(row["cells"] for row in blocks.values())>n:
        raise ValueError("Overlapping block grouping")
    if rank["complete_50m_four_cell_patches"]<=0 or (
        rank["global_complete_50m"]["cells"]!=rank["complete_50m_four_cell_patches"]):
        raise ValueError("50m paired support missing")
    if any(not rank.get(k) for k in (
       "source_values_not_physically_compared",
       "both_sources_fully_reprojected_to_real_25m_analysis_grid",
       "nmd2018_mask_and_2015_structure_cohort_used")):
        raise ValueError("Real original source grid or interpretation gate failed")
    if any(rank.get(k) for k in (
       "source_2010_and_2015_biomass_units_components_certified_comparable",
       "true_kNN_generation_bias_isolated",
       "2010_2015_raw_tTS_ha_difference_computed",
       "2010_2015_physical_increment_computed",
       "historical_2003_2018_model_v2_generated")):
        raise ValueError("Incorrect physical generation attribution")
    # Structural numeric validation: all published stats finite or null.
    def walk(v):
        if isinstance(v,float) and not math.isfinite(v):
            raise ValueError("Non-finite source statistic")
        if isinstance(v,dict):
            for x in v.values():walk(x)
        if isinstance(v,list):
            for x in v:walk(x)
    walk(rank)
    return {
     "status":rank["status"],
     "source":"same verified original 2010 and SLU2015 25m EPSG3006 forest cells PR189/225",
     "synthetic_data_used":False,
     "result":rank,
     "interpretation":"Within-model ordinal ranks, not raw biomass differences, real forest growth or causal kNN methodology attribution",
     "producer_method_info":"Mats Nilsson SLU 2026-12-07: kNN both SLU versions; Landsat/SPOT <=2010, Sentinel2/3D 2015, cell 25m to 12.5m; distinct 2018 species product not SGD2_BIO",
     "SLU2018_species_is_SGD2_BIO":False,
     "physical_biomass_generation_bias_estimated":False,
     "new_biomass_backcast_v2_deployed":False
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    output=validate(json.loads(a.source.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_SLU_GENERATION_ORDINAL_234",{
        "paired":output["result"]["same_cell_pairs"],
        "complete_50m":output["result"]["complete_50m_four_cell_patches"],
        "spearman":output["result"]["global_25m"]["spearman_midrank_r"]})
if __name__=="__main__":main()
