#!/usr/bin/env python3
"""PR347. Sensitivity of descriptive species matching from VERIFIED PR346 aggregates.

No original raster is redownloaded: 1,284 disjoint, actual 25m/20km x modeled
age x source2015 raw HGV x modeled volume-dominance cell aggregates from PR346
are already pixel-verified. This is a deterministic re-aggregation, not a new
original-raster experiment, field validation, inference or causal adjustment.

For each common stratum, all 4 modeled species groups must have >=threshold
cells. Within-stratum standardized species deltas use identical pooled weights
across species. Selection = raw(common support) - raw(full population).
Standardization = weighted(common support) - raw(common support).
These are arithmetic contrasts on two different populations, NOT independent
causal mechanisms. Blocks are excluded one at a time as a sensitivity check;
leave-one-block-out spread is NOT a confidence interval.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

SOURCE346 = "REAL_MATCHED_SPECIES_HEIGHT_AGE_BLOCK_PRODUCT_DIAGNOSTIC_346_NO_CAUSAL_OR_FIELD_TRUTH"
SOURCE345 = "REAL_PAIRED_SPECIES_VOLUME_DOMINANCE_RAW_HEIGHT_PRODUCT_DIFFERENCES_345_NO_FIELD_TRUTH"
STATUS = "VERIFIED_PR346_REAL_AGGREGATE_MATCH_THRESHOLD_LOBO_347_NOT_CAUSAL"
TOTAL = 1286044
THRESHOLDS = (10,30,50,100)
SPECIES = (0,1,2,3)
SPECIES_LABELS = ("Tall","Gran","Lov","Blandad")
FIELD = "mean_SGD2_minus_SLU2015_tTS_ha"


def require(condition,reason):
    if not condition: raise ValueError(reason)


def parse_source(report,pr345):
    require(report.get("status")==SOURCE346 and pr345.get("status")==SOURCE345,
            "Official PR345/346 published source status changed")
    require(report.get("analysis_crs")=="EPSG:3006"
            and report.get("cell_size_m")==25
            and report.get("locked_population_cells")==TOTAL
            and report.get("source_pairing_mass_conserved") is True
            and report.get("all_original_rasters_fully_reprojected_to_actual_working_grid") is True
            and report.get("no_independent_field_accuracy_estimated") is True
            and report.get("V4_authorized") is False,
            "Required actual raster verification lineage changed")
    rows=report["matching_source"]["joint_full_cells"]
    require(len(rows)==report["matching_source"]["total_classes"]==1284,
            "PR346 partition count changed")
    by_group=defaultdict(dict)
    seen=set()
    source_counts=0
    source_sums=[0.,0.,0.]
    per_species=defaultdict(lambda:[0,0.])
    for row in rows:
        block=int(row["block"])
        age=int(row["age2010_class"])
        height=int(row["height2015_raw_class"])
        species=int(row["species2015_volume_class"])
        key=(block,age,height)
        require(0<=age<=4 and 0<=height<=5 and 0<=species<=4,
                "Invalid real source model class")
        require((key,species) not in seen,"Duplicate PR346 source class")
        seen.add((key,species))
        metric=row["metric"]
        n=int(metric["n"])
        require(n>0 and math.isfinite(float(metric[FIELD])),
                "Missing real cell counts or delta")
        require(int(metric["SGD2_higher_cell_count"])
                +int(metric["SLU2015_higher_cell_count"])
                +int(metric["equal_cell_count"])==n,
                "Actual cell polarity distribution not closed")
        require(math.isclose(metric[FIELD],
                metric["mean_SGD2_tTS_ha"]-metric["mean_SLU2015_tTS_ha"],
                abs_tol=1e-7),"Source product delta not closed")
        by_group[key][species] = (n,float(metric[FIELD]))
        source_counts+=n
        for idx,fld in enumerate(("mean_SLU2015_tTS_ha",
                                  "mean_SGD2_tTS_ha",FIELD)):
            source_sums[idx]+=n*float(metric[fld])
        per_species[species][0]+=n
        per_species[species][1]+=n*float(metric[FIELD])
    require(source_counts==TOTAL,"PR346 locked cell sum no longer closes")
    require(math.isclose(source_sums[0]/TOTAL,
            report["overall"]["mean_SLU2015_tTS_ha"],abs_tol=1e-7)
            and math.isclose(source_sums[1]/TOTAL,
            report["overall"]["mean_SGD2_tTS_ha"],abs_tol=1e-7)
            and math.isclose(source_sums[2]/TOTAL,
            report["overall"][FIELD],abs_tol=1e-7),
            "Full source raw biomass mass identity broken")
    src345={int(x["code"]):x["metric"] for x in pr345["groups"]["species2015_volume"]}
    require(set(src345)==set(per_species)=={0,1,2,3,4},
            "Original species including missing class changed")
    for s,(n,total_delta) in per_species.items():
        require(n==src345[s]["n"] and math.isclose(
          total_delta/n,src345[s][FIELD],abs_tol=1e-7),
          "Classwise #345 original species source contradiction")
    return by_group,per_species


def evaluate(by_group,full_species,threshold,excluded_block=None):
    matched=[]
    for key,by_species in sorted(by_group.items()):
        if excluded_block is not None and key[0]==excluded_block:
            continue
        if all(sp in by_species and by_species[sp][0]>=threshold
               for sp in SPECIES):
            matched.append((key,by_species))
    if not matched:
        return {
            "threshold":threshold,
            "excluded_block":str(excluded_block) if excluded_block is not None else None,
            "matched_strata":0,"matched_cells":0,"matched_fraction_full":0.,
            "matched_20km_blocks":0,"estimable":False,"species":[],
            "contrasts_to_pine":[]}
    pooled_total=sum(sum(by[s][0] for s in SPECIES) for _,by in matched)
    species_rows=[]
    for sp,label in zip(SPECIES,SPECIES_LABELS):
        own_n=sum(by[sp][0] for _,by in matched)
        weighted_numerator=sum(
            sum(by[s][0] for s in SPECIES)*by[sp][1]
            for _,by in matched)
        raw_numerator=sum(by[sp][0]*by[sp][1] for _,by in matched)
        unadjusted_full=full_species[sp][1]/full_species[sp][0]
        unadjusted_common=raw_numerator/own_n
        standardized=weighted_numerator/pooled_total
        species_rows.append({
            "species_code":sp,"species":label,
            "full_species_cells":int(full_species[sp][0]),
            "common_support_species_cells":own_n,
            "common_support_fraction_of_species":own_n/full_species[sp][0],
            "unadjusted_full_tTS_ha":unadjusted_full,
            "unadjusted_common_support_tTS_ha":unadjusted_common,
            "standardized_common_support_tTS_ha":standardized,
            "selection_contrast_common_minus_full_tTS_ha":unadjusted_common-unadjusted_full,
            "standardization_contrast_standardized_minus_common_raw_tTS_ha":standardized-unadjusted_common,
            "sum_of_two_contrasts_equals_standardized_minus_full":True,
        })
    pine=species_rows[0]["standardized_common_support_tTS_ha"]
    contrasts=[{"species":row["species"],
                "standardized_minus_tall_tTS_ha":row["standardized_common_support_tTS_ha"]-pine}
                for row in species_rows[1:]]
    return {
        "threshold":threshold,
        "excluded_block":str(excluded_block) if excluded_block is not None else None,
        "matched_strata":len(matched),
        "matched_cells":pooled_total,
        "matched_fraction_full":pooled_total/TOTAL,
        "matched_20km_blocks":len({group[0] for group,_ in matched}),
        "estimable":True,
        "species":species_rows,
        "contrasts_to_pine":contrasts,
    }


def run(pr346,pr345):
    groups,raw=parse_source(pr346,pr345)
    original_blocks=sorted({key[0] for key in groups})
    require(len(original_blocks)==17,"Original 17 geographic 20km blocks missing")
    levels=[]
    for threshold in THRESHOLDS:
        baseline=evaluate(groups,raw,threshold)
        loo=[]
        for block in original_blocks:
            subset=evaluate(groups,raw,threshold,excluded_block=block)
            if subset["estimable"]:
                loo.append({
                    "excluded_20km_block":str(block),
                    "matched_strata":subset["matched_strata"],
                    "matched_cells":subset["matched_cells"],
                    "matched_fraction_full":subset["matched_fraction_full"],
                    "standardized_tTS_ha_by_species":[
                        s["standardized_common_support_tTS_ha"]
                        for s in subset["species"]],
                    "blandad_minus_tall_tTS_ha":
                        subset["species"][3]["standardized_common_support_tTS_ha"]
                        -subset["species"][0]["standardized_common_support_tTS_ha"]
                })
        baseline["leave_one_20km_block_out"]={
            "evaluated_blocks":len(original_blocks),
            "estimable_exclusions":len(loo),
            "results":loo,
            "blandad_minus_tall_min_tTS_ha":min(
                (x["blandad_minus_tall_tTS_ha"] for x in loo),default=None),
            "blandad_minus_tall_max_tTS_ha":max(
                (x["blandad_minus_tall_tTS_ha"] for x in loo),default=None),
            "range_is_statistical_confidence_interval":False,
        }
        levels.append(baseline)
    old=pr346["matched_species"]
    at30=next(x for x in levels if x["threshold"]==30)
    require(at30["matched_strata"]==old["eligible_matched_strata"]
            and at30["matched_cells"]==old["eligible_source_cells"],
            "PR346 published 30-cell common support differs")
    for s,record in enumerate(old["species_standardized"]):
        check=at30["species"][s]
        require(check["species_code"]==record["species_code"]
                and check["common_support_species_cells"]==record["cells_of_species_within_common_support"]
                and math.isclose(check["standardized_common_support_tTS_ha"],
                record["standardized_mean_product_delta_tTS_ha"],abs_tol=1e-8),
                "Recomputed PR346 actual standardization does not match")
    for i,x in enumerate(levels):
        require(x["estimable"],"No four-species matched strata at threshold "+str(x["threshold"]))
        require(i==0 or x["matched_cells"]<=levels[i-1]["matched_cells"],
                "Common support must not grow when tightening threshold")
        for r in x["species"]:
            require(math.isclose(
                r["unadjusted_full_tTS_ha"]
                +r["selection_contrast_common_minus_full_tTS_ha"]
                +r["standardization_contrast_standardized_minus_common_raw_tTS_ha"],
                r["standardized_common_support_tTS_ha"],abs_tol=1e-9),
                "Selection/standardization accounting not additive")
    return {
        "status":STATUS,
        "source_file":"docs/data/matched_biomass_species_height_346.json",
        "source_status":SOURCE346,
        "source_345_status":SOURCE345,
        "input_is_verified_real_pixel_aggregate_not_new_raster_run":True,
        "original_raster_grid_crs":"EPSG:3006",
        "original_raster_grid_cell_size_m":25,
        "original_20km_blocks":17,
        "locked_population_cells":TOTAL,
        "source_full_joint_strata":len(pr346["matching_source"]["joint_full_cells"]),
        "thresholds":list(THRESHOLDS),
        "same_matching_covariates_all_thresholds":[
            "20km_block","modelled_age2010_class","SLU2015_raw_HGV_class"],
        "all_four_species_required_in_each_stratum":True,
        "standardization_uses_identical_pooled_stratum_weights":True,
        "unknown_species_excluded_only_from_matching_not_total":True,
        "selection_and_standardization_are_descriptive_not_causal":True,
        "LOBO_range_is_not_confidence_interval":True,
        "original_2010_age_is_field_age":False,
        "original_HGV_raw_values_proven_metres":False,
        "field_error_accuracy_estimated":False,
        "true_growth_inferred":False,
        "A0_A1_A2_physical_ranking_authorized":False,
        "V4_authorized":False,"V2_V3_changed":False,
        "sensitivity":levels,
        "decision":"NO_FIELD_VALIDATION_NO_CAUSAL_SOURCE_CORRECTION_NO_V4"
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--prior346",type=Path,required=True)
    p.add_argument("--prior345",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    output=run(json.loads(a.prior346.read_text(encoding="utf-8")),
               json.loads(a.prior345.read_text(encoding="utf-8")))
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                        encoding="utf-8")
    print("PASS_REAL_PR346_AGGREGATE_SENSITIVITY_347",json.dumps([
        {"threshold":v["threshold"],"cells":v["matched_cells"],
         "strata":v["matched_strata"],"blocks":v["matched_20km_blocks"]}
        for v in output["sensitivity"]]))


if __name__=="__main__":
    main()
