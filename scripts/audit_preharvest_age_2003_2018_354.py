#!/usr/bin/env python3
"""PR354: first-recorded harvest 2003-2018, estimated pre-event age from
genuine archived SLU Skogskarta AGE2000/2005/2010.

This is modelled age + years elapsed, NOT age measured at cutting.
Only use pre-harvest model epochs (2000 for 2003-2005, 2005 for 2006-2010,
2010 for 2011-2018). For each 2010/2005 anchor, discard cells with any
registered harvest event in the intervening years that may mean post-cut age.
An undated harvest polygon always excludes the cell. Select first recorded
event year per pixel exactly once; later cuts are not misrepresented as first.
Age data in EPSG:3021 is FULL GRID warped to actual SKS EPSG:3006/25m event
grid. No 2000-2002 harvest source is known; all estimates are provisional.
Reference anchors nominal years not actual scanning dates. NO field accuracy
or 2003 observed forest mask claimed. Harvest geometry is temporary only.
"""
from __future__ import annotations
import argparse,hashlib,json,math
from collections import Counter,defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import transform as window_transform
from fetch_and_compare_biomass_native import matches_expected_crs

STATUS="REAL_FIRST_REGISTERED_HARVEST_2003_2018_MODEL_AGE_ANCHORED_2000_2005_2010_354_NOT_MEASURED_CUT_AGE"
AGES=(2000,2005,2010)
YEAR0=2003;YEAR1=2018
BUCKETS=((0,40,"under40"),(40,65,"40_64"),(65,80,"65_79"),
         (80,100,"80_99"),(100,300,"100plus"))

def sha(path):
 h=hashlib.sha256()
 with Path(path).open("rb") as f:
  for block in iter(lambda:f.read(8*1024*1024),b""):h.update(block)
 return h.hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def first_event(bits):
 result=np.full(bits.shape,9999,dtype="int16")
 for y in range(YEAR0,YEAR1+1):
  result=np.where(((bits >> np.uint32(y-YEAR0))&1)!=0,
                  np.minimum(result,y),result)
 return result
def anchor_for(year):
 return 2000 if year<2006 else (2005 if year<2011 else 2010)
def prior_event_mask(bits,anchor,year):
 # After nominal scan year, before a later cut: earlier event would make
 # age at new event equal post-disturbance stand age, not baseline age.
 # Any event in [anchor+1,year) is excluded.
 start=max(anchor+1,YEAR0)
 mask=sum(1<<(v-YEAR0) for v in range(start,year))
 return (bits & np.uint32(mask))!=0
def arr(src,w):
 return np.ma.asarray(src.read(1,window=w,masked=True),dtype="float64").filled(np.nan)
def counter():
 return Counter()
def report(a):
 expected=json.loads(a.source353.read_text(encoding="utf-8"))
 require(expected["status"]=="REAL_SAME_GRID_MULTI_VINTAGE_SOURCE_PRODUCTS_353_NOT_FIELD_ACCURACY_OR_GROWTH"
         and expected["all_15_products_same_cell_support"]>0
         and not expected["can_rank_generation_accuracy_or_assign_weights"],
         "Original source product age provenance not verified")
 old=json.loads(a.original_harvest_qa.read_text(encoding="utf-8"))
 require(old.get("status")=="REGISTERED_HARVEST_EVENT_TIMELINE_NOT_GROUND_TRUTH"
         and old["first_year"]==YEAR0 and old["last_year"]==YEAR1
         and old["date_field"]=="Avvdatum"
         and old["crs"]=="EPSG:3006", "Harvest date source contract changed")
 byyear={y:counter() for y in range(YEAR0,YEAR1+1)}
 blocks=defaultdict(counter)
 total=counter()
 qa={}
 with ExitStack() as st:
  event=st.enter_context(rasterio.open(a.timeline))
  require(matches_expected_crs(event.crs,3006)
          and all(abs(abs(v)-25)<.01 for v in event.res)
          and event.count==4
          and event.tags().get("YEAR_ZERO")==str(YEAR0)
          and event.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)",
          "Harvest raster metadata not verified")
  ageviews={}
  for y in AGES:
   folder=a.age2010 if y==2010 else a.age_history
   p=folder/f"lulea_forest_age_{y}_source_crs_clip.tif"
   check=folder/f"lulea_forest_age_{y}_SHA256SUMS.txt"
   require(p.is_file() and check.is_file(),"Existing original SLU age clip missing")
   record={line.split(maxsplit=1)[1]:line.split(maxsplit=1)[0]
           for line in check.read_text().splitlines() if len(line.split(maxsplit=1))==2}
   require(record.get(p.name)==sha(p),"SLU age clip release checksum mismatch "+str(y))
   src=st.enter_context(rasterio.open(p))
   require(matches_expected_crs(src.crs,3021)
           and src.count==1 and src.nodata==-9999
           and all(abs(abs(v)-25)<.05 for v in src.res),
           "Original 2000-2010 forest age source CRS changed "+str(y))
   qa[str(y)]={"original_epsg":3021,"original_cell_m":25,
               "model_reference_year":y,"sha256":sha(p)}
   ageviews[y]=st.enter_context(WarpedVRT(
     src,crs=event.crs,transform=event.transform,
     width=event.width,height=event.height,
     resampling=Resampling.nearest,
     src_nodata=src.nodata,nodata=-9999,dtype="float32"))
  for _,w in event.block_windows(1):
   inside=event.read(3,window=w)!=0
   bits=event.read(1,window=w).astype("uint32")
   unknown=event.read(2,window=w)!=0
   if not np.any(inside&(bits!=0)):continue
   require(not np.any(((bits>>np.uint32(16))!=0)&inside),
           "Unexpected SKS year bit outside 2003-2018")
   first=first_event(bits)
   agevals={y:arr(ageviews[y],w) for y in AGES}
   row,col=np.indices(first.shape)
   e=event.transform.c+(w.col_off+col+.5)*25
   n=event.transform.f-(w.row_off+row+.5)*25
   geo=(np.floor(e/20000).astype("int32")*1000
        +np.floor(n/20000).astype("int32"))
   for year in range(YEAR0,YEAR1+1):
    m=inside&(first==year)
    if not m.any():continue
    v=byyear[year];m_n=int(m.sum())
    v["first_registered_event_cells"]+=m_n
    total["first_registered_event_cells"]+=m_n
    excluded=m&unknown
    v["undated_polygon_overlap_excluded"]+=int(excluded.sum())
    eligible=m&~unknown
    anchor=anchor_for(year)
    # First event ensures no previous registered 2003+ harvest; this
    # secondary condition is defensive against future alternate choices.
    prior=prior_event_mask(bits,anchor,year)
    v["known_intervening_harvest_excluded"]+=int((eligible&prior).sum())
    eligible &= ~prior
    av=agevals[anchor]
    good=eligible&np.isfinite(av)&(av>0)&(av<300)
    v["missing_or_invalid_pre_event_anchor_age"]+=int((eligible&~good).sum())
    v["modelled_age_at_first_recorded_cut_usable"]+=int(good.sum())
    yrs=av+(year-anchor)
    for lower,upper,label in BUCKETS:
     v["age_"+label]+=int((good&(yrs>=lower)&(yrs<upper)).sum())
    if not np.any(good):continue
    v["sum_projected_age_years"]+=float(np.sum(yrs[good]))
    v["sum_projected_age_squared"]+=float(np.sum(yrs[good]**2))
    v["source_age_anchor_year_sum_for_diagnostics"]+=float(np.sum(av[good]))
    # Audit age-epoch model disagreement on same registered cut cells,
    # including valid alternate BEFORE-event ages only.
    for alternative in AGES:
     if alternative==anchor or alternative>=year:continue
     if np.any(prior_event_mask(bits,alternative,year)&good):continue
     alt=agevals[alternative]
     overlap=good&np.isfinite(alt)&(alt>0)&(alt<300)
     k=int(overlap.sum())
     if k:
      diff=(alt[overlap]+year-alternative)-yrs[overlap]
      v[f"alternate_{alternative}_same_cut_age_cells"]+=k
      v[f"alternate_{alternative}_mean_age_difference_sum"]+=float(diff.sum())
      v[f"alternate_{alternative}_abs_age_difference_sum"]+=float(np.abs(diff).sum())
    for b in np.unique(geo[good]):
     mask=good&(geo==b)
     entry=blocks[(year,int(b))]
     entry["n"]+=int(mask.sum())
     entry["age_sum"]+=float(yrs[mask].sum())
 outyears=[]
 for year in range(YEAR0,YEAR1+1):
  v=byyear[year];n=v["modelled_age_at_first_recorded_cut_usable"]
  nall=v["first_registered_event_cells"]
  require(nall==v["undated_polygon_overlap_excluded"]
       +v["known_intervening_harvest_excluded"]
       +v["missing_or_invalid_pre_event_anchor_age"]+n,
       "Preharvest cohort closure failed "+str(year))
  require(sum(v["age_"+label] for _,_,label in BUCKETS)==n,
          "Modelled age buckets incomplete "+str(year))
  row={"year":year,"source_age_anchor":anchor_for(year),
       "first_registered_event_cells":nall,
       "registered_first_event_area_ha":nall*.0625,
       "undated_harvest_overlap_excluded":v["undated_polygon_overlap_excluded"],
       "known_intervening_harvest_excluded":v["known_intervening_harvest_excluded"],
       "missing_or_invalid_source_age_cells":v["missing_or_invalid_pre_event_anchor_age"],
       "modelled_pre_event_age_usable_cells":n,
       "modelled_pre_event_age_usable_area_ha":n*.0625,
       "mean_modelled_age_at_first_registered_cut_years":
         v["sum_projected_age_years"]/n if n else None,
       "sd_modelled_age_years":
         math.sqrt(max(0.,v["sum_projected_age_squared"]/n
                       -(v["sum_projected_age_years"]/n)**2)) if n else None,
       "modelled_age_buckets":{
          label:int(v["age_"+label]) for _,_,label in BUCKETS
       },
       "alternate_pre_event_source_age_sensitivity":[
          {"age_source_year":alt,"same_cut_cells":v[f"alternate_{alt}_same_cut_age_cells"],
           "mean_age_difference_years":
             v[f"alternate_{alt}_mean_age_difference_sum"]/v[f"alternate_{alt}_same_cut_age_cells"]
             if v[f"alternate_{alt}_same_cut_age_cells"] else None,
           "mean_absolute_age_disagreement_years":
             v[f"alternate_{alt}_abs_age_difference_sum"]/v[f"alternate_{alt}_same_cut_age_cells"]
             if v[f"alternate_{alt}_same_cut_age_cells"] else None}
          for alt in AGES if alt!=anchor_for(year) and alt<year
       ],
       "year_is_exact_cutting_time_confirmed":False,
       "age_is_field_measured_at_cut":False}
  outyears.append(row)
 require(sum(x["first_registered_event_cells"] for x in outyears)==
          total["first_registered_event_cells"],"Annual cut cells don't close")
 require(sum(x["modelled_pre_event_age_usable_cells"] for x in outyears)
         ==sum(v["n"] for v in blocks.values()),"Spatial age cells don't close")
 output={
  "status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
  "first_recorded_event_year":YEAR0,"last_recorded_event_year":YEAR1,
  "forest_age_original_epsg":"EPSG:3021",
  "all_source_raster_grids_reprojected_to_actual_event_grid":True,
  "historic_age_source_SHA256":qa,
  "registered_harvest_source":"Skogsstyrelsen Utford avverkning, Avvdatum, local ephemeral GPKG",
  "harvest_registrations_are_complete_census":False,
  "undated_harvest_polygons_excluded":True,
  "overlapping_dated_years_first_event_only":True,
  "historic_2000_to_2002_harvest_event_history_known":False,
  "model_reference_year_equals_actual_imagery_date_verified":False,
  "model_age_2000_2005_2010_field_accuracy_verified":False,
  "model_age_unit_and_scale_certified_by_independent_SLUMetadata":False,
  "height_indirect_age_regression_used":False,
  "model_age_at_harvest_equals_measured_harvest_age":False,
  "actual_forestry_felling_decision_or_management_age_known":False,
  "NMD2018_forest_mask_used_as_2003_truth":False,
  "all_municipal_first_cuts_known":False,
  "2003_first_events_can_have_earlier_2000_2002_cut_unseen":True,
  "annual":[*outyears],
  "20km_blocks":[
   {"event_year":y,"block_code":str(b),"usable_cut_cells":v["n"],
    "mean_modelled_age_at_cut":v["age_sum"]/v["n"]}
   for (y,b),v in sorted(blocks.items())
  ],
  "total_first_event_cells":total["first_registered_event_cells"],
  "total_usable_modelled_age_at_first_cut_cells":
      sum(x["modelled_pre_event_age_usable_cells"] for x in outyears),
  "total_usable_modelled_age_at_first_cut_area_ha":
      sum(x["modelled_pre_event_age_usable_area_ha"] for x in outyears),
  "2025_model_age_used":False,"physical_V4_authorized":False,
  "V2_V3_changed":False,
  "decision":"PROVISIONAL_FIRST_REGISTERED_FELLING_AGE_FROM_HISTORIC_SLU_MODEL_AND_YEARS_ELAPSED_NOT_GROUND_TRUTH"
 }
 a.output.parent.mkdir(exist_ok=True,parents=True)
 a.output.write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
 print("PASS_REAL_FIRST_RECORDED_CUT_AGE_354",
       json.dumps({"events":output["total_first_event_cells"],
         "usable":output["total_usable_modelled_age_at_first_cut_cells"],
         "blocks":len(output["20km_blocks"])}))
if __name__=="__main__":
 ap=argparse.ArgumentParser()
 for name in ("timeline","age-history","age2010","source353","original-harvest-qa","output"):
  ap.add_argument("--"+name,required=True,type=Path)
 opts=ap.parse_args()
 opts.age_history=getattr(opts,"age_history")
 report(opts)
