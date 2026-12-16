#!/usr/bin/env python3
"""PR351: live SLU Skogskarta 2000 Rt90 directory audit, not a 2003 forest mask.

Reads HTML listing ONLY (no 100-600 MB rasters). Full source raster CRS,
nodata and value semantics are not certified by directory names. A reliable
future pixel audit must examine native GeoTIFF headers, then warp the entire
raster grid to the actual EPSG:3006 25m work grid, with matched source masks.
"""
from __future__ import annotations
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import urllib.request

URL="https://gis.slu.se/data/slu_forest_map/2000/Data/Raster/Rt90/"
STATUS="LIVE_SLU_SKOGSKARTA_2000_Rt90_DIRECTORY_INVENTORY_351_NO_2003_FOREST_MASK"
REQUIRED={
 "age":{"P":"AGE_XX_P_00.tif","G":"age_xx_g_00.tif"},
 "height":{"P":"HEIGHT_XX_P_00.tif","G":"HEIGHT_XX_G_00.tif"},
 "total_stem_volume":{"P":"TOTALVOL_XX_P_00.tif","G":"TOTALVOL_XX_G_00.tif"},
 "pine_stem_volume":{"P":"PINEVOL_XX_P_00.tif","G":"PINEVOL_XX_G_00.tif"},
 "spruce_stem_volume":{"P":"SPRUCEVOL_XX_P_00.tif","G":"SPRUCEVOL_XX_G_00.tif"},
 "birch_stem_volume":{"P":"BIRCHVOL_XX_P_00.tif","G":"BIRCHVOL_XX_G_00.tif"},
 "other_deciduous_volume":{"P":"DECIDUOUSVOL_XX_P_00.tif","G":"DECIDUOUSVOL_XX_G_00.tif"},
 "contorta_stem_volume":{"P":"CONTORTAVOL_XX_P_00.tif","G":"CONTORTAVOL_XX_G_00.tif"},
 "oak_stem_volume":{"P":"OAKVOL_XX_P_00.tif","G":"OAKVOL_XX_G_00.tif"},
 "beech_stem_volume":{"P":"BEECHVOL_XX_P_00.tif","G":"BEECHVOL_XX_G_00.tif"},
}
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=set()
 def handle_starttag(self,tag,attrs):
  if tag.lower()=="a":
   href=dict(attrs).get("href","")
   self.links.add(href.split("?")[0].split("/")[-1])

def require(ok,msg):
 if not ok:raise ValueError(msg)

def audit(html):
 parser=Links();parser.feed(html)
 names=parser.links
 present=sorted(x for x in names if x.lower().endswith(".tif"))
 require(len(present)>=20,"Original source listing lacks expected count of TIFFs")
 grouped=[]
 for key,pair in REQUIRED.items():
  for variant,file in pair.items():
   require(file in names,"Missing original SLU2000 source file: "+file)
   grouped.append({
    "variable":key,"filename":file,
    "catalog_family_code":variant,
    "raw_directory_url":URL+file,
    "listed_by_original_slu_source":True,
    "native_raster_header_inspected":False,
    "native_CRS_EPSG_verified":None,
    "native_NoData_verified":None,
    "physical_scale_and_unit_verified":False,
    "meaning_of_G_vs_P_verified":False,
   })
 have_biomass=any("BIOMASS" in x.upper() and x.lower().endswith(".tif") for x in present)
 have_mask=any(("FOREST" in x.upper() or "MARKTACK" in x.upper() or "LANDCOVER" in x.upper()) and x.lower().endswith(".tif") for x in present)
 return {
  "status":STATUS,"source_directory":URL,"source_reference_year":2000,
  "original_source_listing_checked_live":True,
  "source_catalogue_expected_nominal_year_is_local_acquisition_date":False,
  "source_file_last_modified_is_acquisition_year":False,
  "SLU_metadata_reports_25m_2000_to_2010":True,
  "expected_native_coordinate_family_from_directory":"Rt90",
  "original_source_CRS_EPSG_verified_from_actual_tif_header":None,
  "working_grid_target_crs":"EPSG:3006","working_grid_cell_m":25,
  "full_original_rastergrid_warp_to_working_crs_done":False,
  "original_2018_NMD_is_2003_forest_mask":False,
  "forest_area_2003_verified":False,
  "plot_independent_validation_performed":False,
  "biomass_for_year_2000_observed_or_computed":False,
  "biomass_conversion_from_stem_volume_authorized":False,
  "year_2003_landcover_estimated":False,
  "original_tif_count":len(present),
  "required_tifs_found":len(grouped),
  "raw_tif_file_names":present,
  "required_products":grouped,
  "biomass_tif_present_in_given_directory":have_biomass,
  "independent_land_cover_tif_present_in_given_directory":have_mask,
  "catalogue_variant_G_P_semantics_verified":False,
  "source_method_note":"SLU Skogskarta 2000: remotely-sensed kNN-style forest model, combines NFI plot data and imagery; not independent 2003 landcover/field truth.",
  "historical_2003_possible_role":"Independent modelled forest STRUCTURE anchor near 2003, subject to observation-date and native-grid verification. Not independent land-cover classification.",
  "required_for_next_pixel_test":[
   "Inspect exact GeoTIFF headers for P and G source variants: EPSG/RT90 definition, NoData, geotransform, scale, unit and class semantics.",
   "Verify 2000 map acquisition dates affecting Lulea and forest-mask population (model valid pixels and zero vs nodata).",
   "Download/window-read authentic original 2000 age, height, total volume and tree-species volume rasters without inventing BIOMASS 2000.",
   "Fully warp actual rasters into identical EPSG:3006/25m grid, not simply transform original bounds.",
   "Cross-tab actual 2000 model-valid, 2010 model-valid and NMD2018 strict forest cells with 2003-2018 dated harvest.",
   "Validate which source cells represent forest before claiming 2003 area change; keep unidentified forest conversion unknown."
  ],
  "decision":"CAN_TEST_2000_MODELLED_STRUCTURE_AND_COHORT_ELIGIBILITY_NOT_YET_2003_FOREST_AREA_OR_BIOMASS"
 }

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--output",required=True,type=Path)
 opt=ap.parse_args()
 request=urllib.request.Request(URL,headers={"User-Agent":"kol-mark-och-trad/351-SLU-directory-audit"})
 with urllib.request.urlopen(request,timeout=45) as response:
  assert response.status==200
  html=response.read(500000).decode("utf-8","replace")
 out=audit(html)
 opt.output.parent.mkdir(exist_ok=True,parents=True)
 opt.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
 print("PASS_LIVE_SLU_2000_DIRECTORY_351",out["required_tifs_found"],
       "BIOMASS_TIF",out["biomass_tif_present_in_given_directory"])
if __name__=="__main__":main()
