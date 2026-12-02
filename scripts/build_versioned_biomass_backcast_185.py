#!/usr/bin/env python3
"""Build annual *illustrative* biomass backwards trajectories and version ledger.

Input: already published and explicitly hypothetical bonitet scenarios. These
are NOT field-calibrated forest growth reconstructions. Archived 2010 biomass
is context only, never a fitted target. Future commits with the same numeric
curves create a NO-CHANGE evaluation but not a duplicate plotted model line.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path

START_YEAR=2003
END_YEAR=2018
ANCHORS=(2015,2018)
SCENARIOS=("low","central","high")
SOURCE_STATUS="ILLUSTRATIVE_NOT_FIELD_CALIBRATED"
LEDGER_STATUS="ILLUSTRATIVE_VERSIONED_BACKCAST_2003_2018_NOT_BIOLOGICALLY_CALIBRATED"

def finite_nonnegative(value,what):
    if not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
        raise ValueError(f"{what} must be a finite nonnegative modelled source value")
    return float(value)

def build_model(s):
    if s.get("status")!=SOURCE_STATUS:
        raise ValueError("Uncalibrated scenario must not be relabelled as validated")
    if s.get("crs")!="EPSG:3006" or s.get("cell_m")!=25:
        raise ValueError("Unexpected shared analysis raster CRS or resolution")
    curves={}
    for cohort,group in sorted(s.get("cohorts",{}).items()):
        area=finite_nonnegative(group.get("area_ha"),"area")
        if area<=0 or group.get("cell_count",0)<=0:
            raise ValueError("Empty historical biomass source cohort")
        observed=group.get("modeled_mass_tTS",{})
        reference2010=finite_nonnegative(observed.get("2010"),"2010 model reference")
        curve_rows={}
        for scenario in SCENARIOS:
            row=group.get("scenario_backcast",{}).get(scenario)
            if not isinstance(row,dict):
                raise ValueError(f"Missing scenario {scenario} in {cohort}")
            inc=finite_nonnegative(row.get("assumed_annual_net_gain_tTS"),"assumed annual net gain")
            for anchor in ANCHORS:
                mass=finite_nonnegative(observed.get(str(anchor)),"anchor source mass")
                # No silent zero-clamping of a mathematically negative backcast.
                # A nonphysical negative estimate becomes null and is flagged.
                points=[]
                nonphysical=[]
                for year in range(START_YEAR,anchor+1):
                    raw=mass-(anchor-year)*inc
                    if raw<0:
                        points.append(None)
                        nonphysical.append(year)
                    else:
                        points.append(round(raw,3))
                key=f"{scenario}_from_{anchor}"
                expected=mass-(anchor-2010)*inc
                archive=row.get(f"2010_backcast_from_{anchor}_tTS")
                if not math.isclose(expected,archive,rel_tol=1e-12,abs_tol=0.01):
                    raise ValueError(f"Inconsistent published 2010 scenario in {cohort}/{key}")
                if not math.isclose(points[-1],mass,abs_tol=0.001):
                    raise ValueError("Anchor year was not preserved")
                curve_rows[key]={
                    "anchor_year":anchor,
                    "scenario":scenario,
                    "years":list(range(START_YEAR,anchor+1)),
                    "ton_ts":points,
                    "nonphysical_negative_years_suppressed":nonphysical,
                    "assumed_annual_net_change_tTS":round(inc,3),
                    "anchor_modelled_mass_tTS":round(mass,3),
                }
        curves[cohort]={
            "source_cell_count":int(group["cell_count"]),
            "source_area_ha":round(area,6),
            "archived_2010_model_reference_tTS":round(reference2010,3),
            "series":curve_rows,
        }
    if "age_ge20" not in curves:
        raise ValueError("Missing complete comparison cohort")
    return {
        "start_year":START_YEAR,
        "end_year":END_YEAR,
        "anchor_years":list(ANCHORS),
        "scenario_keys":list(SCENARIOS),
        "curves":curves,
        "not_full_municipality_total":True,
        "2010_reference_is_not_ground_truth":True,
        "2010_reference_not_used_as_model_anchor_or_fit":True,
        "2010_modelled_species_ratio_used_for_scenario_weighting":True,
        "source_scenarios_are_assumed_not_calibrated":True,
        "no_registered_harvest_does_not_prove_no_harvest":True,
        "physical_scenario_units_are_assumed_not_independently_validated":True,
        "version_changes_are_not_validation_improvements":True,
    }

def fingerprint(model):
    # Identity of NUMERIC TIMESERIES only: a changed reference-2010 value,
    # provenance note or README must not invent a new biomass model line.
    numerical={cohort:{
        "cells":group["source_cell_count"],
        "area_ha":group["source_area_ha"],
        "series":{key:{"years":row["years"],"ton_ts":row["ton_ts"]}
                  for key,row in sorted(group["series"].items())}}
        for cohort,group in sorted(model["curves"].items())}
    data=json.dumps(numerical,sort_keys=True,ensure_ascii=False,
                    separators=(",",":"),allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def changes(previous,latest):
    deltas={}
    max_abs=0.0
    compared=0
    all_populations_comparable=True
    for cohort,group in latest["curves"].items():
        old=previous["curves"].get(cohort)
        if old is None or old["source_cell_count"]!=group["source_cell_count"] or not math.isclose(
                old["source_area_ha"],group["source_area_ha"],abs_tol=1e-6):
            deltas[cohort]={"comparable":False,"reason":"CHANGED_GEOGRAPHIC_CELL_POPULATION"}
            all_populations_comparable=False
            continue
        per={}
        for key,newrow in group["series"].items():
            oldrow=old["series"].get(key)
            if not oldrow or oldrow["years"]!=newrow["years"]:
                per[key]={"comparable":False,"reason":"DIFFERENT_ANCHOR_YEAR_AXIS"}
                all_populations_comparable=False
                continue
            d=[]
            for a,b in zip(oldrow["ton_ts"],newrow["ton_ts"]):
                if a is None or b is None:
                    d.append(None)
                else:
                    value=round(b-a,3)
                    d.append(value)
                    max_abs=max(max_abs,abs(value))
                    compared+=1
            per[key]={"years":newrow["years"],"delta_tTS":d}
        per["comparable"]=True
        deltas[cohort]=per
    return {"by_cohort":deltas,
            # A global curve-change magnitude is not valid if ANY cohort or
            # scenario has a changed population/year axis. Partial overlap
            # cannot be silently interpreted as an overall small change.
            "max_abs_tTS":round(max_abs,3) if compared and all_populations_comparable else None,
            "comparable_year_scenario_points":compared,
            "all_cohorts_and_anchors_comparable":all_populations_comparable,
            "different_cohorts_cannot_be_subtracted":True,
            "can_measure_diminishing_changes":compared>0 and all_populations_comparable}

def updated_history(previous,model,commit,pr=None,checked_date=None):
    if not re.fullmatch(r"[a-f0-9]{7,40}",commit):
        raise ValueError("Commit must be a real-looking hexadecimal SHA, not arbitrary label")
    if pr is not None and (not isinstance(pr,int) or pr<1):
        raise ValueError("Invalid PR number")
    day=checked_date or dt.datetime.now(dt.timezone.utc).isoformat()
    result=json.loads(json.dumps(previous)) if previous else {
        "status":LEDGER_STATUS,
        "method":"illustrative_linear_backcast_from_actual_2015_and_2018_modelled_anchors",
        "units_display":"ton TS – illustrative source-derived scenario, uncalibrated",
        "analysis_crs":"EPSG:3006",
        "analysis_cell_m":25,
        "anchor_2015_does_not_project_forward_to_2018":True,
        "no_artificial_biomass_2003_2010_published":True,
        "versions":[],
        "evaluations":[],
    }
    if result.get("status")!=LEDGER_STATUS:
        raise ValueError("Unknown version history schema; refuse overwrite")
    digest=fingerprint(model)
    if any(v["fingerprint"]==digest for v in result["versions"]):
        change_kind="UNCHANGED_NUMERIC_MODEL"
        new_version=None
    else:
        prev=result["versions"][-1] if result["versions"] else None
        delta=changes(prev["model"],model) if prev else None
        new_version={
          "id":f"v{len(result['versions'])+1}",
          "commit":commit,
          "pr":pr,
          "registered_utc":day,
          "fingerprint":digest,
          "previous_version_id":prev["id"] if prev else None,
          "changes_from_previous":delta,
          # Freeze each version independently: later model mutations must
          # never rewrite previous model snapshots or corrupt deltas.
          "model":json.loads(json.dumps(model,ensure_ascii=False,allow_nan=False)),
        }
        result["versions"].append(new_version)
        change_kind="INITIAL_MODEL" if prev is None else "CHANGED_NUMERIC_MODEL"
    if not any(x["commit"]==commit for x in result["evaluations"]):
        d=new_version["changes_from_previous"] if new_version else None
        if change_kind=="INITIAL_MODEL":
            max_change=None
            comparable_count=0
        elif change_kind=="UNCHANGED_NUMERIC_MODEL":
            max_change=0.0
            comparable_count=sum(
                len([v for v in curve["ton_ts"] if v is not None])
                for group in model["curves"].values()
                for curve in group["series"].values())
        else:
            max_change=d["max_abs_tTS"] if d else None
            comparable_count=d["comparable_year_scenario_points"] if d else 0
        result["evaluations"].append({
            "commit":commit,"pr":pr,"checked_utc":day,
            "status":change_kind,
            "plotted_version_id":new_version["id"] if new_version else result["versions"][-1]["id"],
            "fingerprint":digest,
            "max_absolute_numeric_change_tTS":max_change,
            "comparable_year_scenario_points":comparable_count,
            "metric_is_across_cohorts_and_scenarios_not_a_prediction_error":True,
            "zero_means_unchanged_curve_not_validated_model":True,
        })
    # Guard accidental explosion from repeated code/README patches.
    if len(result["versions"])>100 or len(result["evaluations"])>1000:
        raise ValueError("Review long-term archive storage strategy")
    return result,change_kind

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scenario",required=True,type=Path)
    parser.add_argument("--history",required=True,type=Path)
    parser.add_argument("--commit",required=True)
    parser.add_argument("--pr",type=int)
    parser.add_argument("--checked-date")
    args=parser.parse_args()
    model=build_model(json.loads(args.scenario.read_text(encoding="utf-8")))
    before=json.loads(args.history.read_text(encoding="utf-8")) if args.history.exists() else None
    ledger,change=updated_history(before,model,args.commit,args.pr,args.checked_date)
    args.history.parent.mkdir(parents=True,exist_ok=True)
    args.history.write_text(json.dumps(ledger,indent=2,ensure_ascii=False,
                 allow_nan=False)+"\n",encoding="utf-8")
    print("BACKCAST_VERSION_QA",json.dumps({
      "status":ledger["status"],"result":change,
      "versions":len(ledger["versions"]),"evaluations":len(ledger["evaluations"]),
      "anchor_years":model["anchor_years"],"model_cohorts":list(model["curves"]),
      "latest_fingerprint":fingerprint(model),
      "2010_used_as_target":False,
    }))

if __name__=="__main__":
    main()
