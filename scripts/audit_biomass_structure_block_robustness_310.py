#!/usr/bin/env python3
"""PR310: verify spatial robustness of actual #309 paired original model differences.

This is descriptive between-product disagreement, not biological tree growth,
nor an independently estimated source-product bias or spatial SE.
"""
import argparse,json,math
from collections import defaultdict
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
r=json.loads(a.source.read_text(encoding="utf-8"))
assert r["status"]=="REAL_MATCHED_LOCKED_BIOMASS_PRODUCT_DELTA_BY_HEIGHT_DIAMETER_STRATA_309_NOT_GROWTH"
assert r["analysis_crs"]=="EPSG:3006" and r["cell_size_m"]==25
assert r["locked_2003_2018_same_cell_cohort"]==1286044
assert r["whole_source_rasters_warped_to_actual_grid"]
assert not r["physical_historical_growth_model_authorized"]
assert r["structural_strata_same_biomass_cells"]
rows=r["paired_stratified_blocks_20km"]
assert len(rows)==290
structure_coverage={}
details=[]
per_band={}
for year in (2015,2018):
  for var in ("height","diameter"):
    selected=[x for x in rows if x["structure_source_year"]==year and x["variable"]==var]
    valid=sum(x["cells"] for x in selected)
    expected=next(x for x in r["summaries"] if x["anchor"]==year and x["variable"]==var)["positive_finite_structural_cells"]
    assert valid==expected
    structure_coverage[f"{year}:{var}"]={"valid_cells":valid,"missing_or_nonpositive_cells":1286044-valid,"coverage":valid/1286044}
    band_names=sorted(set(x["raw_source_band"] for x in selected))
    for band in band_names:
      sr=[x for x in selected if x["raw_source_band"]==band]
      n=sum(x["cells"] for x in sr)
      s15=sum(x["biomass2015_mean"]*x["cells"] for x in sr)
      s18=sum(x["biomass2018_mean"]*x["cells"] for x in sr)
      d=s18-s15
      assert n>0
      if not math.isclose(d,sum(x["source_product_delta_mean_not_growth"]*x["cells"] for x in sr),rel_tol=1e-8,abs_tol=1):
        raise ValueError(f"Paired difference fails source totals: {year} {var} {band}")
      large=[x for x in sr if x["cells"]>=1000]
      info={"reference_structure_year":year,"structure_variable":var,"raw_source_band":band,
            "paired_cells":n,"area_ha":n*.0625,"mean_2015_product":s15/n,
            "mean_2018_product":s18/n,"mean_absolute_product_difference_tTS_per_ha":d/n,
            "relative_product_difference":d/s15 if s15 else None,
            "20km_blocks_with_valid_band":len(sr),
            "20km_blocks_with_at_least_1000_cells":len(large),
            "20km_large_blocks_positive_difference":sum(x["source_product_delta_mean_not_growth"]>0 for x in large),
            "20km_large_blocks_negative_difference":sum(x["source_product_delta_mean_not_growth"]<0 for x in large),
            "is_same_cells_both_biomass_sources":True}
      details.append(info)
      per_band[(year,var,band)]=info
comparisons=[]
for year in (2015,2018):
    contrasts=(("height","under100_raw","150_199_raw"),
               ("diameter","10_14_raw","20_29_raw"))
    for var,small,large in contrasts:
        groups=defaultdict(dict)
        for x in rows:
            if x["structure_source_year"]!=year or x["variable"]!=var or x["raw_source_band"] not in (small,large):continue
            groups[(x["east_block"],x["north_block"])][x["raw_source_band"]]=x
        matched=[]
        for (east,north),v in sorted(groups.items()):
            if small not in v or large not in v:continue
            low=v[small];high=v[large]
            if min(low["cells"],high["cells"])<1000:continue
            diff=low["source_product_delta_mean_not_growth"]-high["source_product_delta_mean_not_growth"]
            low_pct=low["relative_source_product_difference_of_2015"]
            high_pct=high["relative_source_product_difference_of_2015"]
            matched.append({"east_block":east,"north_block":north,
               "low_cells":low["cells"],"high_cells":high["cells"],
               "low_mean_product_difference_tTS_per_ha":low["source_product_delta_mean_not_growth"],
               "high_mean_product_difference_tTS_per_ha":high["source_product_delta_mean_not_growth"],
               "low_minus_high_absolute_difference_tTS_per_ha":diff,
               "low_relative_difference":low_pct,
               "high_relative_difference":high_pct,
               "low_minus_high_relative_difference_percentage_points":100*(low_pct-high_pct)})
        comparisons.append({
          "reference_structure_year":year,
          "variable":var,
          "low_band":small,"higher_band":large,
          "independent_geographic_20km_blocks_with_both_at_least_1000":len(matched),
          "blocks_where_low_absolute_model_delta_exceeds_high":sum(z["low_minus_high_absolute_difference_tTS_per_ha"]>0 for z in matched),
          "blocks_where_low_relative_model_delta_exceeds_high":sum(z["low_minus_high_relative_difference_percentage_points"]>0 for z in matched),
          "within_block_pairs":matched,
          "independent_field_truth_or_growth_validation":False,
          "inferred_causal_effect_of_structure":False})
output={
 "status":"REAL_309_STRUCTURE_20KM_BLOCK_310_ROBUSTNESS_NOT_BIOLOGICAL_GROWTH",
 "source_pr":309,"source_run_id":48788459403,
 "analysis_crs":"EPSG:3006","cell_size_m":25,
 "locked_same_cell_cohort":1286044,
 "same_biomass_cell_pairs_in_every_structure_stratum":True,
 "source_raster_structural_values_field_calibrated":False,
 "all_structure_variables_independent_of_biomass_product_models":False,
 "nmd2018_harvest_free_mask_guarantees_no_real_harvest":False,
 "source_products_harmonized_physically":False,
 "any_numeric_product_bias_corrected":False,
 "species_and_volume_in_same_locked_cohort_evaluated":False,
 "physical_historical_biomass_model_v4_authorized":False,
 "structure_coverage":structure_coverage,
 "band_summary":details,
 "geographic_matched_block_contrasts":comparisons,
 "interpretation":"Report original-model differences using both tonnes TS/ha and percentage ratios; do not infer greater absolute biomass growth from greater ratios at low baseline biomass. Groups rely on the same modeled structure and biomass source families and are spatially correlated.",
 "next_step":"If systematic across blocks, verify exact 3 m height-zero rule, structure scaling and independent volume/species data on the identical locked population before attempting causal explanation."
}
a.output.parent.mkdir(exist_ok=True,parents=True)
a.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
for c in comparisons:
  print("PR310_WITHIN_BLOCK_CONTRAST",json.dumps({k:v for k,v in c.items() if k!="within_block_pairs"},ensure_ascii=False))
print("PASS_310_VERIFIED_REAL_PR309_MATCHED_STRUCTURE_BLOCKS",len(rows),len(details),len(comparisons))
