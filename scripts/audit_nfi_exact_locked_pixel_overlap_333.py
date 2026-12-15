#!/usr/bin/env python3
"""PR333: exact GRID-CELL membership of public NFI TEMPORARY plot centers.

Recompute SAME PR327/328 locked/candidate source masks, EPSG3006/25m,
from the genuine original remote rasters, then locate original temporary
NFI plot CENTER coordinates in those pixels entirely in runner memory.
This is nominal coordinate overlap, not GNSS/field/model validation!

- Official NFI ReadMe establishes source-coordinate EPSG:3006.
- GPS NAVIGATION until 2023 used handheld Garmin, unknown meter accuracy;
  RTK GNSS 2-5cm introduced 2024: cannot apply to 2015/2018 points.
- Source NFI 7m circle is NOT a 25m square. Report nominal circle-fit
  sensitivity (radius 7m) and no GPS error-corrected match.
- Plot coordinates, dates, plot/tract identifiers and measurements NEVER
  leave runner. Summary groups <10 suppressed; no per-block plot counts.
- Neither model-training independence nor point displacement is verified.
- No Heureka stand register rows, age correction, physical biomass or V4.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from shapely.geometry import Point,shape
from shapely.ops import transform as geom_transform
from pyproj import Transformer

from audit_nfi_lulea_age_species_basal_332 import (
    ROOT, FIELDS, WINDOWS, YEARS, readme_claims, inventory_year,
    number, read_workbook, safe_count
)
from audit_locked_basal_omdrev2_324 import (
    actual_zip_tiff, masked_values, source_vrt, LOCKED
)
from audit_locked_full_city_structure_276 import (
    FOREST_MIN,KNOWN_MIN,WATER_MAX,check_coordinate_system
)
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_sis_norrbotten_raster_headers import FEEDS as SIS_FEEDS,source_url
from audit_basal_area_norrbotten_raster_headers import (
    FEEDS as G_FEEDS, FILENAMES as G_FILENAMES, official_url
)
from fetch_and_compare_biomass_native import matches_expected_crs

TARGET_CANDIDATES=932539
DOUBLE_HEIGHT=927942
REFERENCE_332="REAL_SLU_TEMP_NFI_LULEA_AGE_AND_SPECIES_BASAL_OBSERVATION_AVAILABILITY_332_NOT_HEUREKA_GROWTH"
REFERENCE_326="REAL_20KM_LOCKED_G_SCANINDEX_HGV7M_SAME_CELL_OVERLAP_326_NOT_GROWTH"


def require(condition,message):
    if not condition:raise ValueError(message)


def load(path):
    d=json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(d,dict),"Invalid source json: "+str(path))
    return d


def source_reference(pr332,pr326,pr327):
    require(pr332["status"]==REFERENCE_332
            and pr332["working_boundary_source_crs"]=="EPSG:4326"
            and pr332["working_boundary_fully_reprojected_to"]=="EPSG:3006"
            and pr332["NFI_source_fields_directly_documented_epsg"]==3006
            and pr332["Lulea_working_area_plot_rows_if_at_least10"]==241
            and not pr332["raster_to_plot_spatial_sampling_completed"]
            and not pr332["exact_932539_Heureka_candidate_overlap_measured"]
            and pr332["private_coordinate_and_tract_id_row_data_never_serialized"],
            "PR332 NFI real field source and scientific limitations changed")
    byyr={r["nominal_map_year"]:r for r in pr332["inventory_windows"]}
    require(set(byyr)=={2015,2018}
            and byyr[2015]["plot_rows_if_at_least10"]==101
            and byyr[2018]["plot_rows_if_at_least10"]==70
            and byyr[2015]["field_age_basal_G_and_SIS_same_plot_if_at_least10"]==66
            and byyr[2018]["field_age_basal_G_and_SIS_same_plot_if_at_least10"]==48
            and byyr[2015]["field_non_topcoded_age_basal_G_SIS_same_plot_if_at_least10"]==51
            and byyr[2018]["field_non_topcoded_age_basal_G_SIS_same_plot_if_at_least10"]==39,
            "Previous genuine Lulea sample date-window source counts changed")
    require(pr326["status"]==REFERENCE_326
            and pr326["analysis_crs"]=="EPSG:3006"
            and pr326["cell_size_m"]==25
            and pr326["date_coverage_percent_of_locked"]==100
            and pr326["locked_forest_cells"]==LOCKED
            and pr326["same_cell_counts"][
                "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"
            ]==TARGET_CANDIDATES,
            "Original SKS G and M3 same-cell candidate source baseline changed")
    require(pr327["status"]==
            "REAL_2018_NMD_CROWN_COVER_2010_SLU_MODELLED_AGE_SPECIES_"
            "LOCKED_HEUREKA_CANDIDATES_327_NOT_GROWTH"
            and pr327["analysis_crs"]=="EPSG:3006"
            and pr327["cell_size_m"]==25
            and pr327["candidate_cells_with_G_both_M3_HGVSGD2_ge7m"]==TARGET_CANDIDATES
            and len(pr327["by_20km_block"])==17,
            "Actual PR327 original geographic candidate block inventory changed")
    return byyr,{
        (int(z["east_block"]),int(z["north_block"])):z["candidate_cells"]
        for z in pr327["by_20km_block"]
    }


def original_nfi_points(region,official332):
    """Return original center positions in MEMORY; no raw records exported."""
    wb=read_workbook(None)
    try:
        readme_claims(wb)  # verifies source EPSG:3006 and G in m2/ha
        s=wb["2007-2025"]
        s.reset_dimensions()
        it=s.iter_rows(values_only=True)
        header=[str(x).strip() if x is not None else "" for x in next(it)]
        required=set(FIELDS+(
            "Year","Easting","Northing","Inventory_Date","TractID","PlotID",
            "MeanHeight","StandAge","SiteIndex","SISpecies","MeanDbhAll"))
        require(len(header)==47 and required.issubset(header),
                "NFI original 47-column real sample schema changed")
        ix={k:header.index(k) for k in required}
        pts=[]
        window=defaultdict(Counter)
        uniq=set()
        nationwide_valid=0
        for line in it:
            get=lambda k:line[ix[k]] if ix[k]<len(line) else None
            year=number(get("Year"))
            x=number(get("Easting"))
            y=number(get("Northing"))
            if (year is None or year!=int(year) or int(year) not in YEARS
                    or x is None or y is None):continue
            nationwide_valid+=1
            if not region.covers(Point(x,y)):continue
            plot=get("PlotID")
            tract=get("TractID")
            # Identity is only used for private duplicate detection, never saved.
            if plot is not None and tract is not None:
                key=(str(tract),str(plot),int(year))
                require(key not in uniq,
                        "Duplicated real plot/tract/year rows; cannot claim independent visits")
                uniq.add(key)
            mh=number(get("MeanHeight"))
            age=number(get("StandAge"))
            si=number(get("SiteIndex"))
            sp=number(get("SISpecies"))
            dbh=number(get("MeanDbhAll"))
            values=[number(get(k)) for k in FIELDS]
            bgood=all(z is not None and z>=0 for z in values) and sum(values)>0
            goodage=(age is not None and 0<=age<=101 and
                     mh is not None and mh>=7)
            site=(si is not None and si>0 and sp in (10,20))
            accurate_date=inventory_year(get("Inventory_Date"))==int(year)
            field_complete=bgood and goodage and site and dbh is not None and dbh>0 and accurate_date
            non_topcoded=field_complete and age!=101
            windows=[anchor for anchor,years in WINDOWS.items() if int(year) in years]
            pts.append({
                "x":x, "y":y, "year":int(year),
                "field_complete":bool(field_complete),
                "non_topcoded":bool(non_topcoded),
                "windows":windows,
            })
            for anchor in windows:
                window[anchor]["raw"]+=1
                if field_complete:window[anchor]["complete"]+=1
                if non_topcoded:window[anchor]["non_topcoded"]+=1
        require(nationwide_valid>40000,"Original nationwide plot source unexpectedly incomplete")
        require(len(pts)==official332["Lulea_working_area_plot_rows_if_at_least10"]==241,
                "Original NFI Lulea working-boundary sample changed")
        for a,z in official332["inventory_windows"]:
            pass
    finally:
        wb.close()
    byyear={q["nominal_map_year"]:q for q in official332["inventory_windows"]}
    for anchor in WINDOWS:
        require(window[anchor]["raw"]==byyear[anchor]["plot_rows_if_at_least10"]
                and window[anchor]["complete"]==
                   byyear[anchor]["field_age_basal_G_and_SIS_same_plot_if_at_least10"]
                and window[anchor]["non_topcoded"]==
                   byyear[anchor]["field_non_topcoded_age_basal_G_SIS_same_plot_if_at_least10"],
                "PR332 original real field count does not close for "+str(anchor))
    return pts,window


def index_nominal_point_in_grid(target,x,y):
    """Center-only map in verified target EPSG:3006/25m.

    circle_fits ignores GNSS and navigation errors; no assumption of
    pre-2024 GPS precision and no claim that 7m circle is 25m pixel.
    """
    t=target.transform
    require(abs(t.a-25)<1e-8 and abs(t.e+25)<1e-8
            and abs(t.b)<1e-12 and abs(t.d)<1e-12,
            "Source grid is not north-up EPSG3006 exactly 25m")
    row,col=target.index(x,y)
    if row<0 or col<0 or row>=target.height or col>=target.width:
        return None
    west=t.c+col*25
    north=t.f-row*25
    margin=min(x-west,west+25-x,north-y,y-(north-25))
    require(-1e-6 <= margin <= 12.5+1e-5,
            "Nominal NFI source point outside calculated 25m cell")
    return (row,col, margin>=7-1e-7)


def run(opt):
    pri332=load(opt.source332)
    pri326=load(opt.source326)
    pri327=load(opt.source327)
    _,expected_blocks=source_reference(pri332,pri326,pri327)
    require(len(expected_blocks)==17 and
            sum(expected_blocks.values())==TARGET_CANDIDATES,
            "Original 17 geographic 20km block control not closed")
    geo=load(ROOT/"docs/data/lulea_boundary.geojson")
    require(geo.get("crs",{}).get("properties",{}).get("name")=="EPSG:4326"
            and len(geo.get("features",[]))==1,
            "Lulea source geometry CRS / polygon count changed")
    polygon=shape(geo["features"][0]["geometry"])
    require(polygon.is_valid and not polygon.is_empty,
            "Lulea working boundary invalid")
    lulea3006=geom_transform(
        Transformer.from_crs("EPSG:4326","EPSG:3006",always_xy=True).transform,
        polygon
    )
    require(lulea3006.is_valid and not lulea3006.is_empty,
            "Full polygon transform to 3006 failed")
    pts,nfiwin=original_nfi_points(lulea3006,pri332)
    opt.workdir.mkdir(parents=True,exist_ok=True)
    total=Counter()
    perperiod=defaultdict(Counter)
    blocks=Counter()
    # Dataset plot center and circle fit outputs are ONLY count summaries.
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
      with ExitStack() as stack:
        target=stack.enter_context(rasterio.open(opt.timeline))
        native=stack.enter_context(rasterio.open(opt.nmd))
        check_coordinate_system(target,25,"Original Avvdatum timeline")
        check_coordinate_system(native,10,"Original NMD2018")
        require(target.count==4
                and target.tags().get("YEAR_ZERO")=="2003"
                and target.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)",
                "Not original real 2003-2018 harvest timeline")
        # Never warp categorical NMD codes directly. The original source
        # first produces native EPSG3006 10m binary known-forest/water bands.
        make_indicators(native,opt.workdir/"nmd_native_333.tif",target.bounds)
        indicator=stack.enter_context(
            rasterio.open(opt.workdir/"nmd_native_333.tif"))
        make_water_indicators_263(
            native,indicator,opt.workdir/"nmd_water_native_333.tif")
        watersrc=stack.enter_context(
            rasterio.open(opt.workdir/"nmd_water_native_333.tif"))
        forest=stack.enter_context(WarpedVRT(
            indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        water=stack.enter_context(WarpedVRT(
            watersrc,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        layers={}
        for name,srcsize in (
            ("biomass2015",12.5),("biomass2018",10),
            ("height2015",12.5),("height2018",10),
            ("diameter2015",12.5),("diameter2018",10),
        ):
            src=stack.enter_context(rasterio.open(getattr(opt,name)))
            check_coordinate_system(src,srcsize,name)
            require(src.count==1 and src.nodata is not None,
                    "No original NoData in structure "+name)
            layers[name]=source_vrt(stack,src,target,Resampling.average)
        age=stack.enter_context(rasterio.open(opt.age2010))
        require(matches_expected_crs(age.crs,3021)
                and age.count==1 and age.nodata is not None
                and all(abs(v-25)<.05 for v in age.res),
                "SLU2010 raster age must be native EPSG3021/25m")
        layers["age2010"]=source_vrt(stack,age,target,Resampling.nearest)
        for species,(feed,filename) in SIS_FEEDS.items():
            remote=source_url(feed,filename)
            member=actual_zip_tiff(remote)
            src=stack.enter_context(rasterio.open(
                "/vsizip//vsicurl/"+remote+"/"+member))
            require(matches_expected_crs(src.crs,3006)
                    and src.count==1 and src.nodata is not None
                    and all(abs(v-10)<.05 for v in src.res),
                    "Original native SIS source changed "+species)
            layers["sis_"+species]=source_vrt(
                stack,src,target,Resampling.nearest)
        remote_g=official_url(G_FEEDS["omdrev2"],G_FILENAMES["omdrev2"])
        gfile=actual_zip_tiff(remote_g)
        native_g=stack.enter_context(rasterio.open(
            "/vsizip//vsicurl/"+remote_g+"/"+gfile))
        require(matches_expected_crs(native_g.crs,3006)
                and native_g.count==1 and native_g.nodata is not None
                and all(abs(v-10)<.05 for v in native_g.res)
                and native_g.scales[0]==1 and native_g.offsets[0]==0,
                "Original SKS G 2018 source changed")
        layers["g"]=source_vrt(stack,native_g,target,Resampling.average)

        # No plot coordinates, IDs or field age values written to disk.
        bywindow=defaultdict(list)
        bh,bw=target.block_shapes[0]
        for p in pts:
            found=index_nominal_point_in_grid(target,p["x"],p["y"])
            if found is None:
                total["all_plot_centers_outside_grid"]+=1
                continue
            row,col,fits=found
            p["nominal_full_7m_circle_inside_single25m"] = fits
            p["rowcol"] = (row,col)
            bywindow[(row//bh,col//bw)].append(p)
            total["plot_centers_inside_analysis_grid"]+=1
        require(total["plot_centers_inside_analysis_grid"]+
                total["all_plot_centers_outside_grid"]==len(pts),
                "Plot center grid location partition unclosed")
        for (window_idx,w) in target.block_windows(1):
            inside=target.read(3,window=w)!=0
            if not inside.any() and window_idx not in bywindow:continue
            f=forest.read([1,4],window=w)
            waterfraction=water.read([1,2],window=w)
            strict=(inside&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                    &(waterfraction[0]<=WATER_MAX)
                    &(waterfraction[1]<=WATER_MAX))
            bits=target.read(1,window=w).astype("uint32")
            undated=target.read(2,window=w)!=0
            require(np.all((bits[strict]>>np.uint32(16))==0),
                    "Original registered harvest year outside 2003–2018")
            b15=masked_values(layers["biomass2015"],w)
            b18=masked_values(layers["biomass2018"],w)
            locked=(strict & (bits==0) & (~undated)
                    & np.isfinite(b15)&(b15>=0)
                    & np.isfinite(b18)&(b18>=0))
            if not locked.any() and window_idx not in bywindow:continue
            total["locked"]+=int(locked.sum())
            age2010=masked_values(layers["age2010"],w)
            ageok=np.isfinite(age2010)&(age2010>0)&(age2010<300)
            sisok=[]
            for kind in SIS_FEEDS:
                value=masked_values(layers["sis_"+kind],w)
                sisok.append(np.isfinite(value)&(value>0)&(value<100))
            require(len(sisok)==2,"Two original SIS products absent")
            bothsis=sisok[0]&sisok[1]
            h15=masked_values(layers["height2015"],w)
            h18=masked_values(layers["height2018"],w)
            d15=masked_values(layers["diameter2015"],w)
            d18=masked_values(layers["diameter2018"],w)
            m15=(locked&ageok&bothsis&np.isfinite(h15)&(h15>0)
                 &np.isfinite(d15)&(d15>0))
            m18=(locked&ageok&bothsis&np.isfinite(h18)&(h18>0)
                 &np.isfinite(d18)&(d18>0))
            g=masked_values(layers["g"],w)
            candidate=(m15&m18&np.isfinite(g)&(g>0)
                       &np.isfinite(h18)&(h18>=70.))
            bothheight=candidate&np.isfinite(h15)&(h15>=70.)
            total["candidate"]+=int(candidate.sum())
            total["both_hgv_ge7"]+=int(bothheight.sum())
            if candidate.any():
                rr,cc=np.nonzero(candidate)
                east=target.transform.c+(w.col_off+cc+.5)*25
                north=target.transform.f-(w.row_off+rr+.5)*25
                xy=np.column_stack((
                    np.floor(east/20000).astype("int16"),
                    np.floor(north/20000).astype("int16")))
                keys,counts=np.unique(xy,axis=0,return_counts=True)
                for k,ct in zip(keys,counts):
                    blocks[tuple(map(int,k))]+=int(ct)
            # Geographic sample, aligned with the EXACT original raster
            # grid. Only private plot rowcol exposed to local array index.
            for p in bywindow.get(window_idx,()):
                row,col=p["rowcol"]
                a=row-w.row_off
                b=col-w.col_off
                require(0<=a<w.height and 0<=b<w.width,
                        "Rasterio source target-window position mismatch")
                hitstrict=bool(strict[a,b])
                hitlocked=bool(locked[a,b])
                hitcandidate=bool(candidate[a,b])
                hitboth=bool(bothheight[a,b])
                require(not hitlocked or hitstrict,
                        "Locked plot center not inside true strict forest")
                require(not hitcandidate or hitlocked,
                        "True candidate plot center outside locked cohort")
                require(not hitboth or hitcandidate,
                        "Both heights without source candidate")
                flags={
                    "plot_centers_in_actual_grid":True,
                    "plot_center_strict_NMD2018_forest":hitstrict,
                    "plot_center_locked_2003_2018_forest":hitlocked,
                    "plot_center_exact_Heureka_candidate":hitcandidate,
                    "plot_center_exact_candidate_both_heights":hitboth,
                    "nominal_7m_circle_inside_one_25m_cell":
                        p["nominal_full_7m_circle_inside_single25m"],
                    "candidate_and_nominal_7m_circle_inside_one_25m_cell":
                        hitcandidate and
                        p["nominal_full_7m_circle_inside_single25m"],
                    "candidate_and_same_plot_NFI_age_speciesG_SIS_Dbh":
                        hitcandidate and p["field_complete"],
                    "candidate_and_NFI_exact_non_topcoded_age":
                        hitcandidate and p["non_topcoded"],
                    "candidate_and_NFI_exact_age_nominal_7m_circle_contained":
                        hitcandidate and p["non_topcoded"] and
                        p["nominal_full_7m_circle_inside_single25m"],
                }
                for name,val in flags.items():
                    if val:total["all_years_"+name]+=1
                    for anchor in p["windows"]:
                        if val:perperiod[anchor][name]+=1
                for anchor in p["windows"]:
                    if p["year"]==anchor:
                        perperiod[anchor]["exact_inventory_year"]+=1
                        if hitcandidate:
                            perperiod[anchor]["candidate_exact_inventory_year"]+=1
                            if p["non_topcoded"]:
                                perperiod[anchor]["candidate_exact_year_non_topcoded"]+=1

    require(total["locked"]==LOCKED
            and total["candidate"]==TARGET_CANDIDATES
            and total["both_hgv_ge7"]==DOUBLE_HEIGHT,
            "Original real locked 1286044 / candidate 932539 / bothheight 927942 cohort changed")
    require(set(blocks).issubset(expected_blocks)
            and all(blocks[k]==expected_blocks[k] for k in expected_blocks)
            and len(expected_blocks)==17
            and sum(int(v==0) for v in expected_blocks.values())==2,
            "Original all 17 geographic 20km candidate blocks changed")
    require(total["all_years_plot_centers_in_actual_grid"]==
            total["plot_centers_inside_analysis_grid"],
            "Original plot center raster-window coverage mismatch")

    # Exact output includes only aggregate, suppression on small categories.
    # No coordinates, raster cell ids, source year for any individual point.
    result_windows=[]
    for anchor in WINDOWS:
        c=perperiod[anchor]
        require(c["plot_centers_in_actual_grid"]<=nfiwin[anchor]["raw"],
                "Original full field plot count exceeded in raster sample")
        require(c["plot_center_exact_Heureka_candidate"]<=
                c["plot_center_locked_2003_2018_forest"]<=
                c["plot_centers_in_actual_grid"],
                "NFI real plot candidate partition not closed")
        require(c["candidate_and_NFI_exact_non_topcoded_age"]<=
                c["candidate_and_same_plot_NFI_age_speciesG_SIS_Dbh"]<=
                c["plot_center_exact_Heureka_candidate"],
                "Field reference variables not nested on same center")
        result_windows.append({
            "map_anchor_year":anchor,
            "NFI_field_years":list(WINDOWS[anchor]),
            "NFI_working_area_rows":nfiwin[anchor]["raw"],
            "NFI_same_plot_age_speciesG_SIS_Dbh":nfiwin[anchor]["complete"],
            "NFI_same_plot_non_topcoded_age_and_speciesG":
                nfiwin[anchor]["non_topcoded"],
            "plot_centers_within_exact_25m_grid_if_at_least10":
                safe_count(c["plot_centers_in_actual_grid"]),
            "plot_centers_strict_NMD_forest_if_at_least10":
                safe_count(c["plot_center_strict_NMD2018_forest"]),
            "plot_centers_locked_forest_if_at_least10":
                safe_count(c["plot_center_locked_2003_2018_forest"]),
            "plot_centers_on_exact_932539_candidate_mask_if_at_least10":
                safe_count(c["plot_center_exact_Heureka_candidate"]),
            "plot_centers_on_candidate_with_all_field_Heureka_inputs_if_at_least10":
                safe_count(c["candidate_and_same_plot_NFI_age_speciesG_SIS_Dbh"]),
            "plot_centers_on_candidate_with_non_topcoded_NFI_age_if_at_least10":
                safe_count(c["candidate_and_NFI_exact_non_topcoded_age"]),
            "nominal_NFI_7m_circle_fits_single_25m_grid_cell_if_at_least10":
                safe_count(c["nominal_7m_circle_inside_one_25m_cell"]),
            "candidate_and_non_topcoded_age_and_nominal_circle_fits_cell_if_at_least10":
                safe_count(c["candidate_and_NFI_exact_age_nominal_7m_circle_contained"]),
            "candidate_centers_with_exact_inventory_year_if_at_least10":
                safe_count(c["candidate_exact_inventory_year"]),
            "overlap_years_shared_between_2015_2018_windows":[2016,2017],
            "never_equate_nominal_cell_overlap_with_proven_exact_GNSS_plot_location":True
        })
    output={
        "status":"REAL_NFI_TEMP_PLOT_NOMINAL_EXACT_25M_HEUREKA_MASK_OVERLAP_333_NOT_FIELD_VALIDATION",
        "original_NFI_332_reference_status":REFERENCE_332,
        "original_source_SKS_M3_326_reference_status":REFERENCE_326,
        "original_plot_coordinate_crs":"EPSG:3006",
        "working_boundary_native_crs":"EPSG:4326",
        "working_boundary_full_geometry_reprojected_to":"EPSG:3006",
        "original_NMD_source_crs":"EPSG:3006","original_NMD_pixel_m":10,
        "original_SLU2010_age_source_crs":"EPSG:3021",
        "original_SLU2015_structure_source_crs":"EPSG:3006",
        "original_SKS_omdrev2_G_source_crs":"EPSG:3006",
        "whole_source_raster_grids_resampled_to_actual_EPSG3006_25m":True,
        "NMD_native_categorical_codes_to_indicators_before_resampling":True,
        "real_locked_full_population_cells":LOCKED,
        "real_Heureka_candidate_cells":TARGET_CANDIDATES,
        "real_both_2015_2018_height_ge7m_candidate_cells":DOUBLE_HEIGHT,
        "all_17_real_20km_candidate_blocks_closed_including_2_zero":True,
        "original_NFI_Lulea_working_area_plot_rows":len(pts),
        "plot_centers_within_analysis_grid_if_at_least10":
            safe_count(total["plot_centers_inside_analysis_grid"]),
        "full_plot_center_nominal_7m_circle_fits_25m_grid_cell_if_at_least10":
            safe_count(total["all_years_nominal_7m_circle_inside_one_25m_cell"]),
        "inventory_windows":result_windows,
        "minimum_public_plot_count":10,
        "no_NFI_plot_ids_tract_ids_coordinates_dates_or_field_values_persisted":True,
        "GPS_before2024_Garmin_navigation_to_theoretical_plot_not_centimeter_accuracy":True,
        "2024plus_RTK_navigation_2_5cm_not_applicable_to_2015_2018":True,
        "actual_pre2024_ground_position_accuracy_2015_2018_not_proven":True,
        "2015_2018_plot_to_pixel_accuracy_not_independently_validated":True,
        "original_source_NFI_is_selection_for_remote_sensing_not_design_based_Lulea_total":True,
        "NFI_plot_radius_7m_vs_raster_pixel_25m_are_different_spatial_support":True,
        "7m_circle_nominal_single_cell_fit_ignores_GNSS_position_error":True,
        "NFI_temporary_plot_training_independence_from_SLU_kNN_maps_proven":False,
        "G_SKS_omdrev2_and_NFI_plot_basal_share_are_not_same_year_observations_proven":True,
        "count_overlap_does_not_authorize_species_G_bias_or_age_model_error_estimation":True,
        "independent_field_validation_completed":False,
        "any_Heureka_stand_register_rows_generated":False,
        "annual_volume_growth_estimated":False,
        "new_biomass_V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"Only nominated plot-to-25m-cell membership counts have been proven under published SWEREF99 TM coordinate interpretation; original 932539 candidate mask exactly reproduced. Because pre2024 plot position precision, plot-to-pixel spatial support and training data overlap remain unverified, do NOT call counts independent field validation or tune historical growth. Ask SLU producer about 2015/2018 Garmin GNSS position uncertainty and plot overlap with map training."
    }
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                          encoding="utf-8")
    print("PR333_REAL_SOURCE_NOMINAL_OVERLAP",json.dumps({
        "working_boundary_nfi":len(pts),
        "locked_cells":total["locked"],"candidate_cells":total["candidate"],
        "nominal_period_counts":result_windows,
        "positional_accuracy_field_validation":False,
        "V4":False
    },ensure_ascii=False))
    print("PASS_REAL_NFI_NOMINAL_25M_LOCKED_CANDIDATE_CLOSURE_333_NO_V4")


def synthetic_tests():
    from rasterio.transform import from_origin
    from types import SimpleNamespace
    t=SimpleNamespace(
        transform=from_origin(1000,2000,25,25),
        width=10,height=10,index=lambda x,y:(math.floor((2000-y)/25),math.floor((x-1000)/25))
    )
    assert index_nominal_point_in_grid(t,1012.5,1987.5)==(0,0,True)
    assert index_nominal_point_in_grid(t,1002,1998)==(0,0,False)
    assert index_nominal_point_in_grid(t,999,1998) is None
    assert index_nominal_point_in_grid(t,1260,1998) is None
    print("PASS_SYNTHETIC_333_NOMINAL_7M_CIRCLE_AND_25M_GRID")


if __name__=="__main__":
    synthetic_tests()
    p=argparse.ArgumentParser()
    for name in (
        "timeline","nmd","biomass2015","biomass2018",
        "height2015","height2018","diameter2015","diameter2018",
        "age2010","source332","source326","source327","workdir","output",
    ):
        p.add_argument("--"+name.replace("_","-"),type=Path,required=True)
    run(p.parse_args())
