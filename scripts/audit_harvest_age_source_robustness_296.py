#!/usr/bin/env python3
"""PR296: source-year and harvest-cohort audit for PR295 real raster results.

Compares source-model ages within the SAME registered cut-year population;
the 2015 cohort is a subset of 2018 and not an independent experiment.
Age means are available for age+volume paired cells, never all cut pixels.
"""
import argparse,json,math
from collections import Counter
from pathlib import Path

def check(ok,why):
    if not ok: raise ValueError(why)
def weighted(records,key,weight):
    n=sum(int(r[weight]) for r in records)
    return sum(float(r[key])*r[weight] for r in records if r.get(key) is not None)/n if n else None
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    x=json.loads(args.source.read_text(encoding="utf-8"))
    check(x["status"]=="DATE_VALID_PREHARVEST_HISTORICAL_AGE_AND_VOLUME_295_PRODUCT_DIAGNOSTIC_NOT_GROWTH","Unexpected PR295 artifact")
    check(x["analysis_crs"]=="EPSG:3006" and x["full_raster_grid_reprojection_performed"],"Original age/volume grid not genuinely aligned")
    check(x["biomass_anchors"]==[2015,2018],"Wrong anchor years")
    check(x["age_raster_years"]==[2000,2005,2010],"Age source-year set changed")
    by_year={(r["anchor"],r["cut_year"]):r for r in x["cut_years"]}
    check(len(by_year)==len(x["cut_years"]),"Duplicated year records")
    summaries={}
    for anchor in (2015,2018):
        rows=[r for r in x["cut_years"] if r["anchor"]==anchor]
        grouped={k:Counter() for k in ("2004_2009","2010_2015","2016_2018")}
        for r in rows:
            yr=int(r["cut_year"])
            group="2004_2009" if yr<=2009 else "2010_2015" if yr<=2015 else "2016_2018"
            if r.get("recorded_cut_cells",0)+r.get("missing_preharvest_age",0)==0:continue
            for key in ("recorded_cut_cells","valid_preharvest_age","valid_same_year_volume",
                        "both_age_volume","predicted_age_at_cut_sum","predicted_age_at_cut_sq_sum",
                        "age_below_65","age_65_to_79","age_80_to_99","age_100_or_more",
                        "age_within_15_of_80","age_before_first_known_harvest_registration",
                        "missing_preharvest_age",
                        "chosen_age_source_2000","chosen_age_source_2005","chosen_age_source_2010"):
                grouped[group][key]+=r.get(key,0)
        data={}
        for name,c in grouped.items():
            n=int(c["both_age_volume"]);cut=int(c["recorded_cut_cells"]+c["missing_preharvest_age"])
            sources={str(y):int(c.get("chosen_age_source_"+str(y),0)) for y in (2000,2005,2010)}
            check(sum(sources.values())==c["recorded_cut_cells"],"Historical age-source closure")
            check(sum(int(c[k]) for k in ("age_below_65","age_65_to_79","age_80_to_99","age_100_or_more"))==n,"Age class closure")
            data[name]={
              "registered_cut_cells":cut,
              "pre_event_age_valid":int(c["valid_preharvest_age"]),
              "age_volume_paired":n,
              "paired_fraction":n/cut if cut else None,
              "source_year_count":sources,
              "source2000_share_of_valid_age":sources["2000"]/c["recorded_cut_cells"] if c["recorded_cut_cells"] else None,
              "mean_projected_age_for_paired":c["predicted_age_at_cut_sum"]/n if n else None,
              "fraction_below_65":c["age_below_65"]/n if n else None,
              "fraction_65_to_79":c["age_65_to_79"]/n if n else None,
              "fraction_80_to_99":c["age_80_to_99"]/n if n else None,
              "fraction_100_plus":c["age_100_or_more"]/n if n else None,
              "fraction_age_65_to_95":c["age_within_15_of_80"]/n if n else None
            }
        total=x["by_anchor"][str(anchor)]
        check(sum(v["registered_cut_cells"] for v in data.values())==total["total_registered_cut_cells"],"Anchor population closure")
        check(sum(v["age_volume_paired"] for v in data.values())==total["both_age_volume"],"Paired cell closure")
        summaries[str(anchor)]={"by_cut_period":data,
            "all_registered_cut_cells":total["total_registered_cut_cells"],
            "all_age_volume_paired":total["both_age_volume"],
            "all_paired_mean_projected_age":total["mean_projected_age_for_paired_cells"],
            "age_prior_80_is_empirically_validated":False}
    overlap=[]
    for yr in range(2004,2016):
        a,b=by_year.get((2015,yr)),by_year.get((2018,yr))
        if not a or not b:continue
        # Same underlying event raster but different valid biomass masks:
        # only compare totals/overlap, never pretend independent matched cells.
        overlap.append({"cut_year":yr,
                        "SLU2015_selected_cut_cells":a.get("recorded_cut_cells",0)+a.get("missing_preharvest_age",0),
                        "SGD2_selected_cut_cells":b.get("recorded_cut_cells",0)+b.get("missing_preharvest_age",0),
                        "SLU2015_mean_age_on_paired":a.get("mean_projected_age_for_paired_cells"),
                        "SGD2_mean_age_on_paired":b.get("mean_projected_age_for_paired_cells"),
                        "is_exactly_same_cell_cohort_verified":False})
    check(len(overlap)>0,"No shared harvest-year periods")
    report={"status":"REAL_PR295_HARVEST_AGE_SOURCE_YEAR_AND_CUT_PERIOD_SENSITIVITY_296_NOT_FIELD_VALIDATION",
        "source_run":48751367146,"source_artifact":"real-date-valid-preharvest-age-and-volume-295",
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "true_registered_harvest_years_used":True,
        "harvest_cut_subsets_across_anchors_not_independent":True,
        "identical_cut_year_is_not_proof_of_identical_biomass_cohort":True,
        "age_at_cut_is_extrapolated_from_modelled_product":True,
        "source2000_prior_unrecorded_2000_2002_harvest_risk":True,
        "age_difference_between_anchor_groups_is_true_shift_in_felling_age":False,
        "annual_age_estimates_from_age_rasters_are_field_measurements":False,
        "age80_is_measured_mean":False,
        "summary":summaries,
        "shared_cut_year_comparison":overlap,
        "decision":"Inspect source2000 dependence and within-harvest-period distribution. Do not select V4 based solely on pooled 65.9 vs 84.5 years: anchors have different eligible biomass cells and temporal cut cohorts. If age source product inconsistencies remain unresolved, retain 65/80/100 uncertainty and stop new physical model version."
        }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_PR295_COHORT_SOURCE_CLOSURE_296")
    for anchor,s in summaries.items():
        print("PR296_HARVEST_AGE_CUT_PERIODS",anchor,json.dumps(s["by_cut_period"],ensure_ascii=False))
    print("PASS_NON_INDEPENDENT_ANCHOR_COHORT_WARNINGS_296")
if __name__=="__main__":
    main()
