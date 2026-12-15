#!/usr/bin/env python3
"""PR328 – original SLU2015 pine/spruce/deciduous volume on EXACT PR327 cells.

Three distinct variables: NMD2018 forest COVER at native 10m, SLU2015
MODELLED wood-volume species shares at original 12.5m, and SLU2010 MODELLED
wood-volume dominance (native EPSG3021/25m). Reproject each entire raster
to the real original EPSG3006/25m timeline grid before the same-cell join.

A modeled wood-volume proportion != tree species basal-area share, and
any cross-product difference is NOT biological growth. No new V4.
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

from audit_locked_basal_omdrev2_324 import (
    actual_zip_tiff, masked_values, require, source_vrt, LOCKED
)
from audit_locked_full_city_structure_276 import (
    FOREST_MIN, KNOWN_MIN, WATER_MAX, check_coordinate_system
)
from audit_locked_biomass_sis_bonitet_317 import (
    AGE_LABELS, SPECIES_LABELS, source_age, source_stand_species
)
from audit_heureka_species_age_candidates_327 import (
    LABELS as NMD_LABELS, NMD_CODES, source_reference,
    classify_nmd_fraction, create_native_nmd_groups,
    check_original_pr326_counts
)
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from audit_sis_norrbotten_raster_headers import FEEDS as SIS_FEEDS, source_url
from audit_basal_area_norrbotten_raster_headers import (
    FEEDS as G_FEEDS, FILENAMES as G_FILENAMES, official_url
)
from fetch_and_compare_biomass_native import matches_expected_crs

SLU2015_ROOT = "https://gis.slu.se/data/slu_forest_map/2015/data/"
SLU2015_FILES = {
    "total":"VolTot_leaf.tif",
    "pine":"TallVol_leaf.tif",
    "spruce":"GranVol_leaf.tif",
    "deciduous":"LovVol_leaf.tif",
}
VOLUME_LABELS = (
    "SLU2015_pine_dominant_ge60pct_total_modelled_volume",
    "SLU2015_spruce_dominant_ge60pct_total_modelled_volume",
    "SLU2015_deciduous_dominant_ge60pct_total_modelled_volume",
    "SLU2015_no_single_ge60pct_volume_species",
    "SLU2015_source_nonfinite_or_negative",
    "SLU2015_source_zero_or_nonpositive_total",
    "SLU2015_species_sum_fails_max_1raw_or_5pct_total",
)
CANDIDATES = 932539
DOUBLE_HEIGHT = 927942
PR327_STATUS = (
    "REAL_2018_NMD_CROWN_COVER_2010_SLU_MODELLED_AGE_SPECIES_"
    "LOCKED_HEUREKA_CANDIDATES_327_NOT_GROWTH"
)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def classification_2015(pine,spruce,deciduous,total):
    """Conservative mutually exclusive volume-closure and dominance classes.

    All 2015 values are raw model output after identical-grid resampling.
    The original scientific rule max(1 raw, 5 percent of total) is only a
    quality tolerance; it is NOT assumed independent field measurement.
    """
    require(pine.shape == spruce.shape == deciduous.shape == total.shape,
            "2015 original source species volume target grid mismatch")
    species=np.stack((pine,spruce,deciduous)).astype("float64",copy=False)
    finite=(np.isfinite(total)&(total>=0)&
            np.all(np.isfinite(species)&(species>=0),axis=0))
    total_positive=finite&(total>0)
    sum_species=species.sum(axis=0)
    positive=total_positive&(sum_species>0)
    tol=np.maximum(1.,.05*np.maximum(total,1.))
    closed=positive&(np.abs(sum_species-total)<=tol)
    cls=np.full(total.shape,4,dtype="int16")
    cls[finite & ~(positive)] = 5
    cls[positive & ~closed] = 6
    cls[closed] = 3
    which=np.argmax(species,axis=0)
    # Strictly more than 60% of the total (not merely of 2 conifers).
    # Exact 0.6 boundary is included for comparability to PR317's >=.6.
    max_fraction=np.divide(
        np.max(species,axis=0),total,
        out=np.zeros_like(total,dtype="float64"),
        where=total_positive,
    )
    dominant=closed & (max_fraction>=.60)
    cls[dominant]=which[dominant].astype("int16")
    return cls,closed


def validate_327_source(pr327,pr326):
    require(pr327["status"]==PR327_STATUS and
            pr327["candidate_cells_with_G_both_M3_HGVSGD2_ge7m"]==CANDIDATES
            and pr327["candidate_cells_with_both_HGV_ge7m"]==DOUBLE_HEIGHT
            and pr327["analysis_crs"]=="EPSG:3006"
            and pr327["cell_size_m"]==25
            and pr327["exact_original_locked_forest_cells"]==LOCKED
            and pr327["native_NMD_species_classification_before_full_25m_raster_reprojection"]
            and not pr327["field_observed_annual_biomass_growth_estimated"]
            and not pr327["V4_authorized"]
            and not pr327["V2_V3_changed"],
            "PR327 not a completed real source audit; refuse to proceed")
    for field in ("candidate_NMD2018_cover_majority_counts",
                  "candidate_SLU2010_modelled_age_counts",
                  "candidate_SLU2010_modelled_species_counts"):
        require(sum(pr327[field].values())==CANDIDATES,
                "Unclosed PR327 source partition "+field)
    require(len(pr327["by_20km_block"])==17 and
            sum(b["candidate_cells"] for b in pr327["by_20km_block"])==
                CANDIDATES,
            "PR327 17-block original same-cell source counts not closed")
    require(pr326["status"]==
            "REAL_20KM_LOCKED_G_SCANINDEX_HGV7M_SAME_CELL_OVERLAP_326_NOT_GROWTH"
            and pr326["analysis_crs"]=="EPSG:3006"
            and pr326["cell_size_m"]==25
            and pr326["date_coverage_percent_of_locked"]==100
            and not pr326["physical_growth_V4_authorized"],
            "Original published PR326 locked baseline missing")
    check_original_pr326_counts(pr326["same_cell_counts"])
    require(pr326["same_cell_counts"][
            "G_positive_both_anchors_m3_heightSGD2_ge7m_scan_index_date"]==
            CANDIDATES,
            "PR326 original exact candidate count changed")



def close_20km_blocks_including_zero_candidates(observed, original):
    """Complete original geographic inventory without inventing raster cells.

    Source PR327 reports 17 geographic 20 km blocks, including two with
    ZERO candidate cells. The raster loop visits only blocks containing
    positive candidate counts. Empty original blocks must remain explicit
    zero rows in the result and are not failed/missing geodata.
    """
    extras = set(observed) - set(original)
    require(not extras,
            "Unexpected 20km blocks not present in the original PR327 grid: "
            + repr(sorted(extras)))
    for key, source in original.items():
        expected = int(source["candidate_cells"])
        seen = int(observed[key]["candidate"]) if key in observed else 0
        require(seen == expected,
                f"20km original source mismatch for {key}: "
                f"real={seen} original={expected}")
        if key not in observed:
            require(expected == 0,
                    "Nonempty original block missing real raster samples: "
                    + repr(key))
            observed[key] = Counter()
    require(set(observed) == set(original),
            "Original 17 geographic block keys still do not close")
    return observed


def run(opts):
    source326=read_json(opts.source326)
    source327=read_json(opts.source327)
    ref317=read_json(opts.source317)
    validate_327_source(source327,source326)
    ref_age,ref_spp=source_reference(ref317)
    expected_blocks={
        (int(b["east_block"]),int(b["north_block"])):b
        for b in source327["by_20km_block"]
    }
    require(len(expected_blocks)==17,"Wrong PR327 block count")
    opts.workdir.mkdir(exist_ok=True,parents=True)
    total=Counter()
    age_full=Counter()
    spp_full=Counter()
    nmd_candidate=Counter()
    age_candidate=Counter()
    spp2010_candidate=Counter()
    slab=defaultdict(Counter)
    paired_counts=Counter()
    block_matrix=Counter()
    model_species_sum=Counter()
    model_species_frac=Counter()
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif,.tiff",
                      GDAL_HTTP_MAX_RETRY="3",GDAL_HTTP_TIMEOUT="45",
                      GDAL_CACHEMAX=256):
      with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(opts.timeline))
        native=st.enter_context(rasterio.open(opts.nmd))
        check_coordinate_system(target,25,"Original Avvdatum timeline")
        check_coordinate_system(native,10,"Original NMD2018")
        require(target.count==4
                and target.tags().get("YEAR_ZERO")=="2003"
                and target.tags().get("YEAR_FIELD")=="Avvdatum (NOT Arendear)",
                "Invalid original registered harvest timeline")
        make_indicators(native,opts.workdir/"nmd_native_328.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(opts.workdir/"nmd_native_328.tif"))
        make_water_indicators_263(native,indicator,
                                opts.workdir/"nmd_water_native_328.tif")
        watersrc=st.enter_context(rasterio.open(opts.workdir/"nmd_water_native_328.tif"))
        nmdspecies=create_native_nmd_groups(
            native,indicator,opts.workdir/"nmd_species_native_328.tif")
        native_species=st.enter_context(rasterio.open(nmdspecies))
        forest=st.enter_context(WarpedVRT(
            indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(
            watersrc,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        nmdgroups=st.enter_context(WarpedVRT(
            native_species,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,
            resampling=Resampling.average,dtype="float32"))
        layers={}
        for name,size in (
            ("biomass2015",12.5),("biomass2018",10),
            ("height2015",12.5),("diameter2015",12.5),
            ("height2018",10),("diameter2018",10),
        ):
            src=st.enter_context(rasterio.open(getattr(opts,name)))
            check_coordinate_system(src,size,name)
            require(src.count==1 and src.nodata is not None,
                    "No original NoData in structure "+name)
            layers[name]=source_vrt(st,src,target,Resampling.average)
        for name in ("age2010","volume2010","pine2010","spruce2010"):
            src=st.enter_context(rasterio.open(getattr(opts,name)))
            require(matches_expected_crs(src.crs,3021)
                    and src.count==1 and src.nodata is not None
                    and all(abs(v-25.)<.05 for v in src.res),
                    "SLU2010 original raster must be native EPSG3021/25m")
            layers[name]=source_vrt(
                st,src,target,
                Resampling.nearest if name=="age2010" else Resampling.average)
        for kind,(feed,filename) in SIS_FEEDS.items():
            remote=source_url(feed,filename)
            member=actual_zip_tiff(remote)
            src=st.enter_context(rasterio.open(
                "/vsizip//vsicurl/"+remote+"/"+member))
            require(matches_expected_crs(src.crs,3006)
                    and src.count==1 and src.nodata is not None
                    and all(abs(v-10.)<.05 for v in src.res),
                    "Official native SIS original changed for "+kind)
            layers["sis_"+kind]=source_vrt(
                st,src,target,Resampling.nearest)
        source_url_g=official_url(G_FEEDS["omdrev2"],G_FILENAMES["omdrev2"])
        g_member=actual_zip_tiff(source_url_g)
        native_g=st.enter_context(rasterio.open(
            "/vsizip//vsicurl/"+source_url_g+"/"+g_member))
        require(matches_expected_crs(native_g.crs,3006)
                and native_g.count==1 and native_g.nodata is not None
                and all(abs(v-10.)<.05 for v in native_g.res)
                and native_g.scales[0]==1 and native_g.offsets[0]==0,
                "Original SKS G omdrev2 metadata changed")
        layers["G_omdrev2"]=source_vrt(st,native_g,target,Resampling.average)

        # Original SLU2015 modelled species volume 12.5m EPSG:3006.
        # Do not silently interpret these as G, stem counts, or physical change.
        for species,filename in SLU2015_FILES.items():
            src=st.enter_context(rasterio.open(
                "/vsicurl/"+SLU2015_ROOT+filename))
            require(matches_expected_crs(src.crs,3006)
                    and src.count==1 and src.nodata is not None
                    and all(abs(v-12.5)<.05 for v in src.res)
                    and src.scales[0]==1 and src.offsets[0]==0,
                    "Original SLU2015 species/total raster header changed: "+filename)
            layers["volume2015_"+species]=source_vrt(
                st,src,target,Resampling.average)

        for _,w in target.block_windows(1):
            inside=target.read(3,window=w)!=0
            if not inside.any():continue
            f=forest.read([1,4],window=w)
            wat=water.read([1,2],window=w)
            strict=(inside&(f[0]>=FOREST_MIN)&(f[1]>=KNOWN_MIN)
                    &(wat[0]<=WATER_MAX)&(wat[1]<=WATER_MAX))
            if not strict.any():continue
            bits=target.read(1,window=w).astype("uint32")
            undated=target.read(2,window=w)!=0
            require(np.all((bits[strict]>>np.uint32(16))==0),
                    "Harvest years outside original 2003-2018 source")
            b15=masked_values(layers["biomass2015"],w)
            b18=masked_values(layers["biomass2018"],w)
            locked=(strict&(bits==0)&(~undated)
                    &np.isfinite(b15)&(b15>=0)
                    &np.isfinite(b18)&(b18>=0))
            if not locked.any():continue
            age=masked_values(layers["age2010"],w)
            age_cls=source_age(age)
            ageok=np.isfinite(age)&(age>0)&(age<300)
            vol=masked_values(layers["volume2010"],w)
            pine10=masked_values(layers["pine2010"],w)
            spruce10=masked_values(layers["spruce2010"],w)
            spp10_cls=source_stand_species(vol,pine10,spruce10)
            sisok=[]
            for kind in SIS_FEEDS:
                v=masked_values(layers["sis_"+kind],w)
                sisok.append(np.isfinite(v)&(v>0)&(v<100))
            require(len(sisok)==2,"Both original SIS models required")
            sisboth=sisok[0]&sisok[1]
            h15=masked_values(layers["height2015"],w)
            h18=masked_values(layers["height2018"],w)
            d15=masked_values(layers["diameter2015"],w)
            d18=masked_values(layers["diameter2018"],w)
            m15=(locked&ageok&sisboth
                &np.isfinite(h15)&(h15>0)
                &np.isfinite(d15)&(d15>0))
            m18=(locked&ageok&sisboth
                &np.isfinite(h18)&(h18>0)
                &np.isfinite(d18)&(d18>0))
            G=masked_values(layers["G_omdrev2"],w)
            Gvalid=locked&np.isfinite(G)
            Gpos=Gvalid&(G>0)
            both=m15&m18
            candidate=Gpos&both&np.isfinite(h18)&(h18>=70.)
            eligible_both_heights=candidate&np.isfinite(h15)&(h15>=70.)
            totals={
                "locked":locked,
                "age2010":locked&ageok,
                "sis_both":locked&sisboth,
                "2015_m3":m15,
                "2018_m3":m18,
                "both_anchors_m3":both,
                "G_valid":Gvalid,
                "G_positive":Gpos,
                "G_positive_both_anchors_m3":Gpos&both,
                "candidate":candidate,
                "candidate_both_height_ge7m":eligible_both_heights,
            }
            for k,mask in totals.items():
                total[k]+=int(mask.sum())
            for i,label in enumerate(AGE_LABELS):
                age_full[label]+=int((locked&(age_cls==i)).sum())
            for i,label in enumerate(SPECIES_LABELS):
                spp_full[label]+=int((locked&(spp10_cls==i)).sum())
            if not candidate.any():continue

            nmdfractions=nmdgroups.read(
                list(range(1,1+len(NMD_CODES))),window=w)
            require(np.max(np.abs(
                nmdfractions.sum(axis=0)[candidate]-f[0][candidate]))<5e-4,
                "Native NMD species area classes do not equal original forest fraction")
            nmd_cls=classify_nmd_fraction(nmdfractions,f[1])
            v2015={name:masked_values(
                layers["volume2015_"+name],w) for name in SLU2015_FILES}
            vcls,quality=classification_2015(
                v2015["pine"],v2015["spruce"],
                v2015["deciduous"],v2015["total"])
            vv=vcls[candidate]
            nn=nmd_cls[candidate]
            s10=spp10_cls[candidate]
            aa=age_cls[candidate]
            total["candidate_2015_volume_quality_closed"]+=int(
                np.count_nonzero(quality[candidate]))
            for i,label in enumerate(VOLUME_LABELS):
                total["2015_"+label]+=int(np.count_nonzero(vv==i))
            for i,label in enumerate(NMD_LABELS):
                nmd_candidate[label]+=int(np.count_nonzero(nn==i))
            for i,label in enumerate(AGE_LABELS):
                age_candidate[label]+=int(np.count_nonzero(aa==i))
            for i,label in enumerate(SPECIES_LABELS):
                spp2010_candidate[label]+=int(np.count_nonzero(s10==i))

            both_conifer=(np.isin(vv,(0,1))&np.isin(nn,(0,1)))
            both2010=(np.isin(vv,(0,1))&np.isin(s10,(0,1)))
            allthree=both_conifer&np.isin(s10,(0,1))
            concordance={
                "nmd2018_and_slu2015_conifer_labelled":int(both_conifer.sum()),
                "nmd2018_slu2015_same_pine_or_spruce":int(
                    np.count_nonzero(both_conifer&(vv==nn))),
                "slu2010_and_slu2015_conifer_labelled":int(both2010.sum()),
                "slu2010_slu2015_same_pine_or_spruce":int(
                    np.count_nonzero(both2010&(vv==s10))),
                "three_sources_conifer_labelled":int(allthree.sum()),
                "three_sources_same_pine_or_spruce":int(
                    np.count_nonzero(allthree&(vv==nn)&(vv==s10))),
            }
            for k,v in concordance.items():
                total[k]+=v
            for i in ("total","pine","spruce","deciduous"):
                model_species_sum[i+"_raw_sum_on_quality_cells"]+=float(
                    np.sum(v2015[i][candidate&quality],dtype="float64"))
            # Continuous modeled shares, calculated only where all three
            # original species + total pass the separate closure gate.
            for i in ("pine","spruce","deciduous"):
                fshare=np.divide(v2015[i],v2015["total"],
                        out=np.full(v2015["total"].shape,np.nan),
                        where=quality)
                model_species_frac[i+"_sum_ratio_to_total"]+=float(
                    np.sum(fshare[candidate&quality],dtype="float64"))
            # True triple source intersections, not marginals multiplied.
            combo=np.column_stack((nn,vv,s10,aa))
            keys,freq=np.unique(combo,axis=0,return_counts=True)
            for (n,v,s,a),ct in zip(keys,freq):
                paired_counts[(int(n),int(v),int(s),int(a))]+=int(ct)
            rr,cc=np.nonzero(candidate)
            east=target.transform.c+(w.col_off+cc+.5)*25
            north=target.transform.f-(w.row_off+rr+.5)*25
            blockpairs=np.column_stack((
                np.floor(east/20000).astype("int32"),
                np.floor(north/20000).astype("int32")))
            blocks,inverse=np.unique(blockpairs,axis=0,return_inverse=True)
            for ix,pair in enumerate(blocks):
                block=tuple(map(int,pair))
                selector=inverse==ix
                row,col=rr[selector],cc[selector]
                b=slab[block]
                b["candidate"]+=int(selector.sum())
                b["2015_volume_quality_closed"]+=int(
                    np.count_nonzero(quality[row,col]))
                b["candidate_both_height_ge7m"]+=int(
                    np.count_nonzero(eligible_both_heights[row,col]))
                for i,label in enumerate(VOLUME_LABELS):
                    b[label]+=int(np.count_nonzero(vcls[row,col]==i))
                for i,label in enumerate(NMD_LABELS):
                    b[label]+=int(np.count_nonzero(nmd_cls[row,col]==i))
                for i,label in enumerate(SPECIES_LABELS):
                    b[label]+=int(np.count_nonzero(spp10_cls[row,col]==i))
                for i,label in enumerate(AGE_LABELS):
                    b[label]+=int(np.count_nonzero(age_cls[row,col]==i))
                for i,coords in enumerate(
                        zip(nmd_cls[row,col],vcls[row,col],
                            spp10_cls[row,col],age_cls[row,col])):
                    key=(*block,*tuple(map(int,coords)))
                    block_matrix[key]+=1

    from327=source327
    for name,k in (
        ("locked","locked"),
        ("age2010","age2010"),
        ("sis_both","sis_both"),
        ("2015_m3","2015_m3"),
        ("2018_m3","2018_m3"),
        ("both_anchors_m3","both_anchors_m3"),
        ("G_valid","G_valid"),
        ("G_positive","G_positive"),
        ("G_positive_both_anchors_m3","G_positive_both_anchors_m3"),
    ):
        require(total[name]==source326["same_cell_counts"][k],
                "Original PR326 locked source counts changed: "+name)
    require(total["candidate"]==CANDIDATES
            and total["candidate_both_height_ge7m"]==DOUBLE_HEIGHT,
            "Source candidate mask differs from certified PR326")
    require(dict(age_full)==ref_age and dict(spp_full)==ref_spp,
            "2010 original source model shares differ from PR317 baseline")
    require(dict(nmd_candidate)==from327["candidate_NMD2018_cover_majority_counts"],
            "New real NMD2018 majority mask differs from genuine PR327")
    require(dict(age_candidate)==from327["candidate_SLU2010_modelled_age_counts"],
            "2010 age candidate mask differs from genuine PR327")
    require(dict(spp2010_candidate)==from327["candidate_SLU2010_modelled_species_counts"],
            "2010 species candidate mask differs from genuine PR327")
    require(sum(total["2015_"+k] for k in VOLUME_LABELS)==CANDIDATES,
            "SLU2015 source component QA does not partition candidates")
    require(sum(z for z in paired_counts.values())==CANDIDATES,
            "True NMD2018 x SLU2015 x SLU2010 x AGE2010 same-cell cross-tab not closed")
    require(sum(z for z in block_matrix.values())==CANDIDATES,
            "True 20km block-level triple model cross-tab not closed")
    # Original PR327 contains 17 geographic 20km blocks, but two
    # legitimately have ZERO qualified Heureka candidate pixels.
    # Preserve all source blocks (including explicit 0), never count them
    # as missing geodata or generate synthetic candidate pixels.
    close_20km_blocks_including_zero_candidates(slab, expected_blocks)
    require(len(slab)==17 and
            sum(x["candidate"] for x in slab.values())==CANDIDATES,
            "Original 17 geographic 20km blocks (including zeros) do not close")
    for key,priorblock in expected_blocks.items():
        b=slab[key]
        require(b["candidate"]==priorblock["candidate_cells"]
                and b["candidate_both_height_ge7m"]==
                    priorblock["candidate_both_height_ge7m"],
                "PR327 identical original geographic cell count mismatch")
        for group,field in (
            (NMD_LABELS,"NMD2018_species_cover_classes"),
            (SPECIES_LABELS,"SLU2010_modelled_species_classes"),
            (AGE_LABELS,"SLU2010_modelled_age_classes"),
        ):
            for label in group:
                require(b[label]==priorblock[field][label],
                        "Original 20km source model mismatch "+label)

    report={
        "status":"REAL_SLU2015_SPECIES_VOLUME_VS_NMD2018_2010_ON_EXACT_LOCKED_HEUREKA_CANDIDATES_328_NOT_GROWTH",
        "source_real_pr317_run":49233725641,
        "source_real_pr326_run":49307979898,
        "source_real_pr327_archive_status":from327["status"],
        "analysis_crs":"EPSG:3006","cell_size_m":25,
        "locked_forest_cells":LOCKED,
        "hectares_per_source_cell":.0625,
        "candidate_count":CANDIDATES,
        "candidate_area_ha":CANDIDATES*.0625,
        "original_both_anchor_height_ge7m":DOUBLE_HEIGHT,
        "original_2010_age_volume_source_crs":"EPSG:3021",
        "native_NMD2018_crs":"EPSG:3006",
        "native_NMD2018_pixel_m":10,
        "native_NMD_classes_binarized_before_full_raster_reprojection":True,
        "native_SLU2015_crs":"EPSG:3006",
        "native_SLU2015_pixel_m":12.5,
        "modelled_SLU2015_species_files":SLU2015_FILES,
        "SLU2015_source_volume_unit_independently_certified":False,
        "all_source_rasters_fully_reprojected_to_real_25m_target_grid":True,
        "species_sum_closure_tolerance_raw_max_1_or_5pct_total":True,
        "SLU2015_pine_spruce_deciduous_dominance_threshold_total_share":.60,
        "NMD2018_cover_is_not_species_basal_area_share":True,
        "SLU2015_volume_is_not_species_basal_area_share":True,
        "2010_2015_2018_are_different_modelled_product_times":True,
        "source_original_2010_age_is_not_2015_field_age":True,
        "counts_original_locked_and_candidate":{k:int(total[k])
            for k in ("locked","age2010","sis_both","2015_m3","2018_m3",
                      "both_anchors_m3","G_valid","G_positive",
                      "G_positive_both_anchors_m3","candidate",
                      "candidate_both_height_ge7m")},
        "SLU2015_modelled_source_closed_on_candidate_cells":
            int(total["candidate_2015_volume_quality_closed"]),
        "SLU2015_modelled_source_volume_class_counts":{
            k:int(total["2015_"+k]) for k in VOLUME_LABELS},
        "NMD2018_cover_majority_counts":dict(nmd_candidate),
        "SLU2010_modelled_species_counts":dict(spp2010_candidate),
        "SLU2010_modelled_age_counts":dict(age_candidate),
        "SLU2015_raw_volume_sums_on_closed_cells":
            {k:float(v) for k,v in model_species_sum.items()},
        "SLU2015_species_fraction_mean_on_closed_cells":{
            i:(float(model_species_frac[i+"_sum_ratio_to_total"]/
                total["candidate_2015_volume_quality_closed"])
                if total["candidate_2015_volume_quality_closed"] else None)
            for i in ("pine","spruce","deciduous")},
        "source_model_concordance_counts":{k:int(total[k]) for k in (
            "nmd2018_and_slu2015_conifer_labelled",
            "nmd2018_slu2015_same_pine_or_spruce",
            "slu2010_and_slu2015_conifer_labelled",
            "slu2010_slu2015_same_pine_or_spruce",
            "three_sources_conifer_labelled",
            "three_sources_same_pine_or_spruce",
        )},
        "model_agreement_is_not_field_accuracy_or_true_change":True,
        "joint_NMD2018_x_SLU2015vol_x_SLU2010vol_x_SLU2010age":[
            {"NMD2018_forest_cover":NMD_LABELS[n],
             "SLU2015_vol_species_class":VOLUME_LABELS[v],
             "SLU2010_vol_species_class":SPECIES_LABELS[s],
             "SLU2010_age_class":AGE_LABELS[a],
             "candidate_cells":int(ct)}
            for (n,v,s,a),ct in sorted(paired_counts.items())
        ],
        "20km_blocks":[
            {"east_block":key[0],"north_block":key[1],
             "candidate_cells":int(b["candidate"]),
             "candidate_both_heights_ge7m":int(b["candidate_both_height_ge7m"]),
             "closed_source_2015_volume":int(b["2015_volume_quality_closed"]),
             "SLU2015_modelled_volume_species":{label:int(b[label]) for label in VOLUME_LABELS},
             "NMD2018_forest_cover":{label:int(b[label]) for label in NMD_LABELS},
             "SLU2010_modelled_volume_species":{label:int(b[label]) for label in SPECIES_LABELS},
             "SLU2010_modelled_age":{label:int(b[label]) for label in AGE_LABELS}}
            for key,b in sorted(slab.items())
        ],
        "20km_joint_NMD2018_x_SLU2015vol_x_SLU2010vol_x_SLU2010age":[
            {"east_block":e,"north_block":north,
             "NMD2018_forest_cover":NMD_LABELS[n],
             "SLU2015_vol_species_class":VOLUME_LABELS[v],
             "SLU2010_vol_species_class":SPECIES_LABELS[s],
             "SLU2010_age_class":AGE_LABELS[a],
             "candidate_cells":int(ct)}
            for (e,north,n,v,s,a),ct in sorted(block_matrix.items())
        ],
        "stand_species_basal_area_fractions_verified":False,
        "source_species_field_validation_completed":False,
        "stand_inventory_date_2015_2018_harmonized":False,
        "independent_observed_annual_biomass_increment":False,
        "Heureka_full_importable_stands_verified":False,
        "new_physical_growth_model_V4_authorized":False,
        "V2_V3_changed":False,
        "decision":"Use same-cell documented 2015 modelled wood-volume fractions only as structural scenario inputs after quality closure, NOT observed basal-area or growth. Verify site-indicating species, stand age, and species-specific basal area before Heureka runs."
    }
    opts.output.parent.mkdir(exist_ok=True,parents=True)
    opts.output.write_text(json.dumps(report,indent=2,
                                      ensure_ascii=False,allow_nan=False)+"\n",
                           encoding="utf-8")
    print("PR328_REAL_SLU2015_SPECIES_VOLUME",json.dumps({
        "candidates":CANDIDATES,
        "source_closed":int(total["candidate_2015_volume_quality_closed"]),
        "classes":report["SLU2015_modelled_source_volume_class_counts"],
        "concordance":report["source_model_concordance_counts"],
    },ensure_ascii=False))
    print("PASS_REAL_LOCKED_2015_SPECIES_VOLUME_3_SOURCE_INTERSECTION_328_NO_V4")


def main():
    parser=argparse.ArgumentParser()
    for arg in (
        "timeline","nmd","biomass2015","biomass2018",
        "height2015","diameter2015","height2018","diameter2018",
        "age2010","volume2010","pine2010","spruce2010",
        "source317","source326","source327","workdir","output",
    ):
        parser.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    run(parser.parse_args())


if __name__=="__main__":
    main()
