#!/usr/bin/env python3
"""PR241 source preflight: determine if *genuine* Omdrev=3 SGD items exist in
the Lulea study geography. It does NOT silently fall back to omdrev 1/2,
does NOT claim the exact #237/#239 forest pixels are covered, and does NOT
conflate the service's 10-band image with historical single-band SGD2_BIO.
"""
from __future__ import annotations
import argparse,datetime,json,urllib.parse,urllib.request,urllib.error
from pathlib import Path
from pyproj import CRS,Transformer
from shapely.geometry import shape
from shapely.ops import transform as transform_geom

SERVICE="https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer"
ALTERNATIVE_SERVICE="https://geodata.skogsstyrelsen.se/arcgis/rest/services/SkogligaGrunddata_3_1/ImageServer"
BLOCKED_STATUS="OFFICIAL_SKS_SGD3_CATALOG_SOURCE_ACCESS_BLOCKED_NOT_VERIFIED"
class SourceAccessBlocked(Exception):
    def __init__(self,failures):
        super().__init__("Official source cannot be accessed; no actual coverage verified")
        self.failures=failures
STATUS="OFFICIAL_SKS_SGD3_LULEA_CATALOG_PREFLIGHT_NOT_25M_BIOMASS_VALIDATION"

def get_json(url,query):
    u=url+"?"+urllib.parse.urlencode(query)
    req=urllib.request.Request(u,headers={"User-Agent":"Lulea-statistik-source-audit-241/1.0"})
    try:
        with urllib.request.urlopen(req,timeout=45) as f:
            out=json.load(f)
    except urllib.error.HTTPError as e:
        if e.code in (401,403):
            raise PermissionError(f'HTTP {e.code} for {urllib.parse.urlsplit(url).path}') from e
        raise
    if not isinstance(out,dict) or out.get("error"):
        raise ValueError(f"ArcGIS source request failed: {str(out)[:500]}")
    return out

def verify_service(s):
    if s.get("type") not in ("ImageServer","Image Service","Image Service Layer"):
        # Some ArcGIS versions omit 'type' in ImageServer JSON.
        if "bandCount" not in s or "pixelSizeX" not in s:
            raise ValueError("Source is not recognizable as an ArcGIS ImageServer")
    n=s.get("bandCount")
    if n is not None and n!=10:
        raise ValueError(f"Unexpected SKS source band count {n}; verify service version")
    fields=[x.get("name","").lower() for x in s.get("fields",[]) if isinstance(x,dict)]
    if not any(x in fields for x in ("omdrev","omdev")):
        raise ValueError("Original service has no verified mosaic revolution field; cannot isolate omdrev 3")
    return "Omdrev" if "omdrev" in fields else "Omdev"

def run(boundary_path):
    boundary=json.loads(boundary_path.read_text(encoding="utf-8"))
    if boundary.get("type")!="FeatureCollection" or len(boundary.get("features",[]))!=1:
        raise ValueError("Expected known single-feature Lulea study boundary")
    g=shape(boundary["features"][0]["geometry"])
    if g.is_empty or not g.is_valid or g.bounds[0]<10 or g.bounds[2]>35 or g.bounds[1]<60 or g.bounds[3]>72:
        raise ValueError("Unexpected/invalid EPSG4326 boundary")
    source_crs=CRS.from_epsg(4326);target_crs=CRS.from_epsg(3006)
    gg=transform_geom(Transformer.from_crs(source_crs,target_crs,always_xy=True).transform,g)
    if gg.is_empty or not gg.is_valid:
        raise ValueError("Invalid correctly transformed EPSG3006 geometry")
    xmin,ymin,xmax,ymax=gg.bounds
    # Two distinct REST paths are present in Skogsstyrelsen's published
    # technical description. Never interpret HTTP 401/403 as 'no Omdrev3'.
    failures=[]
    service=None
    for candidate in (SERVICE,ALTERNATIVE_SERVICE):
        try:
            metadata=get_json(candidate,{"f":"pjson"})
            field=verify_service(metadata)
            service=candidate
            break
        except PermissionError as e:
            failures.append({'service':candidate,'error':str(e)})
    if service is None:
        raise SourceAccessBlocked(failures)
    where=f"{field}=3"
    envelope={"xmin":xmin,"ymin":ymin,"xmax":xmax,"ymax":ymax,
              "spatialReference":{"wkid":3006}}
    query={"f":"json","where":where,"geometry":json.dumps(envelope),
           "geometryType":"esriGeometryEnvelope","inSR":3006,
           "spatialRel":"esriSpatialRelIntersects","returnIdsOnly":"true"}
    try:
        result=get_json(service+"/query",query)
    except PermissionError as e:
        raise SourceAccessBlocked(failures+[{"service":service+"/query","error":str(e)}]) from e
    ids=result.get("objectIds")
    if ids is None:ids=[]
    if not isinstance(ids,list) or any(not isinstance(i,int) for i in ids):
        raise ValueError("Official image service returned no reliable catalog object IDs")
    if len(set(ids))!=len(ids):
        raise ValueError("Duplicate mosaic item IDs")
    # Second independent query for count, same envelope, same Omdrev=3 filter.
    try:
        count=get_json(service+"/query",{**query,"returnIdsOnly":"false","returnCountOnly":"true"})
    except PermissionError as e:
        raise SourceAccessBlocked(failures+[{"service":service+"/query","error":str(e)}]) from e
    total=count.get("count")
    if not isinstance(total,int) or total!=len(ids):
        raise ValueError("Source returns inconsistent revolution-3 item count vs IDs")
    # The envelope selects *candidate mosaic catalog items*; it does not
    # prove that a TIFF pixel exists inside the original municipality polygon.
    report={
      "status":STATUS,
      "source_service":service,
      "catalog_query_date_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "study_boundary_source":str(boundary_path),
      "study_boundary_crs":"EPSG:4326",
      "verified_target_crs":"EPSG:3006",
      "study_boundary_bbox_epsg3006":[xmin,ymin,xmax,ymax],
      "source_query_where":where,
      "source_mosaic_revolution_filter_is_explicit":True,
      "service_band_count":metadata.get("bandCount"),
      "service_band_5_documented_as_biomass_tonnes_dry_per_ha":True,
      "service_band_8_documented_as_unixday":True,
      "service_band_indices_are_documented_one_based":True,
      "service_source_product_observations_are_modelled_not_measured":True,
      "omdrev3_catalog_mosaic_items_intersecting_study_bbox":total,
      "omdrev3_catalog_item_ids":sorted(ids),
      "omdrev3_per_pixel_coverage_on_Lulea_boundary_verified":False,
      "omdrev3_per_pixel_coverage_on_fixed_237_cohort_verified":False,
      "omdrev3_per_pixel_coverage_on_109651_age_and_noevent_cohort_verified":False,
      "omdrev3_band_5_values_and_band_8_dates_sampled":False,
      "2025_date_is_observation_year_for_entire_mosaic":False,
      "source_biomass_component_equivalence_with_SLU2015_and_SGD2_verified":False,
      "historical_2025_biomass_anchor_calibrated":False,
      "backward_forward_growth_model_validated":False,
      "physical_v2_generated":False,
      "2010_reference_used":False,
      "next_required_operation":"Run exact image pixels for Omdrev=3 only, band5 biomass and band8 UnixDay on existing EPSG3006 25m same-cell 237/239 mask; verify valid pixels and true scan years before cross-period comparison."
    }
    return report

def synthetic_test():
    assert verify_service({"bandCount":10,"pixelSizeX":12.5,"fields":[{"name":"Omdrev"}]})=="Omdrev"
    assert verify_service({"bandCount":10,"pixelSizeX":12.5,"fields":[{"name":"Omdev"}]})=="Omdev"
    try:verify_service({"bandCount":10,"pixelSizeX":12.5,"fields":[{"name":"Year"}]})
    except ValueError:pass
    else:raise AssertionError("Mosaic generation field not required")
    print("PASS_SYNTHETIC_241_STRICT_REVOLUTION_GATE")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--test-only",action="store_true")
    args=p.parse_args()
    synthetic_test()
    if args.test_only:return
    try:
        data=run(args.boundary)
    except SourceAccessBlocked as e:
        data={
          "status":BLOCKED_STATUS,
          "official_sources_checked":e.failures,
          "last_source_check_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "source_is_undocumented_or_nonexistent":False,
          "omdrev3_catalog_mosaic_items_intersecting_study_bbox":None,
          "omdrev3_catalog_item_ids":None,
          "omdrev3_per_pixel_coverage_on_Lulea_boundary_verified":False,
          "omdrev3_per_pixel_coverage_on_fixed_237_cohort_verified":False,
          "omdrev3_per_pixel_coverage_on_109651_age_and_noevent_cohort_verified":False,
          "omdrev3_band_5_values_and_band_8_dates_sampled":False,
          "source_access_restored":False,
          "source_mosaic_revolution_filter_is_explicit":False,
          "backward_forward_growth_model_validated":False,
          "physical_v2_generated":False,
          "2010_reference_used":False,
          "additional_authentication_needed":None,
          "possible_causes":["server permission restriction","reverse proxy/endpoint policy","runner network access policy"],
          "next_required_operation":"Verify official access through Skogsstyrelsen or use documented official download products. Do not infer Lulea SGD3 coverage.",
        }
        print("SOURCE_BLOCKED_OFFICIAL_SGD3_NO_FALSE_COVERAGE",json.dumps(e.failures))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    if data["status"]==BLOCKED_STATUS:
        print("INCOMPLETE_NOT_VERIFIED_241_401_403_ACCESS_BLOCK")
    else:
        print("PASS_REAL_SKS_SGD3_OMDREV3_CATALOG_241",data["omdrev3_catalog_mosaic_items_intersecting_study_bbox"])

if __name__=="__main__":main()
