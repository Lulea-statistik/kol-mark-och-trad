#!/usr/bin/env python3
"""PR327: true NMD2018 forest species *cover* and SLU model-2010 species/age
on exactly the PR326 G-positive, M3-both, 2018-HGV >=70 candidates.

All 10m NMD categorical pixels are classified in their original grid FIRST.
Only 0/1 area masks are resampled with mean to original 25m EPSG:3006.
Crown-cover classes are not species basal-area shares or field observations.
The original 2010 modeled age/volume surfaces do not date the 2018 forest.
No reconstruction of biomass nor standalone Heureka growth simulation.
"""
from __future__ import annotations

import argparse
import contextlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window, from_bounds

from audit_locked_basal_omdrev2_324 import (
    actual_zip_tiff, masked_values, require, source_vrt, LOCKED
)
from audit_locked_biomass_sis_bonitet_317 import (
    AGE_LABELS, SPECIES_LABELS, source_age, source_stand_species
)
from audit_locked_full_city_structure_276 import (
    FOREST_MIN, KNOWN_MIN, WATER_MAX, check_coordinate_system
)
from join_nmd2018_to_2010_2003_eligibility import (
    FOREST_CODES, TEMP_CODES, make_indicators
)
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_sis_norrbotten_raster_headers import FEEDS as SIS_FEEDS, source_url
from audit_basal_area_norrbotten_raster_headers import (
    FEEDS as G_FEEDS, FILENAMES as G_FILENAMES, official_url
)
from fetch_and_compare_biomass_native import matches_expected_crs

LABELS = (
    "NMD2018_pine_cover_majority",
    "NMD2018_spruce_cover_majority",
    "NMD2018_mixed_conifer_cover_majority",
    "NMD2018_conifer_deciduous_cover_majority",
    "NMD2018_deciduous_cover_majority",
    "NMD2018_no_single_majority",
    "NMD2018_insufficient_known_area",
)
NMD_CODES = (
    (111, 121),
    (112, 122),
    (113, 123),
    (114, 124),
    (115, 116, 117, 125, 126, 127),
)
REQUIRED = {
    "locked": 1286044,
    "age2010": 1144460,
    "sis_both": 1060581,
    "2015_m3": 934876,
    "2018_m3": 935200,
    "both_anchors_m3": 934876,
    "G_valid": 1259873,
    "G_positive": 1259534,
    "G_positive_both_anchors_m3": 934864,
    "G_positive_both_anchors_m3_heightSGD2_ge7m": 932539,
}
# PR326 counts all cover the original locked cohort, but the 7m/G/M3
# candidate key explicitly includes its scan-index date mask. Match that
# exact original field; never silently insert a missing default count.
PREV326_COUNT_KEY = {
    key: (
        "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"
        if key == "G_positive_both_anchors_m3_heightSGD2_ge7m"
        else key
    )
    for key in REQUIRED
}


def check_original_pr326_counts(earlier):
    """Fail closed on schema drift, with the PR326 exact original field names."""
    for local_name, expected_count in REQUIRED.items():
        original_key = PREV326_COUNT_KEY[local_name]
        require(original_key in earlier,
                "PR326 missing real source count key: " + original_key)
        require(earlier[original_key] == expected_count,
                "PR326 original exact cell counts changed: " + original_key)
    require(earlier.get("scan_index_undated") == 0,
            "PR326 scan metadata footprint coverage no longer 100 percent")
    require(earlier.get("G_positive_both_anchors_m3_both_heights_ge7m_scan_index_date")
            == 927942,
            "PR326 original 2015+2018 7m sensitivity changed")


MIN_NATIVE_NMD_COVERAGE = 0.99
DOMINANT_SHARE_OF_25M_CELL = 0.50


def openjson(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def source_reference(pr317):
    age = pr317["2010_source_age_classes"]
    species = pr317["2010_source_species_classes"]
    require(pr317["status"] ==
            "REAL_ORIGINAL_PR317_AGE_SPECIES_2010_LOCKED_FOREST_REFERENCE_NOT_GROWTH"
            and pr317["locked_forest_cells"] == LOCKED
            and pr317["analysis_crs"] == "EPSG:3006"
            and pr317["analysis_cell_m"] == 25
            and pr317["provenance"]["actions_run_id"] == 49233725641
            and pr317["source_is_modelled_2010_not_2018_field_observations"],
            "PR317 original age/species source proof invalid")
    require(set(age) == set(AGE_LABELS) and
            set(species) == set(SPECIES_LABELS) and
            sum(age.values()) == LOCKED and sum(species.values()) == LOCKED,
            "Original SLU2010 PR317 age/species baseline margins invalid")
    return age, species


def create_native_nmd_groups(nmd, indicator, path):
    """Native NMD2018 code -> 0/1 group rasters. Never average class IDs."""
    require(matches_expected_crs(nmd.crs, 3006)
            and all(abs(v-10.) < .01 for v in nmd.res)
            and nmd.count == 1 and matches_expected_crs(indicator.crs, 3006)
            and indicator.res == (10., 10.) and indicator.count == 4,
            "NMD raster and NMD forest indicator must be original EPSG3006/10m")
    lookup = from_bounds(*indicator.bounds, transform=nmd.transform)
    require(abs(lookup.col_off-round(lookup.col_off)) < 1e-5
            and abs(lookup.row_off-round(lookup.row_off)) < 1e-5
            and abs(lookup.width-indicator.width) < 1e-5
            and abs(lookup.height-indicator.height) < 1e-5,
            "Native NMD crop not on the original source pixel grid")
    left = int(round(lookup.col_off))
    top = int(round(lookup.row_off))
    profile = {
        "driver":"GTiff",
        "height":indicator.height,
        "width":indicator.width,
        "count":len(NMD_CODES),
        "dtype":"uint8",
        "crs":indicator.crs,
        "transform":indicator.transform,
        "tiled":True,
        "compress":"deflate",
        "nodata":None
    }
    path.parent.mkdir(parents=True,exist_ok=True)
    with rasterio.open(path,"w",**profile) as out:
        for _,window in out.block_windows(1):
            ww = Window(left+window.col_off,top+window.row_off,
                        window.width,window.height)
            original = nmd.read(1,window=ww,masked=True)
            valid = ~np.ma.getmaskarray(original)
            raw = np.ma.asarray(original).filled(0).astype("int16")
            # A source class is never averaged: first form five true binary
            # 10m masks, then reproject whole mask-grid to the 25m target.
            for band,codes in enumerate(NMD_CODES,1):
                values=(valid & np.isin(raw,codes)).astype("uint8")
                out.write(values,band,window=window)
        out.update_tags(
            source="Naturvardsverket NMD2018 v1.1 BD native 10m",
            source_crs="EPSG:3006",
            method="ORIGINAL_CLASS_CODE_TO_BINARY_MASK_BEFORE_25M_AREA_AVERAGE",
            classes="pine,spruce,mixed_conifer,conifer_deciduous,deciduous")
    return path


def classify_nmd_fraction(fractions, known):
    """A *strict* >50% source-area majority; ties/mosaics remain unresolved."""
    require(fractions.shape[0] == len(NMD_CODES), "Expected NMD original 5 groups")
    vals=np.maximum(fractions.astype("float64",copy=False),0.)
    best=vals.max(axis=0)
    winner=vals.argmax(axis=0).astype("int16")
    ties=np.sum(np.abs(vals-best[np.newaxis,...])<1e-5,axis=0)>1
    winner[(best<=DOMINANT_SHARE_OF_25M_CELL)|ties] = 5
    winner[(~np.isfinite(known))|(known<MIN_NATIVE_NMD_COVERAGE)] = 6
    return winner


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in (
        "timeline","nmd","biomass2015","biomass2018",
        "height2015","diameter2015","height2018","diameter2018",
        "age2010","volume2010","pine2010","spruce2010",
        "source326","source317","workdir","output",
    ):
        parser.add_argument("--"+name.replace("_","-"),
                            type=Path,required=True)
    opts=parser.parse_args()
    prior326=openjson(opts.source326)
    ref317=openjson(opts.source317)
    ref_age,ref_species=source_reference(ref317)
    require(prior326["status"] ==
            "REAL_20KM_LOCKED_G_SCANINDEX_HGV7M_SAME_CELL_OVERLAP_326_NOT_GROWTH"
            and prior326["analysis_crs"] == "EPSG:3006"
            and prior326["cell_size_m"] == 25
            and prior326["scan_index_same_exact_raster_transform_and_shape_as_locked_grid"]
            and prior326["date_coverage_percent_of_locked"] == 100.
            and prior326["same_cell_counts"]["scan_index_undated"] == 0
            and prior326["locked_forest_cells"] == LOCKED
            and not prior326["physical_growth_V4_authorized"],
            "Original PR326 fully covered scan-metadata cohort is required")
    earlier=prior326["same_cell_counts"]
    check_original_pr326_counts(earlier)
    original_blocks={
        (int(b["east_block"]),int(b["north_block"])):b
        for b in prior326["20km_blocks"]
    }
    require(len(original_blocks)==17,"Original 17 geographic blocks required")
    opts.workdir.mkdir(parents=True,exist_ok=True)
    total=Counter()
    age2010=Counter()
    species2010=Counter()
    byblock=defaultdict(Counter)
    nmd_age_species=defaultdict(Counter)
    block_profile=defaultdict(Counter)
    area_fraction_sums=Counter()
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
        with contextlib.ExitStack() as st:
            target=st.enter_context(rasterio.open(opts.timeline))
            original_nmd=st.enter_context(rasterio.open(opts.nmd))
            check_coordinate_system(target,25,"Original harvest timeline")
            check_coordinate_system(original_nmd,10,"Original NMD2018")
            require(target.count==4
                    and target.tags().get("YEAR_ZERO")=="2003"
                    and target.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)",
                    "Harvest years not matching true original source")
            make_indicators(original_nmd,opts.workdir/"nmd_native_327.tif",
                            target.bounds)
            indicator=st.enter_context(rasterio.open(opts.workdir/"nmd_native_327.tif"))
            make_water_indicators_263(original_nmd,indicator,
                                     opts.workdir/"nmd_water_native_327.tif")
            watersrc=st.enter_context(rasterio.open(opts.workdir/"nmd_water_native_327.tif"))
            nmdspecies_path=create_native_nmd_groups(
                original_nmd,indicator,opts.workdir/"nmd_species_native_327.tif")
            species_native=st.enter_context(rasterio.open(nmdspecies_path))
            f=st.enter_context(WarpedVRT(
                indicator,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,
                resampling=Resampling.average,dtype="float32"))
            w=st.enter_context(WarpedVRT(
                watersrc,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,
                resampling=Resampling.average,dtype="float32"))
            nmdgroups=st.enter_context(WarpedVRT(
                species_native,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,
                resampling=Resampling.average,dtype="float32"))
            layers={}
            for name,size in (
                ("biomass2015",12.5),("biomass2018",10.),
                ("height2015",12.5),("diameter2015",12.5),
                ("height2018",10.),("diameter2018",10.),
            ):
                src=st.enter_context(rasterio.open(getattr(opts,name)))
                check_coordinate_system(src,size,name)
                require(src.count==1 and src.nodata is not None,
                        "Missing source NoData or band for "+name)
                layers[name]=source_vrt(st,src,target,Resampling.average)
            for name in ("age2010","volume2010","pine2010","spruce2010"):
                src=st.enter_context(rasterio.open(getattr(opts,name)))
                require(matches_expected_crs(src.crs,3021)
                        and src.count==1 and src.nodata is not None
                        and all(abs(v-25.) < .05 for v in src.res),
                        "Original 2010 source must be EPSG:3021 25m: "+name)
                layers[name]=source_vrt(
                    st,src,target,
                    Resampling.nearest if name=="age2010" else Resampling.average)
            for kind,(feed,filename) in SIS_FEEDS.items():
                url=source_url(feed,filename)
                member=actual_zip_tiff(url)
                src=st.enter_context(rasterio.open(
                    "/vsizip//vsicurl/"+url+"/"+member))
                require(matches_expected_crs(src.crs,3006)
                        and src.count==1 and src.nodata is not None
                        and all(abs(v-10.) < .05 for v in src.res),
                        "Unexpected official SIS native source: "+kind)
                layers["sis_"+kind]=source_vrt(st,src,target,Resampling.nearest)
            url=official_url(G_FEEDS["omdrev2"],G_FILENAMES["omdrev2"])
            member=actual_zip_tiff(url)
            gsrc=st.enter_context(rasterio.open(
                "/vsizip//vsicurl/"+url+"/"+member))
            require(matches_expected_crs(gsrc.crs,3006)
                    and gsrc.count==1 and gsrc.nodata is not None
                    and all(abs(v-10.) < .05 for v in gsrc.res)
                    and gsrc.scales[0]==1 and gsrc.offsets[0]==0,
                    "Unexpected genuine source G original pixel metadata")
            layers["G_omdrev2"]=source_vrt(st,gsrc,target,Resampling.average)
            for _,window in target.block_windows(1):
                inside=target.read(3,window=window)!=0
                if not inside.any():continue
                forest=f.read([1,4],window=window)
                waters=w.read([1,2],window=window)
                strict=(inside&(forest[0]>=FOREST_MIN)
                        &(forest[1]>=KNOWN_MIN)
                        &(waters[0]<=WATER_MAX)
                        &(waters[1]<=WATER_MAX))
                if not strict.any():continue
                bits=target.read(1,window=window).astype("uint32")
                undated=target.read(2,window=window)!=0
                require(np.all((bits[strict]>>np.uint32(16))==0),
                        "Unexpected registered harvest outside 2003-2018")
                bm15=masked_values(layers["biomass2015"],window)
                bm18=masked_values(layers["biomass2018"],window)
                locked=(strict&(bits==0)&(~undated)
                        &np.isfinite(bm15)&(bm15>=0)
                        &np.isfinite(bm18)&(bm18>=0))
                if not locked.any():continue
                age=masked_values(layers["age2010"],window)
                ages=source_age(age)
                vol=masked_values(layers["volume2010"],window)
                pine=masked_values(layers["pine2010"],window)
                spruce=masked_values(layers["spruce2010"],window)
                spp=source_stand_species(vol,pine,spruce)
                ageok=np.isfinite(age)&(age>0)&(age<300)
                sis=[]
                for name in SIS_FEEDS:
                    v=masked_values(layers["sis_"+name],window)
                    sis.append(np.isfinite(v)&(v>0)&(v<100))
                require(len(sis)==2,"Missing original two SIS maps")
                sisboth=sis[0]&sis[1]
                h15=masked_values(layers["height2015"],window)
                h18=masked_values(layers["height2018"],window)
                d15=masked_values(layers["diameter2015"],window)
                d18=masked_values(layers["diameter2018"],window)
                m15=(locked&ageok&sisboth
                     &np.isfinite(h15)&(h15>0)
                     &np.isfinite(d15)&(d15>0))
                m18=(locked&ageok&sisboth
                     &np.isfinite(h18)&(h18>0)
                     &np.isfinite(d18)&(d18>0))
                both=m15&m18
                G=masked_values(layers["G_omdrev2"],window)
                Gvalid=locked&np.isfinite(G)
                Gpos=Gvalid&(G>0)
                candidate=Gpos&both&np.isfinite(h18)&(h18>=70.)
                candidate_bothheight=candidate&np.isfinite(h15)&(h15>=70.)
                counts={
                    "locked":locked,
                    "age2010":locked&ageok,
                    "sis_both":locked&sisboth,
                    "2015_m3":m15,
                    "2018_m3":m18,
                    "both_anchors_m3":both,
                    "G_valid":Gvalid,
                    "G_positive":Gpos,
                    "G_positive_both_anchors_m3":Gpos&both,
                    "G_positive_both_anchors_m3_heightSGD2_ge7m":candidate,
                }
                for name,mask in counts.items():
                    total[name]+=int(mask.sum())
                total["candidate_height2015_ge7m"]+=int(candidate_bothheight.sum())
                for i,label in enumerate(AGE_LABELS):
                    age2010[label]+=int((locked&(ages==i)).sum())
                for i,label in enumerate(SPECIES_LABELS):
                    species2010[label]+=int((locked&(spp==i)).sum())
                if not candidate.any():continue

                cover=nmdgroups.read(list(range(1,1+len(NMD_CODES))),
                                     window=window)
                known=forest[1]
                # All real native NMD forest codes were already partitioned
                # into 5 binary groups before their fractional reprojection.
                fshare=forest[0]
                mismatch=np.abs(cover.sum(axis=0)-fshare)
                require(np.max(mismatch[candidate])<5e-4,
                        "Source NMD species group area fractions differ from original NMD forest")
                classify=classify_nmd_fraction(cover,known)
                cc=classify[candidate]
                aa=ages[candidate]
                ss=spp[candidate]
                for label in LABELS:
                    require(label.startswith("NMD2018_"),"Invalid source class label")
                for i,label in enumerate(LABELS):
                    total["candidate_"+label]+=int((cc==i).sum())
                for i,label in enumerate(AGE_LABELS):
                    total["candidate_"+label]+=int((aa==i).sum())
                for i,label in enumerate(SPECIES_LABELS):
                    total["candidate_"+label]+=int((ss==i).sum())
                total["candidate_direct_pine_or_spruce_proxy_both_classified"]+=int(
                    np.count_nonzero(((cc==0)|(cc==1))&
                                     ((ss==0)|(ss==1))))
                total["candidate_direct_proxy_same_pine_or_spruce"]+=int(
                    np.count_nonzero(((cc==0)&(ss==0))|
                                     ((cc==1)&(ss==1))))
                total["candidate_direct_proxy_different_pine_or_spruce"]+=int(
                    np.count_nonzero(((cc==0)&(ss==1))|
                                     ((cc==1)&(ss==0))))
                for i,label in enumerate(NMD_CODES):
                    area_fraction_sums[LABELS[i]]+=float(
                        np.sum(cover[i][candidate],dtype="float64"))
                # Assign all *whole* 25m target cells, not NMD 10m source IDs.
                rr,cols=np.nonzero(candidate)
                east=target.transform.c+(window.col_off+cols+.5)*25
                north=target.transform.f-(window.row_off+rr+.5)*25
                block_pairs=np.column_stack((
                    np.floor(east/20000).astype("int32"),
                    np.floor(north/20000).astype("int32")))
                block_keys,inverse=np.unique(block_pairs,axis=0,return_inverse=True)
                for ix,key in enumerate(block_keys):
                    selected=(inverse==ix)
                    blk=tuple(map(int,key))
                    vals=byblock[blk]
                    vals["candidate"]+=int(np.sum(selected))
                    r=rr[selected];c=cols[selected]
                    vals["candidate_height2015_ge7m"]+=int(
                        np.count_nonzero(candidate_bothheight[r,c]))
                    for i,label in enumerate(LABELS):
                        vals[label]+=int(np.count_nonzero(classify[r,c]==i))
                    for i,label in enumerate(AGE_LABELS):
                        vals[label]+=int(np.count_nonzero(ages[r,c]==i))
                    for i,label in enumerate(SPECIES_LABELS):
                        vals[label]+=int(np.count_nonzero(spp[r,c]==i))
                    v=np.column_stack((
                        classify[r,c],ages[r,c],spp[r,c])).astype("int16")
                    combos,freq=np.unique(v,axis=0,return_counts=True)
                    for (n,a,s),ncell in zip(combos,freq):
                        combo=(int(n),int(a),int(s))
                        nmd_age_species[combo]["cells"]+=int(ncell)
                        block_profile[(*blk,*combo)]+=int(ncell)
    for k,expected in REQUIRED.items():
        require(total[k]==expected,
                "Current raster sample no longer matches #326 cohort: "+k)
    require(total["candidate_height2015_ge7m"]==
            earlier["G_positive_both_anchors_m3_both_heights_ge7m_scan_index_date"],
            "Native original SLU2015 7m sensitivity differs from PR326")
    require(total["G_positive_both_anchors_m3_heightSGD2_ge7m"] ==
            earlier["G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"],
            "Candidate date proof from 100 percent index coverage failed")
    for k,v in ref_age.items():
        require(age2010[k]==v,"Age model-2010 baseline original PR317 disagrees: "+k)
    for k,v in ref_species.items():
        require(species2010[k]==v,
                "Species model-2010 baseline original PR317 disagrees: "+k)
    N=total["G_positive_both_anchors_m3_heightSGD2_ge7m"]
    require(sum(total["candidate_"+k] for k in LABELS)==N,
            "NMD class groups do not partition true eligible cells")
    require(sum(total["candidate_"+k] for k in AGE_LABELS)==N,
            "Modeled age bins do not partition true eligible cells")
    require(sum(total["candidate_"+k] for k in SPECIES_LABELS)==N,
            "Model-2010 species groups do not partition true eligible cells")
    require(sum(v["cells"] for v in nmd_age_species.values())==N,
            "Joint NMD x modeled-age x modeled-species not closed")
    require(total["candidate_direct_pine_or_spruce_proxy_both_classified"] ==
            total["candidate_direct_proxy_same_pine_or_spruce"]+
            total["candidate_direct_proxy_different_pine_or_spruce"],
            "Conservative pine/spruce concordance classes not closed")
    outblocks=[]
    for block,original in sorted(original_blocks.items()):
        x=byblock[block]
        require(x["candidate"]==
                original["G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"],
                "PR326 locked 20km block candidate source count changed")
        outblocks.append({
            "east_block":block[0],"north_block":block[1],
            "candidate_cells":int(x["candidate"]),
            "candidate_both_height_ge7m":int(x["candidate_height2015_ge7m"]),
            "NMD2018_species_cover_classes":{
                label:int(x[label]) for label in LABELS},
            "SLU2010_modelled_age_classes":{
                label:int(x[label]) for label in AGE_LABELS},
            "SLU2010_modelled_species_classes":{
                label:int(x[label]) for label in SPECIES_LABELS},
        })
    require(len(outblocks)==17 and
            sum(x["candidate_cells"] for x in outblocks)==N,
            "Geographic 20km-block candidate count not closed")
    matrix=[
        {"NMD2018_cover_majority":LABELS[n],
         "SLU2010_modelled_age_class":AGE_LABELS[a],
         "SLU2010_modelled_volume_species_proxy":SPECIES_LABELS[s],
         "candidate_cells":int(v["cells"])}
        for (n,a,s),v in sorted(nmd_age_species.items())
    ]
    block_matrix=[
        {"east_block":e,"north_block":north,
         "NMD2018_cover_majority":LABELS[n],
         "SLU2010_modelled_age_class":AGE_LABELS[a],
         "SLU2010_modelled_volume_species_proxy":SPECIES_LABELS[s],
         "candidate_cells":int(count)}
        for (e,north,n,a,s),count in sorted(block_profile.items())
    ]
    require(sum(v["candidate_cells"] for v in block_matrix)==N,
            "Source block-by-source-species-by-modelled-age matrix not closed")
    output={
        "status":"REAL_2018_NMD_CROWN_COVER_2010_SLU_MODELLED_AGE_SPECIES_LOCKED_HEUREKA_CANDIDATES_327_NOT_GROWTH",
        "source_pr317_actual_actions_run":49233725641,
        "source_pr326_actual_actions_run":49307979898,
        "analysis_crs":"EPSG:3006",
        "cell_size_m":25,
        "native_NMD2018_crs":"EPSG:3006",
        "native_NMD2018_pixel_m":10,
        "native_NMD_original_version":"BD_lan_nmd2018bas_ogeneraliserad_v1_1.zip",
        "native_NMD_species_classification_before_full_25m_raster_reprojection":True,
        "native_NMD_classes_by_type":{
            LABELS[i]:list(codes) for i,codes in enumerate(NMD_CODES)
        },
        "NMD_majority_absolute_cell_fraction_gt":DOMINANT_SHARE_OF_25M_CELL,
        "NMD_class_unknown_if_native_known_fraction_lt":MIN_NATIVE_NMD_COVERAGE,
        "NMD_cover_is_not_basal_area_species_percentage":True,
        "NMD_classes_not_original_SLU2010_species_field_truth":True,
        "SLU2010_age_volume_source_crs":"EPSG:3021",
        "SLU2010_age_and_species_are_model_proxies_not_field_stand_register":True,
        "source_species_proxy_pine_spruce_dominance_threshold":0.60,
        "source_volume_species_proxy_not_2018_species_allometry":True,
        "exact_original_locked_forest_cells":LOCKED,
        "full_orig_raster_reprojection_before_pixel_join":True,
        "original_skanning_index_coverage_proven_100_percent_by_pr326":True,
        "original_2015_and_SGD2_source_dates_independently_harmonized":False,
        "threshold_SGD2_HGV_raw_dm_conditional":70,
        "candidate_Heureka_stands_or_tree_lists_verified":False,
        "candidate_pixels_not_same_as_stand_polygons":True,
        "candidate_cells_with_G_both_M3_HGVSGD2_ge7m":N,
        "candidate_cells_with_both_HGV_ge7m":total["candidate_height2015_ge7m"],
        "baseline_original_PR317_age2010":dict(age2010),
        "baseline_original_PR317_species2010":dict(species2010),
        "candidate_NMD2018_cover_majority_counts":{
            k:int(total["candidate_"+k]) for k in LABELS},
        "candidate_SLU2010_modelled_age_counts":{
            k:int(total["candidate_"+k]) for k in AGE_LABELS},
        "candidate_SLU2010_modelled_species_counts":{
            k:int(total["candidate_"+k]) for k in SPECIES_LABELS},
        "candidate_NMD2018_species_cover_area_fraction_sum_by_group":{
            k:float(v) for k,v in area_fraction_sums.items()},
        "candidate_certain_pine_or_spruce_labels_both_proxies":
            total["candidate_direct_pine_or_spruce_proxy_both_classified"],
        "candidate_pine_or_spruce_proxy_agreement":
            total["candidate_direct_proxy_same_pine_or_spruce"],
        "candidate_pine_or_spruce_proxy_opposition":
            total["candidate_direct_proxy_different_pine_or_spruce"],
        "agreement_not_a_validation_accuracy_or_actual_change":True,
        "joint_count_matrix_NMD2018_x_AGE2010_x_SPECIESVOL2010":matrix,
        "by_20km_block":outblocks,
        "by_20km_NMD2018_age2010_species2010":block_matrix,
        "model_site_indicator_species_verified":False,
        "basal_area_species_shares_verified":False,
        "full_Heureka_growth_parameters_available":False,
        "field_observed_annual_biomass_growth_estimated":False,
        "V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"NMD2018 categorical forest cover and modelled 2010 volume dominance are DIFFERENT dates and measures; identify real 2015/2018 species G fractions and field-relevant age before Heureka registration or physical increments."
    }
    opts.output.parent.mkdir(exist_ok=True,parents=True)
    opts.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,
                                      allow_nan=False)+"\n",encoding="utf-8")
    print("PR327_REAL_SPECIES_AGE_CANDIDATES",json.dumps({
        "candidates":N,
        "by_NMD2018_cover":output["candidate_NMD2018_cover_majority_counts"],
        "by_2010_species_volume_proxy":output["candidate_SLU2010_modelled_species_counts"],
        "by_2010_age":output["candidate_SLU2010_modelled_age_counts"]},
        ensure_ascii=False))
    print("PASS_REAL_SAME_CELL_NMD2018_2010_AGE_SPECIES_327_NO_GROWTH_NO_V4")


if __name__=="__main__":
    main()
