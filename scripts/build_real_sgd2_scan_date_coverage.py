#!/usr/bin/env python3
"""Real SKS vector scan-metadata Omdrev2 coverage across all Lulea.

Read the publicly accessible *vector* 2.5km scanning tiles; they include
Datum, Omdrev, Indexruta and Las_Namn. This is not the SGD2 band8 raster,
and these dates must NOT be linked to SLU Skogskarta 2018 or model pixels
without an independently verified matching source identity.

25m EPSG:3006 grid: full polygon rasterization; no bounding-box-only imagery.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,math,time,urllib.parse,urllib.request
from pathlib import Path
import numpy as np,rasterio
from rasterio.enums import MergeAlg
from rasterio.features import rasterize,geometry_mask
from rasterio.transform import from_origin
from shapely.geometry import shape,mapping
from shapely.ops import transform as geom_transform,unary_union
from pyproj import Transformer

URL="https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0/query"
EPOCH=dt.date(1970,1,1)
def request(payload):
    post=urllib.parse.urlencode({**payload,"f":"json"}).encode("utf-8")
    req=urllib.request.Request(URL,data=post,headers={"User-Agent":"Lulea-statistik-SGD2-metadata-coverage/1.0"})
    for k in range(3):
        try:
            with urllib.request.urlopen(req,timeout=60) as res:ret=json.load(res)
            if "error" in ret:raise ValueError(str(ret["error"])[:400])
            return ret
        except (OSError,ValueError) as e:
            if k==2:raise
            time.sleep(2*(k+1))
def run(a):
    boundary=json.loads(a.boundary.read_text(encoding="utf-8"))
    if boundary.get("type")!="FeatureCollection" or len(boundary.get("features",[]))!=1:
        raise ValueError("Expected known single-feature Lulea boundary")
    g=shape(boundary["features"][0]["geometry"])
    if g.is_empty or not g.is_valid or g.bounds[0]<10 or g.bounds[2]>35 or g.bounds[1]<60 or g.bounds[3]>72:
        raise ValueError("Unexpected Lulea source CRS; WGS84 GeoJSON required")
    bound=geom_transform(Transformer.from_crs(4326,3006,always_xy=True).transform,g)
    xmin,ymin,xmax,ymax=bound.bounds
    env=json.dumps({"xmin":xmin,"ymin":ymin,"xmax":xmax,"ymax":ymax,
                  "spatialReference":{"wkid":3006}})
    # IDs pagination avoids provider transfer record limits. Source layer has an
    # explicit Omdrev attribute, unlike service default latest composite.
    resp=request({"where":"1=1","geometry":env,"geometryType":"esriGeometryEnvelope",
                  "inSR":"3006","spatialRel":"esriSpatialRelIntersects",
                  "returnIdsOnly":"true"})
    ids=resp.get("objectIds")
    if not isinstance(ids,list):raise RuntimeError("No complete object IDs for Lulea scan metadata")
    ids=sorted(set(ids))
    if not ids or len(ids)>50000:raise ValueError("Unexpected number of scan metadata IDs")
    to3006=Transformer.from_crs(4326,3006,always_xy=True).transform
    records=[];filtered=collections.Counter();dates=collections.Counter()
    for start in range(0,len(ids),100):
        batch=ids[start:start+100]
        # ArcGIS JSON returns rings in the declared requested EPSG:3006.
        ret=request({"objectIds":",".join(map(str,batch)),"outFields":"ObjectId,Indexruta,Las_Namn,Datum,Omdrev",
                     "returnGeometry":"true","outSR":"3006"})
        features=ret.get("features")
        if not isinstance(features,list) or len(features)!=len(batch):
            raise RuntimeError("Missing or incomplete source geometry page")
        for feat in features:
            p=feat.get("attributes") or {}
            rot=str(p.get("Omdrev") or "").strip()
            filtered[rot or "missing_omdrev"]+=1
            if rot!="Omdrev 2":continue
            val=str(p.get("Datum") or "").strip()[:10]
            try:
                obs=dt.date.fromisoformat(val)
            except ValueError:
                filtered["invalid_omdrev2_date"]+=1;continue
            if not (2018<=obs.year<=2025):
                filtered["out_of_range_omdrev2_date"]+=1;continue
            geom=feat.get("geometry") or {}
            rings=geom.get("rings")
            if not rings:
                filtered["missing_omdrev2_geometry"]+=1;continue
            # Metadata footprints are 2.5km rectangular scanning index tiles.
            # Test all rings: do not infer footprints merely from bbox.
            from shapely.geometry import Polygon
            if len(rings)!=1:
                filtered["complex_omdrev2_rings_skipped"]+=1;continue
            poly=Polygon(rings[0])
            if not poly.is_valid or poly.is_empty:
                filtered["invalid_omdrev2_polygon"]+=1;continue
            clipped=poly.intersection(bound)
            if clipped.is_empty:continue
            day=(obs-EPOCH).days
            records.append((clipped,day,obs.year,str(p.get("Indexruta") or ""),str(p.get("Las_Namn") or "")))
            dates[obs.isoformat()]+=1
    if not records:raise RuntimeError("No valid Omdrev2 dated metadata tiles in Lulea")
    step=25
    x0=math.floor(xmin/step)*step
    y1=math.ceil(ymax/step)*step
    width=math.ceil((xmax-x0)/step);height=math.ceil((y1-ymin)/step)
    if not (0<width*height<=40000000):raise ValueError("Unexpected grid size")
    aff=from_origin(x0,y1,step,step)
    shp=(height,width)
    inside=geometry_mask([mapping(bound)],transform=aff,out_shape=shp,invert=True)
    dategrid=rasterize(((mapping(poly),day) for poly,day,*_ in records),out_shape=shp,
         transform=aff,fill=0,dtype="int32")
    overlaps=rasterize(((mapping(poly),1) for poly,*_ in records),out_shape=shp,
         transform=aff,fill=0,dtype="uint16",merge_alg=MergeAlg.add)
    multi=(overlaps>1)&inside
    # Unknown where more than one scan tile overlaps; don't choose a date arbitrarily.
    dategrid[multi]=0
    dategrid[~inside]=0
    valid=inside&(dategrid>0)
    if not valid.any():raise RuntimeError("No valid dated cells after rasterization")
    yearcounts=collections.Counter()
    for date,number in dates.items():yearcounts[date[:4]]+=number
    yearcell=collections.Counter()
    for yy in sorted(set(date[:4] for date in dates)):
        d0=(dt.date(int(yy),1,1)-EPOCH).days
        d1=(dt.date(int(yy)+1,1,1)-EPOCH).days
        yearcell[yy]=int(np.count_nonzero(valid&(dategrid>=d0)&(dategrid<d1)))
    profile={"driver":"GTiff","height":height,"width":width,"count":2,
           "dtype":"int32","crs":"EPSG:3006","transform":aff,"compress":"deflate",
           "tiled":True,"nodata":0}
    a.raster.parent.mkdir(parents=True,exist_ok=True)
    with rasterio.open(a.raster,"w",**profile) as dst:
        dst.write(dategrid,1);dst.write(inside.astype("int32"),2)
        dst.set_band_description(1,"SGD2_metadata_scan_date_unixday")
        dst.set_band_description(2,"inside_Lulea_boundary")
        dst.update_tags(product="sgd2",source_crs="EPSG:3006",epoch="1970-01-01",
          source_type="vector_2_5km_laser_date_metadata_NOT_SGD2_band8",
          omdrev_filter="Omdrev 2")
    out={"status":"REAL_SKS_SGD2_OMDREV2_VECTOR_DATES_COVERAGE_NOT_MODEL_ANCHOR",
         "source":URL,"source_crs":"EPSG:3006","target_crs":"EPSG:3006",
         "grid_cell_size_m":25,
         "source_ids":len(ids),"source_omdrev_counts":dict(filtered),
         "dated_omdrev2_tiles_intersecting_lulea":len(records),
         "distinct_omdrev2_scan_dates":len(dates),
         "omdrev2_scan_years_tile_count":dict(sorted(yearcounts.items())),
         "inside_boundary_25m_cells":int(inside.sum()),
         "dated_25m_cells":int(valid.sum()),
         "overlap_ambiguous_25m_cells":int(multi.sum()),
         "undated_or_uncovered_25m_cells":int((inside&~valid&~multi).sum()),
         "dated_25m_cells_by_scan_year":dict(sorted(yearcell.items())),
         "earliest_scan_date":min(dates),"latest_scan_date":max(dates),
         "sample_source_index_ids":sorted(set(r[3] for r in records))[:10],
         "date_precision":"source 2.5km index polygon, NOT SGD2 band8 pixel or SLU product photo date",
         "qa":"Rasterized actual source polygons in EPSG3006; overlapping polygons invalidated. Not a complete source-verified model anchor until match with original SGD2 raster tile IDs.",
         "generated_utc":dt.datetime.now(dt.timezone.utc).isoformat()}
    if int(valid.sum())+int(multi.sum())+int((inside&~valid&~multi).sum())!=int(inside.sum()):
        raise RuntimeError("Coverage partition failed")
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("REAL_SGD2_VECTOR_DATES_COVERAGE",json.dumps({
      k:out[k] for k in ("dated_omdrev2_tiles_intersecting_lulea","earliest_scan_date","latest_scan_date",
       "dated_25m_cells","overlap_ambiguous_25m_cells","undated_or_uncovered_25m_cells","dated_25m_cells_by_scan_year")},ensure_ascii=False))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--raster",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    run(p.parse_args())
if __name__=="__main__":main()
