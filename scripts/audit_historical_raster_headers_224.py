#!/usr/bin/env python3
"""PR224: genuinely probe remote historical raster headers, not inferred file coverage.

All-source comparison requires verified native CRS, resolution and NoData.
A verified remote header does not prove a year-specific Lulea same-cell raster
or physical biomass calibration. Does not read pixel arrays or perform a map join.
"""
from __future__ import annotations
import argparse,datetime,json,math
from pathlib import Path
from audit_sgd2_2015_growth_inputs import audit_one as probe
from fetch_and_compare_biomass_native import matches_expected_crs
import rasterio

BASE15="https://gis.slu.se/data/slu_forest_map/2015/data/"
BASE2="https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/"
SOURCE={
"2010_biomass_original":{"url":"https://gis.slu.se/data/slu_forest_map/2010/Data/Raster/Rt90/BIOMASS_XX_P_10.tif","nominal_year":2010,"expected_res_m":25.0,"expected_epsg":3021,"kind":"modelled_biomass","role":"CONTEXT_ONLY_UNCERTAIN_UNIT_AND_COMPONENTS"},
"2015_total_volume":{"url":BASE15+"VolTot_leaf.tif","nominal_year":2015,"expected_res_m":12.5,"expected_epsg":3006,"kind":"modelled_volume","role":"2015_COVARIATE"},
"2015_pine_volume":{"url":BASE15+"TallVol_leaf.tif","nominal_year":2015,"expected_res_m":12.5,"expected_epsg":3006,"kind":"modelled_pine_volume","role":"2015_SPECIES"},
"2015_spruce_volume":{"url":BASE15+"GranVol_leaf.tif","nominal_year":2015,"expected_res_m":12.5,"expected_epsg":3006,"kind":"modelled_spruce_volume","role":"2015_SPECIES"},
"2015_deciduous_volume":{"url":BASE15+"LovVol_leaf.tif","nominal_year":2015,"expected_res_m":12.5,"expected_epsg":3006,"kind":"modelled_deciduous_volume","role":"2015_SPECIES"},
"2015_diameter":{"url":BASE15+"DGV_leaf.tif","nominal_year":2015,"expected_res_m":12.5,"expected_epsg":3006,"kind":"modelled_DGV","role":"2015_COVARIATE"},
"2015_height":{"url":BASE15+"HGV_leaf.tif","nominal_year":2015,"expected_res_m":12.5,"expected_epsg":3006,"kind":"modelled_height","role":"HEIGHT_NOT_AGE"},
"omdrev2_volume":{"url":BASE2+"SGD2_VOL.tif","nominal_year":None,"expected_res_m":10.0,"expected_epsg":3006,"kind":"modelled_volume","role":"OMDREV2_NOT_SINGLE_2018_DATE"},
"omdrev2_diameter":{"url":BASE2+"SGD2_DGV.tif","nominal_year":None,"expected_res_m":10.0,"expected_epsg":3006,"kind":"modelled_DGV","role":"OMDREV2_NOT_SINGLE_2018_DATE"},
"omdrev2_height":{"url":BASE2+"SGD2_HGV.tif","nominal_year":None,"expected_res_m":10.0,"expected_epsg":3006,"kind":"modelled_height","role":"HEIGHT_NOT_AGE"},
"sgd2_age2025_pine":{"url":BASE2+"alder/SGD2_alder_2025_tall.tif","nominal_year":2025,"expected_res_m":10.0,"expected_epsg":3006,"kind":"modelled_age","role":"2025_NOT_OBSERVED_2018"},
"sgd2_age2025_spruce":{"url":BASE2+"alder/SGD2_alder_2025_gran.tif","nominal_year":2025,"expected_res_m":10.0,"expected_epsg":3006,"kind":"modelled_age","role":"2025_NOT_OBSERVED_2018"},
"sgd2_sis_pine":{"url":BASE2+"sis/SGD2_SIS_tall.tif","nominal_year":None,"expected_res_m":10.0,"expected_epsg":3006,"kind":"site_index","role":"UNVERIFIED_UNITS_AND_VINTAGE"},
"sgd2_sis_spruce":{"url":BASE2+"sis/SGD2_SIS_gran.tif","nominal_year":None,"expected_res_m":10.0,"expected_epsg":3006,"kind":"site_index","role":"UNVERIFIED_UNITS_AND_VINTAGE"}
}
def special_2010(info):
    item={"source_url":info["url"],"kind":info["kind"],"nominal_year":2010,
          "expected_crs":"EPSG:3021","expected_resolution_m":25,
          "physical_units_verified":False,"historical_observation_date_verified":False}
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
                          GDAL_HTTP_MAX_RETRY="1",GDAL_HTTP_TIMEOUT="20"):
            with rasterio.open("/vsicurl/"+info["url"]) as x:
                ok=matches_expected_crs(x.crs,3021)
                res=all(math.isclose(abs(y),25,abs_tol=.1) for y in x.res)
                item["raster_metadata"]={
                   "native_crs_epsg":x.crs.to_epsg() if x.crs else None,
                   "crs_3021_checked":ok,"native_resolution_m":list(x.res),
                   "resolution_checked":res,"shape":[x.width,x.height],
                   "bounds":list(map(float,x.bounds)),"nodata":x.nodata,
                   "scale":list(map(float,x.scales)),
                   "offset":list(map(float,x.offsets)),
                   "native_band_unit":list(x.units)}
                if not ok or not res or x.count!=1 or x.nodata is None:
                    raise ValueError("2010 source native CRS/resolution/NoData mismatch")
                item["remote_raster_metadata_status"]="VERIFIED_GEOMETRY_AND_NODATA"
    except Exception as exc:
        item["remote_raster_metadata_status"]="REMOTE_ACCESS_OR_METADATA_FAILURE"
        item["error"]=str(exc)[:800]
    return item

def audit():
    sources={}
    for name,item in SOURCE.items():
        if name=="2010_biomass_original":value=special_2010(item)
        else:
            meta={"url":item["url"],"nominal_year":item["nominal_year"],
                  "kind":item["kind"],"role":item["role"],
                  "expected_res_m":item["expected_res_m"]}
            value=probe(name,meta)
        value["expected_source_epsg"]=item["expected_epsg"]
        value["native_epsg_not_interchangeable_with_web_map"]=True
        value["nominal_year_is_exact_local_acquisition_date_verified"]=False
        value["complete_25m_Lulea_joint_valid_cell_coverage_verified_by_header"]=False
        value["native_unit_semantic_certified"]=False
        sources[name]=value
    verified=[key for key,v in sources.items() if v["remote_raster_metadata_status"]=="VERIFIED_GEOMETRY_AND_NODATA"]
    return {
       "status":"REAL_REMOTE_HISTORICAL_RASTER_HEADER_AUDIT_NOT_SAME_CELL_COMPLETENESS",
       "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "sources":sources,"catalogued_source_count":len(sources),
       "remote_geometry_verified_count":len(verified),
       "remote_geometry_verified_names":verified,
       "local_original_2010_biomass_crs_expected":"EPSG:3021",
       "2015_and_SGD2_source_crs_expected":"EPSG:3006",
       "actual_2010_source_crs_verified":sources["2010_biomass_original"]["remote_raster_metadata_status"]=="VERIFIED_GEOMETRY_AND_NODATA",
       "historical_2003_full_predictor_set_found":False,
       "historical_2010_full_predictor_set_found":False,
       "2015_vintage_is_actual_local_acquisition_date":False,
       "omdrev2_is_uniformly_dated_2018":False,
       "age_2025_accepted_as_2018_age":False,
       "2010_archived_biomass_physically_comparable_to_2015_and_2018":False,
       "pixelwise_reprojection_or_mask_undertaken":False,
       "complete_joint_forest_cell_coverage_computed":False,
       "previous_joint_Lulea_2015_SGD2_cells_from_PR221":132527,
       "independent_field_biomass_validation_done":False,
       "any_2003_2018_biomass_backcast_generated":False,
       "physical_model_v2_generated":False,
       "blocking_steps":[
         "Inspect source header probe failures without interpreting access errors as nonexistence",
         "Confirm original 2010 biomass unit and aboveground component definition with data producer",
         "Verify source-cell raster values and 2003/2010/2015/SGD2 common forest mask in source CRS and full true reprojection to EPSG:3006 grid",
         "Date individual 2015 and SGD2 model rasters using actual scanning metadata, not product label",
         "Verify any usable historical stand-age product independently of 2025 model labels",
         "Validate same-area units and independency of field plot targets before model deployment"
       ]
    }
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    o=audit()
    assert len(o["sources"])==len(SOURCE)==14
    assert sum(v["remote_raster_metadata_status"]=="VERIFIED_GEOMETRY_AND_NODATA" for v in o["sources"].values())==o["remote_geometry_verified_count"]
    assert not o["complete_joint_forest_cell_coverage_computed"]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_REMOTE_SOURCE_HEADER_AUDIT_224",o["remote_geometry_verified_count"],len(o["sources"]))
if __name__=="__main__":main()
