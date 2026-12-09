#!/usr/bin/env python3
"""PR260: audited geographic contrasts on REAL 75,423 same forest cells.

This deliberately DOES NOT call northing, easting, or geographic block a
distance-to-coast measure. Contrasts between model products are NOT growth.
"""
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def main():
    source=json.loads((ROOT/"docs/data/biomass_sgd3_nonharvest_age_sis_blocks_247.json").read_text(encoding="utf-8"))
    model=json.loads((ROOT/"docs/data/biomass_model_decision_248.json").read_text(encoding="utf-8"))
    assert source["analysis_crs"]=="EPSG:3006" and source["geographic_block_width_m"]==20000
    assert source["original_matched_no_registered_2003_2025_cells"]==model["original_matched_cells"]==75423
    assert source["raw_biomass_differences_are_measured_net_growth"] is False
    rows=source["blocks"]
    assert len(rows)==6 and sum(b["cells"] for b in rows)==75423
    assert len({(b["block_east_20km"],b["block_north_20km"]) for b in rows})==6
    comparison={}
    for key in ("SGD2_minus_SLU2015","SGD3_minus_SGD2","SGD3_minus_SLU2015"):
        weighted=sum(x["cells"]*x[key] for x in rows)/75423
        official=source["all"]["paired_source_product_differences"][key]
        assert math.isclose(weighted,official,abs_tol=1e-8,rel_tol=1e-8)
        comparison[key]={
          "cohort_mean_ton_TS_ha":weighted,
          "block_mean_min_ton_TS_ha":min(b[key] for b in rows),
          "block_mean_max_ton_TS_ha":max(b[key] for b in rows),
          "positive_blocks":sum(b[key]>0 for b in rows),
          "total_blocks":6,
          "range_not_a_biological_growth_range":True
        }
    output={
      "status":"REAL_GEOGRAPHIC_SOURCE_PRODUCT_HETEROGENEITY_NO_COASTAL_DISTANCE_YET",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "block_size_m":20000,"exact_pilot_cells":75423,
      "cohort_area_ha":75423*.0625,"blocks":rows,
      "contrasts":comparison,
      "pre_registered_coast_hypotheses":{
        "H1":"Product-contrast and, only after independent calibration, biological biomass increment may vary along distance to actual marine coastline.",
        "H2":"Potential intermediate inland optimum; very exposed nearest-coast sites could be shorter/wind-limited.",
        "H3":"Apparent gradient may disappear or reverse after holding stand age, species mix, raw site index, management, scanning dates and baseline stock constant."
      },
      "required_source_for_distance":"Marine coastline/marine water polygon with VERIFIED source CRS, usable license, timestamp, and coastal islands/archipelago; inland lakes MUST NOT count as marine coastline.",
      "candidate_source":"SMHI Havsomraden SVAR2016 shapefile, subject to provider use conditions including possible Lantmateriet agreement",
      "candidate_source_url":"https://opendata-download.smhi.se/svar/Havsomraden_2016.zip",
      "shoreline_license_and_geometry_verified_for_this_research":False,
      "actual_distance_to_marine_coast_computed":False,
      "20000m_block_is_not_coastal_zone":True,
      "wind_exposure_directly_measured":False,
      "site_index_units_and_time_certified":False,
      "2025_model_ages_prospective_predictors":False,
      "no_registered_harvest_proves_no_forest_disturbance":False,
      "model_product_contrast_is_observed_biomass_growth":False,
      "field_validation_completed":False,
      "test_specification":[
        "At exact real 25m cells, compute metric Euclidean distance to validated SEA boundary, never distance to arbitrary river/lake nor bounding box.",
        "Marine-distance zones: 0-1km, 1-3km, 3-10km, 10-25km, >=25km; require >=100 cells and >=3 distinct 20km blocks before claiming zone pattern.",
        "Test 2015-2018 and 2018-2025 product differences separately; reference 2015/2018/2025 product levels and 2015 tree species fraction and raw pine/spruce SIS.",
        "Use location-matched age/species/site-index strata and 20km spatial block heldouts; 2025 age permitted for retrospective diagnostic only.",
        "Test distance nonlinear (hump-shaped) and alternative linear/no-effect models; avoid scanning multiple cutoffs for significance.",
        "Separate real plot-calibrated biological increment from raster product contrast; do not make a physical conclusion until independently validated."
      ],
      "decision":"CONFIRMED_GEOGRAPHIC_PRODUCT_HETEROGENEITY; MARINE_COAST_DISTANCE_AND_PHYSICAL_GROWTH_HYPOTHESIS_UNTESTED"
    }
    out=ROOT/"docs/data/biomass_geographic_coast_hypothesis_260.json"
    out.write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_GEOGRAPHIC_SOURCE_PRODUCT_BLOCKS_260",len(rows),75423)
if __name__=="__main__":
    main()
