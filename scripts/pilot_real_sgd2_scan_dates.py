#!/usr/bin/env python3
"""Real SKS SGD2 Omdrev=2 observation dates, SMALL reproducible Lulea sample.

A pilot of ImageServer identify, NOT a full spatial map. Do not equate scanned
SGD2 dates with SLU Skogskarta's independently collected observation dates.
Dates are returned as UnixDay (days since 1970-01-01). Never use a default
latest mosaic, which may contain third-rotation data in 2026.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,time,urllib.parse,urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from shapely.geometry import Point,shape
from shapely.ops import transform
from pyproj import Transformer

URL="https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer/identify"
EPOCH=dt.date(1970,1,1)
def identify(x,y):
    # Official REST specification: zero-index BandIds=7 -> band 8 UnixDay.
    payload={"geometry":json.dumps({"x":x,"y":y,"spatialReference":{"wkid":3006}}),
             "geometryType":"esriGeometryPoint",
             "mosaicRule":json.dumps({"where":"Omdrev=2"}),
             "renderingRule":json.dumps({"rasterFunction":"Urval",
                 "rasterFunctionArguments":{"BandIds":[7,9],
                   "IncludedRanges":[0,65535,0,2]}}),
             "returnGeometry":"false","returnCatalogItems":"false",
             "returnPixelValues":"false","f":"json"}
    encoded=urllib.parse.urlencode(payload).encode("ascii")
    req=urllib.request.Request(URL,data=encoded,headers={
      "User-Agent":"Lulea-statistik-SGD2-acquisition-date-pilot/1.0",
      "Accept":"application/json"})
    for n in range(2):
      try:
        with urllib.request.urlopen(req,timeout=16) as res:
          d=json.load(res)
        if "error" in d:raise RuntimeError("ImageServer: "+str(d["error"])[:350])
        if "value" not in d:raise ValueError("No pixel value field in ImageServer response")
        raw=str(d["value"]).strip()
        if raw.lower() in ("nodata","none","null","nan",""):
          return None
        # Reject ambiguous multi-band output rather than guessing UnixDay.
        day=int(raw)
        if day<14000 or day>22000:return None
        obs=EPOCH+dt.timedelta(days=day)
        if obs.year<2018 or obs.year>2025:
          raise ValueError(f"Omdrev2 value with unexpected scan year {obs}")
        return obs
      except (OSError,ValueError,RuntimeError) as e:
        if n==1:raise
        time.sleep(2*(n+1))
def run(a):
    boundary=json.loads(a.boundary.read_text(encoding="utf-8"))
    if boundary.get("type")!="FeatureCollection" or len(boundary.get("features",[]))!=1:
        raise ValueError("Expected known single-feature Lulea WGS84 GeoJSON")
    wgs=shape(boundary["features"][0]["geometry"])
    if wgs.is_empty or not wgs.is_valid or not (10<wgs.bounds[0]<35 and 60<wgs.bounds[1]<72):
        raise ValueError("Boundary source CRS does not look like EPSG:4326")
    polygon=transform(Transformer.from_crs(4326,3006,always_xy=True).transform,wgs)
    x0,y0,x1,y1=polygon.bounds
    # Regular distributed spatial sample; not an unbiased land/forest estimator.
    proposed=[(x0+(i+0.5)*(x1-x0)/a.n,y0+(j+0.5)*(y1-y0)/a.n)
      for j in range(a.n) for i in range(a.n)]
    pts=[(x,y) for x,y in proposed if polygon.covers(Point(x,y))]
    if len(pts)<8:raise ValueError("Too few points inside verified municipality")
    # Pilot limited by API costs; points and original pixel data not published.
    dates=collections.Counter();errors=[];no_data=0
    # Bound total runtime; the ImageServer can take time per identify request.
    # No more than 5 concurrent public source requests.
    with ThreadPoolExecutor(max_workers=5) as pool:
      futures={pool.submit(identify,x,y):ix for ix,(x,y) in enumerate(pts)}
      for future in as_completed(futures):
        ix=futures[future]
        try:
          d=future.result()
          if d is None:no_data+=1
          else:dates[d.isoformat()]+=1
        except Exception as e:
          errors.append({"grid_index":ix,"type":type(e).__name__,"detail":str(e)[:160]})
    found=sum(dates.values())
    if found==0:
      raise RuntimeError(f"No valid Omdrev2 UnixDay dates: {len(errors)} errors, {no_data} NoData; examples {errors[:2]}")
    if len(errors)>max(3,len(pts)//5):
      raise RuntimeError(f"Too many API identification errors ({len(errors)}/{len(pts)}); no publication")
    years=collections.Counter()
    for iso,c in dates.items():years[iso[:4]]+=c
    d={"status":"REAL_SGD2_OMDREV2_POINT_SAMPLE_NOT_FULL_COVERAGE",
       "source":URL,"requested_mosaic_rule":"Omdrev=2",
       "date_band":"UnixDay band 8, zero-index BandIds=7",
       "source_geography_crs":"EPSG:3006","sample_design":"Regular bbox grid, municipality-intersected point-centre sample; not weighted land/forest sample",
       "grid_rows_columns":a.n,"points_inside_boundary":len(pts),"valid_dates":found,
       "no_data_points":no_data,"api_error_points":len(errors),
       "scan_years":dict(sorted(years.items())),"earliest_sample_date":min(dates),
       "latest_sample_date":max(dates),
       "distinct_sample_dates":len(dates),
       "date_counts":dict(sorted(dates.items())),
       "generated_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
       "caveats":[
         "Actual sampled 2018-2025 SGD2 scan dates, not complete 25m date coverage",
         "NoData is not zero age or zero biomass",
         "Never associate these dates with SLU Skogskarta 2018 or 2015 automatically",
         "Registered harvest polygons and sampled scan points have not been compared",
         "Sampling grid is systematic across municipality, not representative of woodland",
         "Skogsstyrelsen ImageServer service may change values or available source mosaics"
       ]}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SOURCE_VERIFIED_SGD2_DATES",json.dumps({
      k:d[k] for k in ("points_inside_boundary","valid_dates","no_data_points","api_error_points",
                        "earliest_sample_date","latest_sample_date","scan_years")},ensure_ascii=False))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--n",type=int,default=7)
    a=p.parse_args()
    if not 3<=a.n<=12:p.error("n must be 3..12")
    run(a)
if __name__=="__main__":main()
