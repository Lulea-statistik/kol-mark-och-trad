#!/usr/bin/env python3
"""PR218: matched-cell out-of-block predictive value of basal raw pixels."""
import numpy as np
K=5
P=7
FEATURES=["intercept","log1p_total_volume2015_div6","spruce_fraction2015","log1p_DGV2015","SIS_pine_raw_div20","SIS_spruce_raw_div20","basal_raw_div20"]
class Moments:
    def __init__(self):
        self.n=np.zeros(K,dtype="int64");self.xx=np.zeros((K,P,P));self.xy=np.zeros((2,K,P));self.yy=np.zeros((2,K))
    def add(self,fold,x,y):
        if not len(fold):return
        if not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError("Nonfinite inputs")
        for f in range(K):
            ix=fold==f
            if not np.any(ix):continue
            a=x[ix];self.n[f]+=int(ix.sum());self.xx[f]+=a.T@a
            for j in range(2):
                v=y[j,ix];self.xy[j,f]+=a.T@v;self.yy[j,f]+=float(v@v)
def update(m,mask,transform,window,volume,spruce,dgv,sis_pine,sis_spruce,basal,b15,b18,block_m=5000):
    if not isinstance(block_m,int) or block_m<1000:raise ValueError("Invalid spatial block width")
    rows,cols=np.nonzero(mask)
    if not len(rows):return
    if abs(transform.b)>1e-10 or abs(transform.d)>1e-10:raise ValueError("Non north-up grid")
    bx=np.floor((transform.c+(window.col_off+cols+.5)*transform.a)/block_m).astype("int64")
    by=np.floor((transform.f+(window.row_off+rows+.5)*transform.e)/block_m).astype("int64")
    folds=np.mod((bx*73856093)^(by*19349663),K)
    v,s,d,si,sj,g=[a[rows,cols] for a in (volume,spruce,dgv,sis_pine,sis_spruce,basal)]
    if not all(np.isfinite(a).all() for a in (v,s,d,si,sj,g)):raise ValueError("Nonfinite source covariates")
    if min(v.min(),s.min(),d.min(),si.min(),sj.min(),g.min())<0 or s.max()>1.000001:raise ValueError("Invalid source covariates")
    x=np.column_stack((np.ones(len(rows)),np.log1p(v)/6,s,np.log1p(d),si/20,sj/20,g/20))
    m.add(folds,x,np.stack((b15[rows,cols],b18[rows,cols])))
def report(m):
    n=int(m.n.sum())
    if n<100 or np.count_nonzero(m.n)<K:return {"status":"INSUFFICIENT_FOLDS","cells":n}
    results={}
    for j,key in enumerate(("biomass2015","biomass2018")):
        variants={}
        for name,p in (("without_basal",P-1),("plus_basal",P)):
            total=0.;folds=[]
            for f in range(K):
                xx=m.xx.sum(axis=0)[:p,:p]-m.xx[f,:p,:p]
                xy=m.xy[j].sum(axis=0)[:p]-m.xy[j,f,:p]
                ev=np.linalg.eigvalsh(xx)
                if ev[0]<=0 or ev[-1]/ev[0]>1e10:
                    return {"status":"UNSTABLE_COLLINEARITY","cells":n,"outcome":key,"variant":name,"fold":f}
                beta=np.linalg.solve(xx,xy)
                sse=float(m.yy[j,f]-2*beta@m.xy[j,f,:p]+beta@m.xx[f,:p,:p]@beta)
                if sse< -1e-5*max(1.,m.yy[j,f]):raise ValueError("Negative predictive SSE")
                sse=max(0.,sse);total+=sse
                folds.append({"fold":f,"test_cells":int(m.n[f]),"rmse":float(np.sqrt(sse/m.n[f]))})
            variants[name]={"cv_rmse":float(np.sqrt(total/n)),"folds":folds}
        a=variants["without_basal"]["cv_rmse"];b=variants["plus_basal"]["cv_rmse"]
        results[key]={**variants,"rmse_improvement_absolute":float(a-b),
                      "rmse_improvement_percent":float(100*(a-b)/a) if a>0 else None}
    return {"status":"REAL_SAME_CELL_SPATIAL_BLOCK_CV_NOT_PHYSICAL_VALIDATION",
            "analysis_crs":"EPSG:3006","cell_size_m":25,"cells":n,
            "area_ha":n*.0625,"fold_cells":m.n.tolist(),"block_size_m":5000,
            "adjacent_blocks_not_buffered":True,"features":FEATURES,
            "stand_age_control_available":False,"basal_raw_m2_per_ha_verified":False,
            "SIS_scale_and_date_verified":False,"no_independent_field_biomass":True,
            "same_2015_covariates_for_both_products":True,
            "not_a_growth_estimate":True,"nonrepresentative_pilot":True,
            "new_model_v2_created":False,"outcomes":results}
def synthetic_test():
    rng=np.random.default_rng(218);m=Moments()
    for f in range(K):
        n=200;v=rng.uniform(1,300,n);s=rng.uniform(0,1,n);d=rng.uniform(4,40,n)
        si=rng.uniform(5,30,n);sj=rng.uniform(5,30,n);g=rng.uniform(1,40,n)
        x=np.column_stack((np.ones(n),np.log1p(v)/6,s,np.log1p(d),si/20,sj/20,g/20))
        y=40+8*x[:,1]+2*x[:,2]+2*x[:,3]+15*x[:,6]
        m.add(np.full(n,f),x,np.stack((y,y+3)))
    result=report(m)
    assert result["status"].startswith("REAL_"),result
    assert result["outcomes"]["biomass2015"]["rmse_improvement_absolute"]>0
    print("PASS_SYNTHETIC_218_SPATIAL_MOMENTS_REGRESSION")
if __name__=="__main__":synthetic_test()
