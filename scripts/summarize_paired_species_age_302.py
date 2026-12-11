#!/usr/bin/env python3
"""PR302. Descriptive paired block-year pine-spruce ages from verified #301."""
import argparse,json,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
source=json.loads(a.source.read_text(encoding="utf-8"))
assert source["status"]=="REAL_REGISTERED_SPECIES_AGE_SPATIAL_BLOCK_COMPARABILITY_301_SIS_NOT_HISTORICALLY_VERIFIED"
assert source["overall"]["usable_pre_event_age_cells"]==98398
assert source["by_species_2010"]["spruce_dominant"]["cells"]==529
assert source["SIS_historic_observation_year_verified"] is False
all_rows=source["spatial_comparability_same_cut_year_and_20km_block"]
paired=[r for r in all_rows if r["minimum_30_cells_per_species_satisfied"]]
assert len(paired)==source["spatial_matched_blocks_minimum_30_each"]==3
assert sum(r["spruce_cells"] for r in paired)==source["spatial_matched_cut_cells_spruce"]==246
for r in paired:
    assert r["pine_cells"]>=30 and r["spruce_cells"]>=30
    assert math.isclose(r["spruce_minus_pine_age_years"],r["spruce_mean_projected_age"]-r["pine_mean_projected_age"],abs_tol=1e-8)
# Report three different aggregations, none a statistical population estimator.
weights=[min(r["pine_cells"],r["spruce_cells"]) for r in paired]
deltas=[r["spruce_minus_pine_age_years"] for r in paired]
out={
 "status":"REAL_301_MATCHED_BLOCK_YEAR_PINE_SPRUCE_AGE_DIFFERENCE_302_DESCRIPTIVE_ONLY",
 "source_pr":301,"source_run_id":48762709362,
 "analysis_crs":"EPSG:3006","cell_size_m":25,
 "matched_independent_block_year_strata_count":len(paired),
 "spruce_cells_in_comparable_strata":sum(r["spruce_cells"] for r in paired),
 "spruce_cells_in_all_2015_2025_age_valid_cuts":529,
 "matched_spruce_share_of_all_spruce_cuts":sum(r["spruce_cells"] for r in paired)/529,
 "paired_strata":[{"cut_year":r["cut_year"],"east_block":r["east_block"],"north_block":r["north_block"],
     "pine_cells":r["pine_cells"],"spruce_cells":r["spruce_cells"],
     "mean_age_pine":r["pine_mean_projected_age"],
     "mean_age_spruce":r["spruce_mean_projected_age"],
     "spruce_minus_pine_age_years":r["spruce_minus_pine_age_years"]} for r in paired],
 "unweighted_average_of_three_stratum_differences_years":sum(deltas)/len(deltas),
 "minimum_species_cell_count_weighted_mean_difference_years":sum(w*d for w,d in zip(weights,deltas))/sum(weights),
 "median_within_stratum_difference_years":sorted(deltas)[1],
 "positive_difference_in_strata":sum(d>0 for d in deltas),
 "all_three_strata_support_same_direction":all(d>0 for d in deltas) or all(d<0 for d in deltas),
 "bootstrap_confidence_interval_calculated":False,
 "spatial_independence_or_representativeness_demonstrated":False,
 "site_index_adjusted":False,
 "original_age_products_field_observed":False,
 "requires_better_sis_provenance_and_spatial_replication_before_species_v3":True,
 "species_specific_felling_age_parameter_approved":False,
 "decision":"Three matched year-by-20km strata are descriptive diagnostics only. Differences are not field-observed felling ages; do not adopt species-specific V3 felling-age values."
}
a.output.parent.mkdir(exist_ok=True,parents=True)
a.output.write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_MATCHED_301_YEAR_BLOCK_STRATA_302",json.dumps({k:out[k] for k in ("paired_strata","unweighted_average_of_three_stratum_differences_years","minimum_species_cell_count_weighted_mean_difference_years","positive_difference_in_strata")},ensure_ascii=False))
