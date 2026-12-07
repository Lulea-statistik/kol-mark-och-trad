#!/usr/bin/env python3
"""PR230: safe HTTP/ArcGIS API diagnostics for published SGD3.1 image service.

Uses only the producer's PUBLIC documentation example, never private harvest
coordinates. Refuses to infer original historical SLU SGD2_BIO pixel date.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,urllib.parse,urllib.request,urllib.error
from pathlib import Path

BASE="https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer"
# Public illustration in Skogsstyrelsen's 2026 technical manual (EPSG3006).
PUBLIC_POINT=(521656,6243207)
def params():
    return {
     "geometry":json.dumps({"x":PUBLIC_POINT[0],"y":PUBLIC_POINT[1],"spatialReference":{"wkid":3006}}),
     "geometryType":"esriGeometryPoint",
     "mosaicRule":json.dumps({"where":"Omdrev= 2"}),
     "renderingRule":json.dumps({"rasterFunction":"Urval","rasterFunctionArguments":{
         "BandIds":[7,9],"IncludedRanges":[0,65535,0,2]}}),
     "returnGeometry":"false","returnCatalogItems":"false",
     "returnPixelValues":"false","f":"pjson"}
def get_json(url,data=None):
    req=urllib.request.Request(url,data=data,headers={
      "User-Agent":"Lulea-statistik-OpenData-SourceDiagnostic/1.0",
      "Accept":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=22) as response:
            payload=response.read(32768)
            status=response.status
            final=response.geturl()
    except urllib.error.HTTPError as error:
        # Error body can contain confidential echoed request details.
        # Deliberately do not publish or log body or raw URL.
        return {"outcome":"HTTP_FAILURE","http_status":int(error.code),
                "json_parsed":False,"service_error_code":None}
    except urllib.error.URLError as error:
        return {"outcome":"NETWORK_FAILURE","network_error_type":type(error.reason).__name__,
                "http_status":None,"json_parsed":False,"service_error_code":None}
    except Exception as error:
        return {"outcome":"TRANSPORT_FAILURE","network_error_type":type(error).__name__,
                "http_status":None,"json_parsed":False,"service_error_code":None}
    try:
        value=json.loads(payload)
    except (ValueError,UnicodeDecodeError):
        return {"outcome":"UNPARSEABLE_RESPONSE","http_status":int(status),
                "json_parsed":False,"service_error_code":None}
    if not isinstance(value,dict):
        return {"outcome":"NONOBJECT_JSON","http_status":int(status),
                "json_parsed":True,"service_error_code":None}
    if "error" in value:
        err=value["error"]
        code=err.get("code") if isinstance(err,dict) else None
        return {"outcome":"ARCGIS_JSON_ERROR","http_status":int(status),
                "json_parsed":True,"service_error_code":code if isinstance(code,int) else None}
    if "value" in value:
        raw=str(value.get("value"))
        try:
            day=int(raw)
            acceptable=14393<=day<=22000
        except ValueError:
            acceptable=False
        return {"outcome":"VALUE_RETURNED" if acceptable else "UNVERIFIED_PIXEL_VALUE",
                "http_status":int(status),"json_parsed":True,
                "service_error_code":None,"unixday_integer_in_plausible_range":acceptable,
                "location_or_value_published":False}
    return {"outcome":"METADATA_RECEIVED" if "bandCount" in value or
            "serviceDescription" in value or "capabilities" in value else "JSON_NO_EXPECTED_FIELDS",
            "http_status":int(status),"json_parsed":True,"service_error_code":None,
            "band_count":value.get("bandCount") if isinstance(value.get("bandCount"),int) else None,
            "capabilities_has_identify":bool("Image" in str(value.get("capabilities","")))}

def audit():
    requests={
      "service_metadata_GET":(BASE+"?f=pjson",None),
      "public_doc_identify_GET":(BASE+"/identify?"+urllib.parse.urlencode(params()),None),
      "public_doc_identify_POST":(BASE+"/identify",urllib.parse.urlencode(params()).encode("ascii")),
    }
    replies={k:get_json(*v) for k,v in requests.items()}
    for key,v in replies.items():
        if v["outcome"]=="VALUE_RETURNED":
            v["date_value_proven_to_belong_to_historical_SLU_SGD2_BIO"]=False
    codes=collections.Counter(str(v.get("http_status")) for v in replies.values())
    result={
      "status":"LIVE_PUBLIC_IMAGESERVER_HTTP_DIAG_230_NOT_HISTORICAL_SGD2_BIO_VALIDATION",
      "generated_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
      "service":BASE,
      "producer_public_example_epsg":3006,
      "producer_public_example_used":True,
      "requests_performed":list(requests),
      "response_by_request":replies,
      "http_status_counts":dict(codes),
      "historical_harvest_coordinates_used":False,
      "source_2018_slu_sgd2_bio_version_matched_to_service":False,
      "historical_SGD2_BIO_contains_unixday_band_verified":False,
      "pixelwise_harvest_date_verification_done":False,
      "postharvest_rest_biomass_physically_calibrated":False,
      "next_step":"If GET/POST fail, inspect status code and service access; if succeed, verify source lineage against original SGD2_BIO before using dates."
    }
    return result

def synthetic_test():
    assert params()["geometryType"]=="esriGeometryPoint"
    assert json.loads(params()["mosaicRule"])["where"].replace(" ","")=="Omdrev=2"
    assert json.loads(params()["renderingRule"])["rasterFunctionArguments"]["BandIds"]==[7,9]
    assert set(params())=={"geometry","geometryType","mosaicRule","renderingRule",
        "returnGeometry","returnCatalogItems","returnPixelValues","f"}
    print("PASS_SYNTHETIC_230_DOCUMENTED_PUBLIC_IMAGESERVER_REQUEST_CONTRACT")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path)
    p.add_argument("--synthetic",action="store_true")
    args=p.parse_args()
    if args.synthetic:
        synthetic_test()
        return
    if args.out is None:p.error("--out required for real audit")
    r=audit()
    assert len(r["response_by_request"])==3
    assert not r["source_2018_slu_sgd2_bio_version_matched_to_service"]
    assert not r["postharvest_rest_biomass_physically_calibrated"]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_PUBLIC_IMAGESERVER_HTTP_DIAGNOSTIC",r["http_status_counts"],
          {k:v["outcome"] for k,v in r["response_by_request"].items()})
if __name__=="__main__":main()
