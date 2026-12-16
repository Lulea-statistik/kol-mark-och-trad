#!/usr/bin/env python3
"""PR352. Immutable Lulea source-CRS cuts of 7 usable SLU2000 P rasters.

Age P (2000) and total stem volume P (2000) ALREADY exist in separate GitHub
Releases, so do not re-fetch them. P/G meaning needs producer confirmation;
this archive is P-only. All 8 newly cached originals must independently pass
native EPSG:3021/25m, source scales, NoData and polygon sample checks.
Beech P returned zero source-valid municipal pixels in CI run 49820628593; keep it explicitly unarchived, with a source coverage warning.\nThe clips are DERIVATIVES in native source CRS, not national source originals
and NOT a harmonized 2003 landcover/biomass estimate.

To avoid malicious manifests, source file list and provenance reference tags
are pinned in code rather than using dynamic URLs from external JSON.
"""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

import rasterio
from shapely.geometry import shape

from audit_slu_forest_map_2000_351 import STATUS as INVENTORY_STATUS,REQUIRED,URL
from fetch_and_compare_biomass_native import crop_source,EXPECTED,matches_expected_crs

ROOT=Path(__file__).resolve().parents[1]
STATUS="VERIFIED_SOURCE_CRS_SLU2000_8_P_CLIPS_PLUS_2_PRIOR_RELEASE_REFERENCES_352"
TAG="slu-forest-map-2000-lulea-v1"
LAYERS=(
 "height","pine_stem_volume","spruce_stem_volume","birch_stem_volume",
 "other_deciduous_volume","contorta_stem_volume","oak_stem_volume",

)
ALREADY=(
 ("age","forest-age-lulea-2000-2005-v1","lulea_forest_age_2000_source_crs_clip.tif"),
 ("total_stem_volume","total-wood-volume-lulea-2000-2010-v1",
  "lulea_total_volume_2000_source_crs_clip.tif"),
)
MAX_ASSET_BYTES=2_000_000_000

def sha(path):
 h=hashlib.sha256()
 with Path(path).open("rb") as f:
  for block in iter(lambda:f.read(8*1024*1024),b""):h.update(block)
 return h.hexdigest()

def require(condition,msg):
 if not condition:raise ValueError(msg)

def filename(variable):
 return "lulea_slu2000_"+variable+"_P_native_clip.tif"

def verify_existing_prior_clip(directory,variable,tag,name):
 tif=directory/name
 meta=directory/name.replace("_source_crs_clip.tif","_provenance.json")
 checks=directory/name.replace("_source_crs_clip.tif","_SHA256SUMS.txt")
 require(tif.is_file() and meta.is_file() and checks.is_file(),
         "Missing complete existing release files "+tag)
 records=checks.read_text().splitlines()
 require(len(records)==2,"Invalid existing SHA256SUMS lines "+tag)
 for entry in records:
  checksum,realname=entry.split("  ",1)
  require(realname in (tif.name,meta.name),"Invalid checksum file name "+tag)
  require(sha(directory/realname)==checksum,"Existing published asset corrupted "+realname)
 evidence=json.loads(meta.read_text(encoding="utf-8"))
 require(evidence["year"]=="2000","Existing age/volume release year mismatch")
 require(evidence["source_crs"]=="EPSG:3021"
         and evidence["asset_sha256"]==sha(tif),
         "Existing age/volume release provenance mismatch")
 with rasterio.open(tif) as src:
  require(src.count==1 and matches_expected_crs(src.crs,3021)
          and all(abs(abs(r)-25)<.05 for r in src.res)
          and src.nodata==-9999, "Existing source-CRS archive raster changed")
 require(sha(tif)==records[0].split("  ",1)[0],"Existing archive tif not indexed first")
 return {"variable":variable,"original_filename":REQUIRED[variable]["P"],
         "origin_url":URL+REQUIRED[variable]["P"],
         "archive_release":tag,"asset_name":tif.name,
         "asset_sha256":sha(tif),"asset_size_bytes":tif.stat().st_size,
         "reuse_existing_verified_archive":True,
         "new_SLUServer_request_required":False}

def prepare(args):
 catalogue=json.loads(args.inventory.read_text(encoding="utf-8"))
 require(catalogue.get("status")==INVENTORY_STATUS
         and catalogue["original_source_listing_checked_live"] is True
         and catalogue["required_tifs_found"]==20,
         "Original PR351 catalogue not yet source-verified")
 require(catalogue["biomass_tif_present_in_given_directory"] is False
         and catalogue["independent_land_cover_tif_present_in_given_directory"] is False,
         "Source catalogue changed; do not silently infer 2000 biomass or cover")
 boundary_document=json.loads(args.boundary.read_text(encoding="utf-8"))
 require(boundary_document.get("type")=="FeatureCollection"
         and len(boundary_document.get("features",[]))==1,
         "Boundary must have exactly one EPSG:4326 feature")
 geom=shape(boundary_document["features"][0]["geometry"])
 require(geom.is_valid and not geom.is_empty,"Boundary geometry invalid")
 args.directory.mkdir(exist_ok=True,parents=True)
 for layer in LAYERS: EXPECTED[layer]=(3021,25.0)
 source_manifest=[]
 for layer in LAYERS:
  original=REQUIRED[layer]["P"]
  url=URL+original
  dest=args.directory/filename(layer)
  require(not dest.exists(),"Refuse to overwrite existing unverified output "+str(dest))
  info={"sources":{}}
  print("ARCHIVE_ONCE_NATIVE_2000",layer,url,flush=True)
  crop_source(url,layer,geom,dest,info)
  require(dest.is_file() and 0<dest.stat().st_size<MAX_ASSET_BYTES,
          "Asset too large or nonexistent "+layer)
  meta=info["sources"][layer]
  with rasterio.open(dest) as src:
   require(matches_expected_crs(src.crs,3021)
           and src.count==1 and src.nodata==-9999,
           "Output source CRS/NoData/band mismatch "+layer)
   require(all(abs(abs(r)-25)<.05 for r in src.res),
           "Original 25m resolution changed "+layer)
   require(src.width*src.height>0,
           "Source raster has no valid dimensions "+layer)
  record={"variable":layer,"original_filename":original,
   "origin_url":url,"archive_release":TAG,"asset_name":dest.name,
   "asset_sha256":sha(dest),"asset_size_bytes":dest.stat().st_size,
   "source_crs_expected_and_verified":"EPSG:3021",
   "source_resolution_m":25,
   "source_nodata":meta["source_nodata"],
   "source_scale":meta["source_scale"],
   "source_offset":meta["source_offset"],
   "source_valid_pixels_in_project_boundary":meta["valid_inside_polygon_pixels"],
   "source_native_crop_shape":meta["crop_size"],
   "source_2000_model_not_direct_field_truth":True,
   "original_2000_values_are_not_physical_biomass":True,
   "reuse_existing_verified_archive":False}
  source_manifest.append(record)
 # No SLU calls for existing files, independently compare bytes against
 # their own previously published SHA256SUMS and release provenance.
 for variable,tag,name in ALREADY:
  root=args.prior_age if variable=="age" else args.prior_volume
  source_manifest.append(verify_existing_prior_clip(root,variable,tag,name))
 require(len(source_manifest)==9 and len(set(v["variable"] for v in source_manifest))==9,
         "Incorrect P-only source inventory")
 return {"status":STATUS,"created_utc":datetime.now(timezone.utc).isoformat(),
 "new_release_tag":TAG,"source_reference_year":2000,
 "original_directory":URL,
 "original_source_catalogue":"docs/data/slu_forest_map_2000_351.json",
 "project_boundary_file":"docs/data/lulea_boundary.geojson",
 "project_boundary_source_crs":"EPSG:4326",
 "project_boundary_sha256":sha(args.boundary),
 "native_archive_crs":"EPSG:3021","native_archive_resolution_m":25,
 "target_analysis_crs":"EPSG:3006","target_analysis_resolution_m":25,
 "all_new_source_clips_read_from_original_slu_once":True,
 "new_archive_source_tifs":7,
 "previously_archived_and_reused_source_tifs":2,\n "beech_P_Lulea_source_valid_cells_in_failed_run_49820628593":0,\n "beech_P_archived":False,\n "beech_P_not_archived_reason":"Original SLU2000 BEECHVOL_XX_P_00.tif yielded zero source-valid pixels within Lulea project boundary in GitHub Actions run 49820628593; no biological absence inference.",
 "source_p_variables_covered":9,
 "source_g_variant_semantics_verified":False,
 "g_variants_archived":False,
 "all_new_source_clips_are_native_polygon_clips_not_national_original":True,
 "physical_scale_and_class_semantics_independently_certified":False,
 "SLU2000_forest_mask_2003_verified":False,
 "SLU2000_biomass_from_volume_created":False,
 "all_outputs_are_independent_field_measurements":False,
 "published_2000_archive_means_no_further_SLU_fetch_needed_for_P_source_clips":True,
 "V2_V3_changed":False,"physical_V4_authorized":False,
 "source_citation":"SLU Skogskarta, Institutionen for skoglig resurshushallning, SLU",
 "source_description":"https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/",
 "licence_status":"Producer reuse terms should be confirmed for redistribution; attribution and transformation are recorded, not asserted as CC BY.",
 "products":source_manifest,
 "decision":"REUSE_VERIFIED_P_NATIVE_CROPS_FROM_GITHUB_RELEASES_NO_NEW_SLU_CALLS_FOR_THOSE_10_VARIABLES"}

def verify(args):
 meta=args.directory/"slu2000_release_manifest_352.json"
 require(meta.is_file(),"Release manifest not found")
 j=json.loads(meta.read_text(encoding="utf-8"))
 require(j.get("status")==STATUS
         and j.get("source_reference_year")==2000
         and j.get("new_release_tag")==TAG
         and j.get("new_archive_source_tifs")==7
         and j.get("previously_archived_and_reused_source_tifs")==2
         and j.get("source_p_variables_covered")==9,
         "Manifest archive/inventory status invalid")
 require(j["native_archive_crs"]=="EPSG:3021"
         and j["target_analysis_crs"]=="EPSG:3006"
         and j["source_g_variant_semantics_verified"] is False
         and j["g_variants_archived"] is False
         and j["SLU2000_forest_mask_2003_verified"] is False
         and j["SLU2000_biomass_from_volume_created"] is False,
         "Prohibited forest classification or biomass inference in source archive")
 require(len(j["products"])==9,"Wrong number of P sources")
 check=set()
 for x in j["products"]:
  require(x["variable"] not in check,"Duplicate source variable")
  check.add(x["variable"])
  if x["reuse_existing_verified_archive"]:
   require(x["archive_release"] in (ALREADY[0][1],ALREADY[1][1])
           and not x["new_SLUServer_request_required"],
           "Existing raster incorrectly re-fetched")
  else:
   tif=args.directory/x["asset_name"]
   require(tif.is_file() and sha(tif)==x["asset_sha256"]
           and 0<tif.stat().st_size<MAX_ASSET_BYTES,
           "Raster SHA256 mismatch "+x["asset_name"])
   with rasterio.open(tif) as r:
    require(matches_expected_crs(r.crs,3021) and r.count==1
            and r.nodata==-9999
            and all(abs(abs(v)-25)<.05 for v in r.res),
            "Native source grid mismatch "+x["variable"])
 require(check==set(REQUIRED)-{"beech_stem_volume"},"Not all nine source-valid P variables represented")
 print("PASS_SOURCE_VERIFIED_SLU2000_RELEASE_352",len(check),
       "WITH_2_EXISTING_ARCHIVES_BEECH_NODATA_EXCLUDED_NO_2003_FOREST_MASK")

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--directory",type=Path,required=True)
 ap.add_argument("--prepare",action="store_true")
 ap.add_argument("--verify",action="store_true")
 ap.add_argument("--inventory",type=Path,default=ROOT/"docs/data/slu_forest_map_2000_351.json")
 ap.add_argument("--boundary",type=Path,default=ROOT/"docs/data/lulea_boundary.geojson")
 ap.add_argument("--prior-age",type=Path)
 ap.add_argument("--prior-volume",type=Path)
 args=ap.parse_args()
 require(args.prepare != args.verify,"Choose exactly one --prepare or --verify")
 if args.prepare:
  require(args.prior_age and args.prior_volume,
          "Both existing releases must be downloaded and SHA-verified first")
  j=prepare(args)
  meta=args.directory/"slu2000_release_manifest_352.json"
  meta.write_text(json.dumps(j,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                  encoding="utf-8")
  checks=args.directory/"slu2000_SHA256SUMS_352.txt"
  checks.write_text("".join(v["asset_sha256"]+"  "+v["asset_name"]+"\n"
                           for v in j["products"] if not v["reuse_existing_verified_archive"])
                    +sha(meta)+"  "+meta.name+"\n",encoding="utf-8")
 verify(args)
if __name__=="__main__":main()
