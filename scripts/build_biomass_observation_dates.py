#!/usr/bin/env python3
"""Build a verified per-cell observation-date raster for one biomass anchor.

2015 SLU Skogskarta: 2.5km metadata polygons, last photography date Datum_fran.
2018 SGD2: actual laser date from band 8 UnixDay (days since 1970-01-01).
These are NOT interchangeable raster products or necessarily year 2015/2018.
No raster is silently assumed to have a CRS. No biomass values are changed.
"""
from __future__ import annotations
import argparse,datetime as dt,json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import reproject,Resampling
import fiona
from shapely.geometry import shape,mapping
from shapely.ops import transform as geom_transform
from pyproj import CRS,Transformer

EPOCH=dt.date(1970,1,1)
def parse_day(s):
    if s is None:return 0
    if isinstance(s,(dt.date,dt.datetime)): s=s.strftime("%Y%m%d")
    t=str(s).strip()[:10].replace("-","")
    if len(t)<8 or not t[:8].isdigit():return 0
    try:
        x=dt.date(int(t[:4]),int(t[4:6]),int(t[6:8]))
        if x.year<1990 or x.year>2035:return 0
        return (x-EPOCH).days
    except ValueError:return 0

def run(a):
    with rasterio.open(a.grid) as grid:
        if not grid.crs or grid.crs.to_epsg()!=3006 or any(abs(v-25)>1e-8 for v in grid.res):
            raise ValueError("Reference grid must be 25m EPSG:3006")
        shape_grid=(grid.height,grid.width)
        lower=np.zeros(shape_grid,dtype="int32")
        upper=np.zeros(shape_grid,dtype="int32")
        counters={"invalid_date_records":0,"valid_date_records":0,"multiple_date_pixels":0}
        source_crs=""
        if a.product=="sgd2":
            if not a.source:raise ValueError("--source required")
            with rasterio.open(a.source) as src:
                if not src.crs:raise ValueError("Source raster CRS undefined")
                if src.count<a.band:raise ValueError("SGD2 raster lacks expected UnixDay band")
                source_crs=str(src.crs)
                raw=src.read(a.band,masked=True)
                values=np.where(np.ma.getmaskarray(raw),0,raw.data).astype("float64")
                dates=np.where((values>=10000)&(values<=25000),values,0).astype("int32")
                reproject(source=dates,destination=lower,src_transform=src.transform,
                    src_crs=src.crs,src_nodata=0,dst_transform=grid.transform,dst_crs=grid.crs,
                    dst_nodata=0,resampling=Resampling.nearest)
                upper[:]=lower
        else:
            if not a.metadata:raise ValueError("--metadata required")
            layers=fiona.listlayers(a.metadata)
            layer=a.layer or (layers[0] if len(layers)==1 else None)
            if not layer:raise ValueError("Provide --layer when metadata has multiple layers")
            geoms=[]
            with fiona.open(a.metadata,layer=layer) as src:
                if not src.crs and not src.crs_wkt:raise ValueError("Metadata vector CRS undefined")
                crs=CRS.from_user_input(src.crs_wkt or src.crs)
                source_crs=str(crs)
                trans=Transformer.from_crs(crs,grid.crs,always_xy=True).transform
                propcols={k.lower():k for k in src.schema["properties"]}
                col=propcols.get(a.date_field.lower())
                if not col:raise ValueError("Required metadata field not found: "+a.date_field)
                for feat in src:
                    if not feat["geometry"]:continue
                    day=parse_day(feat["properties"].get(col))
                    if day<=0:
                        counters["invalid_date_records"]+=1
                        continue
                    counters["valid_date_records"]+=1
                    geo=geom_transform(trans,shape(feat["geometry"]))
                    if geo.is_empty:continue
                    geoms.append((mapping(geo),day))
            if not geoms:raise ValueError("No valid metadata photo dates")
            # A metadata tile may have overlapping bounds; flag conflicting
            # dates as untrusted rather than choosing an arbitrary later tile.
            first=rasterize(geoms,out_shape=shape_grid,transform=grid.transform,
                            fill=0,dtype="int32",merge_alg=rasterio.enums.MergeAlg.replace)
            count=rasterize(((g,1) for g,_ in geoms),out_shape=shape_grid,
                             transform=grid.transform,fill=0,dtype="int32",
                             merge_alg=rasterio.enums.MergeAlg.add)
            counters["multiple_date_pixels"]=int((count>1).sum())
            first[count>1]=0
            lower[:]=first
            upper[:]=first
        # Expand to cautious observation interval, NOT an exact collection
        # date when metadata only reports last photo date.
        interval_days=int(a.uncertainty_days)
        valid=lower>0
        lower[valid]-=interval_days
        upper[valid]+=interval_days
        profile=grid.profile.copy()
        profile.update(driver="GTiff",dtype="int32",count=2,nodata=0,
                       compress="deflate",tiled=(grid.width>=16 and grid.height>=16))
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with rasterio.open(a.output,"w",**profile) as dst:
            dst.write(lower,1);dst.write(upper,2)
            dst.set_band_description(1,"observation_lower_unix_day")
            dst.set_band_description(2,"observation_upper_unix_day")
            dst.update_tags(product=a.product,epoch="1970-01-01",uncertainty_days=str(interval_days),
                            units="days since 1970-01-01",source_crs=source_crs)
        summary={"status":"OBSERVATION_TIME_ANCHOR_ONLY_NOT_BIOMASSA",
          "product":a.product,"source_crs":source_crs,"analysis_crs":"EPSG:3006",
          "cell_size_m":25,"observation_year_not_assumed":True,
          "source_date_field":"SGD2 band 8 UnixDay" if a.product=="sgd2" else a.date_field,
          "uncertainty_days_each_side":interval_days,
          "valid_cells":int(valid.sum()),"missing_date_cells":int((~valid).sum()),
          "earliest_lower":str(EPOCH+dt.timedelta(days=int(lower[valid].min()))) if valid.any() else None,
          "latest_upper":str(EPOCH+dt.timedelta(days=int(upper[valid].max()))) if valid.any() else None,
          "notes":"2015 photo dates are last photo date per 2.5km tile; conservative interval required if multiple photos. For 2018 SGD2 use actual band8 of correct omdrev, never automatically assume every pixel is from 2018.",
          "qa":counters}
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(summary,ensure_ascii=False))
        return summary
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--product",choices=["slu2015","sgd2"],required=True)
    p.add_argument("--grid",type=Path,required=True)
    p.add_argument("--source",type=Path,help="SGD2 multi-band raster with band 8 UnixDay")
    p.add_argument("--band",type=int,default=8)
    p.add_argument("--metadata",type=Path,help="SLU2015 2.5km index polygons shapefile or GPKG")
    p.add_argument("--layer")
    p.add_argument("--date-field",default="Datum_fran")
    p.add_argument("--uncertainty-days",type=int,default=0)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    if a.uncertainty_days<0 or a.uncertainty_days>1096:p.error("unreasonable date uncertainty")
    run(a)
if __name__=="__main__":main()
