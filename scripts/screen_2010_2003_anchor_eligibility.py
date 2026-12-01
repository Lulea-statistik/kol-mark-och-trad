#!/usr/bin/env python3
"""Real-data 25m EPSG3006 identifiability of 2010 and 2003 historical stands.

No 2010 raster values are read. Sources: independently byte-verified 2015
SLU Skogskarta and 2018 SGD2 biomass excerpts and SKS registered harvest
2003-18 timeline. This is coverage/eligibility only, NOT a reconstruction.

An event between target and anchor means we cannot naively backcast from the
post-event young forest; an earlier pre-event observation may be usable, but
product acquisition dates must be verified before an actual model anchor.
"""
from __future__ import annotations
import argparse,collections,contextlib,json
from pathlib import Path
import numpy as np,rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from fetch_and_compare_biomass_native import matches_expected_crs

BASE=2003
YEAR_MASK={y:np.uint32(sum(1<<(year-BASE) for year in range(y+1,2019)))
           for y in (2003,2010)}
ANCHOR_MASK={y:{anchor:np.uint32(sum(1<<(year-BASE) for year in range(y+1,anchor+1)))
                for anchor in (2015,2018)}
             for y in (2003,2010)}
MAXBIT=np.uint32((1<<16)-1)

def classify(bits,valid15,valid18,target):
    """Exclusive count-preserving eligibility classes, no assumed tree age."""
    if target not in (2003,2010):raise ValueError("Unsupported target")
    cut15=(bits&ANCHOR_MASK[target][2015])!=0
    cut18=(bits&ANCHOR_MASK[target][2018])!=0
    # Cut after 2015, i.e. 2016-2018 (for both targets).
    late=(bits & np.uint32(sum(1<<(y-BASE) for y in range(2016,2019))))!=0
    # 2015 valid before later registered harvest may still be a candidate
    # only if there were NO registered cuts from target+1 to 2015.
    candidate15=valid15&~cut15
    candidate18=valid18&~cut18
    either=candidate15|candidate18
    return {
       "both_anchor_models_no_registered_intervening_cut":candidate15&candidate18,
       "only_2015_model_no_registered_intervening_cut":candidate15&~candidate18,
       "only_2018_model_no_registered_intervening_cut":~candidate15&candidate18,
       "neither_model_with_valid_coverage_but_registered_intervening_cut":
           ~either&(valid15|valid18)&cut18,
       "neither_model_due_to_missing_biomass_coverage":
           ~either&~((valid15|valid18)&cut18),
    }

def run(args):
    with contextlib.ExitStack() as stack:
        events=stack.enter_context(rasterio.open(args.timeline))
        if events.crs is None or events.crs.to_epsg()!=3006 or events.res!=(25.0,25.0) or events.count<3:
            raise ValueError("Expected 25m EPSG3006 original SKS harvest event grid")
        if str(events.tags().get("YEAR_ZERO",""))!="2003":raise ValueError("Bad event encoding")
        src15=stack.enter_context(rasterio.open(args.biomass2015))
        src18=stack.enter_context(rasterio.open(args.biomass2018))
        for yr,s in [(2015,src15),(2018,src18)]:
            if not matches_expected_crs(s.crs,3006) or s.nodata is None or s.count!=1:
                raise ValueError(f"{yr} source CRS or NoData unverified")
            if s.scales[0]!=1 or s.offsets[0]!=0:
                raise ValueError(f"{yr} source scale/offset unexpected")
        vs={yr:stack.enter_context(WarpedVRT(s,crs=events.crs,
                  transform=events.transform,width=events.width,height=events.height,
                  src_nodata=s.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32"))
            for yr,s in [(2015,src15),(2018,src18)]}
        qa=collections.Counter()
        counters={year:collections.Counter() for year in (2010,2003)}
        # Raster-only eligibility flags; no unverified physical biomass units.
        for _,window in events.block_windows(1):
            inside=events.read(3,window=window)!=0
            if not inside.any():continue
            bits=events.read(1,window=window)
            undated=events.read(2,window=window)!=0
            if np.any(bits & np.uint32((~int(MAXBIT))&0xFFFFFFFF)):
                raise ValueError("Unsupported harvest-year bit")
            obs={}
            for yr,vrt in vs.items():
                a=vrt.read(1,window=window,masked=True)
                b=np.ma.asarray(a,dtype=np.float64).filled(np.nan)
                obs[yr]=inside&np.isfinite(b)&(b>=0)
            qa["inside_boundary_cells"]+=int(inside.sum())
            qa["undated_harvest_polygon_cells"]+=int((inside&undated).sum())
            qa["valid_2015_model_cells"]+=int(obs[2015].sum())
            qa["valid_2018_model_cells"]+=int(obs[2018].sum())
            qa["jointly_valid_2015_and_2018_cells"]+=int((obs[2015]&obs[2018]).sum())
            usable=inside&~undated
            for target in (2010,2003):
                cats=classify(bits,obs[2015],obs[2018],target)
                for key,mask in cats.items():
                    counters[target][key]+=int((mask&usable).sum())
                counters[target]["missing_date_harvest_polygons"]+=int((inside&undated).sum())
                cut_target_to_2015=(bits&ANCHOR_MASK[target][2015])!=0
                cut_target_to_2018=(bits&ANCHOR_MASK[target][2018])!=0
                counters[target]["registered_cut_target_to_2015_cells"]+=int((usable&cut_target_to_2015).sum())
                counters[target]["registered_cut_target_to_2018_cells"]+=int((usable&cut_target_to_2018).sum())
                counters[target]["no_recorded_cut_target_to_2018_cells"]+=int((usable&~cut_target_to_2018).sum())
        if qa["inside_boundary_cells"]!=7926380:
            raise ValueError("Unexpected municipal full-grid cell coverage")
        if qa["jointly_valid_2015_and_2018_cells"]<100000:
            raise ValueError("Missing or unusable 2015/2018 source coverage")
        report={}
        keys=("both_anchor_models_no_registered_intervening_cut",
           "only_2015_model_no_registered_intervening_cut",
           "only_2018_model_no_registered_intervening_cut",
           "neither_model_with_valid_coverage_but_registered_intervening_cut",
           "neither_model_due_to_missing_biomass_coverage",
           "missing_date_harvest_polygons")
        for year,c in counters.items():
            total=sum(c[k] for k in keys)
            if total!=qa["inside_boundary_cells"]:raise ValueError(
                f"Nonexclusive cell partition target {year}: {total}")
            report[str(year)]={
                "classes":{k:int(c[k]) for k in keys},
                "potential_preharvest_observation_cells":int(
                    c["both_anchor_models_no_registered_intervening_cut"]+
                    c["only_2015_model_no_registered_intervening_cut"]+
                    c["only_2018_model_no_registered_intervening_cut"]),
                "recorded_cut_target_to_2015_cells":int(c["registered_cut_target_to_2015_cells"]),
                "recorded_cut_target_to_2018_cells":int(c["registered_cut_target_to_2018_cells"]),
                "no_recorded_cut_target_to_2018_cells":int(c["no_recorded_cut_target_to_2018_cells"]),
                "is_reconstructed_biomass":False
            }
        result={
          "status":"REAL_2010_2003_ANCHOR_ELIGIBILITY_SCREEN_NOT_BIOMASS_RECONSTRUCTION",
          "crs":"EPSG:3006","cell_size_m":25,
          "source_rasters":{"2015":"SLU Skogskarta 2015 Biomass_leaf, source EPSG3006",
                            "2018":"SLU-hosted SGD2_BIO (SGD2), source EPSG3006"},
          "uses_2010_model":False,"uses_unverified_2015_stand_age":False,
          "physical_source_units_confirmed":False,
          "metadata_acquisition_dates_independently_matched_to_model_cells":False,
          "municipality_qa":dict(qa),"targets":report,
          "class_interpretation":{
           "both_anchor_models_no_registered_intervening_cut":"Model values exist in both 2015 and 2018 and no registered cut after target until each anchor",
           "only_2015_model_no_registered_intervening_cut":"2015 model available with no registered cut after target until 2015; 2018 not eligible",
           "only_2018_model_no_registered_intervening_cut":"2018 model available with no registered cut after target until 2018; 2015 not eligible",
           "neither_model_with_valid_coverage_but_registered_intervening_cut":"Available later estimates cannot identify earlier standing forest across registered intervening cut",
           "neither_model_due_to_missing_biomass_coverage":"No source model with sufficient valid coverage and no intervening registered cut",
           "missing_date_harvest_polygons":"Overlap with registered harvest polygon lacking Avvdatum; chronology unresolved"},
          "restrictions":[
            "Potential preharvest observations are NOT date-confirmed independent model anchors; calendar year is only provisional",
            "Absence of registered cuts is not proof of continuity",
            "No age layer assumed in 2015 SLU Skogskarta: its product description does not include age",
            "No reconstructed biomass/volume or implied removal fraction; recorded cuts may be thinning",
            "No conversion to tons or carbon without confirming units and product semantics",
            "No 2010 model raster used in prediction, class thresholds, fit or scoring",
            "2003 is before first available registered harvest year: missing pre-2003 events are unobservable",
            "Eligibility-only screening includes water/nonforest pixels with source values until independent forest mask applied",
            "NoData is not zero; valid source zero is retained"
          ]}
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        print("REAL_2010_2003_ELIGIBILITY_ONLY",json.dumps({
          "2010":report["2010"]["classes"],"2003":report["2003"]["classes"]},ensure_ascii=False))
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeline",type=Path,required=True)
    p.add_argument("--biomass2015",type=Path,required=True)
    p.add_argument("--biomass2018",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    run(p.parse_args())
if __name__=="__main__":main()
