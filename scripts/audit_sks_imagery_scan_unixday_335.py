#!/usr/bin/env python3
"""PR335: PROBE official SKS 10-band ImageServer original UnixDay and leaf bands.

This is genuine service-source feasibility, NOT same-cell 932539 source
dating. PR326 used 2.5km scan metadata vector for 100% geographic coverage,
but did NOT verify dated SGD2 model pixels or the image service Band 8.
A source date in the service can still be rasterized 2.5km metadata; no
sub-pixel precision or physical growth is inferred.

Use 17 published 20km Lulea block extents and fixed public sample-grid
positions. Do NOT probe NFI plot coordinates or store private plot data.
Always force mosaicRule Omdrev=2 to avoid newer 2025+ Omdrev=3.
Leaf class descriptions changed across Skogsstyrelsen 2024 and 2026 docs;
report observed raw category codes, do not silently assign leaf-on/off.
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request
from urllib.error import URLError, HTTPError

SERVICE="https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer"
BLOCKED_STATUS="SKS_ARCGIS_IMAGESERVER_ACCESS_BLOCKED_HTTP_401_OR_403_335_NOT_SOURCE_VERIFICATION"
VERIFIED_STATUS="REAL_SKOGSSTYRELSEN_10BAND_OMDREV2_UNIXDAY_LEAF_STATE_SERVICE_PROBE_335_NOT_SAME_CELL_DATING"
TECH_DOC="https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf"
PREV326="REAL_20KM_LOCKED_G_SCANINDEX_HGV7M_SAME_CELL_OVERLAP_326_NOT_GROWTH"
# ArcGIS raster function "Urval" band identifiers use ZERO-based indexing.
# Original 10-band source indices: UnixDay index 7, LovAvLov index 8,
# NMD productive mask index 9.
RULE_DAY={
    "rasterFunction":"Urval",
    "rasterFunctionArguments":{"BandIds":[7,9],"IncludedRanges":[0,65535,0,2]}
}
RULE_LEAF={
    "rasterFunction":"Urval",
    "rasterFunctionArguments":{"BandIds":[8,9],"IncludedRanges":[0,2,0,2]}
}
MOSAIC={"where":"Omdrev=2"}
SAMPLE_OFFSETS=((10000,10000),(5000,15000),(15000,5000))


def require(value, message):
    if not value:
        raise ValueError(message)


def request_json(endpoint,params,timeout=40):
    url=endpoint+"?"+urllib.parse.urlencode(
        {k:(json.dumps(v,ensure_ascii=False,separators=(",",":"))
            if isinstance(v,(dict,list)) else str(v)) for k,v in params.items()}
    )
    last_error=None
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={
                "User-Agent":"MunicipalForestSourceAudit/1.0 (NFI-SGS-335)",
                "Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=timeout) as response:
                raw=response.read(5_000_000)
            require(len(raw)<5_000_000,"Unexpectedly large ArcGIS metadata response")
            result=json.loads(raw)
            require(isinstance(result,dict),"ArcGIS returned non-object")
            require("error" not in result,
                    "ArcGIS image source REST error: "
                    +json.dumps(result["error"],ensure_ascii=False)[:700])
            return result
        except HTTPError as error:
            if error.code in (401,403):
                # Respect the image service access control. Never retry
                # authorization denial, infer data values from 2.5km
                # metadata, or substitute unrelated API credentials.
                raise PermissionError(
                    "SKS official ArcGIS ImageServer returned HTTP "
                    +str(error.code)+
                    "; this runner has no authorized image-service access. "
                    "Ask Skogsstyrelsen for the legitimate REST/WMS "
                    "connection method; do not infer UnixDay/leaf values."
                ) from error
            last_error="HTTP "+str(error.code)
            if error.code not in (429,500,502,503,504):
                raise RuntimeError(
                    "Original SKS ArcGIS ImageServer source returned "
                    +last_error+"; do not substitute another Omdrev"
                ) from error
            if attempt<2: time.sleep(attempt+1)
        except (URLError,TimeoutError) as error:
            last_error=str(error)
            if attempt<2: time.sleep(attempt+1)
    raise RuntimeError("Official SKS ImageServer source request failed: "+str(last_error))


def parse_pixel(result):
    value=result.get("value")
    if value is None:return None
    if isinstance(value,(int,float)) and value==int(value):
        return int(value)
    if isinstance(value,str):
        stripped=value.strip()
        try:
            if float(stripped)==int(float(stripped)):
                return int(float(stripped))
        except (ValueError,TypeError):
            return None
    return None


def identify(x,y,rule):
    return request_json(SERVICE+"/identify",{
        "geometry":{"x":x,"y":y,"spatialReference":{"wkid":3006}},
        "geometryType":"esriGeometryPoint",
        "mosaicRule":MOSAIC,
        "renderingRule":rule,
        "returnGeometry":"false",
        "returnCatalogItems":"false",
        "returnPixelValues":"false",
        "pixelSize":"10,10",
        "f":"json"
    })


def iso_unix_day(v):
    require(type(v) is int and 12000 <= v <= 30000,
            "SKS scan day outside plausible epoch days: "+str(v))
    when=dt.date(1970,1,1)+dt.timedelta(days=v)
    require(dt.date(2002,1,1)<=when<=dt.date(2052,12,31),
            "Original SKS epoch time outside plausible scanning era")
    return when.isoformat()


def check_baseline(s):
    require(s["status"]==PREV326
            and s["analysis_crs"]=="EPSG:3006"
            and s["cell_size_m"]==25
            and s["locked_forest_cells"]==1286044
            and s["same_cell_counts"][
                "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"
            ]==932539
            and s["date_coverage_percent_of_locked"]==100.0,
            "Real 1286044 / 932539 SKS index baseline changed")
    require(s["scan_metadata_vector_not_G_raster_band8"] is True
            and s["dated_G_model_pixel_proven_same_original_scan_tile_identity"] is False
            and s["current_zip_equals_authorized_image_server_verified"] is False
            and s["physical_growth_V4_authorized"] is False,
            "Past 326 limitation unexpectedly changed")
    blocks=s["20km_blocks"]
    require(len(blocks)==17
            and sum(x["locked"] for x in blocks)==1286044
            and sum(x["G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"]
                    for x in blocks)==932539,
            "Original 17 source block counts no longer closed")
    return blocks


def audit(source326,out):
    base=json.loads(Path(source326).read_text(encoding="utf-8"))
    blocks=check_baseline(base)
    meta=request_json(SERVICE,{"f":"json"})
    # The current 2026 official specification says EPSG3006 / 10band.
    count=meta.get("bandCount")
    sourceSR=meta.get("spatialReference") or {}
    epsg=sourceSR.get("wkid",sourceSR.get("latestWkid"))
    require(count==10 and epsg==3006,
            "2026 official image service 10 band / EPSG3006 source header not confirmed: "
            +repr({"bandCount":count,"wkid":epsg}))
    source_catalog=request_json(SERVICE+"/query",{
        "where":"Omdrev=2","returnIdsOnly":"true","f":"json"
    })
    ids=source_catalog.get("objectIds")
    require(isinstance(ids,list) and ids and len(ids)<20000,
            "No actual omdrev2 image sources in live original image service")
    # ArcGIS ObjectIDs are dynamic across image service rebuilds. We record
    # only how many records were found, never treat ids as immutable.
    require(all(type(i) is int for i in ids),
            "Unexpected ArcGIS omdrev2 image service source object ids")

    # Public *deterministic* points in the published 20km geographic
    # blocks. These are NOT NFI positions or confirmed same-mask 25m cells.
    success=Counter()
    by_year=Counter()
    leaf_raw=Counter()
    source_days=Counter()
    lookup_failures=0
    sample_num=0
    same_block_reference=0
    for b in blocks:
        if b["locked"]<=0:continue
        origin_x=int(b["east_block"])*20000
        origin_y=int(b["north_block"])*20000
        original_scan_dates={
            row["date"] for row in b.get("scan_dates",[])
        }
        for dx,dy in SAMPLE_OFFSETS:
            # Named block grid coordinates already certify EPSG3006
            # block grouping. Nothing is reprojected or sampled as raster
            # on a different CRS.
            x=origin_x+dx
            y=origin_y+dy
            sample_num+=1
            date_probe=identify(x,y,RULE_DAY)
            rawday=parse_pixel(date_probe)
            if rawday is None:
                lookup_failures+=1
                continue
            date=iso_unix_day(rawday)
            success["date_and_forced_omdrev2"]+=1
            by_year[date[:4]]+=1
            source_days[date]+=1
            if date in original_scan_dates:
                same_block_reference+=1
            leaf_probe=identify(x,y,RULE_LEAF)
            leaf=parse_pixel(leaf_probe)
            if leaf is None: continue
            require(leaf in (0,1,2),
                    "Unexpected genuine leaf-state categorical code: "+repr(leaf))
            success["date_and_leaf_same_probe"]+=1
            leaf_raw[str(leaf)]+=1
            if sample_num>=51:
                break
    require(sample_num>0,"No actual published SKS 20km blocks to sample")
    require(success["date_and_forced_omdrev2"]>=2,
            "Cannot verify any real pixel UnixDay values in official forced Omdrev2 service")
    require(success["date_and_leaf_same_probe"]>=1,
            "Cannot verify real leaf-state categories in forced Omdrev2 service")
    require(sum(by_year.values())==success["date_and_forced_omdrev2"],
            "Real original scan-date year groups not closed")
    require(sum(leaf_raw.values())==success["date_and_leaf_same_probe"],
            "Real original leaf group samples not closed")
    # We do NOT assert these public block sample points are candidate cells
    # or that per-raster-pixel dates have an independent temporal resolution.
    report={
        "status":VERIFIED_STATUS,
        "official_technical_specification_revised_2026_05_07":TECH_DOC,
        "source_imagery_service":SERVICE,
        "imagery_service_band_count":count,
        "imagery_service_native_crs":"EPSG:3006",
        "live_omdrev2_source_image_records_count":len(ids),
        "forced_mosaicRule_omdrev2":True,
        "mosaicRule_omdrev3_not_assumed_absent":True,
        "sample_method":"Published real 20km geographic block fixed 3 interior points, not individually matched 25m candidate cells, no NFI locations",
        "real_20km_reference_blocks":len(blocks),
        "nominal_public_probe_points":sample_num,
        "probes_without_source_date":lookup_failures,
        "real_omdrev2_unixday_probes":success["date_and_forced_omdrev2"],
        "real_omdrev2_unixday_and_leaf_probes":success["date_and_leaf_same_probe"],
        "real_unixday_by_acquisition_year":dict(sorted(by_year.items())),
        "observed_raw_leaf_state_codes":dict(sorted(leaf_raw.items())),
        "real_unixday_probe_dates":dict(sorted(source_days.items())),
        "probes_dated_same_as_2p5km_metadata_somewhere_in_same20km_block":same_block_reference,
        "old_metadata_vector_and_new_band8_are_proven_same_original_data_vintage":False,
        "original_G_downloaded_zip_and_omdrev2_ImageServer_pixel_values_proven_equal":False,
        "real_932539_candidate_cells_pixel_UNIXDAY_join_completed":False,
        "full_10m_raster_grid_reprojected_to_25m_for_new_band8":False,
        "this_probe_estimates_independent_pixel_date_resolution":False,
        "2024_versus_2026_leaf_coding_documentation_discrepancy":True,
        "leaf_value_1_vs_2_mapping_must_use_current_product_version":True,
        "live_service_access_is_not_independent_skanning_observation":True,
        "NFI_traning_holdout_independence_verified":False,
        "biomass_V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"Confirm original service availability and real Band8/9 before attempting a full 932539-cell same-mask GIS join. Determine whether dates are still 2.5km metadata materialized on 10m pixels and whether G ZIP is same Omdrev2 version. No physical growth until age, species G, and field independence proven."
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                   encoding="utf-8")
    print("PR335_REAL_SKOGSSTYRELSEN_SERVICE",json.dumps({
        "native_epsg":epsg,"bands":count,
        "forced_omdrev2_records":len(ids),
        "successful_unixday_probes":success["date_and_forced_omdrev2"],
        "leaf_state_codes":dict(leaf_raw),
        "years":dict(by_year),
        "not_full_932539_join":True,
        "V4":False
    },ensure_ascii=False))
    print("PASS_REAL_SKOGSSTYRELSEN_UNIXDAY_BAND8_LEAF_BAND9_335_NO_GROWTH")


def classify_explicit_authorization_block(source326,output,error):
    """Emit an audit ACCESS DIAGNOSTIC, never a successful raster observation.

    Only legitimate HTTP 401/403 counts as controlled external dependency.
    All other source/schema/network exceptions still fail the workflow.
    No source-service pixel, year, leaf code or even remote header was read.
    """
    require(isinstance(error,PermissionError),
            "Only explicit HTTP authorization denials can be classified")
    code=401 if "HTTP 401" in str(error) else 403 if "HTTP 403" in str(error) else None
    require(code in (401,403),"Unrecognized authorization blocker: "+str(error))
    original=json.loads(Path(source326).read_text(encoding="utf-8"))
    blocks=check_baseline(original)
    report={
        "status":BLOCKED_STATUS,
        "type":"SOURCE_ACCESS_DIAGNOSTIC_NOT_LIVE_RASTER_EVIDENCE",
        "source_imagery_service":SERVICE,
        "http_status":code,
        "source_request_stage":"original_image_service_metadata_or_later_probe",
        "official_technical_specification_revised_2026_05_07":TECH_DOC,
        "previous_326_locked_forest_cells_original_source":1286044,
        "previous_326_Heureka_candidate_cells_original_source":932539,
        "previous_326_20km_source_blocks":len(blocks),
        "previous_326_source_crs":"EPSG:3006",
        "authenticated_image_service_access_confirmed":False,
        "remote_service_band_count_verified":False,
        "remote_service_crs_verified":False,
        "remote_service_omdrev2_catalog_verified":False,
        "real_unixday_values_verified":False,
        "real_leaf_state_values_verified":False,
        "observed_unixday_values":[],
        "observed_leaf_state_codes":{},
        "observed_acquisition_years":{},
        "new_scanning_date_of_locked_forest_known":False,
        "real_932539_candidate_cells_pixel_UNIXDAY_join_completed":False,
        "current_zip_equals_authorized_image_server_verified":False,
        "release_ready_original_service_data_335":False,
        "publish_as_original_source_results_allowed":False,
        "biomass_V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"BLOCKED_EXTERNAL_ACCOUNT_REQUIRED_ASK_OFFICIAL_SOURCE_PROVIDER_AND_KEEP_PR_DRAFT",
        "source_account_request_url":"https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/anvandarkonto/",
    }
    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                      encoding="utf-8")
    print("PR335_EXPECTED_EXTERNAL_AUTH_BLOCK_NOT_SOURCE_VERIFICATION",
          json.dumps({
              "source":SERVICE,
              "HTTP":code,
              "original_real_dates":0,
              "not_a_successful_data_validation":True,
              "no_publish":True,
              "V4":False
          },ensure_ascii=False))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source326",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument(
        "--classify-auth-block",action="store_true",
        help="Emit a separate, explicitly blocked access diagnostic for HTTP 401/403; "
             "never mark source data verified or publish blocked reports as real data.")
    a=p.parse_args()
    try:
        audit(a.source326,a.output)
    except PermissionError as error:
        if not a.classify_auth_block:
            raise
        classify_explicit_authorization_block(a.source326,a.output,error)
