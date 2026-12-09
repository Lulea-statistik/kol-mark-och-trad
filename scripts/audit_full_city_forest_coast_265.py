#!/usr/bin/env python3
"""PR265: full grid NMD2018 strict forest + coast coverage, without 2025 age gate.

Geographic feasibility ONLY, not a population-wide biomass model.
Original 10m NMD indicators made before 25m reproject/area averages.
GSHHG shoreline distance approximated using a 100m marine-line distance grid;
the output discloses this approximate scale (not exact 25m shortest distances).
"""
from collections import Counter,defaultdict
import argparse,contextlib,json,math,tempfile
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.features import rasterize
from affine import Affine
from scipy.ndimage import distance_transform_edt
from shapely.geometry import box
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_real_marine_distance_261 import MarineCoast261

COAST_LABELS=("0-1km","1-3km","3-10km","10-25km","25km+")
GRID_DISTANCE_M=100
DISTANCE_PAD_M=60000
FOREST_MIN=.99
KNOWN_MIN=.99
WATER_MAX=.001

def marine_distances(coast,actual_bounds):
    xmin,ymin,xmax,ymax=actual_bounds
    x0=math.floor((xmin-DISTANCE_PAD_M)/GRID_DISTANCE_M)*GRID_DISTANCE_M
    y0=math.floor((ymin-DISTANCE_PAD_M)/GRID_DISTANCE_M)*GRID_DISTANCE_M
    xx=math.ceil((xmax+DISTANCE_PAD_M-x0)/GRID_DISTANCE_M)
    yy=math.ceil((ymax+DISTANCE_PAD_M-y0)/GRID_DISTANCE_M)
    if xx*yy>50000000:raise ValueError("Distance grid unexpectedly huge")
    affine=Affine(GRID_DISTANCE_M,0,x0,0,-GRID_DISTANCE_M,y0+yy*GRID_DISTANCE_M)
    shapes=((line,1) for line in coast.coast if line.intersects(box(x0,y0,x0+xx*GRID_DISTANCE_M,y0+yy*GRID_DISTANCE_M)))
    shoreline=rasterize(shapes,out_shape=(yy,xx),transform=affine,fill=0,dtype="uint8",all_touched=True)
    if not np.any(shoreline):raise ValueError("No shoreline rasterized in padded grid")
    dist=distance_transform_edt(shoreline==0)*GRID_DISTANCE_M
    return affine,dist

def zone_for_grid(affine,dist,transform,window,selected):
    rr,cc=np.nonzero(selected)
    e=transform.c+(window.col_off+cc+.5)*25
    n=transform.f-(window.row_off+rr+.5)*25
    j=np.floor((e-affine.c)/GRID_DISTANCE_M).astype(int)
    i=np.floor((affine.f-n)/GRID_DISTANCE_M).astype(int)
    if np.any(i<0) or np.any(j<0) or np.any(i>=dist.shape[0]) or np.any(j>=dist.shape[1]):
        raise ValueError("Marine distance grid does not cover selected target pixels")
    d=dist[i,j]
    if np.any(~np.isfinite(d)):raise ValueError("Nonfinite marine distance")
    zones=np.searchsorted([1000,3000,10000,25000],d,side="right")
    return rr,cc,e,n,zones

def check_coordinate_system(src,size,label):
    if not matches_expected_crs(src.crs,3006) or any(abs(float(v)-size)>0.01 for v in src.res):
        raise ValueError(f"{label} must use verified EPSG:3006 {size}m raster grid")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--timeline",type=Path,required=True)
    parser.add_argument("--nmd",type=Path,required=True)
    parser.add_argument("--post2018-events",type=Path,required=True)
    parser.add_argument("--marine-coast",type=Path,required=True)
    parser.add_argument("--workdir",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    a.workdir.mkdir(parents=True,exist_ok=True)
    counts=Counter()
    north=defaultdict(Counter)
    blocks=defaultdict(Counter)
    coast=MarineCoast261(a.marine_coast)
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        recent=st.enter_context(rasterio.open(a.post2018_events))
        check_coordinate_system(target,25,"2003-2018 timeline")
        check_coordinate_system(native,10,"NMD2018 native")
        check_coordinate_system(recent,25,"2019-2025 recorded harvest")
        if target.count<3 or recent.count<1:raise ValueError("Expected registered harvest rasters missing bands")
        if (target.width,target.height,target.transform)!=(recent.width,recent.height,recent.transform):
            raise ValueError("Post2018 dated harvest raster grid mismatched")
        make_indicators(native,a.workdir/"nmd_native_265.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_265.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"nmd_water_native_265.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"nmd_water_native_265.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        shoreline_affine,shoreline_dist=marine_distances(coast,target.bounds)
        for _,window in target.block_windows(1):
            in_city=target.read(3,window=window)!=0
            counts["in_city_grid_cells"]+=int(in_city.sum())
            if not in_city.any():continue
            fractions=forest.read([1,4],window=window)
            waterfr=water.read([1,2],window=window)
            eligible=in_city&(fractions[0]>=FOREST_MIN)&(fractions[1]>=KNOWN_MIN)&(waterfr[0]<=WATER_MAX)&(waterfr[1]<=WATER_MAX)
            counts["strict_NMD2018_forest_cells"]+=int(eligible.sum())
            counts["strict_NMD2018_forest_ha"]+=int(eligible.sum())*.0625
            if not eligible.any():continue
            old=target.read(1,window=window)
            new=recent.read(1,window=window)
            # Note: newer flags may be bit-coded events, so !=0 means registered event.
            undated=target.read(2,window=window)
            no_registered=eligible&(old==0)&(new==0)&(undated==0)
            counts["strict_forest_without_registered_2003_2025_events"]+=int(no_registered.sum())
            rr,cc,e,n,zones=zone_for_grid(shoreline_affine,shoreline_dist,target.transform,window,eligible)
            no_events=no_registered[rr,cc]
            northband=np.floor(n/20000).astype(int)
            eastband=np.floor(e/20000).astype(int)
            for zone in range(5):
                m=zones==zone
                if not np.any(m):continue
                label=COAST_LABELS[zone]
                counts[label+"_strict_cells"]+=int(m.sum())
                counts[label+"_strict_no_events"]+=int(np.sum(m&no_events))
                for northkey in (0,1):
                    q=m&((n>=7300000)==bool(northkey))
                    north[(label,"north" if northkey else "south")]["strict_cells"]+=int(q.sum())
                    north[(label,"north" if northkey else "south")]["no_recorded_events"]+=int(np.sum(q&no_events))
                for en in np.unique(np.column_stack((eastband[m],northband[m])),axis=0):
                    q=m&(eastband==en[0])&(northband==en[1])
                    key=(int(en[0]),int(en[1]),label)
                    blocks[key]["strict_cells"]+=int(q.sum())
                    blocks[key]["no_recorded_events"]+=int(np.sum(q&no_events))
    sum_zones=sum(counts[label+"_strict_cells"] for label in COAST_LABELS)
    if sum_zones!=counts["strict_NMD2018_forest_cells"]:raise ValueError("Full forest zone partition mismatch")
    if sum(v["strict_cells"] for v in north.values())!=sum_zones:raise ValueError("North-south zone closure failed")
    if sum(v["strict_cells"] for v in blocks.values())!=sum_zones:raise ValueError("Geographic block zone closure failed")
    data={
      "status":"REAL_FULL_25M_LULEA_GRID_STRICT_NMD_FOREST_COVERAGE_NOT_GROWTH",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "nmd_original_crs":"EPSG:3006","nmd_original_cell_m":10,
      "all_target_windows_processed_without_stride":True,
      "no_2025_age_or_2025_biomass_selection":True,
      "marine_coast_source":"GSHHG 2.3.7 high L1 (marine only)",
      "coast_distance_method":"Euclidean marine L1 shoreline rasterized on 100m grid and EDT; approximate coast zone near thresholds",
      "marine_distance_grid_m":GRID_DISTANCE_M,
      "distance_calculation_full_projected_terrain":"EPSG:3006",
      "coast_distance_not_exact":True,
      "strict_land_is_legal_surveyed_land":False,
      "municipal_target_grid_boundary_legally_certified":False,
      "unknown_date_harvest_flags_excluded_from_no_registered_counts":True,
      "strict_NMD_forest_ha":counts["strict_NMD2018_forest_ha"],
      "in_city_grid_cells":counts["in_city_grid_cells"],
      "strict_NMD2018_forest_cells":counts["strict_NMD2018_forest_cells"],
      "strict_forest_no_registered_2003_2025_events":counts["strict_forest_without_registered_2003_2025_events"],
      "zones":[{"zone":k,"strict_forest_cells":counts[k+"_strict_cells"],
                "strict_forest_ha":counts[k+"_strict_cells"]*.0625,
                "strict_no_registered_events":counts[k+"_strict_no_events"]} for k in COAST_LABELS],
      "north_south":[{"zone":key[0],"half":key[1],**v} for key,v in sorted(north.items())],
      "geographic_20km_blocks":[{"east_block":key[0],"north_block":key[1],"zone":key[2],**v}
                                for key,v in sorted(blocks.items())],
      "all_25km_plus_zone_sample_possible":counts["25km+_strict_cells"]>0,
      "north_2025_model_age_not_required":True,
      "no_registered_harvest_does_not_prove_undisturbed":True,
      "forest_2018_not_proof_of_forest_in_2003_2015_2025":True,
      "source_biomass_growth_estimated":False,
      "source_biomass_product_coverage_not_tested":True,
      "municipal_statistical_inference_not_approved":True,
      "physical_v2_approved":False
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_FULL_CITY_GRID_STRICT_FOREST_265",sum_zones,"25km+",counts["25km+_strict_cells"])

if __name__=="__main__":main()
