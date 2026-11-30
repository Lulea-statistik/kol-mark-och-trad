#!/usr/bin/env python3
"""Retrieve REAL Skogsstyrelsen detected harvest polygons for Lulea 2003-2018.

Public output contains only annual aggregate intersected area and polygon counts.
No copyrighted source geometries or personal information are published.
Use SKS actual Avvdatum; Arendear is NOT a fallback date. Account for all dates
and missing dates explicitly. Does NOT estimate harvested volume/biomass.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,math,sys
from pathlib import Path
from shapely.geometry import shape
from shapely.ops import transform as geom_transform,unary_union
from pyproj import CRS,Transformer
from biomass_harvest_overlay import BASE,FIELDS,request

def date_year(value):
    if value is None or value=="": return None
    if isinstance(value,(int,float)):
        # ESRI dates are milliseconds since UTC epoch.
        try:
            return dt.datetime.fromtimestamp(value/1000,dt.timezone.utc).year
        except (OverflowError,ValueError,OSError):return None
    st=str(value).strip()
    if len(st)>=4 and st[:4].isdigit():
        try:
            year=int(st[:4])
            return year if 1900<=year<=2100 else None
        except ValueError:pass
    return None

def analyze(boundary_path:Path,max_ids:int=200000):
    data=json.loads(boundary_path.read_text(encoding="utf-8"))
    if data.get("type")!="FeatureCollection" or len(data.get("features",[]))!=1:
        raise ValueError("Expected project Lulea GeoJSON FeatureCollection with one polygon")
    # GeoJSON standard WGS84 EPSG4326. Verify coordinates physically plausible.
    b=shape(data["features"][0]["geometry"])
    if b.is_empty or not b.is_valid or b.bounds[0]<10 or b.bounds[2]>35 or b.bounds[1]<60 or b.bounds[3]>72:
        raise ValueError("Invalid/unexpected Lulea WGS84 boundary")
    project=geom_transform(Transformer.from_crs(4326,3006,always_xy=True).transform,b)
    xmin,ymin,xmax,ymax=project.bounds
    env=json.dumps({"xmin":xmin,"ymin":ymin,"xmax":xmax,"ymax":ymax,
                    "spatialReference":{"wkid":3006}})
    # Existing verified service: object-ID paging by geographic bbox; DO NOT
    # depend on Kommunnr, which has previously returned null ID results.
    resp=request({"where":"1=1","geometry":env,"geometryType":"esriGeometryEnvelope",
                  "inSR":"3006","spatialRel":"esriSpatialRelIntersects",
                  "returnIdsOnly":"true","f":"json"})
    ids=resp.get("objectIds")
    if not isinstance(ids,list): raise RuntimeError("No objectIds from source; abort rather than publish zeros")
    ids=sorted(set(ids))
    if len(ids)>max_ids:raise ValueError("Abnormal number of source IDs; abort")
    by_year=collections.defaultdict(list)
    polygon_count=collections.Counter()
    excluded=collections.Counter()
    sources=collections.Counter()
    transformer=Transformer.from_crs(4326,3006,always_xy=True).transform
    candidates=0
    undated_intersected=0
    for offset in range(0,len(ids),150):
        group=ids[offset:offset+150]
        response=request({"objectIds":",".join(map(str,group)),"outFields":FIELDS,
                           "returnGeometry":"true","outSR":"4326","f":"geoJSON"},timeout=65)
        features=response.get("features")
        if not isinstance(features,list) or len(features)!=len(group):
            raise RuntimeError("Source response incomplete (pagination); abort")
        for feat in features:
            candidates+=1
            graw=feat.get("geometry")
            if not graw:excluded["missing_geometry"]+=1;continue
            g=geom_transform(transformer,shape(graw))
            if not g.is_valid:excluded["invalid_geometry"]+=1;continue
            g=g.intersection(project)
            if g.is_empty:excluded["outside_boundary"]+=1;continue
            if not g.is_valid:excluded["invalid_clipped_geometry"]+=1;continue
            props=feat.get("properties") or {}
            year=date_year(props.get("Avvdatum"))
            src=str(props.get("Kalladatum") or "Ej angiven")
            sources[src]+=1
            if year is None:
                undated_intersected+=1
                excluded["missing_or_unreadable_Avvdatum"]+=1
            elif 2003<=year<=2018:
                by_year[year].append(g)
                polygon_count[year]+=1
            elif year<2003:excluded["before_2003"]+=1
            else:excluded["after_2018"]+=1
    annual=[]
    annual_union_polys=[]
    for year in range(2003,2019):
        geoms=by_year.get(year,[])
        union=unary_union(geoms) if geoms else None
        area=union.area/10000 if union is not None else 0
        # These are observed detected areas, not total harvest area.
        annual.append({"year":year,"recorded_polygons":int(polygon_count[year]),
                       "union_area_ha":round(area,3)})
        if union is not None:annual_union_polys.append(union)
    allunion=unary_union(annual_union_polys) if annual_union_polys else None
    if not ids or not annual_union_polys:
        raise RuntimeError("No dated 2003-2018 intersected harvest polygons; reject empty dataset")
    return {
        "status":"SOURCE_VERIFIED_REGISTERED_HARVEST_NOT_ALL_ACTUAL_HARVEST",
        "source":"Skogsstyrelsen Utförd avverkning ArcGIS REST MapServer/6",
        "source_query":BASE,"date_field":"Avvdatum",
        "not_date_field":"Arendear","date_source_field":"Kalladatum",
        "source_output_geometry_crs":"EPSG:4326",
        "area_calculation_crs":"EPSG:3006","time_range":[2003,2018],
        "source_caveat":"Satellite-detected registered harvests, spatial/temporal gaps, minimum detection size and missing unreported/small cuts. Date is a registered detection and not necessarily exact actual logging day.",
        "generated_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
        "candidate_feature_ids":len(ids),"fetched_features":candidates,
        "excluded_features":dict(excluded),
        "intersecting_undated_polygons":undated_intersected,
        "date_source_counts":dict(sources),
        "annual":annual,
        "total_distinct_covered_area_ha":round(allunion.area/10000,3),
        "annual_sum_area_ha":round(sum(z["union_area_ha"] for z in annual),3),
        "note":"Do not sum annually unioned area as distinct footprint: repeated cuts can overlap. No per-cell observation dates or biomass/volume reconstruction performed here."
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--output",type=Path,default=Path("docs/data/utford_avverkning_lulea_2003_2018.json"))
    a=p.parse_args()
    result=analyze(a.boundary)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("SOURCE_HARVEST_DATA_OK",result["fetched_features"],
          "dated_annual_records",sum(v["recorded_polygons"] for v in result["annual"]))
if __name__=="__main__":main()
