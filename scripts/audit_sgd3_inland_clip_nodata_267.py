#!/usr/bin/env python3
"""PR267: diagnose whether SGD3 absence is outside archived clip footprint or NoData.

Full municipality EPSG:3006 25m NMD-2018 forest grid, same exact mask and
approximate GSHHG coastal zone assignment as published PR265/PR266. Does not
pretend to verify remote original TIFF pixels or 2025 acquisition year.
"""
import argparse,contextlib,hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.transform import array_bounds
from rasterio.warp import transform_bounds
from audit_full_city_forest_coast_265 import (marine_distances,zone_for_grid,check_coordinate_system,
    COAST_LABELS,FOREST_MIN,KNOWN_MIN,WATER_MAX)
from audit_real_marine_distance_261 import MarineCoast261
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from fetch_and_compare_biomass_native import matches_expected_crs

def class_counts(z,inside,good25,good15,valid18):
    """Count spatial class irrespective of presence in 2025 product."""
    if not (len(z)==len(inside)==len(good25)==len(good15)==len(valid18)):
        raise ValueError("Source coverage group is not length-aligned")
    c=Counter()
    c["strict"]+=len(z)
    c["inside_clip_envelope"]+=int(np.sum(inside))
    c["outside_clip_envelope"]+=int(np.sum(~inside))
    c["sgd3_valid"]+=int(np.sum(good25))
    c["sgd3_nodata_inside_envelope"]+=int(np.sum(inside&~good25))
    c["sgd3_valid_outside_envelope"]+=int(np.sum(~inside&good25))
    c["slu2015_valid"]+=int(np.sum(good15))
    c["sgd2_valid"]+=int(np.sum(valid18))
    c["slu2015_valid_sgd3_missing"]+=int(np.sum(good15&~good25))
    c["slu2015_missing_sgd3_missing"]+=int(np.sum(~good15&~good25))
    c["sgd3_nodata_with_SGD2_valid"]+=int(np.sum(~good25&valid18))
    return c

def validate_counts(c):
    if c["inside_clip_envelope"]+c["outside_clip_envelope"]!=c["strict"]:
        raise ValueError("Envelope partition mismatch")
    if c["sgd3_valid"]+c["sgd3_nodata_inside_envelope"]+c["outside_clip_envelope"]-c["sgd3_valid_outside_envelope"]!=c["strict"]:
        raise ValueError("SGD3 clip geographic missingness partition mismatch")
    if c["sgd3_valid_outside_envelope"]:
        raise ValueError("Unexpected SGD3 valid pixels outside source clip envelope")
    if c["sgd3_valid"]+c["slu2015_valid_sgd3_missing"]+c["slu2015_missing_sgd3_missing"]<c["strict"]:
        # This is not a true partition because 'valid_sgd3' already covers all
        # and two missing categories exactly partition missing cells.
        raise ValueError("Product cross-coverage impossible")

def main():
    parser=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018","biomass2025",
                "provenance2025","marine-coast","prior265","prior266","workdir","output"):
        parser.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    a=parser.parse_args()
    prior265=json.loads(a.prior265.read_text(encoding="utf-8"))
    prior266=json.loads(a.prior266.read_text(encoding="utf-8"))
    origin=json.loads(a.provenance2025.read_text(encoding="utf-8"))
    if prior265.get("status")!="REAL_FULL_25M_LULEA_GRID_STRICT_NMD_FOREST_COVERAGE_NOT_GROWTH":
        raise ValueError("PR265 original forest population missing")
    if prior266.get("status")!="REAL_FULL_CITY_2015_2018_2025_BIOMASS_PRODUCT_COVERAGE_NOT_GROWTH":
        raise ValueError("PR266 original product coverage missing")
    if not origin.get("clip_is_from_official_omdrev3_zip_not_mixed_mosaic"):
        raise ValueError("SGD3 provenance not original official Omdrev3 ZIP")
    if origin.get("pixel_acquisition_year_verified") is not False:
        raise ValueError("Unexpected claim about exact 2025 acquisition time")
    a.workdir.mkdir(parents=True,exist_ok=True)
    all_c=Counter();zones=defaultdict(Counter);hemis=defaultdict(Counter);blocks=defaultdict(Counter)
    coast=MarineCoast261(a.marine_coast)
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(target,25,"2003-2018 actual municipality mask")
        check_coordinate_system(native,10,"NMD2018 native")
        make_indicators(native,a.workdir/"nmd_native_267.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_267.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"nmd_water_native_267.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"nmd_water_native_267.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        products={}
        orig2025=None
        for year,path,native_size in (("2015",a.biomass2015,12.5),
                                       ("2018",a.biomass2018,10),
                                       ("2025",a.biomass2025,10)):
            src=st.enter_context(rasterio.open(path))
            check_coordinate_system(src,native_size,year+" biomass original")
            if src.nodata is None or src.count!=1:raise ValueError("Product nodata/band missing")
            if src.scales[0]!=1 or src.offsets[0]!=0:raise ValueError("Product has unexpected scale")
            if year=="2025":
                orig2025=src
                if origin.get("asset_filename")!=path.name:
                    raise ValueError("Provenance original asset filename differs")
                if origin.get("clip_dimensions")!=[src.width,src.height]:
                    raise ValueError("Provenance original clip dimensions differ")
                # The native source nodata and the clipped raster nodata can differ.
                # The archive normalizes the clip nodata to -9999.
                original_bounds=tuple(float(x) for x in src.bounds)
                original_transform=[float(src.transform.a),float(src.transform.b),
                                    float(src.transform.c),float(src.transform.d),
                                    float(src.transform.e),float(src.transform.f)]
            products[year]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,nodata=-9999,
                resampling=Resampling.average,dtype="float32"))
        coastline_affine,coastgrid=marine_distances(coast,target.bounds)
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not np.any(area):continue
            fractions=forest.read([1,4],window=window)
            waterfr=water.read([1,2],window=window)
            strict=(area&(fractions[0]>=FOREST_MIN)&(fractions[1]>=KNOWN_MIN)
                &(waterfr[0]<=WATER_MAX)&(waterfr[1]<=WATER_MAX))
            if not strict.any():continue
            rr,cc,e,n,classes=zone_for_grid(coastline_affine,coastgrid,target.transform,window,strict)
            # Original source native envelope, NOT a bounding box obtained by merely
            # projecting corners, since both target and original are verified EPSG:3006.
            # WarpedVRT area averaging can use partial source coverage even when
            # a 25m cell CENTRE lies just outside the original clip envelope.
            # Use positive-area pixel-footprint intersection instead.
            inside=(e+12.5>original_bounds[0])&(e-12.5<original_bounds[2])&(
                    n+12.5>original_bounds[1])&(n-12.5<original_bounds[3])
            values={year:np.ma.asarray(view.read(1,window=window,masked=True),dtype="float64").filled(np.nan)[rr,cc]
                    for year,view in products.items()}
            valid={year:np.isfinite(v)&(v>=0) for year,v in values.items()}
            def accumulate(bucket,m):
                if not np.any(m):return
                group=class_counts(classes[m],inside[m],valid["2025"][m],
                       valid["2015"][m],valid["2018"][m])
                bucket.update(group)
            accumulate(all_c,np.ones(len(rr),dtype=bool))
            east=np.floor(e/20000).astype(int);north=np.floor(n/20000).astype(int)
            for i,label in enumerate(COAST_LABELS):
                m=classes==i
                if not np.any(m):continue
                accumulate(zones[label],m)
                for is_north in (False,True):
                    q=m&((n>=7300000)==is_north)
                    accumulate(hemis[(label,"north" if is_north else "south")],q)
                for x,y in np.unique(np.column_stack((east[m],north[m])),axis=0):
                    q=m&(east==x)&(north==y)
                    accumulate(blocks[(int(x),int(y),label)],q)
    validate_counts(all_c)
    if all_c["strict"]!=prior265["strict_NMD2018_forest_cells"]:
        raise ValueError("PR265 full forest mask count changed")
    if all_c["sgd3_valid"]!=prior266["all_city"]["individual_product_valid_counts"]["2025"]:
        raise ValueError("SGD3 coverage count no longer matches PR266")
    if all_c["slu2015_valid"]!=prior266["all_city"]["individual_product_valid_counts"]["2015"]:
        raise ValueError("SLU2015 coverage count no longer matches PR266")
    if all_c["sgd2_valid"]!=prior266["all_city"]["individual_product_valid_counts"]["2018"]:
        raise ValueError("SGD2 coverage count no longer matches PR266")
    def as_dict(bucket):
        validate_counts(bucket)
        return {key:int(value) for key,value in sorted(bucket.items())}
    zz={z["zone"]:z for z in prior266["zones"]}
    for z in COAST_LABELS:
        if zones[z]["strict"]!=zz[z]["strict_forest_cells"] or zones[z]["sgd3_valid"]!=zz[z]["individual_product_valid_counts"]["2025"]:
            raise ValueError("Per-zone source coverage differs from PR266 "+z)
    if sum(c["strict"] for c in zones.values())!=all_c["strict"] or sum(c["strict"] for c in blocks.values())!=all_c["strict"]:
        raise ValueError("Full-grid zone or block partition mismatch")
    result={
      "status":"REAL_SGD3_OFFICIAL_ARCHIVED_CLIP_ENVELOPE_VS_NODATA_DIAGNOSTIC_NOT_SOURCE_ABSENCE_PROOF",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "official_2025_product_archive":"biomass-sgd3-omdrev3-lulea-v1",
      "official_zip_original_member":origin.get("archive_member"),
      "official_zip_source_ATOM":origin.get("source_atom"),
      "official_archive_zip_url":origin.get("archive_url"),
      "SGD3_archived_clip_native_crs":"EPSG:3006",
      "SGD3_archived_clip_bounds_epsg3006":list(original_bounds),
      "SGD3_archived_clip_transform":original_transform,
      "SGD3_archived_clip_dimensions":origin["clip_dimensions"],
      "SGD3_clip_valid_pixel_count_original_10m":origin.get("valid_pixels"),
      "SGD3_original_native_source_nodata":origin.get("source_nodata"),
      "SGD3_archived_clip_nodata":float(orig2025.nodata),
      "SGD3_clip_provenance_asset_sha256":origin.get("asset_sha256"),
      "SGD3_acquisition_year_verified":False,
      "class_method":"Area-averaged original NMD2018 10m forest/sea/lakes to 25m; archived clip envelope intersected with full 25m cell FOOTPRINTS, not just centers; products WarpedVRT fully reprojected to 25m",
      "all_target_windows_no_stride":True,
      "strict_NMD2018_forest_population_exact_265":True,
      "all_three_product_coverage_exact_266":True,
      "total":as_dict(all_c),
      "zones":[{"zone":k,**as_dict(zones[k])} for k in COAST_LABELS],
      "north_south":[{"zone":k[0],"half":k[1],**as_dict(v)} for k,v in sorted(hemis.items())],
      "geographic_20km_blocks":[{"east_block":k[0],"north_block":k[1],"zone":k[2],**as_dict(v)}
                                for k,v in sorted(blocks.items())],
      "outside_clip_envelope_cannot_be_missing_within_archived_clip":True,
      "inside_clip_envelope_nodata_cause_not_verified_without_original_source":True,
      "archive_clipped_to_2018_study_boundary_not_source_natural_data_footprint":True,
      "original_Norrbotten_TIFF_pixel_by_pixel_test_completed":False,
      "published_SGD3_nodata_is_not_evidence_of_zero_biomass":True,
      "spatial_coverage_is_not_biological_growth":True,
      "physical_v2_approved":False,
      "decision":"CHECK_NATIVE_OFFICIAL_ZIP_PIXELS_IN_MISSING_INLAND_AREAS_BEFORE_ASSERTING_SOURCE_COVERAGE"
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_SGD3_CLIP_ENVELOPE_NODATA_267",
          result["total"]["sgd3_valid"],result["total"]["sgd3_nodata_inside_envelope"])

def synthetic_test_267():
    import ast,inspect
    # py_compile cannot detect when an escaped newline swallows an assignment into a comment.
    source=ast.parse(inspect.getsource(main))
    assignments=[node for node in ast.walk(source)
                 if isinstance(node,ast.Assign)
                 for target in node.targets
                 if isinstance(target,ast.Name) and target.id=="original_bounds"]
    assert len(assignments)==1,"Real archived SGD3 bounds initialization must be executable"
    inside=np.array([True,True,False,False])
    good25=np.array([True,False,False,False])
    good15=np.array([True,True,False,True])
    valid18=np.ones(4,dtype=bool)
    c=class_counts(np.zeros(4,dtype=int),inside,good25,good15,valid18)
    validate_counts(c)
    assert c["strict"]==4 and c["inside_clip_envelope"]==2
    assert c["sgd3_nodata_inside_envelope"]==1
    assert c["outside_clip_envelope"]==2
    assert c["sgd3_valid"]==1 and c["slu2015_valid_sgd3_missing"]==2
    print("PASS_SYNTHETIC_267_ENVELOPE_VS_NODATA")

if __name__=="__main__":
    synthetic_test_267()
    main()
