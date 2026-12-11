#!/usr/bin/env python3
"""PR304: official pine/spruce site-index H100 on the identical registered cut cells.

Every selected 25m cell has an original 2010 age estimate (native EPSG3021)
which is warped in full to EPSG3006, 25m. Actual Avvdatum year is used to
project this PRE-event modeled age. Exclude cells with registered cut 2010–14
or undated earlier polygons because 2010 stand continuity is unverified.
Not a field-measured mean, and excludes unrecorded or 2026 events.
"""
import argparse,contextlib,json,zipfile
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from audit_full_city_historical_harvest_270 import FOREST_MIN,KNOWN_MIN,WATER_MAX,check_coordinate_system
from fetch_and_compare_biomass_native import matches_expected_crs
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_sis_norrbotten_raster_headers import FEEDS,source_url
from audit_sis_norrbotten_zip_structure import HTTPRangeFile

YEARS=range(2015,2026)
SI_BANDS=((0,15,'under15'),(15,20,'15_19'),(20,25,'20_24'),(25,30,'25_29'),(30,60,'30plus'))
def first_year(bits,first,last):
    out=np.full(bits.shape,9999,dtype="int16")
    for year in range(first,last+1):
        bit=np.uint32(1<<(year-first))
        out=np.where(((bits.astype("uint32")&bit)!=0)&(out==9999),year,out)
    return out

def main():
    parser=argparse.ArgumentParser()
    for arg in ("historical_timeline","post_timeline","nmd","age2010","volume2010",
                "pine2010","spruce2010","workdir","output"):
        parser.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    opt=parser.parse_args()
    opt.workdir.mkdir(parents=True,exist_ok=True)
    by_year=defaultdict(Counter)
    blocks=defaultdict(Counter)
    counts=Counter()
    strata=defaultdict(Counter)
    per_year_strata=defaultdict(Counter)
    spatial_species=defaultdict(Counter)
    sis_groups=defaultdict(Counter)
    sis_spatial=defaultdict(Counter)
    sis_source_meta={}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.zip,.tif,.tiff',
        GDAL_HTTP_MAX_RETRY='3',GDAL_HTTP_TIMEOUT='45',GDAL_CACHEMAX=256):
      with contextlib.ExitStack() as st:
        old=st.enter_context(rasterio.open(opt.historical_timeline))
        post=st.enter_context(rasterio.open(opt.post_timeline))
        native=st.enter_context(rasterio.open(opt.nmd))
        age=st.enter_context(rasterio.open(opt.age2010))
        volume=st.enter_context(rasterio.open(opt.volume2010))
        pine=st.enter_context(rasterio.open(opt.pine2010))
        spruce=st.enter_context(rasterio.open(opt.spruce2010))
        check_coordinate_system(old,25,"2003-2018 Avvdatum")
        check_coordinate_system(post,25,"2019-2025 Avvdatum")
        check_coordinate_system(native,10,"NMD2018")
        if old.count!=4 or old.tags().get("YEAR_ZERO")!="2003" or old.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Original registered harvest source invalid")
        if post.count!=1 or post.tags().get("YEAR_ZERO")!="2019" or post.tags().get("YEAR_FIELD")!="Avvdatum":
            raise ValueError("Post2018 registered harvest source invalid")
        if (old.width!=post.width or old.height!=post.height or old.transform!=post.transform
            or old.crs!=post.crs):
            raise ValueError("Both dated event rasters must share exact EPSG3006 grid")
        for ds,label in ((age,"AGE2010"),(volume,"TOTALVOL2010"),(pine,"PINEVOL2010"),(spruce,"SPRUCEVOL2010")):
            if (not matches_expected_crs(ds.crs,3021) or ds.count!=1
                or ds.nodata is None or any(abs(z-25)>.05 for z in ds.res)):
                raise ValueError(f"{label} source native grid is not EPSG3021/25m")
        make_indicators(native,opt.workdir/"nmd_native_299.tif",old.bounds)
        indicator=st.enter_context(rasterio.open(opt.workdir/"nmd_native_299.tif"))
        make_water_indicators_263(native,indicator,opt.workdir/"nmd_water_native_299.tif")
        nativewater=st.enter_context(rasterio.open(opt.workdir/"nmd_water_native_299.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,resampling=Resampling.average,dtype="float32"))
        aged=st.enter_context(WarpedVRT(age,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,src_nodata=age.nodata,nodata=-9999,
            resampling=Resampling.nearest,dtype="float32"))
        vold=st.enter_context(WarpedVRT(volume,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,src_nodata=volume.nodata,nodata=-9999,
            resampling=Resampling.average,dtype="float32"))
        pind=st.enter_context(WarpedVRT(pine,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,src_nodata=pine.nodata,nodata=-9999,
            resampling=Resampling.average,dtype="float32"))
        sprd=st.enter_context(WarpedVRT(spruce,crs=old.crs,transform=old.transform,
            width=old.width,height=old.height,src_nodata=spruce.nodata,nodata=-9999,
            resampling=Resampling.average,dtype="float32"))
        # Read both real Norrbotten site-index maps on all identical 25m cells.
        # Neither map is silently assigned to an inferred site-indicating species.
        sis={}
        for kind,(feed,filename) in FEEDS.items():
            remote=source_url(feed,filename)
            with zipfile.ZipFile(HTTPRangeFile(remote)) as z:
                members=[i.filename for i in z.infolist()
                    if not i.is_dir() and i.filename.lower().endswith(('.tif','.tiff'))]
            if len(members)!=1 or members[0].startswith('/') or '..' in members[0].split('/'):
                raise ValueError(f'Unsafe or ambiguous SIS county archive: {filename}')
            original_sis=st.enter_context(rasterio.open('/vsizip//vsicurl/'+remote+'/'+members[0]))
            if (not matches_expected_crs(original_sis.crs,3006)
                or original_sis.count!=1 or original_sis.nodata is None
                or any(abs(z-10)>.05 for z in original_sis.res)
                or original_sis.scales[0]!=1 or original_sis.offsets[0]!=0):
                raise ValueError(f'SIS {kind} 10m source header differs from expected H100 encoding')
            sis_source_meta[kind]={
               'archive':filename,'member':members[0],'crs':'EPSG:3006',
               'native_resolution_m':10,'native_nodata':float(original_sis.nodata),
               'native_dtype':original_sis.dtypes[0],
               'native_scale':float(original_sis.scales[0]),
               'native_offset':float(original_sis.offsets[0]),
               'file_identity_with_2026_product_release_proven':False}
            sis[kind]=st.enter_context(WarpedVRT(original_sis,
               crs=old.crs,transform=old.transform,width=old.width,height=old.height,
               src_nodata=original_sis.nodata,nodata=-9999,
               resampling=Resampling.nearest,dtype='float32'))
        for _,window in old.block_windows(1):
            area=old.read(3,window=window)!=0
            if not area.any():continue
            f=forest.read([1,4],window=window)
            waterfr=water.read([1,2],window=window)
            strict=(area&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                &(waterfr[0]<=WATER_MAX)&(waterfr[1]<=WATER_MAX))
            counts["strict_nmd2018_cells"]+=int(strict.sum())
            if not strict.any():continue
            original=old.read(1,window=window).astype("uint32")
            new=post.read(1,window=window).astype("uint32")
            undated=old.read(2,window=window)!=0
            if ((original[strict]>>np.uint32(16))!=0).any() or ((new[strict]>>np.uint32(7))!=0).any():
                raise ValueError("Unexpected event bits outside permitted years")
            # Earliest recorded 2015..2018 or 2019..2025, keeping each cell once.
            first_old=np.full(original.shape,9999,dtype="int16")
            for year in range(2015,2019):
                first_old=np.where(((original&np.uint32(1<<(year-2003)))!=0)&(first_old==9999),year,first_old)
            first_post=first_year(new,2019,2025)
            first=np.minimum(first_old,first_post)
            # Original 2010 AGE could be recorded after a 2010–2014 harvest.
            # Exclude to avoid treating potentially postcut age as 2010 preharvest age.
            prior_mask=np.uint32(sum(1<<(year-2003) for year in range(2010,2015)))
            interrupted=(original&prior_mask)!=0
            eligible=strict&(first<9999)&~undated
            ageval=np.ma.asarray(aged.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            volval=np.ma.asarray(vold.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            pineval=np.ma.asarray(pind.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            spruceval=np.ma.asarray(sprd.read(1,window=window,masked=True),dtype="float64").filled(np.nan)
            ageok=np.isfinite(ageval)&(ageval>0)&(ageval<300)
            volok=np.isfinite(volval)&(volval>=20)
            species_ok=volok&np.isfinite(pineval)&(pineval>=0)&np.isfinite(spruceval)&(spruceval>=0)
            species_ok &= (pineval+spruceval<=volval*1.2)
            species=np.full(ageval.shape,3,dtype="uint8")
            species=np.where(species_ok,2,species)
            species=np.where(species_ok&(pineval>=.60*volval),0,species)
            species=np.where(species_ok&(spruceval>=.60*volval),1,species)
            # Both species cannot reach >=60% with coherent components.
            if np.any(species_ok&(pineval>=.60*volval)&(spruceval>=.60*volval)):
                raise ValueError("Contradictory 2010 species volume classification")
            # Remote SIS rasters are sampled only on blocks with eligible cuts.
            has_event=strict&(first>=2015)&(first<=2025)&~undated&~interrupted&ageok
            if has_event.any():
                sis_values={key:np.ma.asarray(vrt.read(1,window=window,masked=True),
                    dtype='float64').filled(np.nan) for key,vrt in sis.items()}
            else:
                sis_values={key:np.full(original.shape,np.nan,dtype='float64') for key in sis}
            sis_band={}
            for key,vals in sis_values.items():
                index=np.full(vals.shape,-1,dtype='int8')
                for i,(lo,hi,_) in enumerate(SI_BANDS):
                    index=np.where(np.isfinite(vals)&(vals>=lo)&(vals<hi),i,index)
                sis_band[key]=index
            rr,cc=np.indices(original.shape)
            eb=np.floor((old.transform.c+(window.col_off+cc+.5)*25)/20000).astype("int32")
            nb=np.floor((old.transform.f-(window.row_off+rr+.5)*25)/20000).astype("int32")
            for year in YEARS:
                event=eligible&(first==year)
                if not event.any():continue
                safe=event&~interrupted
                usable=safe&ageok
                pair=usable&volok
                ages=ageval+(year-2010)
                bucket=by_year[year]
                bucket["registered_cut_cells_strict_NMD2018"]+=int(event.sum())
                bucket["excluded_known_intervening_2010_2014_event"]+=int((event&interrupted).sum())
                bucket["valid_pre_event_2010_age"]+=int(usable.sum())
                bucket["valid_same_cell_2010_volume"]+=int(pair.sum())
                if usable.any():
                    bucket["sum_estimated_age_at_first_registered_cut"]+=float(ages[usable].sum(dtype="float64"))
                    bucket["sum_squared_age_at_first_registered_cut"]+=float(np.square(ages[usable]).sum(dtype="float64"))
                    for mn,mx,k in ((0,65,"under65"),(65,80,"65_79"),(80,100,"80_99"),(100,999,"100plus")):
                        bucket["age_class_"+k]+=int((usable&(ages>=mn)&(ages<mx)).sum())
                if pair.any():
                    bucket["sum_same_cell_2010_source_volume"]+=float(volval[pair].sum(dtype="float64"))
                # Identical pre-event 2010 age and source species volumes.
                for klass,name in ((0,"pine_dominant"),(1,"spruce_dominant"),
                                   (2,"other_or_mixed"),(3,"unknown_species")):
                    mask=usable&(species==klass)
                    n=int(mask.sum())
                    if not n:continue
                    for dest in (strata[name],per_year_strata[(year,name)]):
                        dest["cells"]+=n
                        dest["sum_projected_age"]+=float(ages[mask].sum(dtype="float64"))
                        dest["sum_age_sq"]+=float(np.square(ages[mask]).sum(dtype="float64"))
                        dest["sum_raw_age2010"]+=float(ageval[mask].sum(dtype="float64"))
                        if klass!=3:
                            dest["sum_pine_share_totalvolume"]+=float((pineval[mask]/volval[mask]).sum(dtype="float64"))
                            dest["sum_spruce_share_totalvolume"]+=float((spruceval[mask]/volval[mask]).sum(dtype="float64"))
                        for low,high,bname in ((0,65,"under65"),(65,80,"65_79"),(80,100,"80_99"),(100,999,"100plus")):
                            dest["age_"+bname]+=int((ages[mask]>=low).astype("int32").dot((ages[mask]<high).astype("int32")))
                # For each 2010 species group, use each site-index map separately.
                for cls,name in ((0,'pine_dominant'),(1,'spruce_dominant'),
                    (2,'other_or_mixed'),(3,'unknown_species')):
                    species_age=usable&(species==cls)
                    for key in ('pine','spruce'):
                        index=sis_band[key]
                        for band in (-1,0,1,2,3,4):
                            selected=species_age&(index==band)
                            n=int(selected.sum())
                            if not n:continue
                            label='missing_or_outside_H100' if band==-1 else SI_BANDS[band][2]
                            dest=sis_groups[(name,key,label)]
                            dest['cells']+=n
                            dest['sum_projected_age']+=float(ages[selected].sum(dtype='float64'))
                            if band>=0:
                                dest['sum_H100']+=float(sis_values[key][selected].sum(dtype='float64'))
                # Compare same H100 map, band, year and 20km block.
                for bx,by in np.unique(np.column_stack((eb[usable],nb[usable])),axis=0):
                    local=usable&(eb==bx)&(nb==by)
                    for cls,name in ((0,'pine_dominant'),(1,'spruce_dominant')):
                        cohort=local&(species==cls)
                        if not cohort.any():continue
                        for key in ('pine','spruce'):
                            for band in range(len(SI_BANDS)):
                                selected=cohort&(sis_band[key]==band)
                                n=int(selected.sum())
                                if not n:continue
                                dest=sis_spatial[(year,int(bx),int(by),key,band,name)]
                                dest['cells']+=n
                                dest['sum_age']+=float(ages[selected].sum(dtype='float64'))
                # Independently tabulate the original identical cut cells
                # by harvest year, 20 km analysis block, and pre-event species.
                # This allows comparisons WITHOUT mixing different cut years.
                for bx,by in np.unique(np.column_stack((eb[usable],nb[usable])),axis=0):
                    local=usable&(eb==bx)&(nb==by)
                    for klass,name in ((0,"pine_dominant"),(1,"spruce_dominant"),
                                       (2,"other_or_mixed"),(3,"unknown_species")):
                        selected=local&(species==klass)
                        if not selected.any():continue
                        c=spatial_species[(year,int(bx),int(by),name)]
                        c["cells"]+=int(selected.sum())
                        c["sum_age"]+=float(ages[selected].sum(dtype="float64"))
                for bx,by in np.unique(np.column_stack((eb[event],nb[event])),axis=0):
                    m=event&(eb==bx)&(nb==by)
                    u=m&~interrupted&ageok
                    block=blocks[(year,int(bx),int(by))]
                    block["registered"]+=int(m.sum())
                    block["valid"]+=int(u.sum())
                    if u.any():block["sum_age"]+=float(ages[u].sum(dtype="float64"))
    if counts["strict_nmd2018_cells"]!=1425058:
        raise ValueError("Changed forest cohort from verified PR270")
    result={}
    overall=Counter()
    for year in YEARS:
        c=by_year[year]
        n=c["valid_pre_event_2010_age"]
        alln=c["registered_cut_cells_strict_NMD2018"]
        overall.update(c)
        result[str(year)]={
          **dict(c),
          "registered_area_ha":alln*.0625,
          "usable_area_ha":n*.0625,
          "mean_estimated_pre_event_age":c["sum_estimated_age_at_first_registered_cut"]/n if n else None,
          "age_source_year":2010,
          "age_projection_years":year-2010
        }
    valid=overall["valid_pre_event_2010_age"]
    nregistered=overall["registered_cut_cells_strict_NMD2018"]
    if valid<=0:raise ValueError("No verifiable age samples")
    mean=overall["sum_estimated_age_at_first_registered_cut"]/valid
    # Species partitions must exactly reproduce PR299 first-cut age cohort.
    if sum(c["cells"] for c in strata.values())!=valid:
        raise ValueError("Species cohort is not identical to #299 age-valid cohort")
    def finalize(c):
        n=c["cells"]
        return {"cells":n,"area_ha":n*.0625,"mean_projected_felling_age":c["sum_projected_age"]/n if n else None,
                "mean_original_age2010":c["sum_raw_age2010"]/n if n else None,
                "mean_pine_share_of_original_totalvolume":c["sum_pine_share_totalvolume"]/n if n and c["sum_pine_share_totalvolume"] else None,
                "mean_spruce_share_of_original_totalvolume":c["sum_spruce_share_totalvolume"]/n if n and c["sum_spruce_share_totalvolume"] else None,
                "age_distribution":{k:c["age_"+k] for k in ("under65","65_79","80_99","100plus")}}
    group_results={k:finalize(strata[k]) for k in ("pine_dominant","spruce_dominant","other_or_mixed","unknown_species")}
    year_group_results={str(year):{k:finalize(per_year_strata[(year,k)]) for k in group_results} for year in YEARS}
    # Only cross-species comparisons inside exactly the SAME temporal and
    # geographic stratum are comparable. Minimum 30 cells per species/year/block;
    # small spruce cells remain reported but are NOT interpreted as evidence.
    paired=[]
    grouped={}
    for (year,bx,by,name),c in spatial_species.items():
        grouped.setdefault((year,bx,by),{})[name]=c
    for (year,bx,by),members in sorted(grouped.items()):
        pine=members.get("pine_dominant",Counter())
        spruce=members.get("spruce_dominant",Counter())
        pn=int(pine["cells"]);sn=int(spruce["cells"])
        enough=pn>=30 and sn>=30
        paired.append({
          "cut_year":year,"east_block":bx,"north_block":by,
          "pine_cells":pn,"spruce_cells":sn,
          "pine_mean_projected_age":pine["sum_age"]/pn if pn else None,
          "spruce_mean_projected_age":spruce["sum_age"]/sn if sn else None,
          "spruce_minus_pine_age_years":spruce["sum_age"]/sn-pine["sum_age"]/pn if enough else None,
          "minimum_30_cells_per_species_satisfied":enough})
    block_matched=[r for r in paired if r["minimum_30_cells_per_species_satisfied"]]
    # The existing SIS source crosswalk documented in #200 does not establish
    # observation year or physical units. Never treat a raw model code as a
    # defensible historical site-index bin in a 2015-2025 cohort.
    sis_source=json.loads(Path("docs/data/biomass_sis_source_reconciliation_200.json").read_text(encoding="utf-8"))
    if sis_source["source_years_or_physical_SI_units_validated"] is not False:
        raise ValueError("SIS provenance gate changed: re-audit before linking")
    source303=json.loads(Path('docs/data/biomass_sis_source_reconciliation_200.json').read_text(encoding='utf-8'))
    assert source303['analysis_target_crs']=='EPSG:3006'
    assert all(source303['sources'][k]['official_county_header_verified'] for k in ('pine','spruce'))
    rows=[]
    for (name,key,band),c in sorted(sis_groups.items()):
        n=int(c['cells'])
        rows.append({'species_2010':name,'SIS_tree':key,'H100_band':band,'cells':n,
            'area_ha':n*.0625,'mean_age_at_registered_cut':c['sum_projected_age']/n if n else None,
            'mean_H100_on_valid_pixels_m':c['sum_H100']/n if n and band!='missing_or_outside_H100' else None})
    for key in ('pine','spruce'):
        for name in ('pine_dominant','spruce_dominant','other_or_mixed','unknown_species'):
            nn=sum(x['cells'] for x in rows if x['species_2010']==name and x['SIS_tree']==key)
            if nn!=strata[name]['cells']:
                raise ValueError(f'SIS source coverage does not partition #299 valid age cells: {name} {key}')
    matched=[]
    for (year,bx,by,key,band,name),c in sorted(sis_spatial.items()):
        if name!='pine_dominant':continue
        other=sis_spatial.get((year,bx,by,key,band,'spruce_dominant'),Counter())
        pn=c['cells'];sn=other['cells']
        if pn>=30 and sn>=30:
            matched.append({'cut_year':year,'east_block':bx,'north_block':by,
                'same_site_index_map':key,'same_H100_band':SI_BANDS[band][2],
                'pine_cells':pn,'spruce_cells':sn,
                'pine_mean_age':c['sum_age']/pn,
                'spruce_mean_age':other['sum_age']/sn,
                'spruce_minus_pine_age_years':other['sum_age']/sn-c['sum_age']/pn})
    result2026_known=False
    out={
      "status":"REAL_NORRBOTTEN_SIS_H100_ON_EXACT_2015_2025_CUT_CELLS_304_NOT_CAUSAL",
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "SIS_native_crs":"EPSG:3006","SIS_native_cell_size_m":10,
      "SIS_25m_analysis_grids_fully_reprojected":True,
      "SIS_source_metadata":sis_source_meta,
      "SIS_H100_metres_documented_by_product_description_303":True,
      "SIS_exact_source_version_identical_to_product_description_proven":False,
      "SIS_not_causal_growth_or_felling_age":True,
      "SIS_missing_values_never_reclassified_as_low_productivity":True,
      "SIS_H100_bands_m":[[x[0],x[1]] for x in SI_BANDS],
      "same_age_valid_299_cut_cells_by_species_and_SIS":rows,
      "same_year_20km_block_same_index_SIS_comparisons_min_30_each":matched,
      "matched_SIS_year_block_strata_count":len(matched),
      "separate_species_felling_age_model_approved":False,
      "dominance_source_year":2010,
      "dominance_definition":"PINEVOL or SPRUCEVOL >=60% of original TOTALVOL2010 and valid total >=20",
      "dominance_original_crs":"EPSG:3021",
      "dominance_original_rasters_fully_reprojected_to_analysis_crs":True,
      "classification_after_harvest_used":False,
      "species_age_model_independently_field_validated":False,
      "species_is_exactly_age_valid_cohort":True,
      "spatial_comparability_same_cut_year_and_20km_block":paired,
      "spatial_matched_blocks_minimum_30_each":len(block_matched),
      "spatial_matched_cut_cells_pine":sum(r["pine_cells"] for r in block_matched),
      "spatial_matched_cut_cells_spruce":sum(r["spruce_cells"] for r in block_matched),
      "SIS_historic_observation_year_verified":False,
      "SIS_physical_units_verified":False,
      "SIS_historical_bins_result":None,
      "SIS_historical_bins_reason":"The Norrbotten SIS products are raster-header verified but their observation year/physical units and historic comparability have not been independently established, see #200/#286. Do not assign retrospective SIS classes.",
      "cross_species_age_difference_controls_for_SIS":False,
      "aggregate_gran_age_115_is_accepted_growth_assumption":False,
      "by_species_2010":group_results,
      "by_year_and_species":year_group_results,
      "age_native_crs":"EPSG:3021","age_native_resolution_m":25,
      "full_original_age_raster_reprojected_to_analysis_grid":True,
      "years_included":[2015,2025],
      "registered_harvest_source_years":[2003,2025],
      "2026_harvest_records_verified_complete":result2026_known,
      "original_age_source_year":2010,
      "original_age_product_is_model_not_field_measured":True,
      "single_source_year_2010_reduces_cross_generation_method_break":True,
      "biomass_products_2015_and_2018_are_age_observations":False,
      "post2018_registered_harvest_complete":False,
      "unregistered_harvest_proven_absent":False,
      "intervening_known_2010_2014_cuts_excluded":True,
      "2025_age_on_harvested_pixels_backcast_to_pre_cut":False,
      "harvest_type_final_felling_vs_thinning_verified":False,
      "historical_forest_state_for_2015_verified":False,
      "estimated_age_is_actual_harvest_age":False,
      "cell_means_are_area_weighted_for_equal_25m_raster_cells":True,
      "strict_nmd2018_forest_cells":counts["strict_nmd2018_cells"],
      "by_harvest_year":result,
      "overall":{
         "registered_event_cells_on_strict_NMD2018":nregistered,
         "registered_event_area_ha":nregistered*.0625,
         "usable_pre_event_age_cells":valid,
         "usable_area_ha":valid*.0625,
         "valid_fraction_registered":valid/nregistered,
         "mean_projected_age_at_first_registered_cut_years":mean,
         "source_age2010_coverage_and_event_continuity_screen_not_field_validation":True,
         "age_10yr_lower_sensitivity_years":mean-10,
         "age_10yr_upper_sensitivity_years":mean+10,
         "10year_shift_is_assumption_not_confidence_interval":True,
         "mean_age2010_raw_on_selected_pixels":(overall["sum_estimated_age_at_first_registered_cut"]-
             sum((year-2010)*by_year[year]["valid_pre_event_2010_age"] for year in YEARS))/valid
       },
      "spatial_20km_blocks":[{"cut_year":yr,"east_block":x,"north_block":y,
         "registered_cells":c["registered"],"valid_pre_event_age_cells":c["valid"],
         "projected_mean_age":c["sum_age"]/c["valid"] if c["valid"] else None}
         for (yr,x,y),c in sorted(blocks.items())],
      "decision":"Report within-same-year and 20km block pine/spruce comparisons only when each group has >=30 cells. Treat original 2010 species and age as model products. SIS is gated because source year and meaning not independently verified. Do not change V3 or infer a pine/spruce-specific felling age without site index and independent validation."
    }
    opt.output.parent.mkdir(parents=True,exist_ok=True)
    opt.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_REGISTERED_2015_2025_SPECIES_AGE_304",json.dumps(group_results,ensure_ascii=False))
    print("PASS_IDENTICAL_299_AGE_COHORT_301",valid,nregistered,mean)
    print("PASS_REAL_SIS_304_COHORT_PARTITION",len(rows),len(matched))
    print("PR304_SIS_GROUPS",json.dumps([r for r in rows if r['species_2010'] in ('pine_dominant','spruce_dominant')],ensure_ascii=False))
    print("PR304_MATCHED_SIS",json.dumps(matched,ensure_ascii=False))
    for year in YEARS:
        row=result[str(year)]
        print("PR300_YEAR",year,row["registered_cut_cells_strict_NMD2018"],row["valid_pre_event_2010_age"],row["mean_estimated_pre_event_age"])

if __name__=="__main__":
    main()
