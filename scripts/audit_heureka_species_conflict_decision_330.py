#!/usr/bin/env python3
"""PR330: reproducible SOURCE-PROXY disagreement on exact 932539 cells.

Derived solely from the REAL PR327 and PR329 accepted aggregate JSON,
not a new raster, field accuracy estimate, species area G, or physical growth.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

N = 932539
LOCKED = 1286044
STATUS327 = ("REAL_2018_NMD_CROWN_COVER_2010_SLU_MODELLED_AGE_SPECIES_"
             "LOCKED_HEUREKA_CANDIDATES_327_NOT_GROWTH")
STATUS328 = ("REAL_SLU2015_SPECIES_VOLUME_VS_NMD2018_2010_ON_EXACT_LOCKED_"
             "HEUREKA_CANDIDATES_328_NOT_GROWTH")
PINE_NMD = "NMD2018_pine_cover_majority"
SPRUCE_NMD = "NMD2018_spruce_cover_majority"
DECID_NMD = "NMD2018_deciduous_cover_majority"
PINE2015 = "SLU2015_pine_dominant_ge60pct_total_modelled_volume"
SPRUCE2015 = "SLU2015_spruce_dominant_ge60pct_total_modelled_volume"
DECID2015 = "SLU2015_deciduous_dominant_ge60pct_total_modelled_volume"
MIXED2015 = "SLU2015_no_single_ge60pct_volume_species"
PINE2010 = "pine_dominant_model2010"
SPRUCE2010 = "spruce_dominant_model2010"
AGE = ("age2010_0_39", "age2010_40_79", "age2010_80_119", "age2010_120plus")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pct(n, denom):
    return round(100.0 * n / denom, 5) if denom else None


def load(path):
    d=json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(d, dict), "Source JSON not an object")
    return d


def same_counts(observed, expected):
    """Treat explicit real-source zero classes as true zero, not missing data."""
    return (set(observed).issubset(set(expected))
            and all(observed[k] == v for k,v in expected.items())
            and sum(observed.values()) == sum(expected.values()))


def analyze(a,b):
    require(a["status"]==STATUS327 and b["status"]==STATUS328,
            "Original published real-source statuses not verified")
    require(a["exact_original_locked_forest_cells"]==LOCKED
            and b["locked_forest_cells"]==LOCKED
            and a["candidate_cells_with_G_both_M3_HGVSGD2_ge7m"]==N
            and b["candidate_count"]==N,
            "Full 1286044 forest / 932539 candidate population changed")
    require(b["source_real_pr317_run"]==49233725641
            and b["source_real_pr326_run"]==49307979898,
            "PR329 result not linked to genuine native-source audits")
    require(a["analysis_crs"]=="EPSG:3006" and a["cell_size_m"]==25
            and b["analysis_crs"]=="EPSG:3006" and b["cell_size_m"]==25
            and b["all_source_rasters_fully_reprojected_to_real_25m_target_grid"]
            and b["native_NMD_classes_binarized_before_full_raster_reprojection"],
            "Real native raster reprojected target-grid proof missing")
    require(a["candidate_cells_with_both_HGV_ge7m"]==927942
            and b["original_both_anchor_height_ge7m"]==927942,
            "Both anchor height condition changed")
    require(b["SLU2015_modelled_source_closed_on_candidate_cells"]==N,
            "Real SLU2015 component to total check not passed on all cells")
    require(b["source_species_field_validation_completed"] is False
            and b["stand_species_basal_area_fractions_verified"] is False
            and b["independent_observed_annual_biomass_increment"] is False
            and b["new_physical_growth_model_V4_authorized"] is False
            and b["V2_V3_changed"] is False,
            "Scientific stop rules in original PR329 have changed")
    marg2015=b["SLU2015_modelled_source_volume_class_counts"]
    margNMD=b["NMD2018_cover_majority_counts"]
    marg2010=b["SLU2010_modelled_species_counts"]
    margAge=b["SLU2010_modelled_age_counts"]
    for column, prev in (
        (margNMD,a["candidate_NMD2018_cover_majority_counts"]),
        (marg2010,a["candidate_SLU2010_modelled_species_counts"]),
        (margAge,a["candidate_SLU2010_modelled_age_counts"]),
    ):
        require(column==prev and sum(column.values())==N,
                "Original PR327 / PR329 same-cell marginal discrepancy")
    require(sum(marg2015.values())==N, "2015 classes not exhaustive")
    data=b["joint_NMD2018_x_SLU2015vol_x_SLU2010vol_x_SLU2010age"]
    require(isinstance(data,list) and data, "Real 4-way source-cell matrix missing")
    nmd=Counter();s2015=Counter();s2010=Counter();age=Counter()
    pair=Counter();spruce_by_age=defaultdict(Counter)
    three=Counter()
    for row in data:
        n=row["NMD2018_forest_cover"]
        v=row["SLU2015_vol_species_class"]
        s=row["SLU2010_vol_species_class"]
        ag=row["SLU2010_age_class"]
        ct=row["candidate_cells"]
        require(type(ct) is int and ct>0,"Invalid real joint source-cell count")
        nmd[n]+=ct;s2015[v]+=ct;s2010[s]+=ct;age[ag]+=ct
        pair[(n,v)]+=ct
        three[(n,v,s)]+=ct
        if n==SPRUCE_NMD:
            spruce_by_age[ag]["NMD_spruce"]+=ct
            if v==SPRUCE2015:spruce_by_age[ag]["SLU2015_spruce"]+=ct
            elif v==PINE2015:spruce_by_age[ag]["SLU2015_pine"]+=ct
            elif v==MIXED2015:spruce_by_age[ag]["SLU2015_no_dominance"]+=ct
            elif v==DECID2015:spruce_by_age[ag]["SLU2015_deciduous"]+=ct
            else:
                raise ValueError("Non-classified 2015 component on NMD spruce")
    require(same_counts(nmd,margNMD) and same_counts(s2015,marg2015)
            and same_counts(s2010,marg2010) and same_counts(age,margAge),
            "True joint source matrix does not reproduce original four margins, including explicit zero classes")
    require(sum(pair.values())==N, "True NMD x SLU2015 cell matrix unclosed")
    source_conf=b["source_model_concordance_counts"]
    matched = pair[(PINE_NMD,PINE2015)]+pair[(SPRUCE_NMD,SPRUCE2015)]
    require(matched==source_conf["nmd2018_slu2015_same_pine_or_spruce"],
            "Genuine PR329 conifer agreement changed")
    require(pair[(PINE_NMD,PINE2015)]==248715
            and pair[(SPRUCE_NMD,SPRUCE2015)]==15070
            and pair[(SPRUCE_NMD,PINE2015)]==37672
            and pair[(SPRUCE_NMD,MIXED2015)]==117087
            and margNMD[SPRUCE_NMD]==169918
            and marg2015[SPRUCE2015]==16727,
            "Unexpected change to key actual PR329 spruce discrepancy")
    nmd_spruce=margNMD[SPRUCE_NMD]
    require(sum(spruce_by_age[a]["NMD_spruce"] for a in AGE)==nmd_spruce,
            "Original modelled age by NMD spruce does not close")

    original_blocks = {
        (int(x["east_block"]),int(x["north_block"])):x
        for x in b["20km_blocks"]
    }
    prev_blocks = {
        (int(x["east_block"]),int(x["north_block"])):x
        for x in a["by_20km_block"]
    }
    require(len(original_blocks)==len(prev_blocks)==17
            and set(original_blocks)==set(prev_blocks),
            "Original geographic 20km blocks not identical")
    original_joint=b["20km_joint_NMD2018_x_SLU2015vol_x_SLU2010vol_x_SLU2010age"]
    block_counter=defaultdict(Counter)
    for row in original_joint:
        key=(int(row["east_block"]),int(row["north_block"]))
        require(key in original_blocks,"Extra geographic block in true joint cells")
        cell=row["candidate_cells"]
        require(type(cell) is int and cell>0,"Invalid real block joint cell count")
        block_counter[key]["total"]+=cell
        if row["NMD2018_forest_cover"]==SPRUCE_NMD:
            block_counter[key]["NMD_spruce"]+=cell
            if row["SLU2015_vol_species_class"]==SPRUCE2015:
                block_counter[key]["joint_spruce"]+=cell
            if row["SLU2015_vol_species_class"]==PINE2015:
                block_counter[key]["NMD_spruce_SLU2015_pine"]+=cell
            if row["SLU2015_vol_species_class"]==MIXED2015:
                block_counter[key]["NMD_spruce_SLU2015_mixed"]+=cell
        if row["NMD2018_forest_cover"]==PINE_NMD:
            block_counter[key]["NMD_pine"]+=cell
            if row["SLU2015_vol_species_class"]==PINE2015:
                block_counter[key]["joint_pine"]+=cell
    require(sum(z["total"] for z in block_counter.values())==N,
            "True 20km block matrix not closed on actual source candidates")
    report_blocks=[]
    for key in sorted(original_blocks):
        source=original_blocks[key]
        src327=prev_blocks[key]
        count=source["candidate_cells"]
        require(count==src327["candidate_cells"]==
                block_counter[key]["total"],
                "Block population drift from original report " + repr(key))
        require(source["NMD2018_forest_cover"][SPRUCE_NMD]==
                block_counter[key]["NMD_spruce"],
                "NMD spruce share from genuine 20km matrix failed")
        require(source["NMD2018_forest_cover"][PINE_NMD]==
                block_counter[key]["NMD_pine"],
                "NMD pine share from genuine 20km matrix failed")
        require(sum(source["SLU2015_modelled_volume_species"].values())==count,
                "2015 volume model source counts not closed per block")
        report_blocks.append({
            "east_block":key[0],"north_block":key[1],
            "candidate_cells":count,
            "NMD2018_spruce_cells":int(block_counter[key]["NMD_spruce"]),
            "NMD2018_spruce_with_SLU2015_spruce":int(block_counter[key]["joint_spruce"]),
            "NMD2018_spruce_with_SLU2015_pine":int(block_counter[key]["NMD_spruce_SLU2015_pine"]),
            "NMD2018_spruce_with_SLU2015_no_dominant_species":
                int(block_counter[key]["NMD_spruce_SLU2015_mixed"]),
            "NMD2018_spruce_with_SLU2015_spruce_percent":
                pct(block_counter[key]["joint_spruce"],block_counter[key]["NMD_spruce"]),
            "NMD2018_pine_cells":int(block_counter[key]["NMD_pine"]),
            "NMD2018_pine_with_SLU2015_pine":int(block_counter[key]["joint_pine"]),
            "NMD2018_pine_with_SLU2015_pine_percent":
                pct(block_counter[key]["joint_pine"],block_counter[key]["NMD_pine"]),
        })
    zeros=[x for x in report_blocks if x["candidate_cells"]==0]
    require(len(zeros)==2 and len(report_blocks)==17
            and sum(x["candidate_cells"] for x in report_blocks)==N,
            "Need 17 real 20km blocks including the two original zero groups")
    require(sum(x["NMD2018_spruce_cells"] for x in report_blocks)==nmd_spruce
            and sum(x["NMD2018_spruce_with_SLU2015_spruce"] for x in report_blocks)
            ==pair[(SPRUCE_NMD,SPRUCE2015)],
            "True block NMD spruce joint counts do not sum to original municipality")

    age_split=[]
    for ag in AGE:
        c=spruce_by_age[ag]
        row={
            "SLU2010_modelled_age_class":ag,
            "NMD2018_spruce_cells":c["NMD_spruce"],
            "SLU2015_spruce_dominant_cells":c["SLU2015_spruce"],
            "SLU2015_spruce_percent_of_NMD2018_spruce":
                pct(c["SLU2015_spruce"],c["NMD_spruce"]),
            "SLU2015_pine_dominant_cells":c["SLU2015_pine"],
            "SLU2015_no_species_60pct_cells":c["SLU2015_no_dominance"],
            "SLU2015_deciduous_dominant_cells":c["SLU2015_deciduous"],
        }
        require(sum(row[z] for z in (
            "SLU2015_spruce_dominant_cells",
            "SLU2015_pine_dominant_cells",
            "SLU2015_no_species_60pct_cells",
            "SLU2015_deciduous_dominant_cells",
        ))==row["NMD2018_spruce_cells"],
        "Age-stratified NMD spruce by SLU2015 species failed closure")
        age_split.append(row)

    agreement_2010_2015=source_conf["slu2010_slu2015_same_pine_or_spruce"]
    agreement_three=source_conf["three_sources_same_pine_or_spruce"]
    strict_pine=three[(PINE_NMD,PINE2015,PINE2010)]
    strict_spruce=three[(SPRUCE_NMD,SPRUCE2015,SPRUCE2010)]
    require(strict_pine+strict_spruce==agreement_three,
            "Real three-way pine/spruce matching cohorts not closed")
    return {
        "status":"VERIFIED_REAL_SOURCE_2015_2018_SPECIES_PROXY_DISAGREEMENT_330_NOT_FIELD_ACCURACY",
        "original_actual_2015_raster_17_block_qa_actions_run":49511505489,
        "pr327_original_field_age_nmd_model_source_status":a["status"],
        "pr329_original_2015_volume_source_status":b["status"],
        "analysis_crs":"EPSG:3006",
        "locked_source_cells":LOCKED,
        "candidate_cells":N,
        "candidate_area_ha":N*.0625,
        "original_SLU2015_volume_component_closed_cells":N,
        "component_closure_not_independent_volume_accuracy":True,
        "modelled_SLU2015_species_dominance_threshold":.60,
        "NMD2018_cover_majority_threshold":.50,
        "denominator_confounded_by_different_species_measurements_and_thresholds":True,
        "SLU2015_modelled_species_class_counts":marg2015,
        "NMD2018_cover_majority_counts":margNMD,
        "SLU2010_modelled_volume_species_class_counts":marg2010,
        "species_source_by_NMD2018_spruce":{
            "NMD2018_spruce_cells":nmd_spruce,
            "SLU2015_spruce_dominant_cells":pair[(SPRUCE_NMD,SPRUCE2015)],
            "SLU2015_spruce_dominant_percent":pct(pair[(SPRUCE_NMD,SPRUCE2015)],nmd_spruce),
            "SLU2015_pine_dominant_cells":pair[(SPRUCE_NMD,PINE2015)],
            "SLU2015_pine_dominant_percent":pct(pair[(SPRUCE_NMD,PINE2015)],nmd_spruce),
            "SLU2015_no_species_60pct_cells":pair[(SPRUCE_NMD,MIXED2015)],
            "SLU2015_no_species_60pct_percent":pct(pair[(SPRUCE_NMD,MIXED2015)],nmd_spruce),
            "SLU2015_deciduous_dominant_cells":pair[(SPRUCE_NMD,DECID2015)],
        },
        "species_source_by_NMD2018_pine":{
            "NMD2018_pine_cells":margNMD[PINE_NMD],
            "SLU2015_pine_dominant_cells":pair[(PINE_NMD,PINE2015)],
            "SLU2015_pine_dominant_percent":pct(pair[(PINE_NMD,PINE2015)],margNMD[PINE_NMD]),
        },
        "real_2010_model_age_breakdown_for_NMD2018_spruce":age_split,
        "pairwise_conifer_model_agreement":{
            "NMD2018_and_SLU2015_joint_labelled_cells":
                source_conf["nmd2018_and_slu2015_conifer_labelled"],
            "NMD2018_and_SLU2015_matching_cells":matched,
            "NMD2018_and_SLU2015_matching_percent_among_joint_labelled":
                pct(matched,source_conf["nmd2018_and_slu2015_conifer_labelled"]),
            "SLU2010_and_SLU2015_joint_labelled_cells":
                source_conf["slu2010_and_slu2015_conifer_labelled"],
            "SLU2010_and_SLU2015_matching_cells":agreement_2010_2015,
            "SLU2010_and_SLU2015_matching_percent_among_joint_labelled":
                pct(agreement_2010_2015,source_conf["slu2010_and_slu2015_conifer_labelled"]),
            "all_three_conifer_labelled_cells":
                source_conf["three_sources_conifer_labelled"],
            "all_three_matching_cells":agreement_three,
            "all_three_matching_percent_among_joint_labelled":
                pct(agreement_three,source_conf["three_sources_conifer_labelled"]),
            "all_three_matching_pine":strict_pine,
            "all_three_matching_spruce":strict_spruce,
            "all_three_matching_is_not_field_validation":True,
        },
        "geographic_20km_blocks":report_blocks,
        "original_raster_grid_reprojection_verified_by_source":True,
        "cannot_infer_field_species_basal_area_shares":True,
        "cannot_infer_real_2018_stand_mean_age_from_2010_model":True,
        "cannot_infer_annual_growth_or_biomass_change_from_cross_product_agreement":True,
        "Heureka_register_stands_verified":False,
        "model_V4_authorized":False,
        "V2_V3_changed":False,
        "next_scientific_gate":(
            "Source a dated, spatially aligned species-specific basal area or "
            "current tree-composition measurement plus stand-relevant inventory "
            "age and site factors. Do not select tree species by naive consensus "
            "or adjust pine/spruce growth curves on these modeled product labels."
        ),
    }


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source327",type=Path,required=True)
    parser.add_argument("--source328",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    report=analyze(load(opt.source327),load(opt.source328))
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,
                                     allow_nan=False)+"\n",encoding="utf-8")
    print("PR330_REAL_SOURCE_DECISION",json.dumps({
        "candidates":N,
        "source_volume_closed":report["original_SLU2015_volume_component_closed_cells"],
        "NMD_spruce_vs_SLU2015":report["species_source_by_NMD2018_spruce"],
        "age_classes":len(report["real_2010_model_age_breakdown_for_NMD2018_spruce"]),
        "blocks":len(report["geographic_20km_blocks"]),
        "field_accuracy":False, "V4":False
    },ensure_ascii=False))
    print("PASS_REAL_SOURCE_330_NO_SPECIES_G_BASAL_AREA_NO_GROWTH_V4")


if __name__=="__main__":
    main()
