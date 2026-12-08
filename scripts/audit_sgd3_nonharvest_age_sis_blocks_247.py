#!/usr/bin/env python3
"""PR247: quantify source-product differences among the 75,423 identical
SGD3/2025-index/age-valid cells without recorded 2003-2025 harvest.
Stratify by 2025 modeled ages, 2015 spruce share, official *raw* pine/spruce
SIS and 20km independent spatial blocks. NOT measured forest growth.
"""
from collections import Counter,defaultdict
from datetime import date
import numpy as np
DATE0=(date(2025,1,1)-date(1970,1,1)).days
DATE1=(date(2026,1,1)-date(1970,1,1)).days
STATUS="REAL_SGD3_THREE_ANCHOR_NO_REGISTERED_HARVEST_AGE_SPECIES_SIS_BLOCK_DIAGNOSTIC_NOT_GROWTH"
AGE=(0,20,40,60,80,100,140,300)
SPR=(0,.2,.4,.6,.8,1.00001)
SIS=(0,5,10,15,20,25,30,40,float("inf"))
PRODUCTS=("SLU2015","SGD2","SGD3")
class Strata247:
    def __init__(self):
        self.c=Counter()
        self.s=defaultdict(float)
        self.ss=defaultdict(float)
        self.blocks=defaultdict(lambda:{"n":0,"s15":0.,"s18":0.,"s25":0.})
    def _add(self,key,a,b,c):
        if not len(a):return
        n=len(a)
        self.c[key]+=n
        for p,v in zip(PRODUCTS,(a,b,c)):
            x=np.asarray(v,dtype="float64")
            self.s[(key,p)]+=float(x.sum(dtype="float64"))
            self.ss[(key,p)]+=float(np.square(x).sum(dtype="float64"))
    def add(self,base,oldbits,joint,newbits,pineage,spruceage,b15,b18,b25,indexday,
            sprucefrac,sispine,sisspruce,transform,window):
        vals=(base,oldbits,joint,newbits,pineage,spruceage,b15,b18,b25,indexday,sprucefrac,sispine,sisspruce)
        if len({v.shape for v in vals})!=1:raise ValueError("Source grids must match exactly")
        if np.any(joint&~base):raise ValueError("Original forest base and structural mask conflict")
        if transform.a!=25 or transform.e!=-25 or abs(transform.b)>1e-10 or abs(transform.d)>1e-10:
            raise ValueError("Require true EPSG3006 north-up 25m analysis grid")
        if np.any((newbits.astype("uint16")&~np.uint16(127))!=0):raise ValueError("Unexpected event bits")
        goodage=np.isfinite(pineage)&(pineage>0)&(pineage<300)&np.isfinite(spruceage)&(spruceage>0)&(spruceage<300)
        dated=(indexday>=DATE0)&(indexday<DATE1)
        if np.any((indexday>0)&~dated):raise ValueError("Cannot treat out-of-year scan index as 2025")
        mask=joint&(oldbits==0)&(newbits==0)&goodage&np.isfinite(b25)&(b25>=0)&dated
        self.c["matched"]+=int(mask.sum())
        if not mask.any():return
        valid=np.isfinite(sprucefrac)&(sprucefrac>=0)&(sprucefrac<=1)&np.isfinite(sispine)&(sispine>=0)&np.isfinite(sisspruce)&(sisspruce>=0)
        if np.any(mask&~valid):raise ValueError("Original #237 five-source variables not valid on matched cohort")
        for arr in (b15,b18,b25):
            if np.any(mask&(~np.isfinite(arr)|(arr<0))):raise ValueError("Missing or negative paired biomass")
        a=np.asarray(b15,dtype="float64")
        b=np.asarray(b18,dtype="float64")
        c=np.asarray(b25,dtype="float64")
        self._add(("all",),a[mask],b[mask],c[mask])
        for name,v,edges in (("pine_age_2025",pineage,AGE),
                              ("spruce_age_2025",spruceage,AGE),
                              ("spruce_fraction_2015",sprucefrac,SPR),
                              ("raw_SIS_pine",sispine,SIS),
                              ("raw_SIS_spruce",sisspruce,SIS)):
            for k,(lo,hi) in enumerate(zip(edges[:-1],edges[1:])):
                sel=mask&(v>=lo)&(v<hi)
                self._add((name,k),a[sel],b[sel],c[sel])
        # Geographic blocks are independent observation groups, no pixel-level
        # pseudo-replication. Only aggregate values, not coordinates, retained.
        rr,cc=np.nonzero(mask)
        xx=transform.c+(window.col_off+cc+.5)*25
        yy=transform.f+(window.row_off+rr+.5)*(-25)
        grid=np.column_stack((np.floor(xx/20000).astype("int64"),np.floor(yy/20000).astype("int64")))
        keys,inverse=np.unique(grid,axis=0,return_inverse=True)
        for k,xy in enumerate(keys):
            sub=(inverse==k)
            key=tuple(map(int,xy))
            out=self.blocks[key]
            out["n"]+=int(sub.sum())
            out["s15"]+=float(a[rr[sub],cc[sub]].sum(dtype="float64"))
            out["s18"]+=float(b[rr[sub],cc[sub]].sum(dtype="float64"))
            out["s25"]+=float(c[rr[sub],cc[sub]].sum(dtype="float64"))
    def _group(self,key):
        n=int(self.c[key])
        means={p:self.s[(key,p)]/n if n else None for p in PRODUCTS}
        diffs={
          "SGD2_minus_SLU2015":means["SGD2"]-means["SLU2015"] if n else None,
          "SGD3_minus_SGD2":means["SGD3"]-means["SGD2"] if n else None,
          "SGD3_minus_SLU2015":means["SGD3"]-means["SLU2015"] if n else None}
        return {"cells":n,"area_ha":n*.0625,"raw_mean_biomass":means,
                "paired_source_product_differences":diffs}
    def report(self,strict=True):
        if strict and self.c["matched"]!=75423:
            raise ValueError("Original #239/#244/#245 cohort unexpectedly changed")
        if self.c[("all",)]!=self.c["matched"]:
            raise ValueError("Matched primary cohort changed")
        groups={}
        for name,edges in (("pine_age_2025",AGE),("spruce_age_2025",AGE),
                          ("spruce_fraction_2015",SPR),
                          ("raw_SIS_pine",SIS),("raw_SIS_spruce",SIS)):
            rows=[{"min_inclusive":lo,
                   "max_exclusive":float(hi) if np.isfinite(hi) else None,
                   "open_upper_bound":bool(not np.isfinite(hi)),
                   **self._group((name,k))}
                   for k,(lo,hi) in enumerate(zip(edges[:-1],edges[1:]))]
            if sum(v["cells"] for v in rows)!=self.c["matched"]:
                raise ValueError("Missing cells within stratum "+name)
            groups[name]=rows
        blocks=[]
        for key,v in sorted(self.blocks.items()):
            n=v["n"]
            means={"SLU2015":v["s15"]/n,"SGD2":v["s18"]/n,"SGD3":v["s25"]/n}
            blocks.append({"block_east_20km":key[0],"block_north_20km":key[1],
                    "cells":n,"SGD2_minus_SLU2015":means["SGD2"]-means["SLU2015"],
                    "SGD3_minus_SGD2":means["SGD3"]-means["SGD2"],
                    "SGD3_minus_SLU2015":means["SGD3"]-means["SLU2015"]})
        if sum(x["cells"] for x in blocks)!=self.c["matched"]:
            raise ValueError("Spatial blocks do not partition 75,423 source cells")
        eligible=[x for x in blocks if x["cells"]>=100]
        def describe(field):
            if not eligible:return None
            values=np.array([v[field] for v in eligible])
            return {"blocks_ge_100_cells":len(values),"median_unweighted_block":float(np.median(values)),
                    "min_block":float(np.min(values)),"max_block":float(np.max(values)),
                    "share_blocks_positive":float(np.mean(values>0)),
                    "block_count_positive":int(np.sum(values>0))}
        return {"status":STATUS,"analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_matched_no_registered_2003_2025_cells":self.c["matched"],
            "full_pilot_is_spatially_systematic_not_full_municipality":True,
            "no_recorded_event_does_not_prove_undisturbed":True,
            "SLU2025_ages_are_modeled_not_historical_observations":True,
            "raw_SIS_units_and_observation_date_not_certified":True,
            "source_products_biomass_component_equivalence_verified":False,
            "SGD3_2025_scan_date_is_vector_index_not_raster_pixel":True,
            "raw_biomass_differences_are_measured_net_growth":False,
            "independent_field_validation_completed":False,
            "annual_biomass_growth_model_fitted":False,
            "all":self._group(("all",)),"strata":groups,
            "geographic_block_width_m":20000,
            "blocks":blocks,
            "geographic_block_summary":{
                "distinct_blocks":len(blocks),"eligible_blocks_at_least_100_cells":len(eligible),
                "SGD2_minus_SLU2015":describe("SGD2_minus_SLU2015"),
                "SGD3_minus_SGD2":describe("SGD3_minus_SGD2")},
            "note":"Compare raw modelled source products; age and raw SIS strata confound source-method, regional coverage and actual stand growth."}
def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    m=Strata247()
    z=(4,4);base=np.ones(z,bool);old=np.zeros(z,dtype="uint32");new=np.zeros(z,dtype="uint16")
    age=np.full(z,55.);v15=np.full(z,60.);v18=np.full(z,70.);v25=np.full(z,72.)
    fraction=np.full(z,.3);si=np.full(z,17.)
    m.add(base,old,base,new,age,age,v15,v18,v25,np.full(z,DATE0+200),
          fraction,si,si,from_origin(600000,7400000,25,25),Window(0,0,4,4))
    r=m.report(strict=False)
    assert r["all"]["cells"]==16
    assert r["all"]["paired_source_product_differences"]["SGD3_minus_SGD2"]==2
    assert r["geographic_block_summary"]["distinct_blocks"]==1
    for variable in ("raw_SIS_pine","raw_SIS_spruce"):
        final_bin=r["strata"][variable][-1]
        assert final_bin["min_inclusive"]==40
        assert final_bin["max_exclusive"] is None
        assert final_bin["open_upper_bound"] is True
    import json
    serialized=json.dumps(r,allow_nan=False)
    assert "\\\"max_exclusive\\\": null" in serialized
    print("PASS_SYNTHETIC_247_STRATA_SIS_20KM_BLOCKS_JSON_STRICT")
if __name__=="__main__":synthetic_test()
