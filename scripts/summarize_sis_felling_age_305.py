#!/usr/bin/env python3
"""PR305: validate and summarize true #304 artifact, without new model."""
import argparse,json,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
r=json.loads(a.source.read_text(encoding="utf-8"))
assert r["status"]=="REAL_NORRBOTTEN_SIS_H100_ON_EXACT_2015_2025_CUT_CELLS_304_NOT_CAUSAL"
assert r["analysis_crs"]=="EPSG:3006" and r["cell_size_m"]==25
assert r["SIS_native_crs"]=="EPSG:3006" and r["SIS_native_cell_size_m"]==10
assert r["SIS_25m_analysis_grids_fully_reprojected"]
assert not r["SIS_exact_source_version_identical_to_product_description_proven"]
assert not r["separate_species_felling_age_model_approved"]
groups=r["by_species_2010"]
assert groups["spruce_dominant"]["cells"]==529
assert groups["pine_dominant"]["cells"]==34991
assert r["overall"]["usable_pre_event_age_cells"]==98398
rows=r["same_age_valid_299_cut_cells_by_species_and_SIS"]
coverage={}
for species in ("pine_dominant","spruce_dominant","other_or_mixed","unknown_species"):
  coverage[species]={}
  for mapname in ("pine","spruce"):
    selection=[x for x in rows if x["species_2010"]==species and x["SIS_tree"]==mapname]
    n=sum(x["cells"] for x in selection)
    missing=sum(x["cells"] for x in selection if x["H100_band"]=="missing_or_outside_H100")
    assert n==groups[species]["cells"]
    coverage[species][mapname]={"total_age_valid_cells":n,"SIS_H100_valid_cells":n-missing,
       "SIS_missing_or_outside_H100_cells":missing,
       "SIS_valid_fraction_of_age_valid":(n-missing)/n if n else None}
matched=r["same_year_20km_block_same_index_SIS_comparisons_min_30_each"]
assert len(matched)==r["matched_SIS_year_block_strata_count"]==3
for z in matched:
  assert z["pine_cells"]>=30 and z["spruce_cells"]>=30
  assert math.isclose(z["spruce_minus_pine_age_years"],z["spruce_mean_age"]-z["pine_mean_age"],abs_tol=1e-8)
assert len({(z["cut_year"],z["east_block"],z["north_block"]) for z in matched})==1
assert all(z["cut_year"]==2019 and z["east_block"]==41 and z["north_block"]==364 for z in matched)
# Two different SIS map strata can contain the same underlying cut pixels.
out={
 "status":"VERIFIED_REAL_SIS_CUT_AGE_304_DECISION_REPORT_305_DESCRIPTIVE_ONLY",
 "source_pr":304,"source_workflow_run":48776574911,
 "area_per_25m_cell_ha":0.0625,
 "matched_age_valid_299_cells":98398,
 "same_cells_from_299_and_300_verified":True,
 "SIS_raw_values_are_h100_documented_not_observed_growth":True,
 "SIS_archived_raster_version_proven_identical_to_document":False,
 "coverage_by_2010_species_group_and_SIS_map":coverage,
 "within_year_block_and_same_SIS_map_comparisons":matched,
 "matched_comparisons":3,
 "unique_cut_year_block_locations":1,
 "all_matched_cut_years":[2019],
 "matched_rows_are_statistically_independent":False,
 "gran_minus_tall_difference_signs":[1 if z["spruce_minus_pine_age_years"]>0 else -1 if z["spruce_minus_pine_age_years"]<0 else 0 for z in matched],
 "SIS_conditioned_species_age_differences_stable_across_classes":False,
 "SIS_adjusted_effect_on_municipal_mean_identified":False,
 "observed_felling_age_measured":False,
 "approve_gran_specific_age_parameter":False,
 "approve_biomass_model_V4":False,
 "decision":"Do not assign separate age to pine or spruce based on 3 same-location SIS subgroups. Keep historical mean 95.7 as descriptive provisional mean and V3 65/80/100 scenarios. Seek field-verified historical age and more independent matched blocks before biological calibration."
}
a.output.parent.mkdir(exist_ok=True,parents=True)
a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_305_GENUINE_304_SIS_COVERAGE",json.dumps(coverage["spruce_dominant"],ensure_ascii=False))
print("PASS_305_304_SAME_H100_COMPARE_2019",json.dumps(matched,ensure_ascii=False))
