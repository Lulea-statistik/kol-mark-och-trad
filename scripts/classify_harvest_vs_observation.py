#!/usr/bin/env python3
"""Compare SKS Avvdatum with cell-specific observation intervals for 2015/SGD2.

Avoids assigning an entire product to one calendar year. Only Avvdatum is
accepted as event time. Flags: 1=before, 2=after, 4=within uncertainty
interval, 8=no valid event date. Multiple flags can coexist per cell.
This is event screening, never harvested volume / reconstructed biomass.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json
from pathlib import Path
import numpy as np,fiona,rasterio
from rasterio.features import rasterize
from shapely.geometry import shape,mapping
from shapely.ops import transform as geom_transform
from pyproj import CRS,Transformer

EPOCH=dt.date(1970,1,1)
def parse_date(v):
    if v is None or v=="":return None
    if isinstance(v,(dt.datetime,dt.date)):return v.date() if isinstance(v,dt.datetime) else v
    if isinstance(v,(int,float)):
        return dt.datetime.fromtimestamp(v/1000 if abs(v)>1e11 else v,
                                         tz=dt.timezone.utc).date()
    s=str(v).strip()[:10].replace("-","")
    if len(s)<8 or not s[:8].isdigit():return None
    try:return dt.date(int(s[:4]),int(s[4:6]),int(s[6:8]))
    except ValueError:return None

def analyze(a):
    with rasterio.open(a.dates) as dates:
        if dates.crs is None or dates.crs.to_epsg()!=3006 or dates.count<2:
            raise ValueError("Anchor must be two-band EPSG3006 observation-date GeoTIFF")
        if any(abs(v-25)>1e-8 for v in dates.res):
            raise ValueError("Anchor grid must be 25m EPSG3006")
        lower=dates.read(1);upper=dates.read(2)
        valid=(lower>0)&(upper>=lower)
        flags=np.zeros(lower.shape,dtype="uint8")
        props_check=[]
        with fiona.open(a.harvest,layer=a.layer) as src:
            if not src.crs and not src.crs_wkt:raise ValueError("Harvest source CRS unknown")
            cols={k.lower():k for k in src.schema['properties']}
            if "avvdatum" not in cols:raise ValueError("Avvdatum field missing")
            to_grid=Transformer.from_crs(CRS.from_user_input(src.crs_wkt or src.crs),
                                          dates.crs,always_xy=True).transform
            counter=collections.Counter()
            features=0
            for feat in src:
                if not feat["geometry"]:continue
                event=parse_date(feat["properties"].get(cols["avvdatum"]))
                geom=geom_transform(to_grid,shape(feat["geometry"]))
                if geom.is_empty:continue
                if not geom.is_valid:
                    # Avoid automatic geometry-changing repairs for time assignment.
                    counter["invalid_geometry_skipped"]+=1
                    continue
                m=rasterize([(mapping(geom),1)],out_shape=flags.shape,
                     transform=dates.transform,fill=0,dtype="uint8")!=0
                m &=valid
                if not m.any():continue
                features+=1
                if event is None:
                    flags[m]|=8
                    counter["undated_features"]+=1
                else:
                    day=(event-EPOCH).days
                    flags[m&(day<lower)]|=1
                    flags[m&(day>upper)]|=2
                    flags[m&(day>=lower)&(day<=upper)]|=4
                    counter["dated_features"]+=1
        output=a.output
        output.parent.mkdir(parents=True,exist_ok=True)
        profile=dates.profile.copy()
        profile.update(driver="GTiff",dtype="uint8",count=2,nodata=None,
           compress="deflate",tiled=(dates.width>=16 and dates.height>=16))
        with rasterio.open(output,"w",**profile) as dst:
            dst.write(flags,1);dst.write(valid.astype("uint8"),2)
            dst.set_band_description(1,"recorded_harvest_timing_flags")
            dst.set_band_description(2,"anchor_observation_date_known")
            dst.update_tags(mask_flags="1 before; 2 after; 4 overlaps observation interval; 8 undated",
                 only_harvest_date_field="Avvdatum")
        counts={key:int(np.count_nonzero(valid & ((flags & bit) != 0))) for key,bit in
             (("before",1),("after",2),("uncertain_near_observation",4),("undated",8))}
        counts["no_recorded_polygon_overlap"]=int((valid&(flags==0)).sum())
        counts["mixed_before_and_after"]=int((valid & ((flags & 3) == 3)).sum())
        counts["unknown_date"]=int((~valid).sum())
        r={"status":"DATE_AWARE_HARVEST_SCREEN_NOT_RECONSTRUCTED_BIOMASSA",
           "analysis_crs":"EPSG:3006","cell_size_m":25,
           "anchor_date_raster":a.dates.name,"harvest_layer":a.layer,
           "date_field":"Avvdatum","not_date_field":"Arendear",
           "feature_counts":dict(counter),"features_rasterized":features,
           "cells":counts,
           "notes":"Observation interval and acquisition year can vary by location. A 2018 labeled product may not have been scanned in 2018. Early/late classification does not indicate harvest volume or guarantee non-harvested forest."}
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(r,ensure_ascii=False));return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dates",type=Path,required=True)
    p.add_argument("--harvest",type=Path,required=True)
    p.add_argument("--layer",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    analyze(p.parse_args())
if __name__=="__main__":main()
