#!/usr/bin/env python3
"""PR243: discover genuine Omdrev 3 scan dates from EXISTING official SKS
2.5 km index polygon metadata. Does not use SGD2 rows nor infer 2025 from
the product name. Date grid is for source index polygons, NOT proven
per-pixel SGD3 biomass acquisition date.

Reuse #198/#170 MapServer, no duplicated metadata-source inventory.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,math,urllib.parse,urllib.request
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import MergeAlg
from rasterio.features import rasterize,geometry_mask
from rasterio.transform import from_origin
from shapely.geometry import shape,Polygon,mapping
from shapely.ops import transform as geom_transform
from pyproj import CRS,Transformer

URL="https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0/query"
EPOCH=dt.date(1970,1,1)
STATUS="REAL_OFFICIAL_SKS_SGD3_OMDREV3_SCAN_INDEX_DATES_NOT_MATCHED_TO_BIOMASS_PIXEL"

def query(params):
    data=urllib.parse.urlencode({**params,"f":"json"}).encode("utf-8")
    req=urllib.request.Request(URL,data=data,headers={"User-Agent":"Lulea-statistik-SGD3-index-metadata-243/1"})
    with urllib.request.urlopen(req,timeout=70) as x:obj=json.load(x)
    if not isinstance(obj,dict) or obj.get("error"):
        raise ValueError(f"Skogsstyrelsen metadata source error {str(obj)[:450]}")
    return obj

def audit(boundary_file,grid_file,report_file):
    fc=json.loads(boundary_file.read_text(encoding="utf-8"))
    stated=((fc.get("crs") or {}).get("properties") or {}).get("name")
    if stated and CRS.from_user_input(stated).to_epsg()!=4326:
        raise ValueError("Source boundary must be EPSG4326")
    if fc.get("type")!="FeatureCollection" or len(fc.get("features",[]))!=1:
        raise ValueError("Known study-area GeoJSON required")
    g=shape(fc["features"][0]["geometry"])
    if g.is_empty or not g.is_valid or g.bounds[0]<10 or g.bounds[2]>35 or g.bounds[1]<60 or g.bounds[3]>72:
        raise ValueError("Unexpected Lulea EPSG4326 source polygon")
    b=geom_transform(Transformer.from_crs(4326,3006,always_xy=True).transform,g)
    if not b.is_valid or b.is_empty:raise ValueError("Invalid transformation")
    xmin,ymin,xmax,ymax=b.bounds
    env=json.dumps({"xmin":xmin,"ymin":ymin,"xmax":xmax,"ymax":ymax,
                    "spatialReference":{"wkid":3006}})
    # The source already has a verified Omdrev field in existing project scripts.
    # Query *only* the actual new revolution. Unknown values do not count.
    where="Omdrev = 'Omdrev 3'"
    common={"where":where,"geometry":env,"geometryType":"esriGeometryEnvelope",
            "inSR":"3006","spatialRel":"esriSpatialRelIntersects"}
    ids_resp=query({**common,"returnIdsOnly":"true"})
    ids=ids_resp.get("objectIds")
    if not isinstance(ids,list) or len(ids)>50000:
        raise ValueError("Unreliable Omdrev3 source ID response")
    ids=sorted(set(ids))
    count_resp=query({**common,"returnCountOnly":"true"})
    if count_resp.get("count")!=len(ids):
        raise ValueError("Inconsistent metadata ID/count results")
    polygons=[]
    invalid=collections.Counter()
    dates=collections.Counter()
    for i in range(0,len(ids),80):
        part=ids[i:i+80]
        resp=query({"objectIds":",".join(map(str,part)),
                    "outFields":"ObjectId,Indexruta,Las_Namn,Datum,Omdrev,Lov_Avlov",
                    "outSR":"3006","returnGeometry":"true"})
        rows=resp.get("features")
        if not isinstance(rows,list) or len(rows)!=len(part):
            raise ValueError("Incomplete Omdrev3 metadata page")
        for r in rows:
            a=r.get("attributes") or {}
            if str(a.get("Omdrev") or "").strip()!="Omdrev 3":
                raise ValueError("Source returned different generation in explicit Omdrev3 query")
            name=str(a.get("Indexruta") or "")
            las=str(a.get("Las_Namn") or "")
            if not name or not las:
                invalid["missing_source_tile_identifiers"]+=1
                continue
            d=str(a.get("Datum") or "").strip()[:10]
            try:day=dt.date.fromisoformat(d)
            except ValueError:
                invalid["invalid_date"]+=1
                continue
            if not (2025<=day.year<=2026):
                invalid["date_outside_expected_sgd3_start_range"]+=1
                continue
            rings=(r.get("geometry") or {}).get("rings")
            if not rings or len(rings)!=1:
                invalid["missing_or_complex_polygon"]+=1
                continue
            poly=Polygon(rings[0])
            if not poly.is_valid or poly.is_empty:
                invalid["invalid_polygon"]+=1
                continue
            clipped=poly.intersection(b)
            if clipped.is_empty:continue
            polygons.append((clipped,(day-EPOCH).days,day.isoformat(),name,las))
            dates[d]+=1
    step=25
    x0=math.floor(xmin/step)*step
    y1=math.ceil(ymax/step)*step
    w=math.ceil((xmax-x0)/step)
    h=math.ceil((y1-ymin)/step)
    if not (0<w*h<=40_000_000):raise ValueError("Invalid 25m Lulea grid")
    tf=from_origin(x0,y1,25,25)
    inside=geometry_mask([mapping(b)],out_shape=(h,w),transform=tf,invert=True)
    dategrid=np.zeros((h,w),dtype="int32")
    overlaps=np.zeros((h,w),dtype="uint16")
    if polygons:
        dategrid=rasterize(((mapping(p),d) for p,d,*_ in polygons),
                out_shape=(h,w),transform=tf,fill=0,dtype="int32")
        overlaps=rasterize(((mapping(p),1) for p,*_ in polygons),
                out_shape=(h,w),transform=tf,fill=0,dtype="uint16",
                merge_alg=MergeAlg.add)
    ambiguous=(overlaps>1)&inside
    dategrid[ambiguous]=0
    dategrid[~inside]=0
    dated=(dategrid>0)&inside
    n=int(inside.sum())
    unmatched=int((inside&~dated&~ambiguous).sum())
    if int(dated.sum())+int(ambiguous.sum())+unmatched!=n:
        raise ValueError("Coverage classes do not reconcile")
    profile={"driver":"GTiff","height":h,"width":w,"count":2,
             "crs":"EPSG:3006","transform":tf,"dtype":"int32","nodata":0,
             "compress":"deflate","tiled":True}
    grid_file.parent.mkdir(parents=True,exist_ok=True)
    with rasterio.open(grid_file,"w",**profile) as dst:
        dst.write(dategrid,1)
        dst.write(inside.astype("int32"),2)
        dst.set_band_description(1,"SGD3_Omdrev3_VECTOR_SCAN_INDEX_UnixDay_not_raster_band8")
        dst.set_band_description(2,"inside_Lulea_study_boundary")
        dst.update_tags(source=URL,source_epsg="3006",source_type="2.5km_vector_scan_index",
            omdrev="Omdrev 3",pixel_acquisition_identity_proven="FALSE")
    yearcounts=collections.Counter()
    for day in dates:yearcounts[day[:4]]+=dates[day]
    years={}
    for year in (2025,2026):
        lo=(dt.date(year,1,1)-EPOCH).days
        hi=(dt.date(year+1,1,1)-EPOCH).days
        years[str(year)]=int((dated&(dategrid>=lo)&(dategrid<hi)).sum())
    out={"status":STATUS,"source":URL,"source_where":where,
         "source_boundary_crs":"EPSG:4326","raster_crs":"EPSG:3006",
         "raster_cell_size_m":25,"official_sgd3_index_objects_in_bbox":len(ids),
         "official_sgd3_valid_dated_index_polygons_intersect_study_polygon":len(polygons),
         "scanning_dates_distinct":len(dates),
         "earliest_scan_date":min(dates) if dates else None,
         "latest_scan_date":max(dates) if dates else None,
         "index_polygons_by_scan_year":dict(sorted(yearcounts.items())),
         "inside_boundary_25m_cells":n,
         "dated_unique_index_25m_cells":int(dated.sum()),
         "ambiguous_overlapping_index_cells":int(ambiguous.sum()),
         "undated_or_uncovered_25m_cells":unmatched,
         "dated_25m_cells_by_scan_year":years,
         "invalid_source_rows":dict(invalid),
         "sample_source_index_ids":sorted({v[3] for v in polygons})[:12],
         "source_is_2_5km_tile_metadata_not_pixel_level_raster_date":True,
         "match_to_archived_SGD3_biomass_pixel_performed":False,
         "exact_237_239_cohort_coverage_measured":False,
         "source_generation_mixed_with_SGD2":False,
         "biomass_observation_2025_established_for_full_Lulea":False,
         "backward_forward_growth_calibrated":False,
         "next_step":"Cross-compare the archive SGD3 pixels with source 2.5km tile footprints and original band8/date where accessible; never assume generic Omdrev3 index implies pixel-level 2025 date."}
    report_file.parent.mkdir(parents=True,exist_ok=True)
    report_file.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("REAL_OFFICIAL_SGD3_INDEX_METADATA",json.dumps({
       k:out[k] for k in ("official_sgd3_index_objects_in_bbox",
                          "official_sgd3_valid_dated_index_polygons_intersect_study_polygon",
                          "earliest_scan_date","latest_scan_date","dated_25m_cells_by_scan_year")}))
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--raster",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    audit(a.boundary,a.raster,a.report)

if __name__=="__main__":main()
