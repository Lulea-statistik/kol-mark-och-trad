"""Native NMD2018 water classes (61 inland water, 62 sea), true 10m->25m fractions.

Source and pre-existing clipped NMD indicator MUST share same EPSG:3006 10m
grid. Classify BEFORE area-average reprojection to the actual pilot grid.
"""
from pathlib import Path
import numpy as np
import rasterio
from rasterio.windows import Window
from fetch_and_compare_biomass_native import matches_expected_crs

def make_water_indicators_263(source,reference,output):
    if not matches_expected_crs(source.crs,3006) or any(abs(float(v)-10.0)>1e-8 for v in source.res):
        raise ValueError("Original source NMD 10m EPSG:3006 required")
    if not matches_expected_crs(reference.crs,3006) or any(abs(float(v)-10.0)>1e-8 for v in reference.res):
        raise ValueError("Native reference indicator must match NMD resolution and CRS")
    col,row=~source.transform*(reference.transform.c,reference.transform.f)
    col=int(round(col));row=int(round(row))
    if any(abs(float(a)-float(b))>0.001 for a,b in zip(source.transform*(col,row),(reference.transform.c,reference.transform.f))):
        raise ValueError("Original NMD subgrid not exact")
    if col<0 or row<0 or col+reference.width>source.width or row+reference.height>source.height:
        raise ValueError("Native NMD water crop goes outside source raster")
    if any(abs(float(a)-float(b))>1e-8 for a,b in zip((source.transform.a,source.transform.e),(reference.transform.a,reference.transform.e))):
        raise ValueError("Original source and native reference pixel orientation/scale mismatch")
    profile=reference.profile.copy()
    profile.update(count=2,dtype="uint8",nodata=None)
    Path(output).parent.mkdir(parents=True,exist_ok=True)
    with rasterio.open(output,"w",**profile) as dst:
        for _,w in reference.block_windows(1):
            srcwindow=Window(col+int(w.col_off),row+int(w.row_off),int(w.width),int(w.height))
            values=source.read(1,window=srcwindow,masked=True)
            valid=~np.ma.getmaskarray(values)
            raw=np.asarray(values.filled(0))
            dst.write((valid&(raw==62)).astype("uint8"),1,window=w)
            dst.write((valid&(raw==61)).astype("uint8"),2,window=w)
        dst.update_tags(SOURCE="NMD2018 native 10m true class masks",
                        BAND_1="sea_62",BAND_2="lake_river_61",
                        CLASSES_BEFORE_REPROJECTION="TRUE",NATIVE_CRS="EPSG:3006")
