#!/usr/bin/env python3
"""Geographically join official 2.5-km scan-date polygons to Lulea sample cells.

Purpose: audit date coverage and scan-year intervals, not growth or biomass.
The working municipal boundary is not an authoritative municipality polygon.
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.windows import Window, transform as window_transform
from shapely.geometry import Polygon
from shapely.ops import unary_union

from audit_lulea_sks_scan_dates import URL, date_year, extent, request
from fetch_and_compare_biomass_native import matches_expected_crs

ROUNDS=("Omdrev 1","Omdrev 2")


def shape_from_esri(data):
    """Build simple ESRI polygon rings, refusing unsupported geometry."""
    if not isinstance(data,dict):
        raise ValueError("Missing official feature geometry")
    rings=data.get("rings")
    if not isinstance(rings,list) or not rings:
        raise ValueError("No polygon rings")
    polygons=[]
    for ring in rings:
        poly=Polygon(ring)
        if poly.is_empty or not poly.is_valid or poly.area<=0:
            raise ValueError("Invalid official scan-date polygon ring")
        polygons.append(poly)
    if len(polygons)==1:
        return polygons[0]
    # The 2.5km metadata grid should not contain holes; fail rather
    # than mistake unknown topology for a valid data overlap.
    for i,p in enumerate(polygons):
        if any(p.within(q) for j,q in enumerate(polygons) if i!=j):
            raise ValueError("Nested Esri rings need hole-aware geometry parsing")
    return unary_union(polygons)


def load_metadata(mask):
    bounds=list(mask.bounds)
    envelope=json.dumps({"xmin":bounds[0],"ymin":bounds[1],
        "xmax":bounds[2],"ymax":bounds[3],"spatialReference":{"wkid":3006}})
    common={"geometry":envelope,"geometryType":"esriGeometryEnvelope",
        "inSR":"3006","spatialRel":"esriSpatialRelIntersects",
        "where":"Omdrev IN ('Omdrev 1','Omdrev 2')"}
    ids=request({**common,"returnIdsOnly":"true"}).get("objectIds")
    if not isinstance(ids,list) or not ids or len(ids)>20000:
        raise ValueError("Official scan-date ID query failed")
    out={rd:[] for rd in ROUNDS}
    invalid_dates=collections.Counter()
    for start in range(0,len(ids),80):
        batch=ids[start:start+80]
        response=request({"objectIds":",".join(map(str,batch)),
            "outFields":"OBJECTID,Omdrev,Datum",
            "returnGeometry":"true","outSR":"3006"})
        rows=response.get("features")
        if not isinstance(rows,list) or len(rows)!=len(batch):
            raise ValueError("Incomplete official polygon page")
        for row in rows:
            attributes=row.get("attributes") or {}
            rd=attributes.get("Omdrev")
            if rd not in out:
                continue
            yr=date_year(attributes.get("Datum"))
            if yr is None:
                invalid_dates[rd]+=1
                continue
            geom=shape_from_esri(row.get("geometry"))
            if not geom.intersects(Polygon([
                (bounds[0],bounds[1]),(bounds[2],bounds[1]),
                (bounds[2],bounds[3]),(bounds[0],bounds[3])])):
                raise ValueError("Returned official polygon does not overlap query extent")
            out[rd].append((geom,int(yr)))
    return out,dict(invalid_dates),len(ids)


def rasterize_years(items, window, transform, output_shape):
    """Return date grid and coverage count; overlaps are explicitly excluded."""
    year=np.zeros(output_shape,dtype=np.int16)
    coverage=np.zeros(output_shape,dtype=np.uint16)
    if not items:
        return year,coverage
    years=[(g,int(y)) for g,y in items]
    # All polygons must be overlaid on exact raster pixel grid.
    year=rasterize(years,out_shape=output_shape,transform=transform,
                   fill=0,dtype="int16")
    coverage=rasterize([(g,1) for g,_ in years],
                       out_shape=output_shape,transform=transform,
                       fill=0,merge_alg=rasterio.enums.MergeAlg.add,
                       dtype="uint16")
    return year,coverage


def run(mask_path, output_path, max_windows):
    if max_windows<1 or max_windows>16:raise ValueError("max-windows outside limit")
    report={"status":"REAL_SPATIALLY_JOINED_SCAN_YEARS_NOT_RASTER_GROWTH",
        "source_crs_verified":"EPSG:3006",
        "source_is_2_5km_scan_metadata":True,
        "true_pixel_acquisition_time_verified":False,
        "scan_polygons_may_contain_multiple_dates":True,
        "working_boundary_not_official":True,
        "sample_not_official_municipal_area":True,
        "basal_area_units_verified":False,
        "matched_to_positive_basal_area_values":False,
        "growth_per_year_calculated":False,
        "historical_2003_2010_stock_estimated":False}
    with rasterio.open(mask_path) as mask:
        if not matches_expected_crs(mask.crs,3006) or mask.count!=1 or mask.res!=(25.,25.):
            raise ValueError("Require one-band 25m EPSG:3006 working mask")
        features,invalid,downloaded=load_metadata(mask)
        report["official_metadata_object_count"]=downloaded
        report["metadata_polygon_counts"]={rd:len(features[rd]) for rd in ROUNDS}
        report["invalid_dates_by_round"]=invalid
        candidates=[]
        for row in range(0,mask.height,512):
            for col in range(0,mask.width,512):
                w=Window(col,row,min(128,mask.width-col),min(128,mask.height-row))
                inside=mask.read(1,window=w)==1
                if inside.sum()>=100:candidates.append((w,inside))
        if not candidates:raise ValueError("No working-mask sampling windows")
        picks=np.unique(np.linspace(0,len(candidates)-1,
             min(max_windows,len(candidates)),dtype=int))
        total_inside=0
        unique_by_round=collections.Counter()
        overlap_by_round=collections.Counter()
        missing_by_round=collections.Counter()
        paired=0
        intervals=collections.Counter()
        paired_windows=0
        years_by_round={rd:collections.Counter() for rd in ROUNDS}
        # Query geometry is geographic at 2.5km scale. For each small
        # analysis window, only rasterize intersecting official polygons.
        for idx in picks:
            window,inside=candidates[int(idx)]
            shape=(int(window.height),int(window.width))
            win_transform=window_transform(window,mask.transform)
            xmin,ymax=win_transform*(0,0)
            xmax,ymin=win_transform*(shape[1],shape[0])
            cell_window=Polygon([(xmin,ymin),(xmax,ymin),
                    (xmax,ymax),(xmin,ymax)])
            layers={}
            total_inside+=int(inside.sum())
            for rd in ROUNDS:
                relevant=[(p,yr) for p,yr in features[rd] if p.intersects(cell_window)]
                year,cover=rasterize_years(relevant,window,win_transform,shape)
                unique=inside&(cover==1)&(year>0)
                missing_by_round[rd]+=int((inside&(cover==0)).sum())
                overlap_by_round[rd]+=int((inside&(cover>1)).sum())
                unique_by_round[rd]+=int(unique.sum())
                for yr,n in zip(*np.unique(year[unique],return_counts=True)):
                    years_by_round[rd][str(int(yr))]+=int(n)
                layers[rd]=(year,unique)
            y1,v1=layers["Omdrev 1"]
            y2,v2=layers["Omdrev 2"]
            valid=v1&v2&(y2>y1)
            if np.any(valid):paired_windows+=1
            paired+=int(valid.sum())
            intervals.update({str(int(k)):int(n) for k,n in
                zip(*np.unique((y2-y1)[valid],return_counts=True))})
        report.update({
            "sampled_windows":len(picks),
            "working_mask_cells_sampled":total_inside,
            "unique_dated_cells_by_round":dict(unique_by_round),
            "overlap_ambiguous_cells_by_round":dict(overlap_by_round),
            "missing_scan_metadata_cells_by_round":dict(missing_by_round),
            "scan_years_by_round_on_unique_cells":{rd:dict(sorted(c.items()))
                                                      for rd,c in years_by_round.items()},
            "strictly_paired_dated_cells":paired,
            "windows_with_valid_paired_scan_intervals":paired_windows,
            "scan_year_interval_cells":dict(sorted(intervals.items())),
        })
        if paired<1000 or paired_windows<2:
            raise ValueError("Not enough unambiguous geographic scan date joins")
    output_path.parent.mkdir(parents=True,exist_ok=True)
    output_path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",
                           encoding="utf-8")
    print("SPATIAL_SCAN_DATE_JOIN_QA",json.dumps({
       "paired":paired,"windows":paired_windows,
       "year_intervals":report["scan_year_interval_cells"],
       "overlaps":dict(overlap_by_round)}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mask",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--max-windows",type=int,default=8)
    args=parser.parse_args()
    run(args.mask,args.output,args.max_windows)


if __name__=="__main__":
    main()
