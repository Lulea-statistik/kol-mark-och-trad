"""PR263: land/water quality gate plus comparable north-south model-product contrasts.

NMD2018 10m native categories are classified BEFORE true raster reprojection
to the existing 25m EPSG:3006 analysis grid. Strict land is operational
NMD2018 forest cover >=99%, known >=99%, water 61/62 fraction <=0.001;
it is NOT a legal shoreline survey or proof of historical land.
"""
from collections import defaultdict, Counter
from datetime import date
import numpy as np
from audit_real_marine_distance_261 import LABELS
from audit_coastal_common_support_262 import AdjustedCoast262

NORTH_SPLIT_M=7300000
MIN_ARM=20
FIELD_LIST=("SLU2015","SGD2","SGD3","SI_pine","spruce_share_2015")
FIRST=(date(2025,1,1)-date(1970,1,1)).days
LAST=(date(2026,1,1)-date(1970,1,1)).days

class LandNorthSouth263(AdjustedCoast262):
    def __init__(self,shapefile):
        super().__init__(shapefile)
        self.land_counts=defaultdict(Counter)
        self.land_sums=defaultdict(Counter)
        self.ns=defaultdict(lambda:{"n":0,"sum_1518":0.0,"sum_1825":0.0})
        self.received=0
        self.strict_count=0

    def audit_add(self,base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,share,si_pine,si_spruce,transform_grid,window,nmd_forest_fraction,nmd_known_fraction,nmd_marine_fraction,nmd_lake_fraction):
        vals=(base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,share,si_pine,si_spruce,nmd_forest_fraction,nmd_known_fraction,nmd_marine_fraction,nmd_lake_fraction)
        if len({v.shape for v in vals})!=1:raise ValueError("Mask or NMD window not aligned")
        selected=(joint&(oldbits==0)&(newbits==0)&
                  np.isfinite(pine)&(pine>0)&(pine<300)&
                  np.isfinite(spruce)&(spruce>0)&(spruce<300)&
                  np.isfinite(b25)&(b25>=0)&
                  (indexday>=FIRST)&(indexday<LAST))
        if not selected.any():return
        for frac in (nmd_forest_fraction,nmd_known_fraction,nmd_marine_fraction,nmd_lake_fraction):
            if np.any(~np.isfinite(frac[selected])):raise ValueError("Nonfinite NMD fraction")
            if np.any((frac[selected]<-1e-5)|(frac[selected]>1.00001)):raise ValueError("Invalid NMD coverage fraction")
        rr,cc=np.nonzero(selected)
        known=nmd_known_fraction[rr,cc]
        forest=nmd_forest_fraction[rr,cc]
        sea=nmd_marine_fraction[rr,cc]
        lake=nmd_lake_fraction[rr,cc]
        strict=(known>=.99)&(forest>=.99)&(sea<=.001)&(lake<=.001)
        water_any=(sea>.001)|(lake>.001)
        e=transform_grid.c+(window.col_off+cc+.5)*25
        n=transform_grid.f-(window.row_off+rr+.5)*25
        pt=__import__("shapely").points(e,n)
        nearest=self.tree.nearest(pt)
        nearest_lines=np.array([self.coast[int(k)] for k in nearest],dtype=object)
        dist=np.asarray(__import__("shapely").distance(pt,nearest_lines),dtype=float)
        if np.any(~np.isfinite(dist)) or np.any(dist>250000):raise ValueError("Invalid marine distance")
        coast=np.searchsorted([1000,3000,10000,25000],dist,side="right")
        group=(n>=NORTH_SPLIT_M).astype(int)
        eastband=np.floor(e/20000).astype(int)
        basestock=np.searchsorted([75.,125.],b15[rr,cc],side="right")
        sprucebins=np.searchsorted([1/3,2/3],share[rr,cc],side="right")
        sitebins=np.searchsorted([18.,24.],si_pine[rr,cc],side="right")
        bio1518=b18[rr,cc]-b15[rr,cc]
        bio1825=b25[rr,cc]-b18[rr,cc]
        self.received+=len(rr)
        self.strict_count+=int(strict.sum())
        for i,label in enumerate(LABELS):
            m=(coast==i)
            a=self.land_counts[label]
            a["selected"]+=int(m.sum())
            a["strict_land"]+=int(np.sum(m&strict))
            a["nmd_water_overlap"]+=int(np.sum(m&water_any))
            a["nmd_sea_overlap"]+=int(np.sum(m&(sea>.001)))
            a["nmd_lake_overlap"]+=int(np.sum(m&(lake>.001)))
            for condition,identifier in ((m,"all"),(m&strict,"strict")):
                t=self.land_sums[(label,identifier)]
                t["n"]+=int(condition.sum())
                t["sum1518"]+=float(np.sum(bio1518[condition],dtype="float64"))
                t["sum1825"]+=float(np.sum(bio1825[condition],dtype="float64"))
        qualified=strict&(coast<=2)
        keys=np.column_stack((eastband,coast,basestock,sprucebins,sitebins,group))
        for key in np.unique(keys[qualified],axis=0):
            match=qualified&np.all(keys==key,axis=1)
            k=tuple(int(x) for x in key)
            a=self.ns[k]
            a["n"]+=int(match.sum())
            a["sum_1518"]+=float(np.sum(bio1518[match],dtype="float64"))
            a["sum_1825"]+=float(np.sum(bio1825[match],dtype="float64"))

    def report_land_north_south(self,strict=True):
        if strict and self.received!=75423:raise ValueError(f"PR263 exact cohort differs: {self.received}")
        if sum(v["selected"] for v in self.land_counts.values())!=self.received:raise ValueError("Zone totals mismatch")
        if sum(v["strict_land"] for v in self.land_counts.values())!=self.strict_count:raise ValueError("Strict land totals mismatch")
        zones=[]
        for label in LABELS:
            x=self.land_counts[label]
            entry={"zone":label,**{k:int(x[k]) for k in ("selected","strict_land","nmd_water_overlap","nmd_sea_overlap","nmd_lake_overlap")}}
            for identifier in ("all","strict"):
                stat=self.land_sums[(label,identifier)]
                entry[identifier+"_SGD2_minus_SLU2015"]=stat["sum1518"]/stat["n"] if stat["n"] else None
                entry[identifier+"_SGD3_minus_SGD2"]=stat["sum1825"]/stat["n"] if stat["n"] else None
            zones.append(entry)
        matches=[]
        for key,south in self.ns.items():
            if key[-1]!=0 or south["n"]<MIN_ARM:continue
            north=self.ns.get(key[:-1]+(1,))
            if not north or north["n"]<MIN_ARM:continue
            matches.append((key,south,north))
        w=sum(min(s["n"],n["n"]) for k,s,n in matches)
        def delta(field):
            return sum(min(s["n"],n["n"])*(n[field]/n["n"]-s[field]/s["n"]) for _,s,n in matches)/w if w else None
        easts={key[0] for key,_,_ in matches}
        coasts={key[1] for key,_,_ in matches}
        return {
            "status":"REAL_NMD2018_STRICT_LAND_AND_COMPARABLE_NORTH_SOUTH_PRODUCT_DIAGNOSTIC",
            "analysis_crs":"EPSG:3006","cell_size_m":25,
            "original_nmd_crs":"EPSG:3006","nmd_native_cell_m":10,
            "fixed_sample_cells":self.received,"strict_land_cells":self.strict_count,
            "strict_land_rule":"NMD2018 native-class-before-reprojection forest>=99%,known>=99%, marine 62 and inland 61 each <=0.1% of 25m cell",
            "strict_land_is_surveyed_legal_land":False,
            "distance_to_coast_is_land_side_test":False,
            "zones":zones,
            "north_south":{
              "split_northing_m":NORTH_SPLIT_M,
              "north_definition":"EPSG3006 northing >=7300000m",
              "south_definition":"EPSG3006 northing <7300000m",
              "strata":"same EPSG3006 east 20km block, coast zone <=10km, 2015 biomass <75/75-125/>=125, spruce fraction <1/3/1/3-2/3/>=2/3, raw pine site index <18/18-24/>=24",
              "min_cells_per_group_per_stratum":MIN_ARM,
              "matched_strata":len(matches),
              "matched_east_20km_bands":len(easts),
              "matched_coast_zones":len(coasts),
              "south_cells_in_matches":sum(s["n"] for _,s,n in matches),
              "north_cells_in_matches":sum(n["n"] for _,s,n in matches),
              "weighted_matched_count":w,
              "north_minus_south_product_contrasts_ton_TS_ha":{
                "SGD2_minus_SLU2015":delta("sum_1518"),
                "SGD3_minus_SGD2":delta("sum_1825")
              },
              "sufficient_geographic_replication":len(easts)>=3 and len(coasts)>=2 and w>=100,
              "physical_growth_difference_proven":False
            },
            "nmd2018_not_proof_of_land_2015_or_2025":True,
            "wind_exposure_measured":False,
            "2025_age_used_as_adjustment":False,
            "geographic_sample_not_full_inland":True,
            "independent_biomass_growth_validation":False,
            "physical_v2_approved":False
        }

def synthetic_test():
    from collections import defaultdict
    item=LandNorthSouth263.__new__(LandNorthSouth263)
    item.land_counts=defaultdict(Counter)
    item.land_sums=defaultdict(Counter)
    item.ns=defaultdict(lambda:{"n":0,"sum_1518":0.0,"sum_1825":0.0})
    item.received=0;item.strict_count=0
    from shapely.strtree import STRtree
    from shapely.geometry import LineString
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    item.coast=[LineString([(600100,7299900),(600100,7300100)])]
    item.tree=STRtree(item.coast)
    mask=np.ones((2,2),dtype=bool)
    zero=np.zeros((2,2),dtype=int)
    full=np.ones((2,2),dtype=float)
    f=np.array([[1.,.5],[1.,1.]])
    water=np.array([[0.,.5],[0.,0.]])
    item.audit_add(mask,zero,mask,zero,full*50,full*60,full*80,full*90,full*100,
      full*FIRST,full*.4,full*20,full*21,from_origin(600000,7300000,25,25),
      Window(0,0,2,2),f,full,water,np.zeros((2,2)))
    out=item.report_land_north_south(strict=False)
    assert out["fixed_sample_cells"]==4
    assert out["strict_land_cells"]==3
    assert out["zones"][0]["nmd_water_overlap"]==1
    print("PASS_SYNTHETIC_263_STRICT_LAND_AND_NORTH_SOUTH")
if __name__=="__main__":synthetic_test()
