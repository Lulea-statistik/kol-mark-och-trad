#!/usr/bin/env python3
"""PR313: genuine PR312 product-biomass delta, positive in BOTH source rasters.

Not a model for true growth or a source correction.
"""
import argparse,json,math
from collections import defaultdict
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
r=json.loads(a.source.read_text(encoding="utf-8"))
assert r["status"]=="REAL_2015_SGD2_PAIRED_BIOMASS_ZERO_MISMATCH_CONTRIBUTION_312_NOT_GROWTH"
assert r["analysis_crs"]=="EPSG:3006" and r["cell_size_m"]==25
assert r["locked_2003_2018_same_cell_cohort"]==1286044
assert r["biomass_zero_states_mutually_exclusive_and_exhaustive"]
assert not r["physical_historical_growth_model_authorized"]
cats={x["category"]:x for x in r["zero_categories"]}
assert set(cats)=={"both_zero","2015_zero_2018_positive","2018_zero_2015_positive","both_positive"}
x=cats["both_positive"]
assert x["cells"]==1284667
assert sum(v["cells"] for v in cats.values())==1286044
total=sum(v["delta_product_tTS"] for v in cats.values())
assert math.isclose(total,r["total_delta_model_product_tTS"],abs_tol=.01)
positive=x["delta_product_tTS"]
net_zero=total-positive
assert math.isclose(net_zero,r["signed_zero_mismatch_delta_model_product_tTS"],abs_tol=.01)
assert math.isclose(net_zero/total,r["absolute_fraction_of_total_delta_associated_with_zero_mismatch"],abs_tol=1e-10)
blocks=defaultdict(dict)
for row in r["zero_categories_by_20km_block"]:
  key=(row["east_block"],row["north_block"])
  label=row["category"]
  assert label not in blocks[key]
  blocks[key][label]=row
outblocks=[]
for (east,north),v in sorted(blocks.items()):
  pos=v.get("both_positive")
  if pos is None:continue
  totalblock=sum(z["delta_model_product_tTS"] for z in v.values())
  zero=totalblock-pos["delta_model_product_tTS"]
  n=sum(z["cells"] for z in v.values())
  outblocks.append({
    "east_block":east,"north_block":north,"all_locked_cells":n,
    "both_positive_cells":pos["cells"],
    "zero_mismatched_cells":sum(z["cells"] for k,z in v.items() if k in ("2015_zero_2018_positive","2018_zero_2015_positive")),
    "positive_in_both_source_product_mean_delta_tTS_per_ha":pos["mean_delta_model_product_tTS_per_ha"],
    "positive_in_both_total_delta_tTS":pos["delta_model_product_tTS"],
    "zero_mismatch_net_delta_tTS":zero,
    "total_model_product_delta_tTS":totalblock,
    "both_positive_component_share_of_signed_total":pos["delta_model_product_tTS"]/totalblock if abs(totalblock)>1e-9 else None,
    "large_block_at_least_1000_locked_cells":n>=1000,
    "delta_is_observed_biological_growth":False
  })
assert sum(z["all_locked_cells"] for z in outblocks)==1286044
assert sum(z["both_positive_cells"] for z in outblocks)==x["cells"]
assert math.isclose(sum(z["positive_in_both_total_delta_tTS"] for z in outblocks),positive,abs_tol=.1)
assert math.isclose(sum(z["total_model_product_delta_tTS"] for z in outblocks),total,abs_tol=.1)
large=[z for z in outblocks if z["large_block_at_least_1000_locked_cells"]]
output={
 "status":"VERIFIED_REAL_POSITIVE_BOTH_2015_SGD2_BIOMASS_DIFFERENCE_313_NOT_GROWTH",
 "source_pr":312,"source_workflow_run":48793504540,
 "analysis_crs":"EPSG:3006","cell_size_m":25,
 "locked_parent_cells":1286044,
 "both_positive_cells":x["cells"],
 "both_positive_area_ha":x["area_ha"],
 "both_positive_2015_model_mean_tTS_per_ha":x["model2015_raw_density_sum"]/x["cells"],
 "both_positive_2018_model_mean_tTS_per_ha":x["model2018_raw_density_sum"]/x["cells"],
 "both_positive_model_delta_mean_tTS_per_ha":x["mean_delta_product_tTS_per_ha"],
 "both_positive_model_relative_delta_of_2015":(x["model2018_raw_density_sum"]-x["model2015_raw_density_sum"])/x["model2015_raw_density_sum"],
 "both_positive_model_difference_tTS":positive,
 "zero_mismatch_net_difference_tTS":net_zero,
 "overall_model_difference_tTS":total,
 "fraction_of_overall_model_difference_from_both_positive":positive/total,
 "fraction_of_overall_model_difference_from_zero_mismatch":net_zero/total,
 "number_geographic_20km_blocks":len(outblocks),
 "number_large_20km_blocks":len(large),
 "large_blocks_with_positive_both_positive_source_delta":sum(z["positive_in_both_total_delta_tTS"]>0 for z in large),
 "large_blocks_with_negative_both_positive_source_delta":sum(z["positive_in_both_total_delta_tTS"]<0 for z in large),
 "20km_blocks":outblocks,
 "source_models_harmonized_or_field_validated":False,
 "biological_growth_2015_2018_identified":False,
 "zero_model_product_correction_applied":False,
 "new_V4_authorized":False,
 "next_decision":"The both-positive source product level difference dominates. Prioritize producer information on foliage, allometry and acquisition dates, and independent field-reference validation; avoid calibrating any correction factor to product-product differences."
}
a.output.parent.mkdir(exist_ok=True,parents=True)
a.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_BOTH_POSITIVE_SOURCE_PRODUCT_313",json.dumps({k:output[k] for k in ("both_positive_cells","both_positive_model_delta_mean_tTS_per_ha","both_positive_model_relative_delta_of_2015","fraction_of_overall_model_difference_from_both_positive","number_large_20km_blocks","large_blocks_with_positive_both_positive_source_delta")},ensure_ascii=False))
