#!/usr/bin/env python3
"""PR353: REAL common-cell SLU2000/2005/2010 ages and volumes, 2000 species,
2015 and SGD2 HGV structural source-product diagnostics.

Inputs ONLY authenticated immutable GitHub Releases. NO remote SLU TIFFs.
Every original source-CRS raster is FULL-GRID WarpedVRT resampled to one
EPSG:3006 25m grid, not transformed bounds. Spatial records on exact common
pixels, diagnostic rather than field accuracy or biological growth.
SLU2000 beech lacks valid local source cells; no beech absence inference.
There are NO archived P-species sources for 2005/2010/2015/SGD2 here:
no intergeneration pine/spruce misclassification matrix can be justified.
"""
from __future__ import annotations
import argparse,hashlib,json,math
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.transform import Affine
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window, transform as window_transform
from shapely.geometry import shape,mapping
from shapely.ops import transform as transform_shape
from pyproj import Transformer
from fetch_and_compare_biomass_native import matches_expected_crs

STATUS="REAL_SAME_GRID_MULTI_VINTAGE_SOURCE_PRODUCTS_353_NOT_FIELD_ACCURACY_OR_GROWTH"
SOURCE353="VERIFIED_SOURCE_CRS_SLU2000_7_P_CLIPS_PLUS_2_PRIOR_RELEASE_REFERENCES_352"
SOURCE350="SOURCE_VERIFIED_2003_2018_FOREST_MASK_IDENTIFIABILITY_HARVEST_EVENT_CONTEXT_350_NOT_FOREST_CHANGE"
SOURCE348="SOURCE_VERIFIED_BIOMASS_MODEL_DECISION_AND_STOP_GATE_348_NOT_FIELD_VALIDATION"
VAR2000={
 "height2000":"height","pine2000":"pine_stem_volume",
 "spruce2000":"spruce_stem_volume","birch2000":"birch_stem_volume",
 "otherdeciduous2000":"other_deciduous_volume",
 "contorta2000":"contorta_stem_volume","oak2000":"oak_stem_volume"
}
OTHER={
 "age2000":("age","lulea_forest_age_2000_source_crs_clip.tif",3021,25),
 "age2005":("age","lulea_forest_age_2005_source_crs_clip.tif",3021,25),
 "age2010":("age10","lulea_forest_age_2010_source_crs_clip.tif",3021,25),
 "vol2000":("vol","lulea_total_volume_2000_source_crs_clip.tif",3021,25),
 "vol2005":("vol","lulea_total_volume_2005_source_crs_clip.tif",3021,25),
 "vol2010":("vol","lulea_total_volume_2010_source_crs_clip.tif",3021,25),
 "height2015":("structure","height2015.tif",3006,12.5),
 "heightSGD2":("structure","height2018.tif",3006,10),
}
VOLUME=("vol2000","vol2005","vol2010")
AGE=("age2000","age2005","age2010")
HEIGHT=("height2000","height2015","heightSGD2")
SPECIES=("pine2000","spruce2000","birch2000","otherdeciduous2000","contorta2000","oak2000")
ALL=tuple(OTHER)+tuple(VAR2000)
LIMIT=40_000_000

def require(c,msg):
 if not c:raise ValueError(msg)
def sha(f):
 h=hashlib.sha256()
 with Path(f).open("rb") as stream:
  for b in iter(lambda:stream.read(8*1024*1024),b""):h.update(b)
 return h.hexdigest()
def valid(a):
 return np.isfinite(a)&(a>=0)
def convert(ds,w):
 return np.ma.asarray(ds.read(1,window=w,masked=True),dtype="float64").filled(np.nan)
def empty():
 return {"n":0,"sum":0.0,"sq":0.0,"zero":0,"min":float("inf"),"max":float("-inf")}
def add(dest,x):
 x=np.asarray(x,dtype="float64")
 if not x.size:return
 dest["n"]+=len(x);dest["sum"]+=float(np.sum(x,dtype="float64"))
 dest["sq"]+=float(np.dot(x,x));dest["zero"]+=int(np.sum(x==0))
 dest["min"]=min(dest["min"],float(x.min()));dest["max"]=max(dest["max"],float(x.max()))
def finish(x):
 if not x["n"]:return {"count":0,"mean_raw":None,"sd_raw":None,"zero_fraction":None}
 n=x["n"];mean=x["sum"]/n;var=max(0.,x["sq"]/n-mean*mean)
 return {"count":n,"mean_raw":mean,"sd_raw":math.sqrt(var),
         "zero_fraction":x["zero"]/n,"min_raw":x["min"],"max_raw":x["max"]}
def raw_pair(a,b,mask):
 x=a[mask].astype("float64");y=b[mask].astype("float64")
 if len(x)==0:return None
 n=len(x);mx=float(x.mean());my=float(y.mean());delta=y-x
 vx=float(np.mean((x-mx)**2));vy=float(np.mean((y-my)**2))
 cov=float(np.mean((x-mx)*(y-my)))
 return {"n_common":n,"mean_first_raw":mx,"mean_second_raw":my,
         "mean_second_minus_first_raw":float(delta.mean()),
         "mean_absolute_product_difference_raw":float(np.abs(delta).mean()),
         "fraction_second_gt_first":float(np.mean(delta>0)),
         "pearson_source_to_source_not_accuracy":cov/math.sqrt(vx*vy) if vx>0 and vy>0 else None}
def check_files(args):
 j352=json.loads(args.archive352.read_text(encoding="utf-8"))
 j350=json.loads(args.source350.read_text(encoding="utf-8"))
 j348=json.loads(args.source348.read_text(encoding="utf-8"))
 require(j352.get("status")==SOURCE353 and j352["source_p_variables_covered"]==9
         and j352["new_archive_source_tifs"]==7
         and j352["beech_P_archived"] is False,
         "PR352 source cache not in completed verified state")
 require(j350.get("status")==SOURCE350 and j348.get("status")==SOURCE348
         and j350["historical_forest_2003_mask_source_verified"] is False
         and j348["decision_gates"]["permit_new_V4"] is False,
         "Historic cover/physical model stop gate changed")
 require(set(VAR2000.values())==set(x["variable"] for x in j352["products"]
         if not x["reuse_existing_verified_archive"]),"Wrong new source asset lineage")
 paths={}
 for name,variable in VAR2000.items():
  m=next(x for x in j352["products"] if x["variable"]==variable)
  p=args.slu2000/m["asset_name"]
  require(p.is_file() and sha(p)==m["asset_sha256"],
          "Source-release SHA mismatch "+name)
  paths[name]=(p,3021,25)
 for name,(folder,filename,epsg,res) in OTHER.items():
  p=getattr(args,folder)/filename
  require(p.is_file() and p.stat().st_size>0,"Missing pre-archived source "+name)
  paths[name]=(p,epsg,res)
 # Verify source release metadata files, not only TIFF existence.
 for folder,files in (
  (args.slu2000,("slu2000_SHA256SUMS_352.txt",)),
  (args.structure,("structure_release_manifest_282.json",)),
 ):
  for filename in files:require((folder/filename).is_file(),"Source provenance missing "+filename)
 for name in ("2000","2005","2010"):
  for filename in (f"lulea_total_volume_{name}_provenance.json",
                   f"lulea_total_volume_{name}_SHA256SUMS.txt"):
   require((args.vol/filename).is_file(),"Volume release provenance missing "+filename)
 for name,folder in (("2000",args.age),("2005",args.age),("2010",args.age10)):
  for filename in (f"lulea_forest_age_{name}_provenance.json",
                   f"lulea_forest_age_{name}_SHA256SUMS.txt"):
   require((folder/filename).is_file(),"Age release provenance missing "+filename)
 return paths,j352

def main():
 ap=argparse.ArgumentParser()
 for name in ("slu2000","vol","age","age10","structure",
              "archive352","source350","source348","boundary","output"):
  ap.add_argument("--"+name,required=True,type=Path)
 args=ap.parse_args()
 paths,j352=check_files(args)
 bd=json.loads(args.boundary.read_text(encoding="utf-8"))
 require(bd["type"]=="FeatureCollection" and len(bd["features"])==1,"Boundary changed")
 boundary=shape(bd["features"][0]["geometry"])
 require(boundary.is_valid and not boundary.is_empty,"Boundary geometry invalid")
 shape3006=transform_shape(Transformer.from_crs("EPSG:4326","EPSG:3006",always_xy=True).transform,boundary)
 bounds=shape3006.bounds;step=25
 xmin=math.floor(bounds[0]/step)*step
 ymin=math.floor(bounds[1]/step)*step
 xmax=math.ceil(bounds[2]/step)*step
 ymax=math.ceil(bounds[3]/step)*step
 width=int((xmax-xmin)/step);height=int((ymax-ymin)/step)
 require(0<width*height<LIMIT,"Target grid unexpected size")
 target=Affine(step,0,xmin,0,-step,ymax)
 source_stats={name:empty() for name in ALL}
 paired_stats={name:empty() for name in ALL}
 pair_keys=(("vol2000","vol2005"),("vol2005","vol2010"),("vol2000","vol2010"),
            ("age2000","age2005"),("age2005","age2010"),("age2000","age2010"),
            ("height2000","height2015"),("height2015","heightSGD2"))
 pairs={f"{a}_vs_{b}":{"n":0,"sum_x":0.0,"sum_y":0.0,"sum_abs":0.0,
                      "sum_x2":0.0,"sum_y2":0.0,"sum_xy":0.0,
                      "sum_d":0.0,"greater":0} for a,b in pair_keys}
 blocks=defaultdict(lambda:{"n":0,"vol2000_sum":0.0,"vol2010_sum":0.0,
                              "age2000_sum":0.0,"age2010_sum":0.0})
 species_count={"pine":0,"spruce":0,"deciduous":0,"mixed":0,
                "no_matching_species_volume":0}
 species_volume2000=defaultdict(lambda:{"n":0,"vol2000_sum":0.0,"vol2010_sum":0.0})
 total_inside=0;common=0;common_forest_proxy=0
 meta={}
 with ExitStack() as st:
  views={}
  for name,(file,epsg,res) in paths.items():
   source=st.enter_context(rasterio.open(file))
   require(matches_expected_crs(source.crs,epsg) and source.count==1
           and source.nodata is not None
           and all(abs(abs(v)-res)<.05 for v in source.res)
           and source.scales[0]==1 and source.offsets[0]==0,
           "Unverified original source CRS/NoData/scale "+name)
   meta[name]={"sha256":sha(file),"native_EPSG_verified":epsg,
               "native_cell_size_m":res,"native_nodata":float(source.nodata),
               "original_source_name":file.name}
   views[name]=st.enter_context(WarpedVRT(
     source,crs="EPSG:3006",transform=target,width=width,height=height,
     src_nodata=source.nodata,nodata=-9999,resampling=Resampling.average,
     dtype="float32"))
  for rr in range(0,height,256):
   for cc in range(0,width,256):
    w=Window(cc,rr,min(256,width-cc),min(256,height-rr))
    inside=geometry_mask([mapping(shape3006)],out_shape=(int(w.height),int(w.width)),
           transform=window_transform(w,target),invert=True,all_touched=False)
    if not inside.any():continue
    total_inside+=int(inside.sum())
    values={name:convert(view,w) for name,view in views.items()}
    for name,val in values.items():add(source_stats[name],val[inside & valid(val)])
    # Exact complete-case support across ALL 15 products makes the condition
    # interpretable and prevents silently changing forest populations by year.
    joint=inside.copy()
    for val in values.values():joint &= valid(val)
    cnt=int(joint.sum())
    if not cnt:continue
    common+=cnt
    for name,val in values.items():add(paired_stats[name],val[joint])
    for first,second in pair_keys:
     key=f"{first}_vs_{second}"
     x=values[first][joint].astype("float64");y=values[second][joint].astype("float64")
     p=pairs[key];p["n"]+=cnt;p["sum_x"]+=float(x.sum())
     p["sum_y"]+=float(y.sum());p["sum_abs"]+=float(np.abs(y-x).sum())
     p["sum_x2"]+=float(np.dot(x,x));p["sum_y2"]+=float(np.dot(y,y))
     p["sum_xy"]+=float(np.dot(x,y));p["sum_d"]+=float((y-x).sum())
     p["greater"]+=int(np.sum(y>x))
    positive=joint & (values["vol2000"]>0) & (values["vol2005"]>0) & (values["vol2010"]>0)
    common_forest_proxy+=int(positive.sum())
    # Species dominance is a diagnostic only, never a field-observed class.
    spp=np.stack([values[n] for n in SPECIES],axis=0)
    total=values["vol2000"]
    plausible=np.all(np.isfinite(spp)&(spp>=0),axis=0)&(total>0)
    ssum=np.sum(np.where(np.isfinite(spp),spp,0),axis=0)
    closure=plausible & (np.abs(ssum-total)<=np.maximum(1.,.05*np.maximum(total,1)))
    # Pine; Spruce; deciduous birch+other+oak; contorta is NOT merged into pine.
    pvol=values["pine2000"];gvol=values["spruce2000"]
    dvol=values["birch2000"]+values["otherdeciduous2000"]+values["oak2000"]
    classes=np.full(total.shape,4,dtype=np.int8)
    classes[joint]=3
    dom=joint&closure
    classes[dom&(pvol>=.6*total)]=0
    classes[dom&(gvol>=.6*total)]=1
    classes[dom&(dvol>=.6*total)]=2
    classes[joint&~closure]=4
    for index,name in enumerate(("pine","spruce","deciduous","mixed","no_matching_species_volume")):
     target_mask=joint&(classes==index)
     v2000=values["vol2000"][target_mask]
     v2010=values["vol2010"][target_mask]
     count=int(target_mask.sum())
     species_count[name]+=count
     if count:
      s=species_volume2000[name]
      s["n"]+=count;s["vol2000_sum"]+=float(v2000.sum())
      s["vol2010_sum"]+=float(v2010.sum())
    # Spatial 20km grouping on exact EPSG:3006 pixel centres.
    rows,cols=np.nonzero(joint)
    e=xmin+(cc+cols+.5)*step
    n=ymax-(rr+rows+.5)*step
    codes=(np.floor(e/20000).astype("int32")*1000+
           np.floor(n/20000).astype("int32"))
    for code in np.unique(codes):
     select=codes==code
     x=values["vol2000"][joint][select]
     y=values["vol2010"][joint][select]
     ag0=values["age2000"][joint][select];ag10=values["age2010"][joint][select]
     b=blocks[int(code)]
     b["n"]+=int(select.sum())
     b["vol2000_sum"]+=float(x.sum());b["vol2010_sum"]+=float(y.sum())
     b["age2000_sum"]+=float(ag0.sum());b["age2010_sum"]+=float(ag10.sum())
 require(total_inside>0 and common>0 and common_forest_proxy>0,"No valid shared population")
 require(sum(species_count.values())==common,"Species classes don't close to locked population")
 require(sum(b["n"] for b in blocks.values())==common,"20km source blocks do not close")
 for name in paired_stats:require(paired_stats[name]["n"]==common,"Unmatched common cells "+name)
 outputpairs={}
 for key,p in pairs.items():
  require(p["n"]==common,"Unequal pair count")
  n=p["n"];mean_x=p["sum_x"]/n;mean_y=p["sum_y"]/n
  vx=max(0.,p["sum_x2"]/n-mean_x**2)
  vy=max(0.,p["sum_y2"]/n-mean_y**2)
  cov=p["sum_xy"]/n-mean_x*mean_y
  outputpairs[key]={
   "n_same_cells":n,"mean_first_raw":mean_x,"mean_second_raw":mean_y,
   "mean_second_minus_first_raw_not_measured_growth":p["sum_d"]/n,
   "mean_absolute_model_product_difference_raw_not_field_MAE":p["sum_abs"]/n,
   "fraction_second_raw_greater":p["greater"]/n,
   "pearson_model_products_not_accuracy":cov/math.sqrt(vx*vy) if vx>0 and vy>0 else None}
 out={
  "status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
  "original_source_crs_2000_2010":"EPSG:3021",
  "original_source_crs_2015_SGD2":"EPSG:3006",
  "full_source_raster_grids_reprojected_to_actual_working_grid":True,
  "municipal_target_25m_cells_inside_boundary":total_inside,
  "all_15_products_same_cell_support":common,
  "same_cell_area_ha":common*.0625,
  "strict_positive_volume_2000_2005_2010_subset_count":common_forest_proxy,
  "positive_volume_subset_is_validated_2003_forest_mask":False,
  "source_product_count":len(ALL),
  "modelled_P_2000_products_available":9,
  "modelled_beech_P_no_valid_Lulea_cells":True,
  "native_source_product_crs_resolution_sha256":meta,
  "height_2000_to_2015_mean_raw_ratio":(paired_stats["height2015"]["sum"]/paired_stats["height2000"]["sum"] if paired_stats["height2000"]["sum"]>0 else None),
  "height_2000_2015_SGD2_source_unit_scale_mismatch_suspected":(paired_stats["height2000"]["sum"]>0 and paired_stats["height2015"]["sum"]/paired_stats["height2000"]["sum"]>5),
  "height_cross_generation_physical_difference_authorized":False,
  "age_2000_2010_model_difference_is_verified_10_year_ageing":False,
  "age_comparison_needs_rejuvenation_harvest_and_generation_method_audit":True,
  "original_source_height_scale_to_metres_not_independently_verified":True,
 "all_product_valid_on_target_area":{name:finish(v) for name,v in source_stats.items()},
  "all_product_on_15_product_common_cells":{name:finish(v) for name,v in paired_stats.items()},
  "source_pair_diagnostics":outputpairs,
  "species2000_class_on_same_cells_counts":species_count,
  "species2000_class_on_same_cells_volumes":dict(species_volume2000),
  "species2000_class_not_field_truth":True,
  "species_classification_sensitivity_not_independent_confusion_matrix":True,
  "tree_species_2005_2010_2015_SGD2_same_source_products_archived":False,
  "raw_height_or_age_values_physical_units_independently_validated":False,
  "volume_units_and_components_equivalence_independently_verified":False,
  "observed_stand_growth_from_model_differences":False,
  "registered_harvest_overlaid_per_pixel":False,
  "harvest_context_original":"docs/data/historical_forest_mask_gate_350.json",
  "registered_annual_harvest_ha_whole_city_from_PR350":
     json.loads(args.source350.read_text(encoding="utf-8"))["annual_registered_event_areas"],
  "20km_common_support_blocks":[
   {"block_code":str(k),"n":v["n"],
    "mean_volume_2000_raw":v["vol2000_sum"]/v["n"],
    "mean_volume_2010_raw":v["vol2010_sum"]/v["n"],
    "mean_age_2000_raw":v["age2000_sum"]/v["n"],
    "mean_age_2010_raw":v["age2010_sum"]/v["n"]}
   for k,v in sorted(blocks.items())
  ],
  "20km_blocks_leave_one_out_gives_calibrated_CI":False,
  "SLU2000_P_G_semantics_verified":False,
  "SLU2000_exact_local_imagery_date_verified":False,
  "2015_SGD2_exact_same_year_acquisition_verified":False,
  "independent_NFI_field_plot_accuracy_test":False,
  "can_rank_generation_accuracy_or_assign_weights":False,
  "historic_2003_forest_mask_verified":False,
  "physical_V4_authorized":False,"V2_V3_changed":False,
  "decision":"REPRODUCIBLE_DIAGNOSTIC_ONLY_NEED_FIELD_PLOTS_SOURCE_EPOCH_AND_HARVEST_PIXEL_OVERLAY_BEFORE_WEIGHTING"
 }
 args.output.parent.mkdir(exist_ok=True,parents=True)
 args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
 print("PASS_REAL_SAME_GRID_353",json.dumps({
 "n":common,"blocks":len(blocks),"positive_volume_count":common_forest_proxy,
 "species_counts":species_count},ensure_ascii=False))
if __name__=="__main__":main()
