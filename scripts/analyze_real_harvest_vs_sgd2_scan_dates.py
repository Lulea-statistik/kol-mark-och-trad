#!/usr/bin/env python3
"""Overlay REAL SKS Avvdatum with REAL SGD Omdrev2 metadata scan dates.

This is a time-order *screening* for registered harvest polygons, NOT a
reconstruction of trees, volume, biomass, nor a validated raster model anchor.

Sources:
 - date raster (2.5-km vector scan-index footprints, EPSG3006, 25m)
 - temporary SKS harvest polygons (verified Avvdatum, EPSG3006)
Window rasterization avoids rasterizing thousands of polygons over the full
municipality on every iteration. All raster operations use the full 25m grid.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,math
from pathlib import Path
import numpy as np,fiona,rasterio
from rasterio.features import rasterize
from rasterio.windows import Window,from_bounds,transform as window_transform
from shapely.geometry import shape,mapping
from shapely.ops import transform as geom_transform
from pyproj import CRS,Transformer

EPOCH=dt.date(1970,1,1)
def parse(v):
    if not v:return None
    if isinstance(v,dt.datetime):return v.date()
    if isinstance(v,dt.date):return v
    try:return dt.date.fromisoformat(str(v)[:10])
    except ValueError:return None

def analyze(a):
    with rasterio.open(a.dates) as ds:
        if not ds.crs or ds.crs.to_epsg()!=3006 or ds.res!=(25.0,25.0) or ds.count!=2:
            raise ValueError("Expected 25m EPSG3006 two-band dated metadata index")
        if ds.tags().get("omdrev_filter")!="Omdrev 2" or ds.tags().get("source_type")!="vector_2_5km_laser_date_metadata_NOT_SGD2_band8":
            raise ValueError("Wrong provenance: must be real SGD2 Omdrev2 metadata footprints")
        dategrid=ds.read(1)
        inside=ds.read(2).astype(bool)
        valid=(dategrid>0)&inside
        if not valid.any():raise ValueError("No real observed scan dates")
        height,width=dategrid.shape
        # Flags are explicit bitmask: 1=before, 2=after, 4=within sensitivity
        # window, 8=undated. Multiple registered events can coexist.
        flags=np.zeros((height,width),dtype=np.uint8)
        counters=collections.Counter()
        with fiona.open(a.harvest,layer=a.layer) as src:
            if not src.crs and not src.crs_wkt:raise ValueError("No harvest source CRS")
            src_crs=CRS.from_user_input(src.crs_wkt or src.crs)
            convert=Transformer.from_crs(src_crs,ds.crs,always_xy=True).transform
            names={k.lower():k for k in src.schema["properties"]}
            if "avvdatum" not in names:raise ValueError("Missing real Avvdatum")
            for f in src:
                if not f["geometry"]:
                    counters["missing_geometry"]+=1;continue
                event=parse(f["properties"].get(names["avvdatum"]))
                # Consider all 2003-2018 dated events, and every undated event.
                if event is not None and not (2003<=event.year<=2018):
                    counters["excluded_outside_2003_2018"]+=1;continue
                geom=geom_transform(convert,shape(f["geometry"]))
                if geom.is_empty or not geom.is_valid:
                    counters["invalid_or_empty_geometry"]+=1;continue
                x0,y0,x1,y1=geom.bounds
                window=from_bounds(x0,y0,x1,y1,transform=ds.transform)
                col=max(0,int(math.floor(window.col_off)))
                row=max(0,int(math.floor(window.row_off)))
                col1=min(width,int(math.ceil(window.col_off+window.width)))
                row1=min(height,int(math.ceil(window.row_off+window.height)))
                if col1<=col or row1<=row:
                    counters["outside_extent"]+=1;continue
                win=Window(col,row,col1-col,row1-row)
                wh=(row1-row,col1-col)
                present=rasterize([(mapping(geom),1)],out_shape=wh,
                    transform=window_transform(win,ds.transform),fill=0,dtype=np.uint8)!=0
                subvalid=valid[row:row1,col:col1]
                present &=subvalid
                if not present.any():
                    counters["without_dated_scan_overlap"]+=1;continue
                sub=flags[row:row1,col:col1]
                if event is None:
                    sub[present]|=8
                    counters["undated_features_touching_dated_scans"]+=1
                else:
                    day=(event-EPOCH).days
                    observed=dategrid[row:row1,col:col1]
                    # +/- days sensitivity, NOT a verified harvest-date
                    # uncertainty interval. Label the source date separately.
                    before=present&(day < observed-a.margin_days)
                    after=present&(day > observed+a.margin_days)
                    close=present&~(before|after)
                    sub[before]|=1;sub[after]|=2;sub[close]|=4
                    counters["dated_features_touching_scans"]+=1
        if a.flags_grid:
            a.flags_grid.parent.mkdir(parents=True,exist_ok=True)
            profile=ds.profile.copy()
            profile.update(driver="GTiff",dtype="uint8",count=2,nodata=None,
                           compress="deflate")
            with rasterio.open(a.flags_grid,"w",**profile) as dst:
                dst.write(flags,1)
                dst.write(valid.astype("uint8"),2)
                dst.set_band_description(1,"recorded_Avvdatum_timing_vs_SGD2_metadata")
                dst.set_band_description(2,"valid_SGD2_metadata_scan_date")
                dst.update_tags(
                    source_type="SGD2_OMDREV2_2_5KM_VECTOR_SCAN_METADATA_NOT_BAND8",
                    raster_model_acquisition_time_verified="FALSE",
                    source_date_epoch="1970-01-01",
                    harvest_date_field="Avvdatum",
                    timing_margin_days=str(a.margin_days),
                    flag_definitions="1 before; 2 after; 4 within-margin; 8 undated")
        exact=collections.Counter()
        for v in range(16):
            exact[str(v)]=int(np.count_nonzero(valid&(flags==v)))
        counts={"valid_scan_date_cells":int(valid.sum()),
                "missing_scan_date_cells_within_boundary":int((inside&~valid).sum()),
                "outside_boundary_cells":int((~inside).sum()),
                "no_recorded_harvest":exact["0"],
                "any_before_scan":int(np.count_nonzero(valid&((flags&1)!=0))),
                "any_after_scan":int(np.count_nonzero(valid&((flags&2)!=0))),
                "any_within_sensitivity_margin":int(np.count_nonzero(valid&((flags&4)!=0))),
                "any_undated_harvest":int(np.count_nonzero(valid&((flags&8)!=0))),
                "both_before_and_after_scan":int(np.count_nonzero(valid&((flags&3)==3))),
                "any_recorded_harvest":int(np.count_nonzero(valid&(flags!=0)))}
        if sum(exact.values())!=counts["valid_scan_date_cells"]:
            raise RuntimeError("Bitwise exclusivity partition failed")
        if counts["any_recorded_harvest"]+counts["no_recorded_harvest"]!=counts["valid_scan_date_cells"]:
            raise RuntimeError("Coverage failed")
        if counts["valid_scan_date_cells"]+counts["missing_scan_date_cells_within_boundary"]!=int(inside.sum()):
            raise RuntimeError("Municipality partition failed")
        result={"status":"REAL_SKS_HARVEST_VS_SGD2_SCAN_METADATA_NOT_MODELLED_VOLUME",
            "scan_dates_source":"Skogsstyrelsen laserscan 2.5km metadataindex, Omdrev 2, not band8",
            "harvest_source":"Skogsstyrelsen utförd avverkning, Avvdatum, not Arendear",
            "crs":"EPSG:3006","cell_size_m":25,
            "harvest_date_margin_days":a.margin_days,
            "margin_interpretation":"Sensitivity threshold around registered date; NOT certified precision",
            "date_range_harvest_years":[2003,2018],
            "cells":counts,"exact_harvest_bitmask_cells":dict(exact),
            "feature_qa":dict(counters),
            "flag_definitions":{"1":"before metadata scan date excluding margin",
                                "2":"after metadata scan date excluding margin",
                                "4":"inside margin / unclear relative timing",
                                "8":"registered polygon with missing Avvdatum"},
            "limitations":[
              "Date flags may coexist in one cell; class counts are not additive",
              "Records are detected harvest polygons, not proof of actual harvest timing or complete register",
              "Scan date comes from 2.5 km index not validated SGD2 band8; not SLU Skogskarta dates",
              "All cells are municipal-area cells, not restricted to forest/biomass-valid cells",
              "No verified model raster linkage and no volume or biomass reconstructed"
            ]}
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("REAL_SCAN_HARVEST_TEMPORAL_OVERLAY",json.dumps(counts,ensure_ascii=False))
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dates",type=Path,required=True)
    p.add_argument("--harvest",type=Path,required=True)
    p.add_argument("--layer",default="Harvest")
    p.add_argument("--margin-days",type=int,default=30)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--flags-grid",type=Path)
    a=p.parse_args()
    if a.margin_days<0 or a.margin_days>365:p.error("Margin must be 0..365 days")
    analyze(a)
if __name__=="__main__":main()
