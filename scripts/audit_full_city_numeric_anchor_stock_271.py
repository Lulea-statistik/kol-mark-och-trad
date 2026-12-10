#!/usr/bin/env python3
"""PR271: numerical original 2015/2018 biomass model anchor stock by 2003-2018 recorded-harvest eligibility.

Uses original 10m NMD indicators and genuine 2015/SGD2 model raster clips;
2003-2018 Avvdatum bitmask only. Never infers original stand on cut cells,
2025, unobserved harvest 2000-02, removed mass or calibrated growth.
"""
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
# Historical analysis needs no GSHHG/coast-distance or scipy dependency.
# Mirror PR265's exact verified strict NMD forest thresholds and raster CRS checks.
FOREST_MIN=.99
KNOWN_MIN=.99
WATER_MAX=.001

def check_coordinate_system(src,size,label):
    if (not matches_expected_crs(src.crs,3006)
            or any(abs(float(v)-size)>0.01 for v in src.res)):
        raise ValueError(f"{label} must use verified EPSG:3006 {size}m raster grid")
from join_nmd2018_to_2010_2003_eligibility import make_indicators
from make_native_nmd_water_indicators_263 import make_water_indicators_263
from fetch_and_compare_biomass_native import matches_expected_crs

YEAR_ZERO=2003
YEARS=tuple(range(YEAR_ZERO,2019))
ANCHORS=(2015,2018)
HISTORY_MASK=(1<<16)-1

def classify(valid,cutbits,undated,target,anchor):
    if target>anchor:raise ValueError("Target cannot be after anchor")
    # 'Target year' means condition at END of that year. Events strictly after it
    # and through anchor determine whether the anchor can be backcast.
    mask=sum(1<<(yr-YEAR_ZERO) for yr in range(target+1,anchor+1))
    intervene=(cutbits&mask)!=0
    undated_mask=undated!=0
    unknown=valid&undated_mask
    blocked=valid&~undated_mask&intervene
    noevent=valid&~undated_mask&~intervene
    assert np.count_nonzero(unknown)+np.count_nonzero(blocked)+np.count_nonzero(noevent)==np.count_nonzero(valid)
    return unknown,blocked,noevent

def main():
    p=argparse.ArgumentParser()
    for arg in ("timeline","nmd","biomass2015","biomass2018","prior265","workdir","output"):
        p.add_argument("--"+arg.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    prior=json.loads(a.prior265.read_text(encoding="utf-8"))
    if prior["status"]!="REAL_FULL_25M_LULEA_GRID_STRICT_NMD_FOREST_COVERAGE_NOT_GROWTH":
        raise ValueError("Verified PR265 full city population required")
    a.workdir.mkdir(parents=True,exist_ok=True)
    accum=defaultdict(Counter)
    blocks=defaultdict(Counter)
    global_count=Counter()
    with contextlib.ExitStack() as st:
        target=st.enter_context(rasterio.open(a.timeline))
        native=st.enter_context(rasterio.open(a.nmd))
        check_coordinate_system(target,25,"2003-2018 dated harvest grid")
        check_coordinate_system(native,10,"NMD2018 source")
        if target.count!=4 or target.tags().get("YEAR_ZERO")!="2003" or target.tags().get("YEAR_FIELD")!="Avvdatum (NOT Arendear)":
            raise ValueError("Unexpected event bits, bands or year provenance")
        make_indicators(native,a.workdir/"nmd_native_271.tif",target.bounds)
        indicator=st.enter_context(rasterio.open(a.workdir/"nmd_native_271.tif"))
        make_water_indicators_263(native,indicator,a.workdir/"nmd_water_native_271.tif")
        nativewater=st.enter_context(rasterio.open(a.workdir/"nmd_water_native_271.tif"))
        forest=st.enter_context(WarpedVRT(indicator,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        water=st.enter_context(WarpedVRT(nativewater,crs=target.crs,transform=target.transform,
            width=target.width,height=target.height,resampling=Resampling.average,dtype="float32"))
        sources={}
        for year,path,size in ((2015,a.biomass2015,12.5),(2018,a.biomass2018,10)):
            src=st.enter_context(rasterio.open(path))
            check_coordinate_system(src,size,str(year)+" source")
            if src.nodata is None or src.count!=1 or src.scales[0]!=1 or src.offsets[0]!=0:
                raise ValueError("Unexpected source raster nodata, bands or scale")
            sources[year]=st.enter_context(WarpedVRT(src,crs=target.crs,transform=target.transform,
                width=target.width,height=target.height,src_nodata=src.nodata,
                nodata=-9999,resampling=Resampling.average,dtype="float32"))
        for _,window in target.block_windows(1):
            area=target.read(3,window=window)!=0
            if not area.any():continue
            fractions=forest.read([1,4],window=window)
            waterfr=water.read([1,2],window=window)
            strict=(area&(fractions[0]>=FOREST_MIN)&(fractions[1]>=KNOWN_MIN)
                &(waterfr[0]<=WATER_MAX)&(waterfr[1]<=WATER_MAX))
            count=int(strict.sum())
            global_count["strict"]+=count
            if not count:continue
            rr,cc=np.nonzero(strict)
            east=target.transform.c+(window.col_off+cc+.5)*25
            north=target.transform.f-(window.row_off+rr+.5)*25
            eb=np.floor(east/20000).astype(int);nb=np.floor(north/20000).astype(int)
            bits=target.read(1,window=window)[rr,cc]
            undated=target.read(2,window=window)[rr,cc]
            # Shift unsigned year bits instead of masking with Python ~65535,
            # which is negative and raises OverflowError on NumPy uint32.
            if np.any((bits >> np.uint32(16)) != 0):
                raise ValueError("Unexpected post2018 harvest bits")
            valid={}
            values={}
            for year,vrt in sources.items():
                v=np.ma.asarray(vrt.read(1,window=window,masked=True),dtype="float64").filled(np.nan)[rr,cc]
                values[year]=v
                valid[year]=np.isfinite(v)&(v>=0)
                global_count["valid_"+str(year)]+=int(valid[year].sum())
            global_count["joint_valid"]+=int(np.sum(valid[2015]&valid[2018]))
            global_count["undated"]+=int(np.sum(undated!=0))
            for anchor in ANCHORS:
                for year in range(YEAR_ZERO,anchor+1):
                    unknown,cut,clean=classify(valid[anchor],bits,undated,year,anchor)
                    key=(anchor,year)
                    ctr=accum[key]
                    ctr["anchor_valid"]+=int(valid[anchor].sum())
                    ctr["anchor_invalid"]+=int((~valid[anchor]).sum())
                    ctr["undated_unknown"]+=int(unknown.sum())
                    ctr["registered_cut_between"]+=int(cut.sum())
                    ctr["no_registered_intervening_cut"]+=int(clean.sum())
                    # These are original product density sums on the ORIGINAL
                    # individually eligible cells, not harvested tons or
                    # harmonized physical biomass. Never sum invalid/NoData.
                    for name,subset in (("no_registered_intervening_cut",clean),
                                        ("registered_cut_between",cut),
                                        ("undated_unknown",unknown)):
                        ctr["raw_anchor_density_sum_"+name]+=float(values[anchor][subset].sum(dtype="float64"))
                    # Block-wise diagnostics independent of any SGD3/2025 mask.
                    for x,y in np.unique(np.column_stack((eb,nb)),axis=0):
                        q=(eb==x)&(nb==y)
                        b=blocks[(anchor,year,int(x),int(y))]
                        b["anchor_valid"]+=int(np.sum(valid[anchor]&q))
                        b["undated_unknown"]+=int(np.sum(unknown&q))
                        b["registered_cut_between"]+=int(np.sum(cut&q))
                        b["no_registered_intervening_cut"]+=int(np.sum(clean&q))
                        for name,subset in (("no_registered_intervening_cut",clean),
                                            ("registered_cut_between",cut),
                                            ("undated_unknown",unknown)):
                            b["raw_anchor_density_sum_"+name]+=float(values[anchor][subset&q].sum(dtype="float64"))
    expected=prior["strict_NMD2018_forest_cells"]
    if global_count["strict"]!=expected:raise ValueError("PR265 strict full forest closure failed")
    for anchor in ANCHORS:
        for year in range(YEAR_ZERO,anchor+1):
            akey=accum[(anchor,year)]
            if akey["anchor_valid"]!=global_count["valid_"+str(anchor)]:
                raise ValueError("Anchor validity changed within annual population")
            if sum(akey[k] for k in ("anchor_valid","anchor_invalid"))!=expected:
                raise ValueError("Annual forest coverage does not close")
            if sum(akey[k] for k in ("undated_unknown","registered_cut_between","no_registered_intervening_cut"))!=akey["anchor_valid"]:
                raise ValueError("Annual registered harvest partition does not close")
            bkeys=[b for k,b in blocks.items() if k[:2]==(anchor,year)]
            for k in ("anchor_valid","registered_cut_between","undated_unknown","no_registered_intervening_cut"):
                if sum(b[k] for b in bkeys)!=akey[k]:
                    raise ValueError("Geographic 20km blocks do not close "+k)
            for name in ("no_registered_intervening_cut","registered_cut_between","undated_unknown"):
                k="raw_anchor_density_sum_"+name
                actual=sum(b[k] for b in bkeys)
                expected_sum=akey[k]
                if not np.isclose(actual,expected_sum,rtol=1e-10,atol=1e-3):
                    raise ValueError("Block modelled anchor sum does not close "+k)
                if akey[name]>0 and (not np.isfinite(expected_sum) or expected_sum<0):
                    raise ValueError("Nonfinite or negative native-product anchor sum")
    out={"status":"REAL_FULL_CITY_2015_2018_NUMERIC_ANCHOR_STOCK_BY_HARVEST_271_NOT_HISTORICAL_GROWTH",
         "analysis_crs":"EPSG:3006","cell_size_m":25,"cell_area_ha":.0625,
         "full_strict_NMD2018_forest_cells":expected,
         "full_strict_forest_area_ha":expected*.0625,
         "valid_original_2015_cells":global_count["valid_2015"],
         "valid_original_2018_cells":global_count["valid_2018"],
         "joint_valid_original_cells":global_count["joint_valid"],
         "anchor_products_are_separate_not_component_harmonized":True,
         "2000_2002_harvest_history_unknown":True,
         "no_2025_or_SGD3_inputs":True,
         "no_felled_mass_from_harvest_polygons":True,
         "no_historical_biomass_or_growth_estimated":True,
         "raw_product_units_not_harmonized_physical_tTS":True,
         "native_2015_2018_product_density_sum_is_not_felled_biomass":True,
         "no_2010_reference_used":True,
         "undated_harvest_cells_on_strict_forest":global_count["undated"],
         "annual":[{"anchor":key[0],"target_year":key[1],**dict(v)}
                   for key,v in sorted(accum.items())],
         "geographic_20km_blocks":[{"anchor":k[0],"target_year":k[1],
                    "east_block":k[2],"north_block":k[3],**dict(v)}
                    for k,v in sorted(blocks.items())],
         "unregistered_harvest_cannot_be_excluded":True,
         "NMD2018_strict_forest_not_independent_2000_land_cover":True,
         "next_step":"Fit time-relevant age/SIS/structure increments on same exact no-intervening-cut cells, keeping both source product stocks independent",
         "physical_version_2_approved":False}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("PASS_REAL_FULL_CITY_NUMERIC_ANCHOR_STOCK_271",expected,
          global_count["valid_2015"],global_count["valid_2018"])

def test():
    valid=np.array([True,True,True,False])
    bits=np.array([1<<(2007-2003),1<<(2016-2003),0,0],dtype=np.uint32)
    undated=np.array([0,0,1,0])
    unknown,cut,clean=classify(valid,bits,undated,2003,2015)
    assert unknown.tolist()==[False,False,True,False]
    assert cut.tolist()==[True,False,False,False]
    assert clean.tolist()==[False,True,False,False]
    _,cut18,_=classify(valid,bits,undated,2003,2018)
    assert cut18.tolist()==[True,True,False,False]
    _,cut_at_anchor,_=classify(valid,bits,undated,2018,2018)
    assert not cut_at_anchor.any()
    # Regression: 16 year flags are legal, bit 16 and above are forbidden.
    proper=np.array([0,(1<<16)-1,1<<15],dtype=np.uint32)
    assert not np.any((proper>>np.uint32(16))!=0)
    illegal=np.array([1<<16,(1<<16)|1],dtype=np.uint32)
    assert np.all((illegal>>np.uint32(16))!=0)
    print("PASS_SYNTHETIC_271_ANNUAL_HARVEST_DATE_BITS")

if __name__=="__main__":
    test()
    main()
