#!/usr/bin/env python3
"""PR246: Compare original SKS Avvdatum polygons with Omdrev3 2025 scan index
on the genuine existing 25m EPSG3006 grid. Avoid any SGD2/mixed-image dates.
Bit 1=before scan -margin; 2=after scan +margin; 4=within +-margin;
8=recorded polygon but unknown Avvdatum. Multiple bits can coexist.
Dates are from source 2.5km polygons, NOT verified pixel raster acquisition.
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
        if not ds.crs or ds.crs.to_epsg()!=3006 or ds.res!=(25.,25.) or ds.count!=2:
            raise ValueError("Require true #243 Omdrev3 25m EPSG3006 two-band dated index")
        if ds.tags().get("omdrev")!="Omdrev 3" or ds.tags().get("pixel_acquisition_identity_proven")!="FALSE":
            raise ValueError("Cannot mix Omdrev2 or a guessed SGD3 scan date")
        dategrid=ds.read(1);inside=ds.read(2).astype(bool)
        valid=(dategrid>0)&inside
        if not valid.any():raise ValueError("No valid 2025 source scan dates")
        height,width=dategrid.shape
        flags=np.zeros((height,width),dtype=np.uint8)
        counters=collections.Counter()
        with fiona.open(a.harvest,layer=a.layer) as src:
            if not src.crs and not src.crs_wkt:raise ValueError("SKS harvest lacks source CRS")
            srccrs=CRS.from_user_input(src.crs_wkt or src.crs)
            convert=Transformer.from_crs(srccrs,ds.crs,always_xy=True).transform
            names={k.lower():k for k in src.schema["properties"]}
            if "avvdatum" not in names:raise ValueError("Missing real source Avvdatum")
            for f in src:
                if not f["geometry"]:
                    counters["missing_geometry"]+=1;continue
                event=parse(f["properties"].get(names["avvdatum"]))
                # Do not silently include older dates in comparison cohort
                if event is not None and not (2019<=event.year<=2025):
                    counters["excluded_outside_2019_2025"]+=1;continue
                geom=geom_transform(convert,shape(f["geometry"]))
                if geom.is_empty or not geom.is_valid:
                    counters["invalid_or_empty_geometry"]+=1;continue
                win0=from_bounds(*geom.bounds,transform=ds.transform)
                col=max(0,int(math.floor(win0.col_off)))
                row=max(0,int(math.floor(win0.row_off)))
                col1=min(width,int(math.ceil(win0.col_off+win0.width)))
                row1=min(height,int(math.ceil(win0.row_off+win0.height)))
                if col1<=col or row1<=row:
                    counters["outside_extent"]+=1;continue
                win=Window(col,row,col1-col,row1-row)
                touched=rasterize([(mapping(geom),1)],out_shape=(row1-row,col1-col),
                    transform=window_transform(win,ds.transform),dtype="uint8",
                    all_touched=False)!=0
                touched &=valid[row:row1,col:col1]
                if not touched.any():
                    counters["without_2025_scan_overlap"]+=1;continue
                out=flags[row:row1,col:col1]
                if event is None:
                    # An undated event cannot be assigned to 2019-2025;
                    # record a separate uncertain signal, not dated event.
                    out[touched]|=8
                    counters["undated_features_touching_scan"]+=1
                else:
                    day=(event-EPOCH).days
                    scan=dategrid[row:row1,col:col1]
                    before=touched&(day<scan-a.margin_days)
                    after=touched&(day>scan+a.margin_days)
                    close=touched&~(before|after)
                    out[before]|=1;out[after]|=2;out[close]|=4
                    counters["dated_features_touching_scan"]+=1
        if a.flags_grid:
            a.flags_grid.parent.mkdir(parents=True,exist_ok=True)
            profile=ds.profile.copy()
            profile.update(driver="GTiff",dtype="uint8",count=2,nodata=None,compress="deflate")
            with rasterio.open(a.flags_grid,"w",**profile) as dst:
                dst.write(flags,1);dst.write(valid.astype("uint8"),2)
                dst.set_band_description(1,"SKS_Avvdatum_2019_2025_relative_to_2025_SGD3_Omdrev3_index")
                dst.set_band_description(2,"valid_SGD3_2025_vector_scan_index")
                dst.update_tags(source_type="SGD3_OMDREV3_2025_2_5KM_VECTOR_SCAN_INDEX_NOT_BAND8",
                    harvest_date_field="Avvdatum",time_margin_days=str(a.margin_days),
                    raster_model_acquisition_time_verified="FALSE",
                    source_date_epoch="1970-01-01",
                    harvest_date_range="2019-2025",
                    flag_definitions="1 before; 2 after; 4 within-margin; 8 undated")
        exact={str(v):int(np.count_nonzero(valid&(flags==v))) for v in range(16)}
        counts={"valid_2025_scan_index_cells":int(valid.sum()),
                "no_recorded_event_flags":exact["0"],
                "any_before_scan":int(np.count_nonzero(valid&((flags&1)!=0))),
                "any_after_scan":int(np.count_nonzero(valid&((flags&2)!=0))),
                "any_within_30d":int(np.count_nonzero(valid&((flags&4)!=0))),
                "any_undated_event_polygon":int(np.count_nonzero(valid&((flags&8)!=0))),
                "any_registered_or_undated_event":int(np.count_nonzero(valid&(flags!=0)))}
        if sum(exact.values())!=counts["valid_2025_scan_index_cells"]:
            raise ValueError("Source scan-index flags do not partition")
        result={"status":"REAL_SKS_Avvdatum_VS_2025_Omdrev3_VECTOR_SCAN_TIMING_NOT_BIOMASS_PIXEL_DATE",
                "source_type":"SGD3_OMDREV3_2025_2_5KM_VECTOR_SCAN_INDEX_NOT_BAND8",
                "date_source":"Official SKS 2.5km Omdrev3 vector index, NOT SGD3 biomass raster band8",
                "harvest_source":"Official SKS performed harvest polygon Avvdatum, NOT Arendear",
                "analysis_crs":"EPSG:3006","cell_size_m":25,
                "time_margin_days":a.margin_days,
                "margin_is_sensitivity_not_verified_temporal_error":True,
                "scan_date_linked_to_exact_SGD3_biomass_pixel_verified":False,
                "event_years_included":[2019,2025],
                "source_date_iso_year_2025_required":True,
                "count_by_flag":exact,"counts":counts,"source_features_qa":dict(counters),
                "biological_growth_derived":False,
                "causal_harvest_effect_proven":False}
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
        print("PASS_REAL_SGD3_2025_HARVEST_VS_SCAN_INDEX_DATES_246",json.dumps(counts))
        return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--dates",type=Path,required=True)
    p.add_argument("--harvest",type=Path,required=True)
    p.add_argument("--layer",default="Harvest")
    p.add_argument("--margin-days",type=int,default=30)
    p.add_argument("--flags-grid",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    if not 0<=args.margin_days<=90:p.error("Margin must be 0..90")
    analyze(args)
if __name__=="__main__":main()
