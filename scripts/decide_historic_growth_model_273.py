#!/usr/bin/env python3
"""PR273: choose a date-safe historical biomass growth route from actual #271/#272.

No new growth coefficient, no invented pre-cut biomass, no treating independently
modelled age maps as longitudinal observations. Uses published full-city numbers.
"""
import argparse,json,math
from pathlib import Path

AGE_PAIRS=("age_2000_2005","age_2005_2010","age_2000_2010")
ANCHORS=(2015,2018)
SAMPLE_YEARS={2015:range(2003,2016),2018:range(2003,2019)}
MAX_MAE_YEARS=10.0
MIN_WITHIN_TEN_SHARE=.70
MAX_AGE_DECREASE_SHARE=.10

def require(test,why):
    if not test:raise ValueError(why)

def quality_bucket(cohort):
    out={}
    for pair in AGE_PAIRS:
        count=cohort[pair+"_pairs"]
        require(count>0,"No actual paired age cells for "+pair)
        within=cohort[pair+"_within_10"]/count
        decreasing=cohort[pair+"_later_age_lower"]/count
        mae=cohort[pair+"_mae_from_elapsed_years"]
        rmse=cohort[pair+"_rmse_from_elapsed_years"]
        pass_gate=(mae<=MAX_MAE_YEARS and within>=MIN_WITHIN_TEN_SHARE
                   and decreasing<=MAX_AGE_DECREASE_SHARE)
        out[pair]={
          "paired_cells":count,
          "mean_offset_from_elapsed_years":cohort[pair+"_mean_deviation_from_elapsed_years"],
          "mean_abs_offset_years":mae,"root_mean_sq_offset_years":rmse,
          "share_within_plus_minus_10_years":within,
          "share_age_decreased":decreasing,
          "date_consistency_pass":bool(pass_gate)}
    return out

def analyze(anchor_source,age_source):
    require(anchor_source["status"]=="REAL_FULL_CITY_2015_2018_NUMERIC_ANCHOR_STOCK_BY_HARVEST_271_NOT_HISTORICAL_GROWTH","PR271 invalid")
    require(age_source["status"]=="REAL_FULL_FOREST_2015_2018_ANCHOR_HISTORIC_AGE2000_2005_2010_COVERAGE_NOT_GROWTH_272","PR272 invalid")
    require(anchor_source["analysis_crs"]==age_source["analysis_crs"]=="EPSG:3006","Analysis CRS differs")
    require(anchor_source["cell_size_m"]==age_source["cell_size_m"]==25,"Target raster cell differs")
    require(anchor_source["full_strict_NMD2018_forest_cells"]==age_source["strict_forest_cells"]==1425058,"Not same full forest cohort")
    require(anchor_source["anchor_products_are_separate_not_component_harmonized"],"Products unexpectedly harmonized")
    require(age_source["source_age_grids_fully_reprojected_to_actual_analysis_grid"],"No full raster reprojection")
    require(age_source["age_native_crs"]=="EPSG:3021","Unexpected age source CRS")
    require(not age_source["2025_data_used"] and anchor_source["no_2025_or_SGD3_inputs"],"Future data leakage")
    require(not age_source["physical_historical_growth_model_approved"] and anchor_source["no_historical_biomass_or_growth_estimated"],"Unexpected physical estimate")
    results=[]
    for anchor in ANCHORS:
        arow=next(x for x in anchor_source["annual"] if x["anchor"]==anchor and x["target_year"]==2003)
        age=next(x for x in age_source["by_anchor_and_harvest_cohort"] if x["anchor"]==anchor and x["group"]=="clean_after_2003")
        eligible=arow["no_registered_intervening_cut"]
        require(eligible==age["eligible_anchor_cells"],"Numerical source differs from age candidate cohort")
        require(eligible>1000000,"Unexpected reduction of all-city cohort")
        require(arow["raw_anchor_density_sum_no_registered_intervening_cut"]>0,"No real stock anchoring")
        require(arow["undated_unknown"]==34,"Unexpected undated source cohort")
        # Note: an age2000 raster predates the 2003 start of registered cuts.
        # Coverage does NOT prove that its older stand persisted through 2003.
        n3=age["all_three_age_valid"]
        require(0<n3<=min(age["age_"+str(y)+"_valid"] for y in (2000,2005,2010)), "Triple overlap impossible")
        quality=quality_bucket(age)
        all_pass=all(v["date_consistency_pass"] for v in quality.values())
        blocks=[b for b in age_source["geographic_20km_blocks"]
                if b["anchor"]==anchor and b["group"]=="clean_after_2003"]
        require(sum(b["eligible_anchor_cells"] for b in blocks)==eligible,"Block eligibility fails")
        require(sum(b["all_three_age_valid"] for b in blocks)==n3,"Block triple-age closure fails")
        observed=0
        block_q=[]
        for b in blocks:
            if b["eligible_anchor_cells"]==0:continue
            observed+=1
            q={
                "east_block":b["east_block"],"north_block":b["north_block"],
                "eligible_cells":b["eligible_anchor_cells"],
                "age2010_coverage_fraction":b["age_2010_valid"]/b["eligible_anchor_cells"],
                "three_age_coverage_fraction":b["all_three_age_valid"]/b["eligible_anchor_cells"]}
            for pair in AGE_PAIRS:
                n=b[pair+"_pairs"]
                q[pair+"_pairs"]=n
                q[pair+"_share_within_10"]=b[pair+"_within_10"]/n if n else None
                q[pair+"_share_decrease"]=b[pair+"_later_age_lower"]/n if n else None
            block_q.append(q)
        require(observed>0,"No reported geography")
        results.append({
            "anchor":anchor,"target_year":2003,
            "eligible_registered_nonharvest_cells":eligible,
            "eligible_area_ha":eligible*.0625,
            "actual_anchor_source_density_sum":arow["raw_anchor_density_sum_no_registered_intervening_cut"],
            "actual_anchor_source_mean_density":arow["raw_anchor_density_sum_no_registered_intervening_cut"]/eligible,
            "historical_age2000_available_cells":age["age_2000_valid"],
            "historical_age2005_available_cells":age["age_2005_valid"],
            "historical_age2010_available_cells":age["age_2010_valid"],
            "historical_age2010_coverage":age["age_2010_valid"]/eligible,
            "all_three_age_products_valid_cells":n3,
            "all_three_age_coverage":n3/eligible,
            "age_date_coherence":quality,
            "all_three_pair_consistency_gates_pass":all_pass,
            "date_coherence_blocks_calibrating_age_differences_as_growth":not all_pass,
            "regional_20km_blocks":block_q
        })
    # These are criterion checks, not empirically calibrated uncertainty intervals.
    return {
     "status":"REAL_FULL_CITY_HISTORIC_AGE_SOURCE_SELECTION_DECISION_273_NO_PHYSICAL_BACKCAST",
     "sources":["docs/data/biomass_full_forest_numeric_anchor_stock_271.json",
                "docs/data/biomass_full_forest_historic_age_272.json"],
     "analysis_crs":"EPSG:3006","analysis_cell_m":25,
     "original_age_crs":"EPSG:3021","original_age_cell_m":25,
     "full_age_raster_reprojection_verified_by_272":True,
     "max_mean_abs_age_year_deviation_for_gate":MAX_MAE_YEARS,
     "min_share_within_plus_minus10_for_gate":MIN_WITHIN_TEN_SHARE,
     "max_age_decrease_fraction_for_gate":MAX_AGE_DECREASE_SHARE,
     "age_thresholds_are_explicit_screening_policy_not_statistical_certainty":True,
     "anchor_results":results,
     "direct_age2000_2005_2010_differences_allowed_as_empirical_growth":False,
     "age2010_allowed_as_historical_model_proxy_with_validation_only":True,
     "age2010_is_observed_stand_age_verified":False,
     "anchor_products_are_physically_harmonized":False,
     "year2000_2002_harvest_evidence_complete":False,
     "independent_field_calibration_completed":False,
     "actual_historical_biomass_for_2000_or_2003_estimated":False,
     "actual_felled_biomass_estimated":False,
     "2025_data_in_model":False,
     "physical_v2_approved":False,
     "decision":{
       "M0":"Preserve source product 2015/2018 mapped stock without pretending to infer 2003; separate raw product anchors.",
       "M1":"Next: derive testable candidate structural backcast from each anchor's compatible diameter/height/basal area/site index and a specified dated growth function; evaluate on same original pixels in spatial 20km held-out blocks.",
       "M2":"Only if independent field plots or source-consistent structure constraints exist: add verified past stand age and SIS as predictors, with missingness classes and blind holdout. Do not fit age increment using the discontinuous source-age products.",
       "harvested":"Keep pre-event stand biomass UNKNOWN pending dated pre-event stand model/archival observation; no invert through reset.",
       "years_2000_2002":"Show separately as extrapolation sensitivity only, never observed harvest-controlled history.",
       "stop":"Do not issue annual physical biomass or average two source products unless system boundaries, independent calibration and block generalization are validated."
     }
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--anchor271",type=Path,required=True)
    p.add_argument("--ages272",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=analyze(json.loads(a.anchor271.read_text(encoding="utf-8")),
              json.loads(a.ages272.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_HISTORIC_AGE_DECISION_273",[(x["anchor"],x["all_three_pair_consistency_gates_pass"]) for x in o["anchor_results"]])

if __name__=="__main__":main()
