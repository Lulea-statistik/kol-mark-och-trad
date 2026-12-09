#!/usr/bin/env python3
"""Same-cell 2015 pine/spruce and 2015/2018 biomass diagnostic.

Use original SLU 2015 species volume and *both* real anchored biomass
products on exact 25m EPSG:3006 harvest timeline, with NMD2018 forest
classification made in native 10m CRS before area reprojection.

Strictly diagnostic. No 2010 biomass/species/age model input, historical
growth, fitted physical carbon mass or version-v2 scenario claimed.
"""
from __future__ import annotations
from audit_basal_incremental_218 import Moments as BasalIncrementalMoments, update as update_basal_incremental, report as report_basal_incremental
from audit_biomass_variable_screen_219 import screen as screen_biomass_variables_219
from audit_balanced_spatial_blocks_221 import GeographicBlocks as BalancedGeographicBlocks221, analyze as analyze_balanced_blocks_221
from audit_historical_common_pixels_225 import CountOverlap as HistoricalPixelCoverage225
from audit_slu_method_generation_234 import GenerationRanks234
from audit_cellwise_noharvest_backcast_235 import FixedNoHarvest235
from audit_fixed_joint_growth_sources_237 import FixedJoint237
from audit_age2025_on_fixed_growth_cohort_238 import Age2025Support238
from audit_post2018_harvest_age_239 import Post2018Age239
from audit_sgd3_same_cohort_244 import SGD3Overlap244
from audit_sgd3_harvest_age_strata_245 import Decompose245
from audit_sgd3_2025_scan_harvest_timing_246 import ScanEvent246
from audit_sgd3_nonharvest_age_sis_blocks_247 import Strata247
from audit_biomass_model_decision_248 import Decision248
from audit_real_marine_distance_261 import MarineCoast261
from audit_coastal_common_support_262 import AdjustedCoast262
from audit_nmd_land_north_south_263 import LandNorthSouth263
from audit_north_south_block_robustness_264 import NorthSouth264
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_real_age2010_on_248_cohort_254 import HistoricalAge254
from audit_paired_age2010_2025_255 import PairedAge255
from audit_age2000_2005_2010_consistency_256 import HistoricalTripleAge256
from audit_age2005_midpoint_257 import MidAge257
from audit_biomass2010_missingness_226 import Missing2010 as MissingBiomass2010Audit226
from audit_postharvest_biomass_model_products_227 import PostHarvestProduct as PostHarvestBiomass227
import argparse,collections,contextlib,json,math,zipfile
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from fetch_and_compare_biomass_native import matches_expected_crs
from pilot_independent_2015_species_share_188 import volume_share_masks
from pilot_sis_2015_species_volume_pairs import BASE,VOLUMES
from audit_basal_area_norrbotten_raster_headers import FEEDS as BASAL_FEEDS,FILENAMES as BASAL_FILENAMES,official_url as basal_official_url
from audit_sis_norrbotten_raster_headers import FEEDS,source_url
from audit_sis_norrbotten_zip_structure import HTTPRangeFile

START=2003
EARLY=int(sum(1<<(y-START) for y in range(2011,2016)))
LATE=int(sum(1<<(y-START) for y in range(2016,2019)))
ALL=int(sum(1<<(y-START) for y in range(2003,2019)))
HARVEST_CLASSES=("no_registered_2011_2018",
   "registered_2011_2015_only","registered_2016_2018_only",
   "registered_both_2011_2015_and_2016_2018")

def harvest_class(flags):
    early=(flags & np.uint32(EARLY))!=0
    late=(flags & np.uint32(LATE))!=0
    return early.astype(np.uint8)+2*late.astype(np.uint8)

def registered_intervening_harvest(flags,year,anchor):
    """Boolean recorded event AFTER target year and UP TO anchor year.

    No registration does NOT prove no event; calendar-year boundaries can
    differ from satellite reference dates. No biomass is inferred here.
    """
    if not (START<=year<anchor<=2018):
        raise ValueError("Invalid history year and observation anchor")
    bits=sum(1<<(y-START) for y in range(year+1,anchor+1))
    return (np.asarray(flags,dtype="uint32") & np.uint32(bits))!=0

def accumulator_add(acc,group,ref15,ref18,spruce):
    count=ref15.size
    if not count:return
    if any(v.size!=count for v in (ref18,spruce)):
        raise ValueError("A paired group has different source-cell populations")
    if any(not np.isfinite(v).all() for v in (ref15,ref18,spruce)):
        raise ValueError("Nonfinite source product values")
    d=acc[group]
    d["cells"]+=int(count)
    d["sum_biomass2015_source_tTS"]+=float(ref15.sum(dtype=np.float64)*.0625)
    d["sum_biomass2018_source_tTS"]+=float(ref18.sum(dtype=np.float64)*.0625)
    d["sum_spruce_fraction"]+=float(spruce.sum(dtype=np.float64))
    d["sum_difference_density_raw"]+=float((ref18-ref15).sum(dtype=np.float64))
    d["sum_squared_difference_density_raw"]+=float(np.square(ref18-ref15).sum(dtype=np.float64))

def _new_basal_biomass_acc():
    return {"cells":0,"sum_G_raw":0.,"sum_G_raw_squared":0.,
            "sum_biomass2015_density":0.,"sum_biomass2018_density":0.,
            "sum_delta_density":0.}

def _new_acc():
    return {"cells":0,"sum_biomass2015_source_tTS":0.,
            "sum_biomass2018_source_tTS":0.,"sum_spruce_fraction":0.,
            "sum_difference_density_raw":0.,"sum_squared_difference_density_raw":0.}

VOLUME_BINS_2015_RAW=(0.,50.,100.,200.,300.,float("inf"))

def bin_total_volume_2015(raw_total):
    """Fixed source model bins, not independently verified true stand volume."""
    x=np.asarray(raw_total,dtype="float64")
    if not np.isfinite(x).all() or np.any(x<0):
        raise ValueError("Invalid native model 2015 total-volume raster values")
    out=np.searchsorted(np.asarray(VOLUME_BINS_2015_RAW[1:-1]),x,side="right").astype(np.uint8)
    return out

def bin_species(spruce):
    # Edge 1.0 belongs in final 90-100% bin
    return np.minimum(np.asarray(spruce*10,dtype=np.int8),9)

def analyze(args):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
       CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff,.zip",
       GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",GDAL_CACHEMAX=128):
      with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(args.timeline))
        if not matches_expected_crs(target.crs,3006) or target.res!=(25.,25.) or target.count<3:
            raise ValueError("Timeline must be 25m EPSG:3006, 3+ bands")
        if str(target.tags().get("YEAR_ZERO",""))!="2003":
            raise ValueError("Harvest date-bit base not verified")
        nmd=st.enter_context(rasterio.open(args.nmd))
        if not matches_expected_crs(nmd.crs,3006) or nmd.res!=(10.,10.):
            raise ValueError("Original NMD2018 native 10m EPSG3006 required")
        nmd_meta=make_indicators(nmd,args.workdir/"nmd_native_10m_indicators.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(args.workdir/"nmd_native_10m_indicators.tif"))
        land=st.enter_context(WarpedVRT(indicator,crs=target.crs,
            transform=target.transform,width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        water_view_263=None
        if args.north_south_land_263:
            water_native_path=args.workdir/'nmd_native_10m_water_263.tif'
            make_water_indicators_263(nmd,indicator,water_native_path)
            water_native=st.enter_context(rasterio.open(water_native_path))
            water_view_263=st.enter_context(WarpedVRT(water_native,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                resampling=Resampling.average,dtype='float32'))
        views={}
        for name,path in (("biomass2015",args.biomass2015),
                          ("biomass2018",args.biomass2018)):
            src=st.enter_context(rasterio.open(path))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("Biomass source missing georeferencing/nodata: "+name)
            expected=12.5 if name=="biomass2015" else 10.
            if any(abs(float(r)-expected)>.1 for r in src.res):
                raise ValueError("Unexpected original biomass resolution: "+name)
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected biomass scaling")
            views[name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,
                dtype="float32"))
        age2010_254_view=None
        if args.age2010_254:
            srcage=st.enter_context(rasterio.open(args.age2010_254))
            if not matches_expected_crs(srcage.crs,3021) or srcage.count!=1 or srcage.nodata is None:
                raise ValueError('PR254 requires archived original age2010 EPSG:3021, one band, nodata')
            if any(abs(float(v)-25)>0.1 for v in srcage.res) or srcage.scales[0]!=1 or srcage.offsets[0]!=0:
                raise ValueError('PR254 original 2010 age grid/scaling mismatch')
            age2010_254_view=st.enter_context(WarpedVRT(srcage,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=srcage.nodata,nodata=-9999.,resampling=Resampling.nearest,dtype='float32'))
        historical_age_256={}
        if args.age2000_256 or args.age2005_256:
            if not (args.age2000_256 and args.age2005_256 and args.age2010_254):
                raise ValueError('PR256 requires all three original archived SLU ages')
            for year,path in [('2000',args.age2000_256),('2005',args.age2005_256)]:
                srcage=st.enter_context(rasterio.open(path))
                if not matches_expected_crs(srcage.crs,3021) or srcage.count!=1 or srcage.nodata is None:
                    raise ValueError('PR256 source '+year+' must be EPSG3021 single band nodata')
                if any(abs(float(v)-25)>0.1 for v in srcage.res) or srcage.scales[0]!=1 or srcage.offsets[0]!=0:
                    raise ValueError('PR256 source '+year+' must be original 25m identity scale')
                historical_age_256[year]=st.enter_context(WarpedVRT(srcage,crs=target.crs,
                    transform=target.transform,width=target.width,height=target.height,
                    src_nodata=srcage.nodata,nodata=-9999.,resampling=Resampling.nearest,dtype='float32'))
        historical_views_225={}
        historical_sources_225={}
        if args.historical_pixels_225:
            if not args.biomass2010 or not args.basal_incremental_218:
                raise ValueError("PR225 requires provenance-verified 2010 source and the joint PR218 cell mask")
            src=st.enter_context(rasterio.open(args.biomass2010))
            if not matches_expected_crs(src.crs,3021) or src.count!=1 or src.nodata is None:
                raise ValueError("2010 archived source must be original EPSG:3021 1band nodata")
            if any(abs(float(x)-25.)>.1 for x in src.res):
                raise ValueError("2010 original source resolution must be 25m")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected 2010 source scaling")
            historical_views_225["biomass2010"]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,dtype="float32"))
            historical_sources_225["biomass2010"]={"source":"byte-verified SLU 2010 release original EPSG:3021 clip",
                "native_crs":"EPSG:3021","native_cell_m":25,"unit_certified":False}
            for name,url,nativeres in (
                ("height2015","https://gis.slu.se/data/slu_forest_map/2015/data/HGV_leaf.tif",12.5),
                ("volume_sgd2","https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_VOL.tif",10.),
                ("height_sgd2","https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_HGV.tif",10.)):
                src=st.enter_context(rasterio.open("/vsicurl/"+url))
                if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                    raise ValueError("PR225 invalid native CRS/NoData/band of "+name)
                if any(abs(float(x)-nativeres)>.1 for x in src.res):
                    raise ValueError("PR225 unexpected native resolution "+name)
                if src.scales[0]!=1 or src.offsets[0]!=0:
                    raise ValueError("PR225 unexpected raw raster scaling "+name)
                historical_views_225[name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                    transform=target.transform,width=target.width,height=target.height,
                    src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,dtype="float32"))
                historical_sources_225[name]={"source_url":url,"native_crs":"EPSG:3006",
                    "native_cell_m":nativeres,"uniform_local_acquisition_year_verified":False}
        for name,filename in VOLUMES.items():
            src=st.enter_context(rasterio.open("/vsicurl/"+BASE+filename))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("2015 species raster missing CRS/nodata: "+filename)
            if any(abs(float(r)-12.5)>.1 for r in src.res):
                raise ValueError("Unexpected 2015 species raster cell size")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected 2015 species scaling")
            views["volume_"+name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,
                dtype="float32"))
        structure_views={}
        structure_sources={}
        if args.basal_diameter_same_cohort:
            for name,url,native_res in (
                ("DGV_2015","https://gis.slu.se/data/slu_forest_map/2015/data/DGV_leaf.tif",12.5),
                ("DGV_SGD2","https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_DGV.tif",10.)):
                src=st.enter_context(rasterio.open("/vsicurl/"+url))
                if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                    raise ValueError("Invalid diameter source native CRS/band/nodata "+name)
                if any(abs(float(x)-native_res)>.1 for x in src.res):
                    raise ValueError("Unexpected original diameter resolution "+name)
                if src.scales[0]!=1 or src.offsets[0]!=0:
                    raise ValueError("Nonidentity scaling in model DGV raster")
                structure_views[name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                    transform=target.transform,width=target.width,height=target.height,
                    src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,dtype="float32"))
                structure_sources[name]={"source_url":url,"native_crs":"EPSG:3006",
                     "native_cell_m":native_res,"target_crs":"EPSG:3006","target_cell_m":25,
                     "model_is_field_observation":False,"physical_units_verified":False}
            url=basal_official_url(BASAL_FEEDS["omdrev2"],BASAL_FILENAMES["omdrev2"])
            with zipfile.ZipFile(HTTPRangeFile(url)) as arc:
                members=[i.filename for i in arc.infolist() if not i.is_dir()
                         and i.filename.lower().endswith((".tif",".tiff"))]
            if len(members)!=1 or members[0].startswith("/") or ".." in members[0].split("/"):
                raise ValueError("Unexpected official Norrbotten omdrev2 basal archive")
            src=st.enter_context(rasterio.open("/vsizip//vsicurl/"+url+"/"+members[0]))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError("Incorrect official basal EPSG/band/NoData")
            if src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Undocumented basal area scaling")
            structure_sources["basal_omdrev2"]={
                "source_official_atom":BASAL_FEEDS["omdrev2"],"archive":BASAL_FILENAMES["omdrev2"],
                "member":members[0],"native_crs":"EPSG:3006",
                "native_cell_m":list(map(float,src.res)),
                "target_crs":"EPSG:3006","target_cell_m":25,
                "physical_units_verified":False,"observation_date_per_pixel_verified":False}
            structure_views["basal_omdrev2"]=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,dtype="float32"))
        sisviews={}
        sis_provenance={}
        if args.sis_same_cohort:
            for species,(feed,filename) in FEEDS.items():
                url=source_url(feed,filename)
                with zipfile.ZipFile(HTTPRangeFile(url)) as source_zip:
                    entries=[x.filename for x in source_zip.infolist()
                         if not x.is_dir() and x.filename.lower().endswith((".tif",".tiff"))]
                if len(entries)!=1 or entries[0].startswith("/") or ".." in entries[0].split("/"):
                    raise ValueError("Unexpected Norrbotten SIS source ZIP raster members")
                source=st.enter_context(rasterio.open(
                    "/vsizip//vsicurl/"+url+"/"+entries[0]))
                if not matches_expected_crs(source.crs,3006) or source.count!=1 or source.nodata is None:
                    raise ValueError("SIS "+species+": incorrect original EPSG/bands/NoData")
                if any(abs(float(x)-10.)>.1 for x in source.res):
                    raise ValueError("SIS "+species+": unexpected 10m source grid")
                if source.scales[0]!=1 or source.offsets[0]!=0:
                    raise ValueError("SIS has unexplained band scaling")
                sisviews[species]=st.enter_context(WarpedVRT(source,crs=target.crs,
                  transform=target.transform,width=target.width,height=target.height,
                  src_nodata=source.nodata,nodata=-9999.,
                  resampling=Resampling.nearest,dtype="float32"))
                sis_provenance[species]={
                    "official_atom_feed":feed,"official_county_zip":filename,
                    "source_member":entries[0],"verified_native_epsg":3006,
                    "verified_native_resolution_m":10,
                    "target_epsg":3006,"target_resolution_m":25,
                    "full_source_grid_warped_to_target":True,
                    "source_physical_units_verified":False,
                    "source_observation_year_verified":False,
                    "site_index_used_as_annual_growth_rate":False,
                }
        age2025_views_238={}
        if args.age2025_fixed_cohort_238:
            if not (args.sis_basal_dgv_joint and args.fixed_joint_237):
                raise ValueError('PR238 requires exact #237 source mask already available in same real run')
            for name,url in (
                ('pine2025','https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/PINE_AGE_2025.tif'),
                ('spruce2025','https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/SPRUCE_AGE_2025.tif')):
                src=st.enter_context(rasterio.open('/vsicurl/'+url))
                if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                    raise ValueError('2025 age source original 10m EPSG3006 header not verified: '+name)
                if any(abs(float(v)-10)>.1 for v in src.res) or src.scales[0]!=1 or src.offsets[0]!=0:
                    raise ValueError('Unexpected original age2025 cell size or scaling: '+name)
                age2025_views_238[name]=st.enter_context(WarpedVRT(src,crs=target.crs,
                     transform=target.transform,width=target.width,height=target.height,
                     src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.nearest,dtype='float32'))
        post2018_event_view_239=None
        if args.post2018_events_239:
            if not (args.age2025_fixed_cohort_238 and args.fixed_joint_237):
                raise ValueError('PR239 must reuse age source #238 and exact same #237 fixed cohort')
            v=st.enter_context(rasterio.open(args.post2018_events_239))
            if not matches_expected_crs(v.crs,3006) or v.res!=(25.,25.) or v.count!=1 or v.dtypes[0]!='uint16':
                raise ValueError('Post2018 SKS events must be genuine 25m EPSG3006 uint16 yearbits')
            if v.transform!=target.transform or v.shape!=target.shape:
                raise ValueError('Post2018 and original verified #189 timeline must be same grid')
            if v.tags().get('SOURCE')!='Skogsstyrelsen detected performed harvest' or v.tags().get('YEAR_FIELD')!='Avvdatum':
                raise ValueError('Unknown post2018 event source provenance')
            if v.tags().get('YEAR_ZERO')!='2019' or v.tags().get('YEAR_LAST')!='2025':
                raise ValueError('Post2018 years not exactly 2019-2025')
            post2018_event_view_239=v
        sgd3_biomass_view_244=None
        sgd3_index_view_244=None
        if args.sgd3_biomass_244 or args.sgd3_index_dates_244:
            if not (args.sgd3_biomass_244 and args.sgd3_index_dates_244 and
                    args.post2018_events_239 and args.age2025_fixed_cohort_238 and args.fixed_joint_237):
                raise ValueError('PR244 requires both SGD3 sources AND exact original #237-239 masks')
            src=st.enter_context(rasterio.open(args.sgd3_biomass_244))
            if not matches_expected_crs(src.crs,3006) or src.count!=1 or src.nodata is None:
                raise ValueError('Archived official Omdrev3 biomass source metadata invalid')
            if any(abs(float(v)-10)>.1 for v in src.res) or src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError('Unexpected archived SGD3 native resolution/scale')
            sgd3_biomass_view_244=st.enter_context(WarpedVRT(src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=src.nodata,nodata=-9999.,resampling=Resampling.average,dtype='float32'))
            dated_src=st.enter_context(rasterio.open(args.sgd3_index_dates_244))
            if not matches_expected_crs(dated_src.crs,3006) or dated_src.res!=(25.,25.) or dated_src.count!=2:
                raise ValueError('PR243 original Omdrev3 index must be EPSG3006 /25m 2-band')
            if dated_src.tags().get('omdrev')!='Omdrev 3' or dated_src.tags().get('pixel_acquisition_identity_proven')!='FALSE':
                raise ValueError('Unexpected source type: must be real Omdrev3 2.5km scanning index')
            sgd3_index_view_244=st.enter_context(WarpedVRT(dated_src,crs=target.crs,
                transform=target.transform,width=target.width,height=target.height,
                src_nodata=0,nodata=0,resampling=Resampling.nearest))
        sgd3_timing_flags_246=None
        if args.sgd3_timing_flags_246:
            if not (args.sgd3_biomass_244 and args.sgd3_index_dates_244 and args.post2018_events_239):
                raise ValueError('PR246 must use real #244 2025 SGD3 source and original #239 registered event mask')
            source=st.enter_context(rasterio.open(args.sgd3_timing_flags_246))
            if not matches_expected_crs(source.crs,3006) or source.res!=(25.,25.) or source.count!=2:
                raise ValueError('PR246 timing source must be true EPSG3006/25m two-band')
            if source.tags().get('source_type')!='SGD3_OMDREV3_2025_2_5KM_VECTOR_SCAN_INDEX_NOT_BAND8':
                raise ValueError('PR246 cannot mix earlier scan index or latest composite')
            if source.tags().get('time_margin_days')!='30' or source.tags().get('raster_model_acquisition_time_verified')!='FALSE':
                raise ValueError('Unknown timing source / margin')
            if source.transform!=target.transform or source.shape!=target.shape:
                raise ValueError('PR246 SKS event scan timing flags must match the real #189 25m grid exactly')
            sgd3_timing_flags_246=source
        scanview=None
        if args.scan_flags:
            src=st.enter_context(rasterio.open(args.scan_flags))
            if not matches_expected_crs(src.crs,3006) or src.res!=(25.,25.) or src.count!=2:
                raise ValueError("Real SKS/SGD2 metadata timing flags must be 25m EPSG3006 two-band")
            if src.tags().get("source_type")!="SGD2_OMDREV2_2_5KM_VECTOR_SCAN_METADATA_NOT_BAND8":
                raise ValueError("Unverified scan metadata provenance; must not infer true raster timing")
            if src.tags().get("raster_model_acquisition_time_verified")!="FALSE" or (
                    src.tags().get("timing_margin_days")!="30"):
                raise ValueError("Missing real source scan-timing uncertainty safeguards")
            if src.transform!=target.transform or src.shape!=target.shape:
                raise ValueError("Scan flags not exactly on harvest and biomass analysis cell grid")
            scanview=src
        structure_counts=collections.Counter()
        structure_sums=collections.defaultdict(float)
        structure_sums_sq=collections.defaultdict(float)
        structure_joint=collections.Counter()
        basal_biomass_bins=collections.defaultdict(_new_basal_biomass_acc)
        basal_incremental_all=BasalIncrementalMoments() if args.basal_incremental_218 else None
        basal_incremental_control=BasalIncrementalMoments() if args.basal_incremental_218 else None
        spatial_moments_220={size:{"all":BasalIncrementalMoments(),"no_harvest":BasalIncrementalMoments()} for size in (10000,20000)} if args.spatial_stability_220 else None
        balanced_blocks_221={"all":BalancedGeographicBlocks221(),"no_harvest":BalancedGeographicBlocks221()} if args.balanced_blocks_221 else None
        history_coverage_225=HistoricalPixelCoverage225() if args.historical_pixels_225 else None
        missingness_226=MissingBiomass2010Audit226() if args.missing_biomass2010_226 else None
        generation_234=GenerationRanks234() if args.slu_method_sensitivity_234 else None
        fixed_backcast_235=FixedNoHarvest235() if args.fixed_backcast_235 else None
        fixed_joint_237=FixedJoint237() if args.fixed_joint_237 else None
        age2025_cohort_238=Age2025Support238() if args.age2025_fixed_cohort_238 else None
        post2018_age_239=Post2018Age239() if args.post2018_events_239 else None
        sgd3_244=SGD3Overlap244() if args.sgd3_biomass_244 else None
        sgd3_245=Decompose245() if args.sgd3_biomass_244 else None
        sgd3_246=ScanEvent246() if args.sgd3_timing_flags_246 else None
        sgd3_247=Strata247() if args.sgd3_timing_flags_246 else None
        biomass_models_248=Decision248() if args.sgd3_timing_flags_246 else None
        marine_coast_261=(NorthSouth264(args.marine_coast_261) if args.north_south_block_264 else LandNorthSouth263(args.marine_coast_261) if args.north_south_land_263 else AdjustedCoast262(args.marine_coast_261) if args.coastal_adjusted_262 else MarineCoast261(args.marine_coast_261)) if args.marine_coast_261 else None
        if args.north_south_block_264 and not args.north_south_land_263:
            raise ValueError('PR264 requires exact PR263 strict NMD land and north south mask')
        if args.north_south_land_263 and not (args.marine_coast_261 and args.coastal_adjusted_262):
            raise ValueError('PR263 requires real marine coastline and coastal comparison pipeline')
        if args.coastal_adjusted_262 and not args.marine_coast_261:
            raise ValueError('PR262 requires verified PR261 marine coastline')
        if marine_coast_261 is not None and not args.sgd3_timing_flags_246:
            raise ValueError('PR261 requires exact real #248 mask, not a new selected cohort')
        age2010_254=HistoricalAge254() if args.age2010_254 else None
        paired_age_255=PairedAge255() if args.age2010_254 else None
        historical_triple_256=HistoricalTripleAge256() if historical_age_256 else None
        midpoint_257=MidAge257() if historical_age_256 else None
        if age2010_254 is not None and not args.sgd3_timing_flags_246:
            raise ValueError('PR254 requires the complete #248 real mask')
        if fixed_joint_237 is not None and not (args.sis_basal_dgv_joint and args.fixed_backcast_235):
            raise ValueError('PR237 requires the already verified #214 and #235 masks')
        if generation_234 is not None and not (args.historical_pixels_225 and args.basal_incremental_218):
            raise ValueError('PR234 requires verified original 2010 and five-structure cohort')
        postharvest_227=PostHarvestBiomass227() if args.postharvest_modelled_biomass_227 else None
        if postharvest_227 is not None and (not args.scan_flags or not args.basal_diameter_same_cohort):
            raise ValueError('PR227 requires scan metadata and actual paired basal/DGV source')
        if missingness_226 is not None and not args.historical_pixels_225:
            raise ValueError('PR226 requires original PR225 raster readers')
        combined_cohort_counts=collections.Counter()
        sis_counts=collections.Counter()
        sis_sums=collections.defaultdict(float)
        sis_squares=collections.defaultdict(float)
        sis_bins=collections.Counter()
        accum=collections.defaultdict(_new_acc)
        counts=collections.Counter()
        annual=collections.Counter()
        preharvest=collections.defaultdict(_new_acc)
        preharvest_multiyear=collections.Counter()
        scan_counts=collections.Counter()
        scan_model_mass=collections.defaultdict(_new_acc)
        control_products=collections.defaultdict(_new_acc)
        joint_control_products=collections.defaultdict(_new_acc)
        windows=0
        for index,w in target.block_windows(1):
            # Spatially systematic, not a population-wide probability sample.
            if (int(w.row_off)//256)%args.stride!=0 or (
                    int(w.col_off)//256)%args.stride!=0:
                continue
            inside=target.read(3,window=w)!=0
            if not inside.any():continue
            windows+=1
            yearbits=target.read(1,window=w).astype("uint32")
            undated=target.read(2,window=w)!=0
            if np.any((yearbits & np.uint32(~ALL & 0xFFFFFFFF))!=0):
                raise ValueError("Unrecognized dated harvest bit outside 2003-2018")
            fractions=land.read([1,2,3,4],window=w)
            forest=(fractions[3]>=.99)&(fractions[0]>=.5)
            counts["sample_inside_cells"]+=int(inside.sum())
            counts["sample_2018_forest_majority_cells"]+=int(np.sum(inside&forest))
            counts["sample_undated_harvest_cells"]+=int(np.sum(inside&forest&undated))
            val={}
            for name,src in views.items():
                masked=src.read(1,window=w,masked=True)
                val[name]=np.ma.asarray(masked,dtype="float64").filled(np.nan)
            ok_s,share=volume_share_masks(
                val["volume_pine"],val["volume_spruce"],
                val["volume_deciduous"],val["volume_total"],inside)
            base=ok_s&forest&~undated
            v15=val["biomass2015"];v18=val["biomass2018"]
            base &= np.isfinite(v15)&np.isfinite(v18)&(v15>=0)&(v18>=0)
            historical_values_225=None
            if history_coverage_225 is not None:
                historical_values_225={
                    name:np.ma.asarray(src.read(1,window=w,masked=True),dtype="float64").filled(np.nan)
                    for name,src in historical_views_225.items()
                }
                history_coverage_225.add("nmd2018_forest",inside&forest&~undated,historical_values_225)
                history_coverage_225.add("paired_biomass_species",base,historical_values_225)
            counts["sample_paired_forest_biomass_and_species_cells"]+=int(base.sum())
            if fixed_backcast_235 is not None:
                fixed_backcast_235.add(base,yearbits,v15,v18,share)
            if not base.any():continue
            if structure_views:
                groups=harvest_class(yearbits)
                raw={}
                good={}
                for name,src in structure_views.items():
                    raw[name]=np.ma.asarray(src.read(1,window=w,masked=True),
                                           dtype="float64").filled(np.nan)
                    good[name]=base&np.isfinite(raw[name])&(raw[name]>=0)
                    structure_counts[(name,"valid")]+=int(good[name].sum())
                    structure_counts[(name,"invalid")]+=int((base&~good[name]).sum())
                    if good[name].any():
                        x=raw[name][good[name]]
                        structure_sums[(name,"valid")]+=float(x.sum())
                        structure_sums_sq[(name,"valid")]+=float(np.square(x).sum())
                    for h,label in enumerate(HARVEST_CLASSES):
                        selection=good[name]&(groups==h)
                        structure_counts[(name,label)]+=int(selection.sum())
                both=good["basal_omdrev2"]&good["DGV_SGD2"]
                triple=both&good["DGV_2015"]
                structure_joint["basal_dgv_sgd2"]+=int(both.sum())
                structure_joint["all_three"]+=int(triple.sum())
                for h,label in enumerate(HARVEST_CLASSES):
                    structure_joint[("all_three",label)]+=int(np.count_nonzero(triple&(groups==h)))
            if sisviews:
                sis_values={}
                harvest_sis=harvest_class(yearbits)
                sis_valid={}
                for sp,src in sisviews.items():
                    sis_raw=np.ma.asarray(src.read(1,window=w,masked=True),
                                       dtype="float64").filled(np.nan)
                    sis_values[sp]=sis_raw
                    ok=base&np.isfinite(sis_raw)&(sis_raw>=0)
                    sis_valid[sp]=ok
                    sis_counts[(sp,"valid")]+=int(ok.sum())
                    sis_counts[(sp,"missing")]+=int((base&~ok).sum())
                    if ok.any():
                        sis_sums[(sp,"all")]+=float(sis_raw[ok].sum())
                        sis_squares[(sp,"all")]+=float(np.square(sis_raw[ok]).sum())
                    for h,label in enumerate(HARVEST_CLASSES):
                        selected=ok&(harvest_sis==h)
                        n=int(selected.sum())
                        sis_counts[(sp,label)]+=n
                        if n:
                            sis_sums[(sp,label)]+=float(sis_raw[selected].sum())
                            sis_squares[(sp,label)]+=float(np.square(sis_raw[selected]).sum())
                    for i,(lo,hi) in enumerate(((0,5),(5,10),(10,15),(15,20),
                                                (20,25),(25,30),(30,40),(40,float("inf")))):
                        sis_bins[(sp,i)]+=int(np.count_nonzero(ok&(sis_raw>=lo)&(sis_raw<hi)))
                both=sis_valid["pine"]&sis_valid["spruce"]
                sis_counts[("both","valid")]+=int(both.sum())
                sis_counts[("both","missing")]+=int((base&~both).sum())
                for h,label in enumerate(HARVEST_CLASSES):
                    sis_counts[("both",label)]+=int(np.count_nonzero(both&(harvest_sis==h)))
            if structure_views and sisviews and args.sis_basal_dgv_joint:
                joint=triple & sis_valid["pine"] & sis_valid["spruce"]
                if fixed_joint_237 is not None:
                    fixed_joint_237.add(base,yearbits,joint,share,target.transform,w)
                if age2025_cohort_238 is not None:
                    ag={name:np.ma.asarray(src.read(1,window=w,masked=True),dtype='float64').filled(np.nan)
                        for name,src in age2025_views_238.items()}
                    age2025_cohort_238.add(base,yearbits,joint,share,ag)
                    if post2018_age_239 is not None:
                        newer=post2018_event_view_239.read(1,window=w)
                        post2018_age_239.add(base,yearbits,joint,newer,ag)
                        if sgd3_244 is not None:
                            b3=np.ma.asarray(sgd3_biomass_view_244.read(1,window=w,masked=True),
                               dtype='float64').filled(np.nan)
                            scan3=sgd3_index_view_244.read(1,window=w)
                            sgd3_244.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                v15,v18,b3,scan3)
                            sgd3_245.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                v15,v18,b3,scan3,share)
                            if sgd3_246 is not None:
                                flags3=sgd3_timing_flags_246.read(1,window=w)
                                sgd3_246.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                    v15,v18,b3,scan3,flags3)
                                sgd3_247.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                    v15,v18,b3,scan3,share,sis_values['pine'],sis_values['spruce'],
                                    target.transform,w)
                                biomass_models_248.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                    v15,v18,b3,scan3,share,sis_values['pine'],sis_values['spruce'],
                                    target.transform,w)
                                if marine_coast_261 is not None:
                                    marine_coast_261.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                        v15,v18,b3,scan3,share,sis_values['pine'],sis_values['spruce'],target.transform,w)
                                    if args.north_south_land_263:
                                        nativewater=water_view_263.read([1,2],window=w)
                                        marine_coast_261.audit_add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                            v15,v18,b3,scan3,share,sis_values['pine'],sis_values['spruce'],
                                            target.transform,w,fractions[0],fractions[3],nativewater[0],nativewater[1])
                                if age2010_254 is not None:
                                    age10=np.ma.asarray(age2010_254_view.read(1,window=w,masked=True),dtype='float64').filled(np.nan)
                                    age2010_254.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                        b3,scan3,age10,target.transform,w)
                                    paired_age_255.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                        b3,scan3,age10,target.transform,w)
                                    if historical_triple_256 is not None:
                                        age00=np.ma.asarray(historical_age_256['2000'].read(1,window=w,masked=True),dtype='float64').filled(np.nan)
                                        age05=np.ma.asarray(historical_age_256['2005'].read(1,window=w,masked=True),dtype='float64').filled(np.nan)
                                        historical_triple_256.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                            b3,scan3,age00,age05,age10,target.transform,w)
                                        midpoint_257.add(base,yearbits,joint,newer,ag['pine2025'],ag['spruce2025'],
                                            b3,scan3,age00,age05,age10,target.transform,w)
                combined_cohort_counts["all_valid"]+=int(joint.sum())
                combined_cohort_counts["missing_any"]+=int((base & ~joint).sum())
                combined_cohort_counts["sis_only_both"]+=int((sis_valid["pine"] & sis_valid["spruce"]).sum())
                combined_cohort_counts["structure_all_three"]+=int(triple.sum())
                for h,label in enumerate(HARVEST_CLASSES):
                    combined_cohort_counts[("both",label)]+=int(np.count_nonzero(joint&(groups==h)))
            if args.basal_incremental_218:
                if not (structure_views and sisviews):
                    raise ValueError("Five source product readers required for PR218")
                mm=triple & sis_valid["pine"] & sis_valid["spruce"]
                if history_coverage_225 is not None:
                    history_coverage_225.add("five_structural_variables",mm,historical_values_225)
                if missingness_226 is not None:
                    missingness_226.add(mm,historical_values_225["biomass2010"],{
                        "total_volume_2015":val["volume_total"],
                        "spruce_fraction_2015":share,
                        "DGV_2015":raw["DGV_2015"],
                        "HGV_2015":historical_values_225["height2015"],
                        "volume_SGD2":historical_values_225["volume_sgd2"],
                        "HGV_SGD2":historical_values_225["height_sgd2"],
                        "DGV_SGD2":raw["DGV_SGD2"],
                        "basal_SGD2_raw":raw["basal_omdrev2"],
                        "SIS_pine_raw":sis_values["pine"],
                        "SIS_spruce_raw":sis_values["spruce"],
                        "biomass_2015_model":v15,
                        "biomass_2018_model":v18
                    },groups,target.transform,w)
                if generation_234 is not None:
                    generation_234.add(mm,historical_values_225["biomass2010"],v15,
                        share,val["volume_total"],groups,target.transform,w)
                inputs=(target.transform,w,val["volume_total"],share,
                        raw["DGV_2015"],sis_values["pine"],sis_values["spruce"],
                        raw["basal_omdrev2"],v15,v18)
                update_basal_incremental(basal_incremental_all,mm,*inputs)
                update_basal_incremental(basal_incremental_control,mm&(groups==0),*inputs)
                if args.balanced_blocks_221:
                    balanced_blocks_221["all"].add(mm,*inputs)
                    balanced_blocks_221["no_harvest"].add(mm&(groups==0),*inputs)
                if args.spatial_stability_220:
                    for block_m,cohorts in spatial_moments_220.items():
                        update_basal_incremental(cohorts["all"],mm,*inputs,block_m=block_m)
                        update_basal_incremental(cohorts["no_harvest"],mm&(groups==0),*inputs,block_m=block_m)
            if args.basal_biomass_same_cells:
                if not (structure_views and sisviews):
                    raise ValueError("Both source readers are required for basal biomass profile")
                profile_mask=triple & sis_valid["pine"] & sis_valid["spruce"]
                basal_raw=raw["basal_omdrev2"]
                edges=np.asarray((0,5,10,15,20,25,30,40,float("inf")),dtype="float64")
                profile_bins=np.searchsorted(edges[1:-1],basal_raw,side="right")
                for h,label in enumerate(HARVEST_CLASSES):
                    for band in range(8):
                        mask=profile_mask & (groups==h) & (profile_bins==band)
                        if not mask.any():continue
                        rec=basal_biomass_bins[(label,band)]
                        n=int(mask.sum())
                        rec["cells"]+=n
                        rec["sum_G_raw"]+=float(np.sum(basal_raw[mask],dtype=np.float64))
                        rec["sum_G_raw_squared"]+=float(np.sum(np.square(basal_raw[mask]),dtype=np.float64))
                        rec["sum_biomass2015_density"]+=float(np.sum(v15[mask],dtype=np.float64))
                        rec["sum_biomass2018_density"]+=float(np.sum(v18[mask],dtype=np.float64))
                        rec["sum_delta_density"]+=float(np.sum(v18[mask]-v15[mask],dtype=np.float64))
            # This tests potential same-cell historical eligibility only.
            # It does NOT remove actual harvested mass nor supply a growth curve.
            for anchor in (2015,2018):
                for year in range(START,anchor):
                    blocked=registered_intervening_harvest(yearbits,year,anchor)
                    cutoff=base & blocked
                    retained=base & ~blocked
                    annual[(anchor,year,"blocked_registered_event_cells")]+=int(cutoff.sum())
                    annual[(anchor,year,"not_blocked_by_registered_event_cells")]+=int(retained.sum())
            harvest=harvest_class(yearbits)
            if scanview is not None:
                scan_flag=scanview.read(1,window=w).astype("uint8")
                scan_known=scanview.read(2,window=w)!=0
                # Only cells with a single recorded 2016-2018 year and no
                # earlier/undated event are admitted (harvest group 2).
                # Flags relate to 2.5km metadata, not necessarily SGD2 model.
                if postharvest_227 is not None:
                    postharvest_227.add(base,yearbits,harvest,scan_known,scan_flag,
                        v15,v18,share,val["volume_total"],raw["basal_omdrev2"],raw["DGV_2015"])
                for evt in (2016,2017,2018):
                    event_bit=np.uint32(1<<(evt-START))
                    selected=base&(harvest==2)&((yearbits&event_bit)!=0)
                    if not selected.any():continue
                    kinds={
                        "missing_scan_metadata":selected&~scan_known,
                        "scan_before_event_nominal":selected&scan_known&(scan_flag==2),
                        "scan_after_event_nominal":selected&scan_known&(scan_flag==1),
                        "within_30d_or_mixed":selected&scan_known&(
                            ((scan_flag&4)!=0) | ((scan_flag&3)==3) | ((scan_flag&8)!=0)),
                        "no_matching_timing_flag":selected&scan_known&(scan_flag==0),
                    }
                    for label,mask in kinds.items():
                        n=int(mask.sum())
                        scan_counts[(str(evt),label)]+=n
                        if n:
                            accumulator_add(scan_model_mass,(str(evt),label),
                                            v15[mask],v18[mask],share[mask])
                    if sum(int(mask.sum()) for mask in kinds.values())!=int(selected.sum()):
                        raise ValueError("Unclassified or overlapping scan/event timing flags")
            # Contrast each registered 2016-2018 event with 2011-2018
            # no-registered-event controls of the SAME 2015 spruce-share bin.
            # These are pooled observational MODEL products, not a causal
            # matched-control experiment and not measured harvested biomass.
            no_event=base&(harvest==0)
            vol_bins=bin_total_volume_2015(
                np.nan_to_num(val["volume_total"],nan=0.,posinf=0.))
            species_bins=bin_species(np.nan_to_num(share,nan=0.))
            for species_id in range(10):
                for volume_id in range(5):
                    matched=no_event&(species_bins==species_id)&(vol_bins==volume_id)
                    if matched.any():
                        accumulator_add(joint_control_products,
                            ("control",species_id,volume_id),
                            v15[matched],v18[matched],share[matched])
            for i in range(10):
                selected=no_event&(bin_species(np.nan_to_num(share,nan=0.))==i)
                if selected.any():
                    accumulator_add(control_products,("control",i),
                        v15[selected],v18[selected],share[selected])
            # A recorded 2016-2018 event has a nominally earlier 2015
            # biomass MODEL anchor. It is not harvested quantity.
            # Exclude earlier 2011-15 events from the clean pre-event group;
            # keep multiple 2016-18 events separately and never sum them twice.
            later_only=base&(harvest==2)
            events_later=np.zeros(yearbits.shape,dtype=np.uint8)
            for harvestyear in (2016,2017,2018):
                event=(yearbits & np.uint32(1<<(harvestyear-START)))!=0
                events_later+=event.astype(np.uint8)
                group=later_only&event
                if group.any():
                    year_bins=species_bins
                    for species_id in range(10):
                        for volume_id in range(5):
                            matched=group&(species_bins==species_id)&(vol_bins==volume_id)
                            if matched.any():
                                accumulator_add(joint_control_products,
                                    (str(harvestyear),species_id,volume_id),
                                    v15[matched],v18[matched],share[matched])
                    for i in range(10):
                        sampled=group&(year_bins==i)
                        if sampled.any():
                            accumulator_add(control_products,(harvestyear,i),
                                v15[sampled],v18[sampled],share[sampled])
                    accumulator_add(preharvest,(harvestyear,"all"),
                        v15[group],v18[group],share[group])
            for multiple in (1,2,3):
                preharvest_multiyear[str(multiple)]+=int(
                    np.sum(later_only&(events_later==multiple)))
            bins=bin_species(np.nan_to_num(share,nan=0.))
            for h,label in enumerate(HARVEST_CLASSES):
                pick=base&(harvest==h)
                counts["sample_"+label]+=int(pick.sum())
                if not pick.any():continue
                accumulator_add(accum,(label,"all_species"),v15[pick],v18[pick],share[pick])
                for i in range(10):
                    selected=pick&(bins==i)
                    if selected.any():
                        accumulator_add(accum,(label,f"spruce_fraction_{i*10:02d}_{(i+1)*10:02d}"),
                            v15[selected],v18[selected],share[selected])
        if windows<2 or counts["sample_paired_forest_biomass_and_species_cells"]<1000:
            raise ValueError("Insufficient true same-cell forest biomass/species pairs")
        if sum(counts["sample_"+x] for x in HARVEST_CLASSES)!=counts["sample_paired_forest_biomass_and_species_cells"]:
            raise ValueError("Harvest groups not an exhaustive partition")
        results={}
        for (h,group),v in sorted(accum.items()):
            n=v["cells"]
            row={"cells":n,"area_ha":n*.0625,
                "modelled_mass2015_tTS_on_selected_cells":v["sum_biomass2015_source_tTS"],
                "modelled_mass2018_tTS_on_selected_cells":v["sum_biomass2018_source_tTS"],
                "mean_spruce_fraction_2015":v["sum_spruce_fraction"]/n,
                "mean_model_product_difference_density_raw":v["sum_difference_density_raw"]/n,
                "rmse_of_model_product_difference_density_raw":
                    math.sqrt(v["sum_squared_difference_density_raw"]/n)}
            results.setdefault(h,{})[group]=row
        for label in HARVEST_CLASSES:
            if "all_species" not in results.get(label,{}):continue
            total=results[label]["all_species"]
            split=[v for k,v in results[label].items() if k!="all_species"]
            if sum(v["cells"] for v in split)!=total["cells"]:
                raise ValueError("Species fraction bins do not cover matched cohort")
            for key in ("modelled_mass2015_tTS_on_selected_cells",
                        "modelled_mass2018_tTS_on_selected_cells"):
                if not math.isclose(sum(v[key] for v in split),total[key],
                                    rel_tol=1e-10,abs_tol=.05):
                    raise ValueError("Same-cell mass did not reconcile by spruce share")
        registered_timeline={}
        n_all=counts["sample_paired_forest_biomass_and_species_cells"]
        for anchor in (2015,2018):
            items=[]
            prev=None
            for year in range(START,anchor):
                retained=annual[(anchor,year,"not_blocked_by_registered_event_cells")]
                blocked=annual[(anchor,year,"blocked_registered_event_cells")]
                if retained+blocked!=n_all:
                    raise ValueError("Annual historic eligibility lost source cells")
                if prev is not None and retained<prev:
                    # Moving closer to anchor cannot introduce an event.
                    raise ValueError("Annual registered-harvest eligibility must be monotone")
                prev=retained
                items.append({
                    "target_year":year,"anchor_year":anchor,
                    "same_valid_source_cells":n_all,
                    "not_blocked_by_registered_event_cells":retained,
                    "blocked_by_registered_event_cells":blocked,
                    "not_blocked_area_ha":round(retained*.0625,4),
                    "blocked_area_ha":round(blocked*.0625,4),
                })
            registered_timeline[str(anchor)]=items
        yearwise_2015_standing_reference={}
        for harvestyear in (2016,2017,2018):
            v=preharvest[(harvestyear,"all")]
            n=v["cells"]
            yearwise_2015_standing_reference[str(harvestyear)]={
                "registered_harvest_year":harvestyear,
                "cells_with_event":n,
                "area_ha":n*.0625,
                "modelled_standing_2015_tTS_at_later_event_locations":
                    v["sum_biomass2015_source_tTS"],
                "modelled_standing_2018_tTS_at_same_locations":
                    v["sum_biomass2018_source_tTS"],
                "mean_spruce_fraction_model2015":
                    v["sum_spruce_fraction"]/n if n else None,
                "harvested_tTS_estimate":None,
                "pre_event_model_value_is_not_actual_felled_mass":True,
            }
        if preharvest_multiyear["1"]+preharvest_multiyear["2"]+preharvest_multiyear["3"]!=counts[
                 "sample_registered_2016_2018_only"]:
            raise ValueError("2016-18 event multiplicity mismatches eligible cells")
        if sum(row["cells_with_event"] for row in yearwise_2015_standing_reference.values())!=sum(
                  m*preharvest_multiyear[str(m)] for m in (1,2,3)):
            raise ValueError("Sum of event year counts mismatches multi-year accounting")
        reference_strata={}
        for (grp,bin_index),record in sorted(control_products.items(),key=lambda x:(
             str(x[0][0]),x[0][1])):
            n=record["cells"]
            reference_strata.setdefault(str(grp),{})[str(bin_index)]={
                "cells":n,
                "area_ha":n*.0625,
                "modelled_mass2015_tTS":record["sum_biomass2015_source_tTS"],
                "modelled_mass2018_tTS":record["sum_biomass2018_source_tTS"],
                "mean_spruce_fraction2015":record["sum_spruce_fraction"]/n,
            }
        if sum(x["cells"] for x in reference_strata.get("control",{}).values())!=counts[
                 "sample_no_registered_2011_2018"]:
            raise ValueError("No-event controls do not match previous reference population")
        for year in (2016,2017,2018):
            if sum(x["cells"] for x in reference_strata.get(str(year),{}).values())!=yearwise_2015_standing_reference[str(year)]["cells_with_event"]:
                raise ValueError("Harvest-year bins do not equal earlier pre-event reference")
        joint_rows={}
        for (grp,sp_id,vol_id),record in sorted(joint_control_products.items()):
            n=record["cells"]
            joint_rows.setdefault(grp,{})[f"s{sp_id}_v{vol_id}"]={
                "cells":n,
                "area_ha":n*.0625,
                "spruce_fraction_decile_index":sp_id,
                "volume2015_bin_index":vol_id,
                "modelled_mass2015_tTS":record["sum_biomass2015_source_tTS"],
                "modelled_mass2018_tTS":record["sum_biomass2018_source_tTS"],
                "mean_spruce_fraction2015":record["sum_spruce_fraction"]/n,
            }
        if sum(v["cells"] for v in joint_rows.get("control",{}).values())!=counts[
                 "sample_no_registered_2011_2018"]:
            raise ValueError("Two-factor control cells do not cover original control group")
        for year in (2016,2017,2018):
            if sum(v["cells"] for v in joint_rows.get(str(year),{}).values())!=yearwise_2015_standing_reference[str(year)]["cells_with_event"]:
                raise ValueError("Two-factor event cells do not cover original event group")
        scan_time_report=None
        if scanview is not None:
            rows={}
            for yr in (2016,2017,2018):
                year=str(yr)
                labels=("missing_scan_metadata","scan_before_event_nominal",
                        "scan_after_event_nominal","within_30d_or_mixed",
                        "no_matching_timing_flag")
                vals={}
                for label in labels:
                    n=scan_counts[(year,label)]
                    record=scan_model_mass[(year,label)]
                    vals[label]={
                        "cells":n,
                        "area_ha":n*.0625,
                        "source_model2015_tTS":record["sum_biomass2015_source_tTS"],
                        "source_model2018_tTS":record["sum_biomass2018_source_tTS"],
                    }
                expected=yearwise_2015_standing_reference[year]["cells_with_event"]
                if sum(x["cells"] for x in vals.values())!=expected:
                    raise ValueError("Real 2016-18 event cells lost in scan-date join")
                rows[year]={"event_cells":expected,"timing_classes":vals}
            scan_time_report={
                "status":"REAL_SAME_FOREST_BIOMASS_CELLS_SKS_AVVDATUM_VS_SGD2_SCAN_METADATA_NOT_MODEL_DATE",
                "source_type":"SGD2_OMDREV2_2_5KM_VECTOR_SCAN_METADATA_NOT_BAND8",
                "analysis_crs":"EPSG:3006","cell_size_m":25,
                "same_paired_source_biomass_cells_as_PR195":True,
                "nominal_day_margin":30,
                "not_verified_SGD2_model_raster_acquisition_date":True,
                "metadata_scan_date_is_not_SLU_2015_product_date":True,
                "source_2015_2018_biomass_product_methods_harmonized":False,
                "biological_harvested_biomass_estimated":False,
                "pre_post_scan_class_is_not_causal_harvest_effect":True,
                "nonprobability_pilot_sample":True,
                "model_version_v2_created":False,
                "groups":rows,
            }
        structure_report=None
        if structure_views:
            nbase=counts["sample_paired_forest_biomass_and_species_cells"]
            groups={}
            for name in structure_views:
                n=structure_counts[(name,"valid")]
                if n+structure_counts[(name,"invalid")]!=nbase:
                    raise ValueError("Structure validity partitions changed reference population")
                if sum(structure_counts[(name,h)] for h in HARVEST_CLASSES)!=n:
                    raise ValueError("Structure harvest groups do not reconcile")
                groups[name]={
                   "valid_cells":n,"invalid_or_missing_cells":structure_counts[(name,"invalid")],
                   "valid_ha":n*.0625,
                   "mean_raw":structure_sums[(name,"valid")]/n if n else None,
                   "std_raw":math.sqrt(max(0.,structure_sums_sq[(name,"valid")]/n-
                           (structure_sums[(name,"valid")]/n)**2)) if n else None,
                   "valid_by_harvest_group":{h:structure_counts[(name,h)] for h in HARVEST_CLASSES},
                }
            if sum(structure_joint[("all_three",h)] for h in HARVEST_CLASSES)!=structure_joint["all_three"]:
                raise ValueError("Three-way source cell support lost in event grouping")
            structure_report={
               "status":"REAL_BASAL_DGV_SOURCE_COVERAGE_ON_SAME_BIOMASS_COHORT_NO_STEM_COUNT",
               "analysis_crs":"EPSG:3006","cell_size_m":25,
               "base_cells":nbase,"same_cells_as_PR189_biomass_pilot":True,
               "sources":structure_sources,"per_variable":groups,
               "joint_basal_and_2018_dgv_cells":structure_joint["basal_dgv_sgd2"],
               "joint_all_three_cells":structure_joint["all_three"],
               "joint_all_three_by_harvest_group":{h:structure_joint[("all_three",h)] for h in HARVEST_CLASSES},
               "raster_grids_fully_warped_to_target":True,
               "nmd_classes_native_before_warp":True,
               "mean_DGV_is_quadratic_mean_DBH_verified":False,
               "tree_stem_count_or_diameter_distribution_observed":False,
               "basal_area_physical_units_verified":False,
               "growth_or_felled_biomass_estimated":False,
               "historic_tree_biomass_functions_applied":False,
               "new_versioned_v2_created":False,
            }
        sis_report=None
        if sisviews:
            nbase=counts["sample_paired_forest_biomass_and_species_cells"]
            groups={}
            for sp in ("pine","spruce"):
                valid=sis_counts[(sp,"valid")]
                missing=sis_counts[(sp,"missing")]
                if valid+missing!=nbase:
                    raise ValueError("SIS sample validity does not reconcile to SAME base cells")
                if sum(sis_counts[(sp,k)] for k in HARVEST_CLASSES)!=valid:
                    raise ValueError("SIS harvest strata do not reconcile to base valid cells")
                if sum(sis_bins[(sp,i)] for i in range(8))!=valid:
                    raise ValueError("SIS raw histogram does not reconcile")
                groups[sp]={
                    "valid_cells":valid,"missing_or_invalid_cells":missing,
                    "valid_area_ha":valid*.0625,"missing_area_ha":missing*.0625,
                    "mean_raw_value":sis_sums[(sp,"all")]/valid if valid else None,
                    "std_raw_value":math.sqrt(max(0.,
                         sis_squares[(sp,"all")]/valid-
                         (sis_sums[(sp,"all")]/valid)**2)) if valid else None,
                    "raw_bin_edges":[0,5,10,15,20,25,30,40,None],
                    "raw_bin_counts":[sis_bins[(sp,i)] for i in range(8)],
                    "harvest_classes":{
                      k:{"valid_cells":sis_counts[(sp,k)],
                         "mean_raw_value":sis_sums[(sp,k)]/sis_counts[(sp,k)]
                            if sis_counts[(sp,k)] else None}
                      for k in HARVEST_CLASSES},
                }
            both=sis_counts[("both","valid")]
            if both+sis_counts[("both","missing")]!=nbase:
                raise ValueError("Pine+spruce SIS joint support does not reconcile")
            for k in HARVEST_CLASSES:
                if sis_counts[("both",k)]>counts["sample_"+k]:
                    raise ValueError("SIS support cannot exceed original harvest strata")
            sis_report={
                "status":"REAL_SAME_183407_BIOMASS_COHORT_COUNTY_SIS_RAW_VALUES_NOT_GROWTH",
                "analysis_crs":"EPSG:3006","cell_size_m":25,
                "same_cells_as_2015_species_biomass_and_harvest_pilot":True,
                "base_cells":nbase,"joint_valid_cells":both,
                "joint_missing_or_invalid_cells":sis_counts[("both","missing")],
                "joint_valid_by_harvest_class":{
                   k:sis_counts[("both",k)] for k in HARVEST_CLASSES},
                "source":sis_provenance,"raw_values":groups,
                "source_physical_units_and_observation_year_verified":False,
                "source_is_modelled_not_measured_growth":True,
                "source_SIS_age_site_product_equivalence_verified":False,
                "historical_2003_2018_biomass_growth_estimated":False,
                "new_versioned_biomass_v2_created":False,
                "nonprobability_spatial_sample_not_municipal_total":True,
                "no_2025_age_used":True,
            }
        joint_report=None
        if args.sis_basal_dgv_joint:
            if not (structure_report and sis_report):
                raise ValueError("Both original SIS and structure source readers required for joint cohort")
            nbase=counts["sample_paired_forest_biomass_and_species_cells"]
            n=combined_cohort_counts["all_valid"]
            if n+combined_cohort_counts["missing_any"]!=nbase:
                raise ValueError("Joint SIS+basal+DGV mask does not partition biomass cohort")
            if sum(combined_cohort_counts[("both",h)] for h in HARVEST_CLASSES)!=n:
                raise ValueError("Joint SIS+basal+DGV harvest strata do not reconcile")
            if not 0<=n<=min(sis_report["joint_valid_cells"],structure_report["joint_all_three_cells"]):
                raise ValueError("Five-product joint coverage exceeds component masks")
            if combined_cohort_counts["sis_only_both"]!=sis_report["joint_valid_cells"]:
                raise ValueError("SIS support differs from published same-cohort reference")
            if combined_cohort_counts["structure_all_three"]!=structure_report["joint_all_three_cells"]:
                raise ValueError("Basal/DGV support differs from published reference")
            joint_report={
               "status":"REAL_SIS_PINE_SPRUCE_BASAL_DGV2015_DGVSGD2_JOINT_25M_COVERAGE_NOT_GROWTH",
               "analysis_crs":"EPSG:3006","cell_size_m":25,
               "base_cells":nbase,"joint_all_five_valid_cells":n,
               "joint_all_five_valid_ha":n*.0625,
               "missing_at_least_one_cells":nbase-n,
               "sis_pine_spruce_joint_cells":sis_report["joint_valid_cells"],
               "basal_and_DGV2015_and_DGVSGD2_joint_cells":structure_report["joint_all_three_cells"],
               "joint_by_harvest_group":{h:combined_cohort_counts[("both",h)] for h in HARVEST_CLASSES},
               "raster_masks_evaluated_on_exact_same_pixels":True,
               "raster_grids_fully_reprojected_to_25m_EPSG3006":True,
               "joint_population_is_pilot_not_unbiased_municipal_total":True,
               "basal_zip_physical_unit_service_equivalence_verified":False,
               "SIS_physical_scale_and_source_year_verified":False,
               "DGV_represents_quadratic_mean_Dq":False,
               "source_is_modelled_not_measured_tree_growth":True,
               "new_biomass_v2_created":False,
            }
        incremental_report=None
        variable_screen_219=None
        spatial_stability_220=None
        balanced_result_221=None
        if args.balanced_blocks_221 and not args.spatial_stability_220:
            raise ValueError("PR221 requires earlier comparable spatial model results")
        if args.spatial_stability_220 and not args.basal_variable_screen_219:
            raise ValueError("PR220 requires same analysis as PR219")
        if args.basal_variable_screen_219 and not args.basal_incremental_218:
            raise ValueError("PR219 requires exact PR218 matching population")
        if args.basal_incremental_218:
            if joint_report is None:
                raise ValueError("Five source products are required for matched comparison")
            if int(basal_incremental_all.n.sum())!=joint_report["joint_all_five_valid_cells"]:
                raise ValueError("PR218 sample differs from PR214")
            if int(basal_incremental_control.n.sum())!=joint_report["joint_by_harvest_group"]["no_registered_2011_2018"]:
                raise ValueError("PR218 control sample differs from PR214")
            if args.balanced_blocks_221:
                balanced_result_221=analyze_balanced_blocks_221(balanced_blocks_221["all"],balanced_blocks_221["no_harvest"])
                if balanced_result_221["status"]=="REAL_BALANCED_WHOLE_20KM_BLOCK_REGRESSION_DIAGNOSTIC":
                    if balanced_result_221["all_joint_cells"]["cells"]!=joint_report["joint_all_five_valid_cells"]:
                        raise ValueError("PR221 all-cell population differs from PR214")
                    if balanced_result_221["no_registered_2011_2018"]["cells"]!=joint_report["joint_by_harvest_group"]["no_registered_2011_2018"]:
                        raise ValueError("PR221 no-event population differs from PR214")
            if args.spatial_stability_220:
                for size,cohorts in spatial_moments_220.items():
                    assert int(cohorts["all"].n.sum())==joint_report["joint_all_five_valid_cells"]
                    assert int(cohorts["no_harvest"].n.sum())==joint_report["joint_by_harvest_group"]["no_registered_2011_2018"]
                spatial_stability_220={
                    "status":"REAL_GEOGRAPHIC_BLOCK_SENSITIVITY_OF_MODELED_BIOMASS",
                    "EPSG":"EPSG:3006","cell_size_m":25,
                    "same_joint_cells_as_214_218_219":True,
                    "block_variants":{
                        str(size):{
                            "all_joint_cells":screen_biomass_variables_219(cohorts["all"],allow_unfit_full=True,block_m=size),
                            "no_registered_2011_2018":screen_biomass_variables_219(cohorts["no_harvest"],allow_unfit_full=True,block_m=size)
                        }
                        for size,cohorts in spatial_moments_220.items()
                    },
                    "no_independent_field_reference":True,
                    "model_v2_created":False
                }
            if args.basal_variable_screen_219:
                variable_screen_219={
                    "all_joint_cells":screen_biomass_variables_219(basal_incremental_all),
                    "no_registered_2011_2018":screen_biomass_variables_219(basal_incremental_control),
                    "matching_PR214_PR218":True,"model_v2_created":False}
            incremental_report={
                "status":"REAL_SAME_CELL_INCREMENTAL_BASAL_PREDICTIVE_DIAGNOSTIC_NOT_GROWTH",
                "all_joint_cells":report_basal_incremental(basal_incremental_all),
                "no_registered_2011_2018":report_basal_incremental(basal_incremental_control),
                "matched_with_PR214":True,"stand_age_not_controlled":True,
                "no_model_v2":True
            }
        basal_biomass_report=None
        if args.basal_biomass_same_cells:
            if joint_report is None:
                raise ValueError("Missing simultaneous SIS basal DGV mask")
            bands=[]
            total=0
            edges=[0,5,10,15,20,25,30,40,None]
            for h in HARVEST_CLASSES:
                for i in range(8):
                    v=basal_biomass_bins[(h,i)]
                    n=v["cells"]
                    total+=n
                    bands.append({
                       "harvest_class":h,
                       "G_raw_lower":edges[i],"G_raw_upper_exclusive":edges[i+1],
                       "cells":n,"area_ha":n*.0625,
                       "mean_G_raw":v["sum_G_raw"]/n if n else None,
                       "mean_biomass2015_source_density":v["sum_biomass2015_density"]/n if n else None,
                       "mean_biomass2018_source_density":v["sum_biomass2018_density"]/n if n else None,
                       "mean_2018_minus_2015_model_product_difference_density":v["sum_delta_density"]/n if n else None,
                    })
            if total!=joint_report["joint_all_five_valid_cells"]:
                raise ValueError("Every five-product valid raster cell must be in one basal bin and harvest group")
            for h in HARVEST_CLASSES:
                n=sum(row["cells"] for row in bands if row["harvest_class"]==h)
                if n!=joint_report["joint_by_harvest_group"][h]:
                    raise ValueError("Basal bins do not reconcile registered harvest groups")
            basal_biomass_report={
                "status":"REAL_SAME_FIVE_PRODUCT_CELLS_BASAL_BIOMASS_MODEL_PRODUCT_ASSOCIATION_NOT_GROWTH",
                "analysis_crs":"EPSG:3006","cell_size_m":25,
                "base_cells":joint_report["base_cells"],
                "matched_cells":total,
                "matched_area_ha":total*.0625,
                "basal_values_are_raw_model_pixels_not_certified_m2_per_ha":True,
                "biomass_2015_and_2018_are_separate_model_products_not_independent_growth":True,
                "biomass_products_are_not_independent_field_weighted_truth":True,
                "mean_biomass_source_density_is_not_historical_increment":True,
                "target_raster_grids_fully_reprojected_to_EPSG3006_25m":True,
                "sampling_is_not_municipal_total":True,
                "harvest_registration_absence_not_proof_no_harvest":True,
                "new_model_v2_created":False,
                "raw_basal_class_edges":[0,5,10,15,20,25,30,40,None],
                "rows":bands,
            }
        historical_report_225=history_coverage_225.report(historical_sources_225) if history_coverage_225 else None
        missingness_report_226=missingness_226.report() if missingness_226 else None
        if missingness_report_226 is not None and historical_report_225 is not None:
            c=historical_report_225["cohorts"]["five_structural_variables"]["counts"]
            if missingness_report_226["pilot_cells"]!=historical_report_225["cohorts"]["five_structural_variables"]["cells"]:
                raise ValueError("PR226 full sample count differs from PR225")
            if missingness_report_226["cohorts"]["2010_valid"]["cells"]!=c["biomass2010_valid"]:
                raise ValueError("PR226 2010 valid count differs from PR225")
            if missingness_report_226["cohorts"]["2010_missing"]["cells"]!=(
                    missingness_report_226["pilot_cells"]-c["biomass2010_valid"]):
                raise ValueError("PR226 2010 missing count differs from PR225")
        if historical_report_225 is not None:
            assert joint_report is not None
            if historical_report_225["cohorts"]["five_structural_variables"]["cells"]!=joint_report["joint_all_five_valid_cells"]:
                raise ValueError("PR225 cell intersection differs from verified PR214 population")
            if historical_report_225["cohorts"]["paired_biomass_species"]["cells"]!=counts["sample_paired_forest_biomass_and_species_cells"]:
                raise ValueError("PR225 and baseline matched cohort differ")
        fixed_report_235=fixed_backcast_235.report() if fixed_backcast_235 else None
        fixed_joint_report_237=fixed_joint_237.report() if fixed_joint_237 else None
        age2025_report_238=age2025_cohort_238.report() if age2025_cohort_238 else None
        post2018_report_239=post2018_age_239.report() if post2018_age_239 else None
        if post2018_report_239 is not None:
            if fixed_joint_report_237 is None or age2025_report_238 is None:
                raise ValueError('No verified original #237/#238 cohort to screen')
            if post2018_report_239['original_pilot_fixed_joint_cells']!=130623 or post2018_report_239['original_pilot_fixed_joint_cells']!=fixed_joint_report_237['exact_joint_fixed_overlap_cells']:
                raise ValueError('Post2018 history not matched to original #237 cells')
            if post2018_report_239['both2025_age_on_fixed']!=age2025_report_238['pine_and_spruce_valid_cells'] or post2018_report_239['both2025_age_on_fixed']!=120344:
                raise ValueError('Post2018 screened age not matched to verified original #238')
        if age2025_report_238 is not None:
            if fixed_joint_report_237 is None or age2025_report_238['matched_fixed_joint_237_cells']!=fixed_joint_report_237['exact_joint_fixed_overlap_cells']:
                raise ValueError('PR238 2025 age pixel population differs from exact PR237 verified cohort')
            if age2025_report_238['matched_fixed_joint_237_cells']!=130623:
                raise ValueError('PR238 source population has changed versus verified PR237')
        if fixed_joint_report_237 is not None:
            if joint_report is None or fixed_report_235 is None:
                raise ValueError('PR237 depends on source #214 and #235 reports')
            if fixed_joint_report_237['base_cells']!=counts['sample_paired_forest_biomass_and_species_cells'] or fixed_joint_report_237['base_cells']!=183407:
                raise ValueError('PR237 base source cohort does not reconcile')
            if fixed_joint_report_237['fixed235_cells']!=fixed_report_235['number_of_fixed_cells'] or fixed_joint_report_237['fixed235_cells']!=180126:
                raise ValueError('PR237 fixed source cohort does not reconcile')
            if fixed_joint_report_237['joint214_cells']!=joint_report['joint_all_five_valid_cells'] or fixed_joint_report_237['joint214_cells']!=132527:
                raise ValueError('PR237 previously verified SIS and structure source cohort does not reconcile')
        if fixed_report_235 is not None:
            if fixed_report_235['number_of_fixed_cells']>counts['sample_paired_forest_biomass_and_species_cells']:
                raise ValueError('PR235 fixed forest cohort exceeds source 2015/SGD2 cohort')
            if fixed_report_235['number_of_fixed_cells']+fixed_report_235['excluded_registered_harvest_cells']+fixed_report_235['excluded_invalid_or_missing_source_cells']!=counts['sample_paired_forest_biomass_and_species_cells']:
                raise ValueError('PR235 fixed cohort source partition does not reconcile')
        generation_report_234=generation_234.report() if generation_234 else None
        if generation_report_234 is not None:
            assert historical_report_225 is not None
            c=historical_report_225['cohorts']['five_structural_variables']['counts']
            if generation_report_234['same_cell_pairs']!=c['biomass2010_valid']:
                raise ValueError('PR234 ranks differ from PR225 genuine original 2010 pixel count')
            if generation_report_234['same_cell_pairs']!=116935:
                raise ValueError('PR234 source cohort unexpectedly changed; investigate before publish')
        postharvest_report_227=postharvest_227.report() if postharvest_227 else None
        if postharvest_report_227 is not None:
            for year in (2016,2017,2018):
                if postharvest_report_227["years"][str(year)]["registered_event_summary"]["cells"]!=(
                    sum(scan_counts[(str(year),label)] for label in (
                        "missing_scan_metadata","scan_before_event_nominal",
                        "scan_after_event_nominal","within_30d_or_mixed","no_matching_timing_flag"))):
                    raise ValueError("PR227 harvest-by-scan strata differ from verified PR198 source population")
        sgd3_report_244=sgd3_244.report() if sgd3_244 is not None else None
        sgd3_report_245=sgd3_245.report() if sgd3_245 is not None else None
        sgd3_report_246=sgd3_246.report() if sgd3_246 is not None else None
        sgd3_report_247=sgd3_247.report() if sgd3_247 is not None else None
        biomass_models_report_248=biomass_models_248.report() if biomass_models_248 is not None else None
        marine_coast_report_261=marine_coast_261.report() if marine_coast_261 is not None else None
        north_south_land_report_263=marine_coast_261.report_land_north_south() if args.north_south_land_263 else None
        age2010_report_254=age2010_254.report() if age2010_254 is not None else None
        paired_age_report_255=paired_age_255.report() if paired_age_255 is not None else None
        triple_age_report_256=historical_triple_256.report() if historical_triple_256 is not None else None
        midpoint_report_257=midpoint_257.report() if midpoint_257 is not None else None
        report={
            "status":"REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "nmd_original_crs":"EPSG:3006","nmd_original_resolution_m":10,
            "nmd_binary_classes_before_reprojection":True,
            "forest_threshold_source_fraction":.5,
            "forest_known_fraction_required":.99,
            "biomass2015_native_cell_m":12.5,"biomass2018_native_cell_m":10.,
            "2015_species_native_cell_m":12.5,
            "source_2010_biomass_species_or_age_used":False,
            "2010_reference_may_be_used_after_independent_model":True,
            "actual_2015_2018_modelled_biomass_same_cells":True,
            "biomass_product_difference_is_measured_growth":False,
            "sample_is_unbiased_municipal_total":False,
            "sampled_block_windows":windows,"sampling_stride":args.stride,
            "no_registered_harvest_proves_no_harvest":False,
            "same_cell_mask_comparable_to_v1_population":False,
            "new_versioned_biomass_v2_created":False,
            "species_2015_source_model_are_independent_field_observations":False,
            "harvest_strata_with_different_stand_history_not_combined_for_backcast":True,
            "source_2015_2018_biomass_component_equivalence_verified":False,
            "original_nmd_crop_metadata":nmd_meta,
            "historical_pixelwise_coverage_225":historical_report_225,
            "biomass2010_missingness_226":missingness_report_226,
            "slu_model_generation_ordinal_234":generation_report_234,
            "cellwise_fixed_noharvest_backcast_235":fixed_report_235,
            "fixed_noharvest_joint_sis_structure_overlap_237":fixed_joint_report_237,
            "age2025_fixed_joint_support_238":age2025_report_238,
            "post2018_registered_harvest_age_screen_239":post2018_report_239,
            "sgd3_2025_scan_same_cells_244":sgd3_report_244,
            "sgd3_harvest_age_decomposition_245":sgd3_report_245,
            "sgd3_2025_actual_harvest_vs_scan_index_246":sgd3_report_246,
            "sgd3_no_harvest_ages_sis_spatial_blocks_247":sgd3_report_247,
            "biomass_2025_three_model_decision_248":biomass_models_report_248,
            "marine_coast_distance_261":marine_coast_report_261,
            "nmd_strict_land_north_south_263":north_south_land_report_263,
            "historical_age2010_exact_248_cohort_254":age2010_report_254,
            "paired_model_age2010_2025_diagnostic_255":paired_age_report_255,
            "historical_age2000_2005_2010_consistency_256":triple_age_report_256,
            "historical_2005_midpoint_same_cells_257":midpoint_report_257,
            "postharvest_modelled_biomass_227":postharvest_report_227,
            "sis_raw_values_same_biomass_cohort":sis_report,
            "joint_sis_basal_dgv_cohort":joint_report,
            "basal_biomass_five_product_profile":basal_biomass_report,
            "basal_incremental_spatial_cv_218":incremental_report,
            "biomass_variable_screen_219":variable_screen_219,
            "biomass_spatial_stability_220":spatial_stability_220,
            "biomass_balanced_block_validation_221":balanced_result_221,
            "basal_diameter_same_biomass_cohort":structure_report,
            "scan_vs_harvest_metadata_same_cells":scan_time_report,
            "harvest_vs_control_two_factor_reference":{
                "status":"REAL_SAME_CELL_SPECIES_AND_2015_VOLUME_BIN_REFERENCE_NOT_FELLED_MASS",
                "all_2015_and_2018_biomass_cells_are_identical_within_strata":True,
                "2015_volume_is_modelled_not_measured":True,
                "only_species_and_start_volume_controlled":True,
                "stand_age_site_quality_spatial_context_not_controlled":True,
                "same_modelled_species_share_decile_as_previous_PR":True,
                "no_recorded_event_does_not_prove_undisturbed":True,
                "product_definition_and_scan_timing_still_unverified":True,
                "actual_harvest_tonnes_estimated":False,
                "independent_biomass_ground_truth":False,
                "source_2010_biomass_or_age_used":False,
                "same_population_as_backcast_v1":False,
                "2015_total_volume_raw_bin_edges":list(VOLUME_BINS_2015_RAW[:-1])+[None],
                "rows_by_group_and_joint_bin":joint_rows,
            },
            "harvest_vs_no_registered_event_product_reference":{
                "status":"REAL_2015_2018_MODEL_PRODUCT_CHANGE_BY_SPRUCE_BIN_NOT_CAUSAL_HARVEST",
                "comparison_2015_and_2018_on_identical_source_cells":True,
                "no_recorded_event_not_equivalent_to_no_actual_harvest":True,
                "2010_species_or_biomass_used":False,
                "same_species_bin_is_not_matched_age_or_site_quality":True,
                "biomass_product_ratio_is_not_true_growth":True,
                "2018_acquisition_vs_harvest_order_not_verified":True,
                "biomass_felled_tTS_calculated":False,
                "biological_harvest_intensity_inferred":False,
                "selection_is_nonprobability_spatial_pilot":True,
                "same_cell_population_as_v1":False,
                "rows_by_group_and_2015_spruce_fraction_decile":reference_strata,
            },
            "reference_stock_at_later_registered_harvest":{
                "status":"MODELLED_2015_STANDING_STOCK_AT_LATER_REGISTERED_HARVEST_NOT_FELLED_MASS",
                "source_is_2015_modelled_biomass":True,
                "harvest_source_is_real_Avvdatum":True,
                "source_2015_anchor_known_before_registered_2016_to_2018_event_year":True,
                "source_2015_biomass_is_measured_pre_harvest_volume":False,
                "estimate_felled_dry_biomass":False,
                "multi_year_events_must_not_be_doubly_counted":True,
                "unknown_within_year_acquisition_order":True,
                "no_2011_to_2015_event_accepted_in_pre_reference_group":True,
                "estimated_stump_or_slash_removal":False,
                "analysis_population_not_municipal_total":True,
                "events_2016_to_2018":yearwise_2015_standing_reference,
                "unique_cell_event_multiplicity":dict(preharvest_multiyear),
            },
            "annual_historical_eligibility":{
                "status":"REAL_REGISTERED_HARVEST_YEARWISE_COHORT_FILTER_NOT_BIOMASS_CHANGE",
                "based_on_real_avvdatum_yearbits":True,
                "exclude_event_year_after_target_through_anchor_inclusive":True,
                "missing_record_does_not_prove_no_harvest":True,
                "calendar_year_may_differ_from_acquisition_day":True,
                "not_independent_2003_2010_forest_mask":True,
                "not_a_growth_or_mortality_model":True,
                "not_a_calculated_harvested_volume":True,
                "population_is_pilot_not_v1":True,
                "anchored_annual_series":registered_timeline,
            },
            "counts":dict(counts),
            "strata":results,
        }
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                               encoding="utf-8")
        print("SAME_CELL_2015_SPECIES_2015_2018_BIOMASS_QA",json.dumps({
            "matched":counts["sample_paired_forest_biomass_and_species_cells"],
            "windows":windows,
            "harvest_strata":{k:counts["sample_"+k] for k in HARVEST_CLASSES},
            "no_new_biomass_v2":True
        }))
        return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--timeline",required=True,type=Path)
    p.add_argument("--biomass2010",type=Path)
    p.add_argument("--age2010-254",type=Path)
    p.add_argument("--marine-coast-261",type=Path)
    p.add_argument("--coastal-adjusted-262",action="store_true")
    p.add_argument("--north-south-land-263",action="store_true")
    p.add_argument("--north-south-block-264",action="store_true")
    p.add_argument("--age2000-256",type=Path)
    p.add_argument("--age2005-256",type=Path)
    p.add_argument("--historical-pixels-225",action="store_true")
    p.add_argument("--missing-biomass2010-226",action="store_true")
    p.add_argument("--slu-method-sensitivity-234",action="store_true")
    p.add_argument("--fixed-backcast-235",action="store_true")
    p.add_argument("--fixed-joint-237",action="store_true")
    p.add_argument("--age2025-fixed-cohort-238",action="store_true")
    p.add_argument("--post2018-events-239",type=Path)
    p.add_argument("--sgd3-biomass-244",type=Path)
    p.add_argument("--sgd3-index-dates-244",type=Path)
    p.add_argument("--sgd3-timing-flags-246",type=Path)
    p.add_argument("--postharvest-modelled-biomass-227",action="store_true")
    p.add_argument("--nmd",required=True,type=Path)
    p.add_argument("--biomass2015",required=True,type=Path)
    p.add_argument("--biomass2018",required=True,type=Path)
    p.add_argument("--workdir",required=True,type=Path)
    p.add_argument("--report",required=True,type=Path)
    p.add_argument("--stride",type=int,default=3)
    p.add_argument("--scan-flags",type=Path)
    p.add_argument("--basal-diameter-same-cohort",action="store_true")
    p.add_argument("--sis-same-cohort",action="store_true")
    p.add_argument("--sis-basal-dgv-joint",action="store_true")
    p.add_argument("--basal-biomass-same-cells",action="store_true")
    p.add_argument("--basal-incremental-218",action="store_true")
    p.add_argument("--basal-variable-screen-219",action="store_true")
    p.add_argument("--spatial-stability-220",action="store_true")
    p.add_argument("--balanced-blocks-221",action="store_true")
    a=p.parse_args()
    if not 1<=a.stride<=16:raise ValueError("Invalid spatial stride")
    a.workdir.mkdir(parents=True,exist_ok=True)
    analyze(a)
if __name__=="__main__":
    main()
