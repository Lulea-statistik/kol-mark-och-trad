#!/usr/bin/env python3
"""Build a 2003-2018 recorded-harvest timeline on Lulea's 25 m EPSG:3006 grid.

Only Avvdatum is treated as an actual harvest date. Arendear is an application
registration year and is NEVER substituted. No reconstruction of biomass or
harvested volume is attempted. Input is an authorized local SKS GeoPackage.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,math
from pathlib import Path
import numpy as np
import fiona
import rasterio
from rasterio.features import rasterize,geometry_mask
from shapely.geometry import shape,mapping
from shapely.ops import transform
from pyproj import CRS,Transformer

FIRST,LAST=2003,2018
def year_from_date(v):
    if v is None or v=="":
        return None
    if isinstance(v,(int,float)):
        # ArcGIS date fields may be Unix milliseconds in REST outputs.
        return dt.datetime.fromtimestamp(v/1000 if abs(v)>1e11 else v,
                                         tz=dt.timezone.utc).year
    if isinstance(v,(dt.datetime,dt.date)):
        return v.year
    try:
        return int(str(v)[:4]) if str(v)[:4].isdigit() else None
    except (ValueError,TypeError):
        return None

def analyze(args):
    with rasterio.open(args.grid) as grid:
        if not grid.crs or grid.crs.to_epsg()!=3006 or any(abs(v-25)>1e-8 for v in grid.res):
            raise ValueError("Reference grid must be an actual 25m EPSG:3006 raster")
        if not grid.transform.is_rectilinear:
            raise ValueError("Rotated reference grid unsupported")
        profile=grid.profile.copy()
        doc=json.loads(args.boundary.read_text(encoding="utf-8"))
        # Explicit source CRS: the project's Lulea boundary is a GeoJSON in 4326.
        if args.boundary_epsg!=4326:
            raise ValueError("Boundary CRS must be explicitly checked for this workflow (EPSG4326)")
        if doc.get("type")=="FeatureCollection":
            geoms=[shape(f["geometry"]) for f in doc["features"]]
        elif doc.get("type")=="Feature":
            geoms=[shape(doc["geometry"])]
        else:
            raise ValueError("Expected GeoJSON Feature/FeatureCollection")
        from shapely.ops import unary_union
        wgs=unary_union(geoms)
        boundary=transform(Transformer.from_crs(4326,3006,always_xy=True).transform,wgs)
        if boundary.is_empty or not boundary.is_valid:
            raise ValueError("Boundary invalid")
        inside=geometry_mask([mapping(boundary)],out_shape=(grid.height,grid.width),
                             transform=grid.transform,invert=True)
        if not inside.any():
            raise ValueError("Boundary does not overlap target grid")
        groups=collections.defaultdict(list)
        counts=collections.Counter()
        source_types=collections.Counter()
        undated=[]
        missing_geometry=0
        overlapping_features=0
        layers=fiona.listlayers(args.harvest)
        if args.layer:
            if args.layer not in layers:raise ValueError(f"Unknown GPKG layer {args.layer}")
            layers=[args.layer]
        else:
            candidates=[]
            for layer in layers:
                with fiona.open(args.harvest,layer=layer) as s:
                    if any(k.lower()=="avvdatum" for k in s.schema["properties"]):
                        candidates.append(layer)
            if len(candidates)!=1:
                raise ValueError(f"Choose --layer; {len(candidates)} layers have Avvdatum")
            layers=candidates
        with fiona.open(args.harvest,layer=layers[0]) as src:
            if not src.crs_wkt and not src.crs:raise ValueError("Harvest dataset has no source CRS")
            src_crs=CRS.from_user_input(src.crs_wkt or src.crs)
            # Spatial indexing on GPKG uses source-native coordinates.
            bound_src=transform(Transformer.from_crs(3006,src_crs,always_xy=True).transform,boundary)
            to3006=Transformer.from_crs(src_crs,3006,always_xy=True).transform
            props={k.lower():k for k in src.schema["properties"]}
            if "avvdatum" not in props:raise ValueError("Missing real harvest-date field Avvdatum")
            for feature in src.filter(bbox=bound_src.bounds):
                if not feature["geometry"]:
                    missing_geometry+=1;continue
                g=transform(to3006,shape(feature["geometry"]))
                if not g.is_valid: 
                    # Do not silently simplify; repair topology if valid fix exists.
                    try:
                        from shapely.validation import make_valid
                        g=make_valid(g)
                    except ImportError:
                        g=g.buffer(0)
                g=g.intersection(boundary)
                if g.is_empty:continue
                y=year_from_date(feature["properties"].get(props["avvdatum"]))
                srcfield=props.get("kalladatum")
                source_types[str(feature["properties"].get(srcfield)) if srcfield else "not_supplied"]+=1
                if y is None:
                    undated.append(g);counts["undated"]+=1
                elif FIRST<=y<=LAST:
                    groups[y].append(g);counts[str(y)]+=1
                elif y<FIRST:counts["before_2003"]+=1
                else:counts["after_2018"]+=1
        bits=np.zeros((grid.height,grid.width),dtype="uint32")
        year_areas={}
        for y in range(FIRST,LAST+1):
            geom=groups.get(y,[])
            if not geom:year_areas[str(y)]=0.;continue
            mask=rasterize(((mapping(g),1) for g in geom),out_shape=bits.shape,
                           transform=grid.transform,fill=0,dtype="uint8",
                           all_touched=False).astype(bool)&inside
            bits[mask] |= np.uint32(1 << (y-FIRST))
            year_areas[str(y)]=float(mask.sum()*.0625)
        unknown=np.zeros(bits.shape,dtype="uint8")
        if undated:
            unknown=(rasterize(((mapping(g),1) for g in undated),out_shape=bits.shape,
                transform=grid.transform,fill=0,dtype="uint8",all_touched=False).astype(bool)&inside).astype("uint8")
        distinct=np.zeros(bits.shape,dtype="uint8")
        for i in range(LAST-FIRST+1):
            distinct+=((bits>>np.uint32(i)) & np.uint32(1)).astype("uint8")
        profile.update(driver="GTiff",dtype="uint32",count=4,nodata=None,
                       compress="deflate",tiled=(grid.width>=16 and grid.height>=16))
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with rasterio.open(args.output,"w",**profile) as dst:
            for index,band in enumerate((bits,unknown.astype("uint32"),
                                         inside.astype("uint32"),distinct.astype("uint32")),start=1):
                dst.write(band,index)
            for i,desc in enumerate(("recorded_harvest_year_bits_2003_to_2018",
               "harvest_polygons_without_valid_Avvdatum","inside_Lulea_boundary",
               "distinct_recorded_harvest_year_count"),start=1):
                dst.set_band_description(i,desc)
            dst.update_tags(SOURCE="Skogsstyrelsen Utförd avverkning; local authorized GeoPackage",
                YEAR_FIELD="Avvdatum (NOT Arendear)",YEAR_ZERO=FIRST,
                QUALIFIER="Detected polygons only; incomplete for some harvests")
        # Classify backward routes without pretending polygons measure harvested mass.
        route_summary=[]
        for anchor in (2015,2018):
            for target in range(FIRST,anchor):
                maskbits=sum(1 << (y-FIRST) for y in range(target+1,anchor+1))
                has_event=(bits & np.uint32(maskbits)) != 0
                unknown_here=(unknown>0)&inside
                undisturbed=inside&~has_event&~unknown_here
                known_only=inside&has_event&~unknown_here
                route_summary.append({
                   "target_year":target,"anchor_year":anchor,
                   "no_recorded_event_and_no_undated_cells":int(undisturbed.sum()),
                   "dated_harvest_between_target_and_anchor_cells":int(known_only.sum()),
                   "undated_polygon_cells":int(unknown_here.sum()),
                   "note":"Dated harvest year equals calendar year; satellite timing may differ from actual operation. Undated polygons have priority. All 2015/2018 anchor cell validity to be intersected separately."
                })
        # No event is NOT equivalent to no true harvest.
        coverage={
          "status":"REGISTERED_HARVEST_EVENT_TIMELINE_NOT_GROUND_TRUTH",
          "crs":"EPSG:3006","cell_size_m":25,"first_year":FIRST,"last_year":LAST,
          "source_file":args.harvest.name,"source_layer":layers[0],
          "date_field":"Avvdatum","not_a_date_field":"Arendear",
          "date_source_counts":dict(source_types),
          "backcast_route_screening":route_summary,
          "polygon_counts":dict(counts),
          "rasterized_area_ha_by_year":year_areas,
          "inside_boundary_cells":int(inside.sum()),
          "cells_with_recorded_harvest":int(np.count_nonzero(bits)),
          "cells_in_more_than_one_recorded_year":int(np.count_nonzero(distinct>1)),
          "cells_in_undated_harvest_polygon":int(np.count_nonzero(unknown)),
          "uncertainty":"Source observations since 2003; no registered harvest does not prove no cut. Missing small/unreported cuts and temporally uncertain detection; polygon is not measured felled volume.",
          "raster_bands":{"1":"16-bit annual event presence bitmask 2003 at bit0 through 2018 at bit15",
             "2":"overlap with undated polygons","3":"Lulea boundary inside 1/outside 0",
             "4":"number of distinct years with registered harvest"}
        }
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(coverage,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("REGISTERED_HARVEST_AUDIT",json.dumps({k:coverage[k] for k in
            ("inside_boundary_cells","cells_with_recorded_harvest",
             "cells_in_more_than_one_recorded_year","cells_in_undated_harvest_polygon")}))
        return coverage

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--harvest",type=Path,required=True,help="Authorized local GPKG with Avvdatum")
    p.add_argument("--layer",help="Required if more than one layer has Avvdatum")
    p.add_argument("--grid",type=Path,required=True,help="EPSG:3006, 25m, Lulea-clipped target grid")
    p.add_argument("--boundary",type=Path,default=Path("docs/data/lulea_boundary.geojson"))
    p.add_argument("--boundary-epsg",type=int,default=4326)
    p.add_argument("--output",type=Path,default=Path("metadata/lulea_harvest_events_2003_2018.tif"))
    p.add_argument("--report",type=Path,default=Path("metadata/lulea_harvest_events_2003_2018.json"))
    analyze(p.parse_args())
if __name__=="__main__":main()
