#!/usr/bin/env python3
"""PR228: paired actual harvest day and image-service omdrev2 UnixDay sample.

NOT proof that image-service pixels are the historical SLU SGD2_BIO raster
used for the biomass analysis. Safe failure: record blocked source, no dates
imputed. Only aggregate summaries are published, never coordinates.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,hashlib,json,math
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import numpy as np
import rasterio,fiona
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.windows import Window
from shapely.geometry import shape,Point
from shapely.ops import transform as geom_transform
from shapely.strtree import STRtree
from pyproj import CRS,Transformer
from pilot_real_sgd2_scan_dates import identify as identify_imagedate
from fetch_and_compare_biomass_native import matches_expected_crs

def parse_day(v):
    if v is None or str(v).strip()=="":return None
    if isinstance(v,dt.datetime):return v.date()
    if isinstance(v,dt.date):return v
    try:return dt.date.fromisoformat(str(v).strip()[:10])
    except ValueError:return None

def rank(x,y,year):
    return int.from_bytes(hashlib.sha256(f"{int(x)}:{int(y)}:{year}:228".encode()).digest()[:8],"big")

def source_records(gpkg):
    data=[]
    with fiona.open(gpkg,layer="Harvest") as src:
        src_crs=CRS.from_user_input(src.crs_wkt or src.crs)
        tf=Transformer.from_crs(src_crs,3006,always_xy=True).transform
        key=next((k for k in src.schema["properties"] if k.lower()=="avvdatum"),None)
        if key is None:raise ValueError("Original source has no Avvdatum")
        for feat in src:
            day=parse_day(feat["properties"].get(key))
            if day is None or day.year not in (2016,2017,2018) or not feat["geometry"]:
                continue
            geom=geom_transform(tf,shape(feat["geometry"]))
            if not geom.is_valid or geom.is_empty:continue
            data.append((geom,day))
    if not data:raise ValueError("No verified dated 2016-2018 harvest polygons")
    geoms=[x[0] for x in data]
    return data,STRtree(geoms)

def match_day(point,records,index,year):
    ix=index.query(Point(*point))
    dates={records[int(i)][1] for i in ix if records[int(i)][0].covers(Point(*point))
           and records[int(i)][1].year==year}
    return next(iter(dates)) if len(dates)==1 else None

def sampled_centers(timeline,flags,biomass,nmd,max_per_year):
    # This is same 25m grid and unchanged NMD native-10m forest mask as PR189.
    from join_nmd2018_to_2010_2003_eligibility import make_indicators
    import tempfile
    from pathlib import Path
    with rasterio.open(timeline) as t,rasterio.open(flags) as sf,rasterio.open(biomass) as b,rasterio.open(nmd) as nm:
        if not matches_expected_crs(t.crs,3006) or t.res!=(25.,25.) or t.count<3:
            raise ValueError("Source timeline is not 25m EPSG3006")
        if not matches_expected_crs(sf.crs,3006) or sf.transform!=t.transform or sf.shape!=t.shape:
            raise ValueError("Scan flags do not align with target grid")
        if sf.tags().get("raster_model_acquisition_time_verified")!="FALSE":
            raise ValueError("Missing caveat on metadata scan date")
        if not matches_expected_crs(nm.crs,3006) or nm.res!=(10.,10.):
            raise ValueError("Original NMD must be native 10m EPSG3006")
        if not matches_expected_crs(b.crs,3006) or b.count!=1 or b.nodata is None:
            raise ValueError("Wrong biomass source CRS/NoData")
        with tempfile.TemporaryDirectory() as td:
            make_indicators(nm,Path(td)/"nmd_indicators.tif",t.bounds)
            with rasterio.open(Path(td)/"nmd_indicators.tif") as nind, \
                 WarpedVRT(nind,crs=t.crs,transform=t.transform,width=t.width,height=t.height,
                    resampling=Resampling.average,dtype="float32") as nf, \
                 WarpedVRT(b,crs=t.crs,transform=t.transform,width=t.width,height=t.height,
                    src_nodata=b.nodata,nodata=-9999,resampling=Resampling.average,dtype="float32") as bv:
                candidates={year:[] for year in (2016,2017,2018)}
                all_cells=collections.Counter()
                for _,w in t.block_windows(1):
                    if (int(w.row_off)//256)%3!=0 or (int(w.col_off)//256)%3!=0:continue
                    f=nf.read([1,2,3,4],window=w)
                    forest=(f[3]>=.99)&(f[0]>=.5)
                    inside=t.read(3,window=w)!=0
                    undated=t.read(2,window=w)!=0
                    yearbits=t.read(1,window=w).astype("uint32")
                    scan=sf.read(1,window=w).astype("uint8")
                    scan_known=sf.read(2,window=w)!=0
                    source=np.ma.asarray(bv.read(1,window=w,masked=True),dtype="float64").filled(np.nan)
                    for year in (2016,2017,2018):
                        bit=np.uint32(1<<(year-2003))
                        only_late=(yearbits & np.uint32(sum(1<<(y-2003) for y in range(2011,2016))))==0
                        m=inside&forest&~undated&only_late&((yearbits&bit)!=0)&scan_known&np.isfinite(source)&(source>=0)
                        rows,cols=np.nonzero(m)
                        all_cells[str(year)]+=len(rows)
                        for row,col in zip(rows,cols):
                            x,y=t.transform*(int(w.col_off)+int(col)+.5,int(w.row_off)+int(row)+.5)
                            candidates[year].append((rank(x,y,year),float(x),float(y),int(scan[row,col]),float(source[row,col])))
                # Avoid treating dozens of adjacent pixels as independent harvests.
                selected={}
                for year,items in candidates.items():
                    seen=set();chosen=[]
                    for item in sorted(items):
                        _,x,y,scan,bio=item
                        group=(math.floor(x/2500),math.floor(y/2500))
                        if group in seen:continue
                        seen.add(group);chosen.append((x,y,scan,bio))
                        if len(chosen)>=max_per_year:break
                    selected[year]=chosen
                return selected,dict(all_cells)

def run(args):
    chosen,all_cells=sampled_centers(args.timeline,args.flags,args.biomass,args.nmd,args.max_per_year)
    records,tree=source_records(args.harvest)
    summary={}
    successful=0;failures=0
    failure_categories=collections.Counter()
    for year,items in chosen.items():
        rec=collections.Counter()
        raw_total=0.;by_category=collections.defaultdict(list)
        dated=[]
        for x,y,scan,bio in items:
            day=match_day((x,y),records,tree,year)
            if day is None:
                rec["non_unique_or_unmatched_harvest_day"]+=1
                continue
            rec["unique_harvest_day"]+=1
            dated.append((x,y,day,bio))
        # Bounded concurrent requests to the official service, as in the
        # preexisting #153 UnixDay pilot. No unbounded retries/raster downloads.
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs={pool.submit(identify_imagedate,x,y):(day,bio) for x,y,day,bio in dated}
            for job in as_completed(jobs):
                day,bio=jobs[job]
                try:
                    obs=job.result()
                    if obs is None:
                        rec["image_service_nodata"]+=1
                        continue
                except Exception as exc:
                    failures+=1
                    rec["image_service_error"]+=1
                    # Never log coordinates, harvest geometries or complete
                    # server responses; keep only stable diagnostic categories.
                    signature=type(exc).__name__
                    msg=str(exc).lower()
                    if "403" in msg or "forbidden" in msg:signature="HTTP_403_FORBIDDEN"
                    elif "404" in msg:signature="HTTP_404_NOT_FOUND"
                    elif "429" in msg:signature="HTTP_429_RATE_LIMIT"
                    elif "500" in msg or "502" in msg or "503" in msg:
                        signature="HTTP_5XX_SERVER"
                    elif "timed out" in msg or "timeout" in msg:
                        signature="TIMEOUT"
                    elif "pixel value field" in msg:signature="MISSING_VALUE_FIELD"
                    elif "unexpected scan year" in msg:signature="UNEXPECTED_OMDREV2_YEAR"
                    elif "no data" in msg or "nodata" in msg:signature="NODATA_EXCEPTION"
                    elif "imageserver" in msg:signature="IMAGESERVER_RESPONSE_ERROR"
                    failure_categories[signature]+=1
                    continue
                successful+=1
                gap=(obs-day).days
                # A live image-service day is not proven to be SGD2_BIO's day.
                klass="service_after_more_than_30d" if gap>30 else (
                    "service_before_more_than_30d" if gap < -30 else "within_30d")
                rec[klass]+=1
                by_category[klass].append(bio)
                raw_total+=bio
        summary[str(year)]={"eligible_event_cells_in_pilot_without_full_species_mask":all_cells[str(year)],
          "sampled_spatially_distinct_2_5km_cells":len(items),
          "counts":dict(rec),
          "source_model_SGD2_raw_density_means_by_service_day_class":{
             k:sum(v)/len(v) for k,v in by_category.items() if len(v)>=5},
          "minimum_samples_for_public_mean":5}
    return {"status":"REAL_OMDREV2_IMAGESERVER_UNIXDAY_VS_AVVDATUM_POINT_PILOT_NOT_SGD2_BIO_PROVENANCE",
      "image_server":"https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer/identify",
      "service_mosaic_filter":"Omdrev=2","service_date_band":"zero-index BandIds=7, UnixDay",
      "sampling_crs":"EPSG:3006","cell_size_m":25,
      "years":summary,"successful_date_identifications":successful,"service_errors":failures,
      "service_error_categories":dict(sorted(failure_categories.items())),
      "service_error_categories_sum_matches_errors":sum(failure_categories.values())==failures,
      "sampling_is_systematic_stride3_and_max_one_point_per_2_5km_tile":True,
      "source_SGD2_BIO_raster_is_same_product_version_as_service_verified":False,
      "service_is_3_1_while_reference_SGD2_BIO_is_SLU_original":True,
      "point_service_date_is_proven_historical_biomass_observation_date":False,
      "harvest_date_field":"Avvdatum","date_margin_days":30,
      "publishable_physical_rest_biomass_tTS_ha":False,
      "all_source_density_results_are_product_proxies_not_felled_mass":True,
      "new_physical_backcast_created":False}

def main():
    p=argparse.ArgumentParser()
    for key in ("timeline","flags","biomass","nmd","harvest","output"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--max-per-year",type=int,default=8)
    a=p.parse_args()
    if not 1<=a.max_per_year<=20:raise ValueError("Unsafe sampling limit")
    o=run(a)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PR228_SERVICE_DATE_POINT_PILOT",json.dumps({
       "success":o["successful_date_identifications"],"errors":o["service_errors"],
       "samples":{k:x["sampled_spatially_distinct_2_5km_cells"] for k,x in o["years"].items()}}))
if __name__=="__main__":main()
