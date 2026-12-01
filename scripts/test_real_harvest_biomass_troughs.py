#!/usr/bin/env python3
"""Empirical test of biomass troughs after registered harvest in Lulea.

Read REAL SLU biomass source clips 2010/2015/2018 and SKS registered
harvest year bitmask, on an actual common EPSG3006 25m raster grid.
No invented percent loss or zero/NoData substitution. Observed values
are separate *model estimates* and may differ by method and acquisition
date; any trough is a signal, not proof of actual logged mass.
"""
from __future__ import annotations
import argparse,collections,json,math
from pathlib import Path
import numpy as np,rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.windows import Window

FIRST=2003
ANNUAL_MASK=sum(1<<i for i in range(16))
def label_2018_year(age):
    if age is None:return "no_recorded_2003_2018"
    if age<0:return "event_after_2018"
    if age<=1:return "0_1_years_since_registered"
    if age<=3:return "2_3_years_since_registered"
    if age<=5:return "4_5_years_since_registered"
    if age<=10:return "6_10_years_since_registered"
    return "11_15_years_since_registered"

def age_bucket(bitmask):
    if not bitmask:return "no_recorded_2003_2018"
    last=FIRST+int(bitmask).bit_length()-1
    return label_2018_year(2018-last)

def summarize_pair(x,y):
    # Input per cell is unverified physical source unit; no fabricated 'minimum'.
    n=len(x)
    return {"cells":n,
       "area_ha":round(n*0.0625,4),
       "mean_start_source_raw":round(float(np.mean(x)),3),
       "mean_end_source_raw":round(float(np.mean(y)),3),
       "mean_change_source_raw":round(float(np.mean(y-x)),3),
       "median_change_source_raw":round(float(np.median(y-x)),3),
       "share_modelled_decrease_pct":round(100*float(np.mean(y<x)),2),
       "share_modelled_increase_pct":round(100*float(np.mean(y>x)),2),
       "share_modelled_same_pct":round(100*float(np.mean(y==x)),2),
       "change_of_cohort_mean_pct":round(100*float((np.mean(y)-np.mean(x))/np.mean(x)),2)
            if np.mean(x)>0 else None,
       "within_cell_median_relative_pct":round(100*float(np.median(
            (y[x>0]-x[x>0])/x[x>0])),2) if np.any(x>0) else None,
       "eligible_positive_baseline_cells":int(np.count_nonzero(x>0))}

def analyze(a):
    paths={"2010":a.biomass2010,"2015":a.biomass2015,"2018":a.biomass2018}
    # Check source identity rather than letting VRT automatically accept wrong data.
    from fetch_and_compare_biomass_native import matches_expected_crs
    from contextlib import ExitStack
    groups=collections.defaultdict(lambda:[[],[],[]])
    qc=collections.Counter()
    with ExitStack() as stack:
        timeline=stack.enter_context(rasterio.open(a.timeline))
        if timeline.crs is None or timeline.crs.to_epsg()!=3006 or timeline.res!=(25.0,25.0) or timeline.count<4:
            raise ValueError("Timeline must be original full 25m EPSG3006 harvest-year bitmask")
        if str(timeline.tags().get("YEAR_ZERO",""))!="2003":
            raise ValueError("Timeline must identify annual bits starting in 2003")
        # Require the correct original source CRS, scale and NoData.
        sr={yr:stack.enter_context(rasterio.open(p)) for yr,p in paths.items()}
        for yr,s in sr.items():
            epsg=3021 if yr=="2010" else 3006
            if not matches_expected_crs(s.crs,epsg):
                raise ValueError(f"{yr}: invalid original source CRS: {s.crs}")
            if s.nodata is None:
                raise ValueError(f"{yr}: missing source NoData")
            if s.scales[0]!=1 or s.offsets[0]!=0:
                raise ValueError(f"{yr}: not normalized tTS/ha source")
        vrt={yr:stack.enter_context(WarpedVRT(s,crs=timeline.crs,
                  transform=timeline.transform,width=timeline.width,height=timeline.height,
                  resampling=Resampling.average,src_nodata=s.nodata,nodata=-9999,dtype="float32"))
             for yr,s in sr.items()}
        # Both masks come directly from the documented timeline.
        for _,window in timeline.block_windows(1):
            bits=timeline.read(1,window=window)
            undated=timeline.read(2,window=window)!=0
            inside=timeline.read(3,window=window)!=0
            if not inside.any():continue
            val={}
            for yr,s in vrt.items():
                m=s.read(1,window=window,masked=True)
                val[yr]=np.ma.asarray(m,dtype="float64").filled(np.nan)
            finite={yr:np.isfinite(x)&(x>=0) for yr,x in val.items()}
            qc["inside_boundary_cells"]+=int(inside.sum())
            qc["undated_polygon_cells"]+=int(np.count_nonzero(inside&undated))
            qc["registered_2003_2018_cells"]+=int(np.count_nonzero(inside&(bits>0)))
            if np.any(bits & np.uint32((~ANNUAL_MASK) & 0xFFFFFFFF)):\n                raise ValueError("Unsupported event year bits")
            valid=inside & ~undated
            for y0,y1,window_mask,name in (
                 ("2010","2015",sum(1<<(yr-FIRST) for yr in range(2011,2016)),"2010_2015"),
                 ("2015","2018",sum(1<<(yr-FIRST) for yr in range(2016,2019)),"2015_2018")):
                joint=valid&finite[y0]&finite[y1]
                qc["valid_pair_"+name]+=int(joint.sum())
                observed_harvest=(bits&window_mask)!=0
                older_harvest=(bits!=0)&~observed_harvest
                for status,mask in (
                    ("recorded_within_period",observed_harvest),
                    ("no_recorded_within_period",~observed_harvest),
                    ("recorded_outside_period_only",older_harvest)):
                    pick=joint&mask
                    if not pick.any():continue
                    groups[("pair",name,status)][0].append(val[y0][pick])
                    groups[("pair",name,status)][1].append(val[y1][pick])
            joint3=valid&finite["2010"]&finite["2015"]&finite["2018"]
            qc["valid_three_year_cells"]+=int(joint3.sum())
            if joint3.any():
                # Cohort = elapsed time from latest registered harvest to 2018,
                # not the assumed time since an actual clear-cut.
                vals=bits[joint3]
                keys=np.array([age_bucket(int(b)) for b in vals])
                for bucket in sorted(set(keys)):
                    pick=keys==bucket
                    for y0,y1 in (("2010","2015"),("2015","2018")):
                        groups[("cohort",bucket,y0+"_"+y1)][0].append(val[y0][joint3][pick])
                        groups[("cohort",bucket,y0+"_"+y1)][1].append(val[y1][joint3][pick])
                # 'Trough' means model estimate is lower at 2015 than both
                # 2010 and 2018; never assume biological minimum or exact logging.
                mid_low=(val["2015"][joint3]<val["2010"][joint3]) & (
                         val["2015"][joint3]<val["2018"][joint3])
                for bucket in sorted(set(keys)):
                    pick=keys==bucket
                    key=("trough",bucket,"2015_low_versus_2010_and_2018")
                    groups[key][0].append(mid_low[pick].astype(float))
                    groups[key][1].append(np.ones(int(pick.sum())))
    out={}
    for (typ,interval,key),lists in groups.items():
        x=np.concatenate(lists[0]);y=np.concatenate(lists[1])
        if typ=="trough":
            out.setdefault("2015_modelled_trough_by_latest_recorded_harvest",{})[interval]={
               "valid_three_year_cells":len(x),
               "share_2015_model_lower_than_2010_and_2018_pct":round(100*float(x.mean()),2)}
        elif typ=="pair":
            out.setdefault("pairwise_comparison",{}).setdefault(interval,{})[key]=summarize_pair(x,y)
        else:
            out.setdefault("harvest_age_cohort_comparison",{}).setdefault(interval,{})[key]=summarize_pair(x,y)
    if qc["valid_three_year_cells"]<1000:
        raise ValueError("Insufficient real 3-year comparable cells")
    result={"status":"REAL_MODELED_BIOMASSA_HARVEST_EVENT_STUDY_DESCRIPTIVE_ONLY",
      "source_years":[2010,2015,2018],"units":"unverified physical source raster unit; comparative raw model values only",
      "source_crs_by_year":{"2010":"EPSG:3021","2015":"EPSG:3006","2018":"EPSG:3006"},
      "analysis_crs":"EPSG:3006","analysis_cell_m":25,
      "methods":"Actual 2010/2015/2018 native source raster crops fully reprojected to 25m EPSG3006 using WarpedVRT.average; SKS real registered Avvdatum event-year bitmask; exclude undated event polygons; no zero imputation; no physical minima or causal attribution.",
      "source_date_limit":"Avvdatum may represent satellite detection not logging day; period 2010-15 uses registered 2011..15, 2015-18 registered 2016..18; not actual scan dates.",
      "model_date_limit":"2015 and 2018 model estimates use different acquisition times and methods; 2018 SGD2 metadata dates are NOT assigned as SLU Skogskarta 2018 observation dates.",
      "inside_and_valid_counts":dict(qc),
      **out,
      "caveats":[
       "Low reported biomass after registered harvest is a TESTABLE model signal, not guaranteed (thinning, residual trees, early regrowth)",
       "Absence of registered harvest does not prove no disturbance",
       "2010/2015/2018 estimates are different model products; decreases can be model artefacts",
       "Comparison excludes cells with absent or negative/nodata model values, not treating them as zero",
       "Harvest year groups do not identify tree species, intervention type or measured harvest biomass",
       "Chronological identification from coarse calendar years may disagree with within-year photo/laser survey dates",
       "No biomass backcasting, zero-initialization, fixed percent reduction or calibrated growth curve",
       "Physical units and content of release raster assets are not independently validated; no ton TS/ha claim"
      ]}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("VERIFIED_REAL_MODELLED_BIOMASSA_TROUGH_SCREEN",
          json.dumps(result["inside_and_valid_counts"],ensure_ascii=False))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeline",type=Path,required=True)
    for yr in (2010,2015,2018):p.add_argument("--biomass"+str(yr),type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    analyze(p.parse_args())
if __name__=="__main__":main()
