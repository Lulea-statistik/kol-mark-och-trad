#!/usr/bin/env python3
"""PR363: explicit historical-model decision and noncausal counterfactual sensitivity.
All inputs are verified aggregate reports from merged PRs. No new raster/model calibration.
"""
import argparse,json,math
from pathlib import Path
STATUS="HISTORICAL_MODEL_DECISION_AND_OPPORTUNITY_COST_363_NOT_NEW_V4"
METHODS=("V3_80","B","E","F","F_time_only")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def compute(a,b,c,d,e):
    require(a["status"]=="REAL_TIME_STAND_AGE_WEIGHT_AND_V3_TRANSFER_SENSITIVITY_357_NOT_FIELD_VALIDATED","357")
    require(b["status"]=="VERIFIED_HISTORICAL_VOLUME_COVERAGE_AND_COMMON_SUPPORT_SENSITIVITY_360","360")
    require(c["status"]=="REAL_HARVEST_OVERLAP_VOLUME_PRODUCT_CHANGE_361_NOT_CAUSAL","361")
    require(d["status"]=="REAL_HISTORIC_AGE_VOLUME_SIGNATURE_362_NOT_HARVEST_CLASSIFICATION","362")
    require(e["decision_gates"]["permit_new_V4"] is False,"348 gate")
    require(all(x["analysis_crs"]=="EPSG:3006" and x["cell_size_m"]==25 for x in (a,b,c,d,e)),"analysis grid")
    require(c["source360_common_change_closure"] and d["source361_exact_cell_and_volume_closure"],"closure flags")
    require(all(not x["physical_V4_authorized"] and not x["V2_V3_changed"] for x in (a,b,c,d)),"changed model")
    profiles=("large_loss_positive_reset","large_loss_zero_end")
    budget=[]
    for y in (2000,2005):
        for threshold in (25,50,75):
            for g in ("interior","boundary","later_only","no_registered","undated_overlap","prior_no_inperiod"):
                r=[x for x in d["summary"] if x["scenario"]=="S1" and x["start"]==y and x["threshold_pct"]==threshold and x["group"]==g]
                require(len(r)==6,"profile count")
                ref=next(x for x in c["summary"] if x["scenario"]=="S1" and x["support"]=="common3" and x["start"]==y and x["end"]==y+5 and x["group"]==g)
                gross=sum(x["gross_loss_volume"] for x in r)
                require(sum(x["cells"] for x in r)==ref["cells"] and math.isclose(gross,ref["gross_loss_volume"],abs_tol=.001),"PR361 gross closure")
                reset=sum(x["gross_loss_volume"] for x in r if x["profile"] in profiles)
                require(0<=reset<=gross,"reset budget")
                out={"start":y,"end":y+5,"threshold_pct":threshold,"group":g,"gross_loss":gross,
                    "reset_loss":reset,"reset_fraction":reset/gross if gross else None,
                    "net_change":ref["change_volume"]}
                if y==2000:
                    rebound=sum(x["age_volume_rebound_gross_loss_volume"] for x in r)
                    both=sum(x["age_volume_rebound_gross_loss_volume"] for x in r if x["profile"] in profiles)
                    parts={"reset_not_rebound":reset-both,"rebound_not_reset":rebound-both,"both":both,"neither":gross-reset-rebound+both}
                    require(min(parts.values())>=-.001 and math.isclose(sum(parts.values()),gross,abs_tol=.001),"exclusive signature budget")
                    out.update(rebound_loss=rebound,rebound_fraction=rebound/gross if gross else None,exclusive_loss_budget=parts)
                else:out.update(rebound_loss=None,rebound_fraction=None,exclusive_loss_budget=None)
                budget.append(out)
    # Sensitivity only, not a model: restore a fraction of the volume decrease
    # on jointly rebounding cells without an event in the nominal period.
    v0=next(x["volume_common"] for x in b["rows"] if x["scenario"]=="S1" and x["year"]==2000)
    v5=next(x["volume_common"] for x in b["rows"] if x["scenario"]=="S1" and x["year"]==2005)
    no=next(x["rebound_loss"] for x in budget if x["start"]==2000 and x["threshold_pct"]==50 and x["group"]=="no_registered")
    later=next(x["rebound_loss"] for x in budget if x["start"]==2000 and x["threshold_pct"]==50 and x["group"]=="later_only")
    require(math.isclose(v5-v0,sum(x["net_change"] for x in budget if x["start"]==2000 and x["threshold_pct"]==50),abs_tol=.001),"PR360 net closure")
    sensitivities=[]
    for scope,eligible in (("no_registered",no),("no_registered_plus_later_only",no+later)):
        for f in (0.,.5,1.):
            restored=f*eligible
            sensitivities.append({"scope":scope,"fraction":f,"hypothetical_restored_volume":restored,
                "S1_2000_common_volume":v0,"hypothetical_2005_common_volume":v5+restored,
                "hypothetical_change_pct":100*((v5+restored)/v0-1)})
    v3=[];max_total=0.;max_cut=0.;max_fe_total=0.;max_fe_cut=0.
    for r in a["central_existing_V3_transfer_scenarios"]:
        t=r["overall_scenario_tTS_assumed"];k=r["cut_component_tTS_assumed"]
        require(set(METHODS)==set(t)==set(k),"methods")
        require(all(math.isclose(t[m],r["V0_tTS_assumed"]+k[m],abs_tol=.001) for m in METHODS),"V3 closure")
        dt=max(abs(t[m]-t["V3_80"])/t["V3_80"] for m in METHODS)
        dk=max(abs(k[m]-k["V3_80"])/k["V3_80"] for m in METHODS) if k["V3_80"] else None
        max_total=max(max_total,dt);max_cut=max(max_cut,dk or 0)
        max_fe_total=max(max_fe_total,abs(t["F"]-t["E"])/t["E"])
        if k["E"]:max_fe_cut=max(max_fe_cut,abs(k["F"]-k["E"])/k["E"])
        v3.append({"anchor":r["anchor"],"year":r["target_year"],"cut_cells":r["cut_cells"],"total_tTS_assumed":t,"cut_tTS_assumed":k,
            "max_total_fraction_vs_80":dt,"max_cut_fraction_vs_80":dk})
    gate=max_total<a["pragmatic_total_threshold"] and max_cut<a["pragmatic_cut_threshold"]
    require(gate,"age-method marginal sensitivity now exceeds decision thresholds; reassess")
    level=[]
    for y in (2000,2005,2010):
        s0=next(r for r in b["rows"] if r["year"]==y and r["scenario"]=="S0")
        s1=next(r for r in b["rows"] if r["year"]==y and r["scenario"]=="S1")
        s2=next(r for r in b["dynamic_S2"] if r["year"]==y)
        level.append({"year":y,"S0_available":s0["volume_available"],"S1_available":s1["volume_available"],"S2_available":s2["S2_available_volume"],
            "S1_common":s1["volume_common"],"S1_missing_area_ha":s1["missing_area_ha"],
            "S1_half_class_mean":s1["volume_sensitivity"]["0.5"],"S1_full_class_mean":s1["volume_sensitivity"]["1.0"]})
    return {"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,"source_prs":[348,357,360,361,362],
        "loss_budget":budget,"hypothetical_rebound_sensitivity":sensitivities,"historical_level_sensitivity":level,
        "V3_existing_scenarios":v3,"max_total_fraction_vs_V3_80":max_total,"max_cut_fraction_vs_V3_80":max_cut,
        "max_F_vs_E_total_fraction":max_fe_total,"max_F_vs_E_cut_fraction":max_fe_cut,
        "pragmatic_total_threshold":a["pragmatic_total_threshold"],"pragmatic_cut_threshold":a["pragmatic_cut_threshold"],
        "age_control_2010_product_reference":a["control_2010_product_reference"],
        "decision":{"keep_V3_unchanged":True,"age_summary_primary":"B","age_summary_sensitivity":["E","F","F_time_only"],
            "historical_level_primary_diagnostic":"S1","historical_trend_primary_diagnostic":"S1_common3","separate_S0_S2_sensitivity":True,
            "pause_unvalidated_physical_model_iterations":True,"resume_conditions":e["decision_gates"]["resume_only_if"]},
        "hypothetical_restore_is_not_correction":True,"physical_V4_authorized":False,"V2_V3_changed":False}

def main():
    p=argparse.ArgumentParser()
    for k in ("source357","source360","source361","source362","source348","output"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    j=compute(*[json.loads(getattr(a,k).read_text()) for k in ("source357","source360","source361","source362","source348")])
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(j,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_HISTORICAL_DECISION_363",j["max_total_fraction_vs_V3_80"],j["max_cut_fraction_vs_V3_80"])
if __name__=="__main__":main()
