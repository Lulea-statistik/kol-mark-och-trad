#!/usr/bin/env python3
"""PR239: rasterize ONLY registered 2019-2025 Avvdatum polygons from already
downloaded authorized SKS GPKG. Do not overwrite existing 2003-2018 grid.
Source geometry is EPSG-verified; output aligns to original 25m EPSG3006 grid.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json
from pathlib import Path
import numpy as np
import fiona,rasterio
from rasterio.features import rasterize
from shapely.geometry import shape,mapping
from shapely.ops import transform
from pyproj import CRS,Transformer
from build_harvest_timeline_2003_2018 import year_from_date

FIRST,LAST=2019,2025
def build(gpkg,grid,out,report):
    with rasterio.open(grid) as base:
        if base.crs is None or base.crs.to_epsg()!=3006 or base.res!=(25.,25.):
            raise ValueError("Original same-grid raster must be EPSG3006 25m")
        shape2=(base.height,base.width)
        transform2=base.transform
        profile=base.profile.copy()
    geoms=collections.defaultdict(list)
    counts=collections.Counter()
    if "Harvest" not in fiona.listlayers(gpkg):raise ValueError("Missing original SKS Harvest layer")
    with fiona.open(gpkg,layer="Harvest") as src:
        crs=CRS.from_user_input(src.crs_wkt or src.crs)
        to3006=Transformer.from_crs(crs,3006,always_xy=True).transform
        if not any(x.lower()=="avvdatum" for x in src.schema["properties"]):
            raise ValueError("Actual original dated Avvdatum missing")
        key=next(x for x in src.schema["properties"] if x.lower()=="avvdatum")
        for feat in src:
            year=year_from_date(feat["properties"].get(key))
            if year is None:
                counts["unknown_date"]+=1
                continue
            if year<FIRST or year>LAST:
                continue
            if not feat["geometry"]:
                counts["missing_geometry"]+=1
                continue
            geom=transform(to3006,shape(feat["geometry"]))
            if geom.is_empty:continue
            if not geom.is_valid:
                raise ValueError("Invalid source geometry: do not modify silently")
            geoms[year].append(geom)
            counts[str(year)]+=1
    bits=np.zeros(shape2,dtype="uint16")
    area={}
    for year in range(FIRST,LAST+1):
        polygons=geoms[year]
        if polygons:
            mask=rasterize(((mapping(g),1) for g in polygons),
                out_shape=shape2,transform=transform2,fill=0,dtype="uint8",
                all_touched=False)
            bits[mask!=0]|=np.uint16(1<<(year-FIRST))
        area[str(year)]=float(np.count_nonzero(bits & np.uint16(1<<(year-FIRST)))*.0625)
    profile.update(driver="GTiff",dtype="uint16",count=1,nodata=None,compress="deflate")
    out.parent.mkdir(parents=True,exist_ok=True)
    with rasterio.open(out,"w",**profile) as dst:
        dst.write(bits,1)
        dst.set_band_description(1,"recorded_Avvdatum_2019_2025_year_bits")
        dst.update_tags(SOURCE="Skogsstyrelsen detected performed harvest",
            YEAR_FIELD="Avvdatum",YEAR_ZERO="2019",YEAR_LAST="2025",
            "NO_OBSERVED_HARVEST_NOT_PROVEN":"TRUE")
    result={"status":"REAL_SKS_POST2018_REGISTERED_HARVEST_TIMELINE_NOT_COMPLETE_HISTORY",
            "source":"same authorized live SKS Harvest GeoPackage as #189",
            "date_field":"Avvdatum","not_date_field":"Arendear",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "first_year":FIRST,"last_year":LAST,
            "registered_polygon_count_by_year":{str(y):int(counts[str(y)]) for y in range(FIRST,LAST+1)},
            "registered_raster_area_ha_by_year":area,
            "registered_any_2019_2025_raster_cells":int(np.count_nonzero(bits)),
            "unknown_date_polygons_excluded_from_dated_mask":int(counts["unknown_date"]),
            "post2018_coverage_complete_and_current":False,
            "registered_polygon_absence_proves_no_harvest":False,
            "source_data_may_have_reporting_lag":True,
            "reference_grid_is_same_as_2003_2018":True,
            "unverified_biomass_observation_date_not_inferred":True}
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("PASS_REAL_SKOGSSTYRELSEN_2019_2025_Avvdatum_GRID",result["registered_any_2019_2025_raster_cells"])
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--harvest",type=Path,required=True)
    p.add_argument("--grid",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    build(a.harvest,a.grid,a.output,a.report)
if __name__=="__main__":main()
