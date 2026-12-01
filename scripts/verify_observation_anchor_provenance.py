#!/usr/bin/env python3
"""Verify product provenance and spatial alignment before date-aware backcasting.

Do NOT treat SGD2 scan dates as dates of SLU Skogskarta 2018. Verification
does NOT validate a biological growth model or completeness of SKS harvests.
"""
from __future__ import annotations
import argparse,datetime as dt,json,math
from pathlib import Path
import numpy as np,rasterio
from rasterio.windows import Window

EPOCH=dt.date(1970,1,1)
VALID_MODELS={"SLU_SKOGSKARTA_2015":"slu2015","SKS_SGD_OMDREV2":"sgd2"}
def validate(a):
    expected=VALID_MODELS[a.model_product]
    qa={"status":"OBSERVATION_ANCHOR_VERIFIED_NOT_BIOMASSA_RECONSTRUCTION",
        "model_product":a.model_product,"expected_observation_product":expected,
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "same_grid":False,"raster_date_source_tag_verified":False}
    with rasterio.open(a.dates) as dates, rasterio.open(a.model) as model:
        # Model may be a 12.5 m source raster; full grid resampling is required
        # upstream. We do not falsely demand that native grids are the same.
        if not dates.crs or dates.crs.to_epsg()!=3006 or dates.count!=2 or any(abs(z-25)>1e-8 for z in dates.res):
            raise ValueError("Observation dates must be 2-band 25m EPSG:3006 raster")
        if not model.crs or model.crs.to_epsg() not in (3006,3021):
            raise ValueError("Model/source CRS unverified")
        if dates.tags().get("product")!=expected:
            raise ValueError("Date source PRODUCT mismatch: no SGD2 dates for SLU raster")
        actual_date_source=dates.tags().get("source_crs","")
        if not actual_date_source:
            raise ValueError("Observation date source CRS missing")
        if not a.source_evidence.exists():
            raise ValueError("Missing explicit source provenance manifest")
        evidence=json.loads(a.source_evidence.read_text(encoding="utf-8"))
        if evidence.get("product")!=expected or evidence.get("model_product")!=a.model_product:
            raise ValueError("Provenance manifest product does not match model and dates")
        if evidence.get("date_source")!=("SGD2 band 8 UnixDay" if expected=="sgd2" else "Datum_fran"):
            raise ValueError("Unexpected/unsupported observation-date source")
        if evidence.get("source_is_real") is not True:
            raise ValueError("Source evidence not explicitly real")
        if not evidence.get("source_uri_or_filename") or not evidence.get("source_origin_description"):
            raise ValueError("Missing observable source provenance")
        if expected=="sgd2" and evidence.get("mosaic_omdrev")!=2:
            raise ValueError("SGD2 must have verified Omdrev=2")
        if expected=="slu2015" and evidence.get("index_tile_size_m")!=2500:
            raise ValueError("SLU2015 must have verified 2.5km metadata index")
        # Confirm actual spatial intersection rather than relying on filenames.
        db=dates.bounds;mb=model.bounds
        if model.crs!=dates.crs:
            from rasterio.warp import transform_bounds
            mb=transform_bounds(model.crs,dates.crs,*mb,densify_pts=21)
        x0=max(db.left,mb.left);x1=min(db.right,mb.right)
        y0=max(db.bottom,mb.bottom);y1=min(db.top,mb.top)
        if x1<=x0 or y1<=y0:raise ValueError("Dates and model do not overlap geographically")
        valid=0;bad=0;total=0;earliest=99999;latest=0
        for _,window in dates.block_windows(1):
            lo=dates.read(1,window=window,masked=True)
            hi=dates.read(2,window=window,masked=True)
            arrlo=lo.filled(0).astype("int64")
            arrhi=hi.filled(0).astype("int64")
            good=(arrlo>0)&(arrhi>=arrlo)&(arrlo>=7305)&(arrhi<=24000)
            bad+=int(np.count_nonzero(((arrlo>0)|(arrhi>0))&~good))
            total+=arrlo.size;valid+=int(good.sum())
            if good.any():
                earliest=min(earliest,int(arrlo[good].min()))
                latest=max(latest,int(arrhi[good].max()))
        if bad>0:raise ValueError(f"Invalid observation intervals in {bad} cells")
        if valid==0:raise ValueError("No verifiable observation dates")
        qa.update({"raster_date_source_tag_verified":True,
            "model_source_crs":str(model.crs),"date_source_crs":actual_date_source,
            "valid_date_cells":valid,"unavailable_date_cells":total-valid,
            "earliest_observation":str(EPOCH+dt.timedelta(days=earliest)),
            "latest_observation":str(EPOCH+dt.timedelta(days=latest)),
            "observation_interval_only":True,
            "spatial_overlap_m2":round((x1-x0)*(y1-y0),2),
            "source_origin_description":evidence["source_origin_description"],
            "date_source":evidence["date_source"],
            "limitations":"Product identity provided by explicit source evidence; source metadata and exact acquisition dates still require independent review. This is not a biomass estimate."})
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(qa,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("OBSERVATION_DATE_PROVENANCE_QA",json.dumps(qa,ensure_ascii=False))
    return qa
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-product",choices=sorted(VALID_MODELS),required=True)
    p.add_argument("--model",type=Path,required=True,help="Exact biomass/volume model product raster")
    p.add_argument("--dates",type=Path,required=True,help="Per-cell lower/upper acquisition dates, 25m 3006")
    p.add_argument("--source-evidence",type=Path,required=True,help="Source lineage manifest (no unsupported defaults)")
    p.add_argument("--output",type=Path,required=True)
    validate(p.parse_args())
if __name__=="__main__":main()
