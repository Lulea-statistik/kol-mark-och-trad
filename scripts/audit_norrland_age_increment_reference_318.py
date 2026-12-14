#!/usr/bin/env python3
"""PR318: age-dependent Northern Norrland observed volume increment reference.

Apply published *regional* age-profile bounds to the exact PR317 source
age-bin cells; DO NOT invent within-bin ages, change tonnes dry matter to
m3sk, claim growth, or use these rates as a 2003-2018 growth model.
"""
from __future__ import annotations
import argparse,json,math
from collections import defaultdict,Counter
from pathlib import Path

# SOU 2025:21 section 8.1.1 table 8.1, transcription from Skogsdata
# 2024 table 3.31c. Means for increment years 2014-2022 (mean year 2018).
# Northern Norrland (N Norrland), NOT exclusively Norrbotten/Lulea;
# productive forest land outside formally protected areas, incl. increment
# of felled trees. Volumetric standing stem cubic metres, NOT tTS biomass.
REGIONAL_AGE_INCREMENT=(
  (0,21,"0_20",0.7),
  (21,41,"21_40",4.2),
  (41,61,"41_60",4.2),
  (61,81,"61_80",4.0),
  (81,101,"81_100",3.6),
  (101,121,"101_120",3.4),
  (121,math.inf,"121_plus",2.7),
)
SOURCE_AGE_2010={
  "unknown_model_age2010":None,
  "age2010_0_39":(0,40), # condition in PR317 is 0<AGE2010<40
  "age2010_40_79":(40,80),
  "age2010_80_119":(80,120),
  "age2010_120plus":(120,300)
}
NOMINAL_2016_OFFSET=6
REGION_SOURCE={
  "title":"SOU 2025:21 table 8.1, reproducing SLU Skogsdata 2024 table 3.31c",
  "url":"https://lagen.nu/sou/2025:21",
  "source_section":"8.1.1, table 8.1, page 189",
  "growth_years_in_source":[2014,2022],
  "regional_source_name":"N Norrland (Northern Norrland)",
  "includes_counties":["Norrbotten","Vasterbotten"],
  "land_class":"productive forest land excluding formally protected areas",
  "increment_includes_felled_trees":True,
  "volume_unit":"m3sk/ha/year",
  "not_direct_reference_for_Lulea_forest_cells":True
}

def age_cohort_allowed_reference(label):
    src=SOURCE_AGE_2010.get(label,"INVALID")
    if src=="INVALID":raise ValueError(f"Unknown PR317 modeled age class: {label}")
    if src is None:return None
    lo,hi=src
    lo+=NOMINAL_2016_OFFSET
    hi+=NOMINAL_2016_OFFSET
    overlapping=[(code,float(rate)) for lower,upper,code,rate in REGIONAL_AGE_INCREMENT if lo<upper and hi>lower]
    if not overlapping:raise ValueError("No matching regional benchmark age class")
    rate_min=min(x[1] for x in overlapping)
    rate_max=max(x[1] for x in overlapping)
    return {
      "proxy_age_2016_low":lo,
      "proxy_age_2016_high_exclusive":hi,
      "regional_age_classes_intersecting_proxy":[code for code,_ in overlapping],
      "regional_volume_increment_lower_m3sk_ha_year":rate_min,
      "regional_volume_increment_upper_m3sk_ha_year":rate_max,
      "within_proxy_age_bin_weighting_known":False
    }

def as_nonnegative_number(v,name):
    x=float(v)
    if not math.isfinite(x) or x<0:raise ValueError(f"Invalid {name}: {v}")
    return x

def combine(rows):
    n=sum(int(x["cells"]) for x in rows)
    b15=sum(int(x["cells"])*float(x["original_biomass2015_model_mean_tTS_ha"]) for x in rows)
    b18=sum(int(x["cells"])*float(x["original_SGD2_model_mean_tTS_ha"]) for x in rows)
    m=sum(int(x["cells"]) for x in rows if x["age2010_model_class"] in SOURCE_AGE_2010 and SOURCE_AGE_2010[x["age2010_model_class"]] is not None)
    lo=sum(int(x["cells"])*age_cohort_allowed_reference(x["age2010_model_class"])["regional_volume_increment_lower_m3sk_ha_year"] for x in rows if SOURCE_AGE_2010[x["age2010_model_class"]] is not None)
    hi=sum(int(x["cells"])*age_cohort_allowed_reference(x["age2010_model_class"])["regional_volume_increment_upper_m3sk_ha_year"] for x in rows if SOURCE_AGE_2010[x["age2010_model_class"]] is not None)
    d=(b18-b15)/n if n else None
    return {
      "cells":n,
      "area_ha":n*.0625,
      "cells_with_usable_source_age_model":m,
      "cells_with_unusable_source_age_model":n-m,
      "2015_original_model_mean_tTS_ha":b15/n if n else None,
      "SGD2_original_model_mean_tTS_ha":b18/n if n else None,
      "model_product_delta_mean_tTS_ha_not_growth":d,
      "northern_norrland_2014_2022_average_volume_increment_lower_m3sk_ha_year":lo/m if m else None,
      "northern_norrland_2014_2022_average_volume_increment_upper_m3sk_ha_year":hi/m if m else None,
      "regional_volume_increment_is_actual_Lulea_stand_growth":False,
      "original_biomass_product_delta_is_real_growth":False,
      "bounds_are_regional_reference_age_bin_values_not_statistical_confidence_intervals":True
    }

def main():
  ap=argparse.ArgumentParser()
  ap.add_argument("--source317",type=Path,required=True)
  ap.add_argument("--output",type=Path,required=True)
  args=ap.parse_args()
  data=json.loads(args.source317.read_text(encoding="utf-8"))
  if data["status"]!="REAL_LOCKED_2015_SGD2_SIS_H100_AGE2010_SPECIES2010_BONITET_REFERENCE_317_NOT_GROWTH":
    raise ValueError("Require actual PR317 result")
  if data["locked_paired_cells"]!=1286044 or data["analysis_crs"]!="EPSG:3006" or data["analysis_pixel_m"]!=25:
    raise ValueError("PR317 locked population and GIS grid changed")
  if data["source_product_biomass_components_harmonized"] is not False or data["numeric_growth_model_or_V4_created"] is not False:
    raise ValueError("PR317 biomass/physical growth gate invalid")
  if data["source_2010_species_and_age_are_modeled_not_field_truth"] is not True:
    raise ValueError("PR317 source age provenance lost")
  original_rows=data["by_H100_2010_age_species_geographic_20km_block"]
  assert len(original_rows)>100
  rows_by_map=defaultdict(list)
  for row in original_rows:
    kind=row["SIS_map"]
    if kind not in ("pine","spruce"):raise ValueError("Unexpected SIS map")
    assert row["age2010_model_class"] in SOURCE_AGE_2010
    n=int(row["cells"])
    if n<=0:raise ValueError("Nonpositive source stratum")
    for field in ("original_biomass2015_model_mean_tTS_ha","original_SGD2_model_mean_tTS_ha"):
        as_nonnegative_number(row[field],field)
    rows_by_map[kind].append(row)
  if set(rows_by_map)!={"pine","spruce"}:
    raise ValueError("Both original SIS source maps required")
  overview={}
  for kind,rows in rows_by_map.items():
    c=combine(rows)
    if c["cells"]!=1286044:raise ValueError(f"Double-count or population loss: {kind}")
    if not math.isclose(c["2015_original_model_mean_tTS_ha"],data["raw_SLU2015_model_mean"],abs_tol=.001):
        raise ValueError("2015 original source mass not closed")
    if not math.isclose(c["SGD2_original_model_mean_tTS_ha"],data["raw_SGD2_model_mean"],abs_tol=.001):
        raise ValueError("SGD2 original source mass not closed")
    overview[kind]=c
  if overview["pine"]["cells_with_usable_source_age_model"]!=overview["spruce"]["cells_with_usable_source_age_model"]:
    raise ValueError("Identical locked population has differing source ages")
  for key in ("northern_norrland_2014_2022_average_volume_increment_lower_m3sk_ha_year",
              "northern_norrland_2014_2022_average_volume_increment_upper_m3sk_ha_year"):
    if not math.isclose(overview["pine"][key],overview["spruce"][key],abs_tol=1e-10):
        raise ValueError("Both SIS maps change the shared source age reference")
  year_groups=[]
  age_examples={}
  for name in SOURCE_AGE_2010:
      age_examples[name]=age_cohort_allowed_reference(name)
      for kind,rows in rows_by_map.items():
          rr=[r for r in rows if r["age2010_model_class"]==name]
          if rr:year_groups.append({"SIS_map":kind,"age2010_model_class":name,
                "reference_age_profile":age_examples[name],**combine(rr)})
  subgroups=[]
  for kind,rows in rows_by_map.items():
    group=defaultdict(list)
    for r in rows:
        key=(r["age2010_model_class"],r["H100_raw_band"],r["standing_species_2010_model_class"],
             r["east_20km_block"],r["north_20km_block"])
        group[key].append(r)
    for (age,site,species,e,n),rr in sorted(group.items()):
        s=combine(rr)
        subgroups.append({"SIS_map":kind,"age2010_model_class":age,
            "H100_raw_band":site,"standing_species_2010_model_class":species,
            "east_20km_block":e,"north_20km_block":n,
            "reference_age_profile":age_examples[age],**s})
  for kind in ("pine","spruce"):
      if sum(r["cells"] for r in subgroups if r["SIS_map"]==kind)!=1286044:
          raise ValueError("Subgroups do not close")
  age_known=overview["pine"]["cells_with_usable_source_age_model"]
  if age_known<500000:raise ValueError("Fewer modeled age cells than expected; cannot compare regional profile")
  known=[r for r in rows_by_map["pine"] if SOURCE_AGE_2010[r["age2010_model_class"]] is not None]
  known_reference=combine(known)
  # Strictly COUNTERFACTUAL: if the difference between two unharmonized
  # models were biological 3yr gross growth, this ratio would be required.
  # No conversion factor is estimated, fitted, or adopted.
  d=known_reference["model_product_delta_mean_tTS_ha_not_growth"]
  low=known_reference["northern_norrland_2014_2022_average_volume_increment_lower_m3sk_ha_year"]
  high=known_reference["northern_norrland_2014_2022_average_volume_increment_upper_m3sk_ha_year"]
  if not (0<low<=high and math.isfinite(d)):raise ValueError("Age-profile bounds broken")
  implied=sorted([d/(3*high),d/(3*low)])
  out={
    "status":"REAL_PR317_LOCKED_COHORT_2010_AGE_VS_N_NORRLAND_2014_2022_VOLUME_INCREMENT_REFERENCE_318_NOT_GROWTH",
    "source_pr":317,"source_github_run":49233725641,
    "source_empirical_age_increment":REGION_SOURCE,
    "source_north_norrland_age_increment_classes":[{"age_year_low":a,"age_year_high_exclusive":b if math.isfinite(b) else None,
      "age_class":name,"mean_annual_volume_increment_m3sk_ha":v} for a,b,name,v in REGIONAL_AGE_INCREMENT],
    "source_north_norrland_all_age_mean_m3sk_ha_year":3.2,
    "observational_norrbotten_2019_reference_m3sk_ha_year":2.7,
    "norrbotten_2019_and_north_norrland_2014_2022_are_different_spatiotemporal_statistics":True,
    "region_reference_is_county_specific_Lulea_growth":False,
    "original_2010_age_is_modeled_not_field_measured":True,
    "nominal_2016_age_projection_offset_years":NOMINAL_2016_OFFSET,
    "age_projection_not_independent_or_observed":True,
    "region_age_classes_cannot_be_apportioned_without_original_cell_age":True,
    "within_wide_age_class_2010_assignment_uses_min_max_overlapping_northern_age_bins":True,
    "same_locked_2015_SGD2_biomass_cells":1286044,
    "analysis_crs":"EPSG:3006","cell_size_m":25,
    "same_cells_both_SIS_map_strata_without_doubling":True,
    "overall_by_SIS_map":overview,
    "conditional_known_2010_model_age_population":known_reference,
    "counterfactual_tTS_per_m3sk_if_entire_product_delta_is_exact_3yr_biological_gross_growth":{
      "lower_numeric_ratio":implied[0],"upper_numeric_ratio":implied[1],
      "is_calibrated_dry_mass_conversion":False,
      "is_legitimate_method_to_attribute_real_growth":False,
      "source_products_not_harmonized":True,
      "source_age_proxy_and_region_temporal_support_do_not_match_pixelwise":True
    },
    "by_2010_modeled_age_class_and_SIS_source":year_groups,
    "by_SIS_H100_source_age_species_20km_block":subgroups,
    "regional_volume_growth_in_m3sk_is_measured_biomass_change_in_tTS":False,
    "forest_land_and_formal_protection_population_match_proven":False,
    "producer_observation_time_match_proven":False,
    "outcome_is_2003_to_2018_physical_backcast":False,
    "real_historical_biomass_correction_applied":False,
    "new_V4_authorized":False,
    "V2_V3_changed":False,
    "decision":"External age-specific regional reference shows plausible ordering of volume productivity without inserting a growth coefficient into dry-mass biomass. For quantitative backcast require cellwise age from a defensible observation year, verified stand/species site growth equations, harmonized timber volume-to-biomass function, and county/land-design matching."
  }
  args.output.parent.mkdir(exist_ok=True,parents=True)
  args.output.write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
  print("PR318_OFFICIAL_N_NORRLAND_AGE_GROWTH",json.dumps(out["source_north_norrland_age_increment_classes"],ensure_ascii=False))
  print("PR318_SHARED_CELL_AGE_PROFILE",json.dumps({
     "locked":1286044,
     "model_age_covered":age_known,
     "regional_volume_growth_bounds_m3sk_ha_year":[low,high],
     "both_products_delta_known_age_tTS_ha":d,
     "counterfactual_biomass_per_volume_ratio_NOT_ESTIMATE":implied
     },ensure_ascii=False))
  for row in year_groups:
      print("PR318_AGE_GROUP",json.dumps({k:v for k,v in row.items() if k not in ("reference_age_profile",)},ensure_ascii=False))
  print("PASS_REAL_NORTH_NORRLAND_AGE_GROWTH_REFERENCE_NO_BIOMASS_MODEL_318")
if __name__=="__main__":
  main()
