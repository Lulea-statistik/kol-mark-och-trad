#!/usr/bin/env python3
"""PR280: quantified source-product temporal break on common 2000/05/10 forest cells.

No physical growth, biomass conversion or inferred historical disturbance.
Uses published original-sourced PR279 block sums and exact three-way cohort.
"""
import argparse,json,math
from pathlib import Path

SOURCE="REAL_FULL_CITY_LOCKED_2000_2005_2010_HISTORICAL_WOOD_VOLUME_PRODUCTS_279_NOT_GROWTH"
MIN_BLOCK_CELLS=1000
START=2000
YEARS=(2000,2005,2010)

def require(cond,why):
    if not cond: raise ValueError(why)

def ratio(a,b):
    return b/a-1 if a>0 else None

def analyze(src):
    require(src["status"]==SOURCE,"Wrong published original volume audit")
    require(src["analysis_crs"]=="EPSG:3006" and src["cell_size_m"]==25
            and src["original_volume_crs"]=="EPSG:3021"
            and src["original_volume_full_grid_warp_done"],"Source CRS or raster reprojection incorrect")
    require(src["locked_dual_anchor_cells"]==1286044,"Original locked sample changed")
    common=src["historical_volume_triple_valid_cells"]
    sums={int(k):float(v) for k,v in src["historical_volume_product_all_three_raw_sums"].items()}
    require(set(sums)==set(YEARS) and common>0,"No three-year identical cell population")
    blocks=[]
    reliable=[]
    for b in sorted(src["geographic_20km_blocks"],key=lambda z:(z["east_block"],z["north_block"])):
        n=b["common_three"]
        vals={y:float(b["common_sum_"+str(y)]) for y in YEARS}
        require(n>=0 and all(math.isfinite(v) and v>=0 for v in vals.values()),
                "Invalid original volume source block")
        if not n:continue
        rel1=ratio(vals[2000],vals[2005])
        rel2=ratio(vals[2005],vals[2010])
        relfull=ratio(vals[2000],vals[2010])
        safe=n>=MIN_BLOCK_CELLS and all(vals[y]>0 for y in YEARS)
        row={
            "east_block":b["east_block"],"north_block":b["north_block"],
            "same_three_year_cells":n,"meets_1000_cell_diagnostic_threshold":safe,
            "raw_product_sum_by_year":{str(k):v for k,v in vals.items()},
            "source_relative_change_2000_2005":rel1,
            "source_relative_change_2005_2010":rel2,
            "source_relative_change_2000_2010":relfull,
            "second_period_product_change_exceeds_first":bool(rel1 is not None and rel2 is not None and rel2>rel1),
            "second_period_source_product_increase":bool(rel2 is not None and rel2>0)
        }
        blocks.append(row)
        if safe:reliable.append(row)
    require(sum(b["same_three_year_cells"] for b in blocks)==common,
            "Block triple-valid population doesn't close")
    for year in YEARS:
        if not math.isclose(sum(b["raw_product_sum_by_year"][str(year)] for b in blocks),
                            sums[year],rel_tol=1e-10,abs_tol=.01):
            raise ValueError("Block original volume sum discrepancy")
    require(len(reliable)>=5,"Too few reliable geographical blocks for broad claim")
    large_sums={y:sum(b["raw_product_sum_by_year"][str(y)] for b in reliable) for y in YEARS}
    r1=ratio(sums[2000],sums[2005])
    r2=ratio(sums[2005],sums[2010])
    r3=ratio(sums[2000],sums[2010])
    require(all(x is not None for x in (r1,r2,r3)),"Invalid nonpositive source-volume sums")
    robust1=ratio(large_sums[2000],large_sums[2005])
    robust2=ratio(large_sums[2005],large_sums[2010])
    countpos=sum(b["second_period_source_product_increase"] for b in reliable)
    countaccel=sum(b["second_period_product_change_exceeds_first"] for b in reliable)
    # Influence: remove the single most populous >=1000-cell block, re-aggregate
    # the retained population on the exact original fixed three-year support.
    biggest=max(reliable,key=lambda b:b["same_three_year_cells"])
    excluding={
      y:sums[y]-biggest["raw_product_sum_by_year"][str(y)] for y in YEARS
    }
    leave_biggest={
      "excluded_block":{"east_block":biggest["east_block"],
                        "north_block":biggest["north_block"],
                        "cells":biggest["same_three_year_cells"]},
      "remaining_common_cells":common-biggest["same_three_year_cells"],
      "change_2000_2005":ratio(excluding[2000],excluding[2005]),
      "change_2005_2010":ratio(excluding[2005],excluding[2010])
    }
    out={
      "status":"REAL_LOCKED_2000_2005_2010_VOLUME_PRODUCT_TEMPORAL_BLOCK_DIAGNOSTIC_280_NOT_GROWTH",
      "source":"docs/data/biomass_full_forest_locked_historical_volume_279.json",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "original_source_crs":"EPSG:3021","original_source_m":25,
      "source_full_raster_reprojection_already_verified_in_279":True,
      "same_three_epoch_forest_cells":common,
      "same_three_epoch_area_ha":common*.0625,
      "original_product_sum_by_year":{str(y):sums[y] for y in YEARS},
      "relative_raw_product_change_2000_2005":r1,
      "relative_raw_product_change_2005_2010":r2,
      "relative_raw_product_change_2000_2010":r3,
      "annualized_raw_product_ratio_2000_2005":(sums[2005]/sums[2000])**.2-1,
      "annualized_raw_product_ratio_2005_2010":(sums[2010]/sums[2005])**.2-1,
      "annualized_ratios_are_not_measured_tree_growth":True,
      "geographical_block_count":len(blocks),
      "min_reliable_block_cells":MIN_BLOCK_CELLS,
      "reliable_geographical_blocks":len(reliable),
      "reliable_blocks_with_positive_2005_2010_source_product_change":countpos,
      "reliable_blocks_with_larger_second_period_product_change":countaccel,
      "positive_later_period_share_of_reliable_blocks":countpos/len(reliable),
      "accelerating_later_period_share_of_reliable_blocks":countaccel/len(reliable),
      "large_block_only_common_cells":sum(b["same_three_year_cells"] for b in reliable),
      "large_block_only_relative_change_2000_2005":robust1,
      "large_block_only_relative_change_2005_2010":robust2,
      "leave_largest_geographical_block_out":leave_biggest,
      "blocks":blocks,
      "source_vintage_and_algorithm_comparability_verified":False,
      "unrecorded_2000_2002_harvests_ruled_out":False,
      "2018_NMD_mask_is_verified_2000_forest":False,
      "true_net_tree_growth_or_felled_biomass_observed":False,
      "biomass_2000_calculated":False,
      "independent_field_validation_completed":False,
      "2025_data_used":False,
      "physical_v2_approved":False,
      "decision":"This is a cross-vintage historical volume-product discontinuity diagnostic. Assess model generations and independent historical inventory evidence before interpreting source ratios as net stand growth or deriving biomass 2000."
    }
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source279",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=analyze(json.loads(a.source279.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    reread=json.loads(a.output.read_text(encoding="utf-8"))
    require(reread["status"]==o["status"],"Invalid serialized output")
    print("PASS_REAL_HISTORIC_VOLUME_BLOCK_BREAK_280",o["same_three_epoch_forest_cells"],
          o["reliable_blocks_with_positive_2005_2010_source_product_change"],
          o["reliable_geographical_blocks"])
if __name__=="__main__":main()
