#!/usr/bin/env python3
"""PR221: count-balanced whole 20-km spatial blocks in EPSG:3006.

Only accumulated cross-products per block, never cell records, are retained.
Fold allocation is determined once from ALL matching cells and reused for the
no-registered-harvest subset to avoid outcome-dependent sample partitions.
"""
from collections import defaultdict
import numpy as np
from audit_basal_incremental_218 import K,P,Moments
from audit_biomass_variable_screen_219 import screen

BLOCK_M=20000

class GeographicBlocks:
    def __init__(self):
        self.by_block={}
        self.cells=0
    def add(self,mask,transform,window,volume,spruce,dgv,sis_pine,sis_spruce,basal,b15,b18):
        rr,cc=np.nonzero(mask)
        if not len(rr):return
        if abs(transform.b)>1e-10 or abs(transform.d)>1e-10:
            raise ValueError("Non-north-up EPSG:3006 target grid")
        xx=transform.c+(window.col_off+cc+.5)*transform.a
        yy=transform.f+(window.row_off+rr+.5)*transform.e
        bx=np.floor(xx/BLOCK_M).astype("int64")
        by=np.floor(yy/BLOCK_M).astype("int64")
        v,s,d,si,sj,g=[a[rr,cc] for a in (volume,spruce,dgv,sis_pine,sis_spruce,basal)]
        if not all(np.isfinite(a).all() for a in (v,s,d,si,sj,g)):
            raise ValueError("Nonfinite matched covariates")
        if min(v.min(),s.min(),d.min(),si.min(),sj.min(),g.min())<0 or s.max()>1.000001:
            raise ValueError("Invalid matched covariates")
        x=np.column_stack((np.ones(len(rr)),np.log1p(v)/6,s,np.log1p(d),si/20,sj/20,g/20))
        y=np.stack((b15[rr,cc],b18[rr,cc]))
        coords=np.column_stack((bx,by))
        unique,inverse=np.unique(coords,axis=0,return_inverse=True)
        for i,k in enumerate(unique):
            sel=inverse==i
            key=(int(k[0]),int(k[1]))
            if key not in self.by_block:self.by_block[key]=Moments()
            self.by_block[key].add(np.zeros(int(sel.sum()),dtype="int8"),x[sel],y[:,sel])
        self.cells+=len(rr)

def _n(m):
    return int(m.n.sum())

def allocate(all_blocks):
    """Greedy descending-cell assignment, deterministic tie break.

    A block is indivisible. Five *nonempty* block groups required.
    Not a random split and not chosen using target biomass values.
    """
    items=sorted(((key,_n(m)) for key,m in all_blocks.by_block.items()),
                 key=lambda x:(-x[1],x[0][0],x[0][1]))
    if len(items)<K:
        return None
    fold_n=[0]*K
    fold_blocks=[0]*K
    mapping={}
    for key,n in items:
        f=min(range(K),key=lambda j:(fold_n[j],fold_blocks[j],j))
        mapping[key]=f
        fold_n[f]+=n
        fold_blocks[f]+=1
    if not all(fold_blocks) or not all(fold_n):
        raise ValueError("Balanced allocation produced empty fold")
    return mapping

def combine(blocks,mapping):
    m=Moments()
    block_n=[0]*K
    for key,source in blocks.by_block.items():
        f=mapping[key]
        block_n[f]+=1
        m.n[f]+=source.n[0]
        m.xx[f]+=source.xx[0]
        m.xy[:,f,:]+=source.xy[:,0,:]
        m.yy[:,f]+=source.yy[:,0]
    if int(m.n.sum())!=blocks.cells:
        raise ValueError("Geographic block moments do not reconcile")
    return m,block_n

def analyze(all_blocks,no_harvest):
    mapping=allocate(all_blocks)
    if mapping is None:return {"status":"INSUFFICIENT_DISTINCT_SPATIAL_BLOCKS",
                               "distinct_blocks":len(all_blocks.by_block)}
    if not set(no_harvest.by_block).issubset(mapping):
        raise ValueError("No-harvest block outside main cohort")
    am,ac=combine(all_blocks,mapping)
    nm,nc=combine(no_harvest,mapping)
    if not all(nm.n):
        return {"status":"EMPTY_NO_HARVEST_FOLD","fold_cell_counts":nm.n.tolist()}
    return {
        "status":"REAL_BALANCED_WHOLE_20KM_BLOCK_REGRESSION_DIAGNOSTIC",
        "block_crs":"EPSG:3006","cell_size_m":25,"block_width_m":BLOCK_M,
        "distinct_blocks":len(mapping),"assignment_is_outcome_blind":True,
        "all_blocks_held_whole":True,"adjacent_blocks_not_buffered":True,
        "all_joint_cells":{"blocks_per_fold":ac,**screen(am,allow_unfit_full=True,block_m=BLOCK_M)},
        "no_registered_2011_2018":{"blocks_per_fold":nc,**screen(nm,allow_unfit_full=True,block_m=BLOCK_M)},
        "block_distribution":{
            "all_cells_per_fold":am.n.tolist(),
            "control_cells_per_fold":nm.n.tolist(),
            "distinct_whole_blocks_per_fold":ac,
        },
        "not_independent_field_validation":True,
        "not_a_growth_or_harvest_estimate":True,
        "model_v2_created":False,
    }

def synthetic_test():
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    t=from_origin(400000,7400000,25,25)
    a=GeographicBlocks();h=GeographicBlocks()
    for i in range(10):
        win=Window(i*800,0,20,20)
        mask=np.ones((20,20),dtype=bool)
        rng=np.random.default_rng(221+i)
        v=rng.uniform(1,300,(20,20));s=rng.uniform(.1,.9,(20,20))
        d=rng.uniform(3,30,(20,20));si=rng.uniform(6,25,(20,20))
        sj=rng.uniform(6,25,(20,20));g=rng.uniform(3,35,(20,20))
        b15=v*.4+d; b18=g*5+v*.1
        inputs=(t,win,v,s,d,si,sj,g,b15,b18)
        a.add(mask,*inputs);h.add(mask,*inputs)
    out=analyze(a,h)
    assert out["status"].startswith("REAL_"),out
    assert min(out["block_distribution"]["all_cells_per_fold"])>0
    assert min(out["block_distribution"]["distinct_whole_blocks_per_fold"])>0
    assert out["all_joint_cells"]["cells"]==4000
    print("PASS_SYNTHETIC_221_WHOLE_BLOCK_ALLOCATION")
if __name__=="__main__":synthetic_test()
