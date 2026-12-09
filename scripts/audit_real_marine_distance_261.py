"""PR261: actual forest-cell distance to verified marine level-1 GSHHG coastline.

GSHHG shoreline geometry (not lake edges) is reprojected in full, clipped
from original boundary before local reprojection. Source-product difference
is NOT biological growth. No new historical age, no regression.
"""
from collections import Counter,defaultdict
from datetime import date
import math
from pathlib import Path
import numpy as np
from pyproj import CRS,Transformer
from shapely.geometry import shape,box
from shapely.ops import transform
from shapely.strtree import STRtree
import shapely

EDGES=(0,1000,3000,10000,25000,float("inf"))
LABELS=("0-1km","1-3km","3-10km","10-25km","25km+")
FIELDS=("SLU2015","SGD2","SGD3","SI_pine","SI_spruce","spruce_share_2015",
        "model_age_pine_2025","model_age_spruce_2025")
FIRST=(date(2025,1,1)-date(1970,1,1)).days
LAST=(date(2026,1,1)-date(1970,1,1)).days

def iter_lines(geom):
    if geom.is_empty:return
    if geom.geom_type in ("LineString","LinearRing"):
        yield geom
    elif hasattr(geom,"geoms"):
        for part in geom.geoms:
            yield from iter_lines(part)

class MarineCoast261:
    def __init__(self,shapefile):
        import fiona
        self.shapefile=str(shapefile)
        # Geographic envelope provides a very generous buffer relative to Lulea.
        # It is a CLIP OF EXISTING MARINE BOUNDARY, NOT bbox perimeter coastline.
        bbox=box(17,63,27,68)
        coastal=[]
        with fiona.open(str(shapefile)) as src:
            source_crs=CRS.from_user_input(src.crs_wkt or src.crs)
            if source_crs.to_epsg()!=4326:
                raise ValueError(f"GSHHG GSHHS_h_L1 unexpected CRS {source_crs}; expected EPSG:4326")
            to_grid=Transformer.from_crs(source_crs,"EPSG:3006",always_xy=True).transform
            for feature in src.filter(bbox=(17,63,27,68)):
                geom=shape(feature["geometry"])
                # Level 1 is land-ocean edge. Never include lake boundaries (L2).
                # Clip the boundary itself so the bbox edges are NEVER added.
                clipped=geom.boundary.intersection(bbox)
                for line in iter_lines(clipped):
                    if line.length==0:continue
                    local=transform(to_grid,line)
                    if local.length>0:coastal.append(local)
        if not coastal:raise ValueError("No verifiable GSHHG L1 coastline near Lulea")
        self.coast=coastal
        self.tree=STRtree(coastal)
        self.n_edges=len(coastal)
        self.by_zone=defaultdict(lambda:{"n":0,"sum":Counter(),"blocks":Counter(),"distance_sum_m":0.0})
        self.n=0
        self.sum_all=Counter()
    def add(self,base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,share,si_pine,si_spruce,transform_grid,window):
        vals=(base,oldbits,joint,newbits,pine,spruce,b15,b18,b25,indexday,share,si_pine,si_spruce)
        if len({v.shape for v in vals})!=1:raise ValueError("Coastal inputs misaligned")
        if abs(transform_grid.a-25)>1e-8 or abs(transform_grid.e+25)>1e-8:
            raise ValueError("PR261 expected EPSG3006 north-up 25 m analysis grid")
        selected=(joint&(oldbits==0)&(newbits==0)&
                  np.isfinite(pine)&(pine>0)&(pine<300)&
                  np.isfinite(spruce)&(spruce>0)&(spruce<300)&
                  np.isfinite(b25)&(b25>=0)&
                  (indexday>=FIRST)&(indexday<LAST))
        if not selected.any():return
        for array in (b15,b18,si_pine,si_spruce,share):
            if np.any(selected&~np.isfinite(array)):raise ValueError("Nonfinite selected source value")
        rr,cc=np.nonzero(selected)
        x=transform_grid.c+(window.col_off+cc+.5)*25
        y=transform_grid.f-(window.row_off+rr+.5)*25
        points=shapely.points(x,y)
        nearest=self.tree.nearest(points)
        nearest_lines=np.array([self.coast[int(k)] for k in nearest],dtype=object)
        dist=np.asarray(shapely.distance(points,nearest_lines),dtype=float)
        if np.any(~np.isfinite(dist)) or np.any(dist<0) or np.any(dist>250000):
            raise ValueError("Invalid coastline distance, missing coast or bbox")
        zone=np.searchsorted(np.asarray(EDGES[1:]),dist,side="right")
        bx=np.floor(x/20000).astype(int);by=np.floor(y/20000).astype(int)
        fields={
          "SLU2015":b15[rr,cc],"SGD2":b18[rr,cc],"SGD3":b25[rr,cc],
          "SI_pine":si_pine[rr,cc],"SI_spruce":si_spruce[rr,cc],
          "spruce_share_2015":share[rr,cc],
          "model_age_pine_2025":pine[rr,cc],
          "model_age_spruce_2025":spruce[rr,cc]}
        if hasattr(self,"stratify_add"):
            self.stratify_add(zone,bx,by,fields)
        self.n+=len(rr)
        for key,a in fields.items():
            self.sum_all[key]+=float(np.sum(a,dtype="float64"))
        for index,label in enumerate(LABELS):
            m=(zone==index)
            if not np.any(m):continue
            q=self.by_zone[label]
            q["n"]+=int(m.sum())
            q["distance_sum_m"]+=float(np.sum(dist[m]))
            for key,a in fields.items():
                q["sum"][key]+=float(np.sum(a[m],dtype="float64"))
            pairs,counts=np.unique(np.column_stack((bx[m],by[m])),axis=0,return_counts=True)
            for pair,count in zip(pairs,counts):
                q["blocks"][tuple(map(int,pair))]+=int(count)
    def report(self,strict=True):
        if strict and self.n!=75423:raise ValueError(f"Exact #248 population was not reproduced: {self.n}")
        if sum(q["n"] for q in self.by_zone.values())!=self.n:raise ValueError("Distance zone closure failed")
        zones=[]
        for label in LABELS:
            q=self.by_zone[label];n=q["n"]
            means={key:q["sum"][key]/n if n else None for key in FIELDS}
            d1518=means["SGD2"]-means["SLU2015"] if n else None
            d1825=means["SGD3"]-means["SGD2"] if n else None
            zones.append({
              "coast_distance_zone":label,"cells":n,"area_ha":n*.0625,
              "mean_distance_m":q["distance_sum_m"]/n if n else None,
              "source_means_ton_TS_per_ha":{key:means[key] for key in ("SLU2015","SGD2","SGD3")},
              "source_product_differences_ton_TS_per_ha":{"SGD2_minus_SLU2015":d1518,"SGD3_minus_SGD2":d1825},
              "covariate_means":{key:means[key] for key in FIELDS[3:]},
              "20km_blocks_with_cells":len(q["blocks"]),
              "20km_blocks_with_at_least_100_cells":sum(c>=100 for c in q["blocks"].values()),
              "insufficient_for_spatial_inference":n<100 or sum(c>=100 for c in q["blocks"].values())<3
            })
        total_means={key:self.sum_all[key]/self.n for key in FIELDS}
        return {
          "status":"REAL_GSHHG_MARINE_COAST_DISTANCES_EXACT_248_CELLS_PRODUCT_CONTRAST_NOT_GROWTH",
          "analysis_crs":"EPSG:3006","cell_size_m":25,
          "source_coast_crs":"EPSG:4326","coast_source":"GSHHG 2.3.7 high L1 land-ocean boundary",
          "marine_shoreline_source_url":"https://www.soest.hawaii.edu/pwessel/gshhg/gshhg-shp-2.3.7.zip",
          "source_license":"GNU LGPL, cite GSHHG Wessel & Smith; maintain notices",
          "coastal_line_components":self.n_edges,
          "exact_pilot_cells":self.n,
          "sample_area_ha":self.n*.0625,
          "distance_method":"nearest exact projected point-to-GSHHG-L1 shoreline, not lakes, not bbox",
          "all_cohort_source_means":{k:total_means[k] for k in ("SLU2015","SGD2","SGD3")},
          "coast_distance_zones":zones,
          "boundary_source_is_2017_GSHHG_not_survey_grade":True,
          "wind_exposure_directly_measured":False,
          "source_product_contrast_is_biological_growth":False,
          "independent_field_validation_completed":False,
          "sample_is_unbiased_municipality":False,
          "2025_model_ages_retrospective_only":True,
          "no_physical_v2":True
        }

def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    from shapely.geometry import LineString
    c=MarineCoast261.__new__(MarineCoast261)
    c.coast=[LineString([(600100,7399900),(600100,7400100)])]
    c.tree=STRtree(c.coast);c.n_edges=1
    c.by_zone=defaultdict(lambda:{"n":0,"sum":Counter(),"blocks":Counter(),"distance_sum_m":0.0})
    c.n=0;c.sum_all=Counter()
    a=np.ones((2,2),bool);z=np.zeros((2,2),dtype="uint32")
    age=np.full((2,2),75.);bio=np.full((2,2),90.)
    c.add(a,z,a,z,age,age,bio,bio+5,bio+7,np.full((2,2),FIRST+100),
          np.full((2,2),.4),np.full((2,2),15.),np.full((2,2),17.),
          from_origin(600000,7400000,25,25),Window(0,0,2,2))
    q=c.report(strict=False)
    assert q["exact_pilot_cells"]==4
    assert sum(x["cells"] for x in q["coast_distance_zones"])==4
    assert abs(q["all_cohort_source_means"]["SGD3"]-97)<1e-8
    print("PASS_SYNTHETIC_GSHHG_DISTANCE_ZONE_261")
if __name__=="__main__":synthetic_test()
