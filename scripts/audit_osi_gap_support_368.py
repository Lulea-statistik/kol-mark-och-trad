#!/usr/bin/env python3
"""Bound actual coverage of missing SLU 2000 by historical point proximity.
No imputation published: later forest support is not proof of forest in 2000.
"""
import argparse,collections,json,math,tempfile,zipfile
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from pyproj import Transformer
from shapely.geometry import mapping
from scipy.spatial import cKDTree
from audit_osi_lulea_365 import sha,SHA
from audit_osi_slu2000_366 import getrows,cv,stats,check,rounded,native_boundary,block_improvement
from audit_osi_historical_age_367 import history_features

YEARS=(2000,2005,2010)
STATUS='REAL_OSI_GAP_SUPPORT_368_NOT_IMPUTED_FOREST_OR_BIOMASS'
def load_rasters(folder,meta,boundary):
    z=[];t=None;sh=None;hashes={}
    for y in YEARS:
        for k in ('age','vol'):
            name=k+str(y);m=meta[name];p=folder/m['original_source_name'];check(sha(p)==m['sha256'],'source hash '+name)
            with rasterio.open(p) as ds:
                check(ds.crs.to_epsg()==3021 and ds.res==(25.,25.) and ds.nodata==-9999 and ds.count==1 and ds.scales==(1.,) and ds.offsets==(0.,),'metadata '+name)
                if t is None:t=ds.transform;sh=ds.shape
                check(sh==ds.shape and np.allclose(tuple(t),tuple(ds.transform),atol=1e-7,rtol=0),'grid '+name)
                z.append(ds.read(1).astype('float32'));hashes[name]=m['sha256']
    a=np.stack(z).reshape(3,2,*sh);del z
    inside=geometry_mask([mapping(native_boundary(boundary,3021))],out_shape=sh,transform=t,invert=True)
    valid=np.all(np.isfinite(a)&(a>=0),axis=1)&inside
    return a,valid,inside,t,hashes

def groups(rows,xy,transform):
    # Collapse only geometric support, preserve alternatives for duplicate records.
    b,osi,_,_,_=history_features(rows,xy);uniq,inv=np.unique(xy,axis=0,return_inverse=True);members=collections.defaultdict(list)
    for i,k in enumerate(inv):members[k].append(i)
    ff=np.column_stack((b[:,2],osi));mean=np.vstack([ff[members[k]].mean(axis=0) for k in range(len(uniq))]);lo=np.vstack([ff[min(members[k],key=lambda i:(rows[i]['Alder'],rows[i]['fid']))] for k in range(len(uniq))]);hi=np.vstack([ff[max(members[k],key=lambda i:(rows[i]['Alder'],rows[i]['fid']))] for k in range(len(uniq))]);rep=np.array([len(members[k]) for k in range(len(uniq))]);
    x,y=transform.transform(uniq[:,0],uniq[:,1]);return uniq,np.column_stack((x,y)),mean,lo,hi,rep

def block(xy):return np.floor(xy[:,0]/20000).astype(int)*10000+np.floor(xy[:,1]/20000).astype(int)
def report_cv(y,Xbase,Xosi,Xlo,Xhi,anchor,cellblocks,sourceblocks,mask):
    # Do not let a single source point straddle train/test block boundary.
    m=mask&(cellblocks==sourceblocks);ix=np.flatnonzero(m)
    if len(ix)<50:return {'eligible_cells':int(mask.sum()),'same_block_cells':len(ix),'status':'INSUFFICIENT'}
    _,inv,counts=np.unique(anchor[ix],return_inverse=True,return_counts=True);w=np.ones(len(y));w[ix]=1/counts[inv]
    result={'eligible_cells':int(mask.sum()),'same_block_cells':len(ix),'excluded_cross_block_cells':int(mask.sum()-len(ix)),'unique_anchors':len(counts)}
    for label,weights in [('equal_cell',np.ones(len(y))),('equal_anchor',w)]:
        p0=cv(y,Xbase,m,weights,cellblocks);p1=cv(y,Xosi,m,weights,cellblocks);plo=cv(y,Xlo,m,weights,cellblocks);phi=cv(y,Xhi,m,weights,cellblocks);same=m&np.isfinite(p0)&np.isfinite(p1)&np.isfinite(plo)&np.isfinite(phi)
        q={'evaluated_cells':int(same.sum()),'blocks':len(set(cellblocks[same])),'metrics':{k:stats(y[same],p[same],weights[same]) for k,p in [('baseline',p0),('osi_mean',p1),('osi_min_age_record',plo),('osi_max_age_record',phi)]},'block_improvement':block_improvement(y,p0,p1,same,weights,cellblocks)};result[label]=q
    return result

def summarize(a,valid,inside,t,rows,xy):
    gap=inside&~valid[0];later_pos=(valid[1]&(a[1,1]>0))|(valid[2]&(a[2,1]>0));candidate=gap&later_pos;rr,cc=np.where(candidate);N=len(rr);check(N>0,'empty gaps')
    x,y=t*(cc+.5,rr+.5);cx=np.column_stack((x,y));to3006=Transformer.from_crs(3021,3006,always_xy=True);xx,yy=to3006.transform(x,y);xycell=np.column_stack((xx,yy));cb=block(xycell)
    u,native,feat,lo,hi,reps=groups(rows,xy,Transformer.from_crs(3006,3021,always_xy=True));pc,pr=(~t)*(native[:,0],native[:,1]);pc=np.floor(pc).astype(int);pr=np.floor(pr).astype(int);on=(pr>=0)&(pc>=0)&(pr<a.shape[-2])&(pc<a.shape[-1]);isgap=np.zeros(len(u),bool);isgap[on]=gap[pr[on],pc[on]];is_target=np.zeros(len(u),bool);is_target[on]=candidate[pr[on],pc[on]]
    targetid=rr*a.shape[-1]+cc;pointid=pr*a.shape[-1]+pc;celllookup={int(k):i for i,k in enumerate(targetid)};direct=np.full(N,-1,dtype=int)
    for j in np.flatnonzero(is_target):
        i=celllookup[int(pointid[j])];old=direct[i]
        if old<0 or np.sum((native[j]-cx[i])**2)<np.sum((native[old]-cx[i])**2):direct[i]=j
    result={'municipal_native_cells':int(inside.sum()),'missing_2000_pair_inside':int(gap.sum()),'gap_with_later_valid_pair':int((gap&(valid[1]|valid[2])).sum()),'gap_with_positive_later_volume':N,'gap_positive_later_area_ha':N*.0625,'gap_without_positive_later_volume':int((gap&~later_pos).sum()),'gap_with_positive_2005':int((gap&valid[1]&(a[1,1]>0)).sum()),'gap_with_positive_2010':int((gap&valid[2]&(a[2,1]>0)).sum()),'gap_positive_both':int((gap&valid[1]&valid[2]&(a[1,1]>0)&(a[2,1]>0)).sum()),'unique_osi_locations':len(u),'osi_locations_center_in_gap':int(isgap.sum()),'osi_locations_center_in_candidate':int(is_target.sum()),'osi_candidate_direct_unique_cells':int((direct>=0).sum()),'scenarios':{}}
    # Do not silently drop historically productive point locations lacking later corroboration.
    no_later=isgap&~is_target;positive=no_later&(feat[:,2]>0)&((feat[:,1]-2000+feat[:,0])>0)
    result['historical_gap_without_later_positive_reference']={'point_locations':int(no_later.sum()),'unique_native_cells':int(len(np.unique(pointid[no_later]))),'positive_raw_age_and_volume_locations_mean_record':int(positive.sum()),'positive_raw_age_and_volume_unique_cells':int(len(np.unique(pointid[positive]))),'nominal_exact_cell_ha_not_verified_forest':float(len(np.unique(pointid[no_later]))*.0625),'note':'Historical productive class only; no later positive-volume corroboration. Report separately, no extrapolation or validation.'}
    scenarios={'direct_cell':direct}
    for label,eligible in [('strict_gap_anchor',isgap),('any_osi_anchor',on)]:
        ids=np.flatnonzero(eligible);check(len(ids)>0,'no anchors');dist,ind=cKDTree(native[ids]).query(cx,k=1,distance_upper_bound=100.0000001);near=np.full(N,-1,dtype=int);ok=np.isfinite(dist);near[ok]=ids[ind[ok]]
        for r in (25,50,100):scenarios[f'{label}_{r}m']=np.where(dist<=r,near,-1)
    for label,ind in scenarios.items():
        m=ind>=0; ii=np.maximum(ind,0);dist=np.linalg.norm(native[ii]-cx,axis=1);aids=np.unique(ii[m]);f=feat[ii];fl=lo[ii];fh=hi[ii];sourceblocks=block(u[ii]);base=np.column_stack((xycell[:,0]/1000,xycell[:,1]/1000));Xs=[np.column_stack((base,z)) for z in (f,fl,fh)];q={'cells':int(m.sum()),'nominal_ha':float(m.sum()*.0625),'percent_of_candidate':rounded(100*m.sum()/N),'unique_anchors':len(aids),'repeated_location_anchors':int((reps[aids]>1).sum()),'cells_assigned_repeated_location':int(np.sum(m&(reps[ii]>1))),'cells_anchor_center_missing_2000':int(np.sum(m&isgap[ii])),'distance_median_m':rounded(np.median(dist[m])) if m.any() else None,'distance_max_m':rounded(dist[m].max()) if m.any() else None,'raw_osi_age2000_hypothesis_mean':rounded(f[m,1].mean()) if m.any() else None,'raw_osi_age2000_min_record_mean':rounded(fl[m,1].mean()) if m.any() else None,'raw_osi_age2000_max_record_mean':rounded(fh[m,1].mean()) if m.any() else None,'raw_osi_volume_mean':rounded(f[m,2].mean()) if m.any() else None,'raw_volume_times_nominal_cell_area_index_not_m3sk':rounded(f[m,2].sum()*.0625),'reference_tests':{}}
        # All tests use actual later positive-volume reference cells, not 2000 truth.
        for j in (1,2):
            good=m&valid[j,rr,cc]&(a[j,1,rr,cc]>0)
            for k,metric in enumerate(('age','volume')):
                y=a[j,k,rr,cc].astype(float);q['reference_tests'][f'{YEARS[j]}_{metric}']=report_cv(y,base,*Xs,ii,cb,sourceblocks,good)
            if j==2:
                both=good&valid[1,rr,cc];prev=a[1,:,rr,cc];check(prev.shape==(N,2),'previous shape');B=np.column_stack((base,prev));Xs2=[np.column_stack((B,z)) for z in (f,fl,fh)];q['reference_tests']['2010_age_with_2005_anchor']=report_cv(a[2,0,rr,cc].astype(float),B,*Xs2,ii,cb,sourceblocks,both)
        result['scenarios'][label]=q
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--zip',type=Path,required=True);p.add_argument('--boundary',type=Path,required=True);p.add_argument('--source353',type=Path,required=True);p.add_argument('--rasters',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();check(sha(args.zip)==SHA,'OSI source');meta=json.loads(args.source353.read_text())['native_source_product_crs_resolution_sha256']
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(args.zip) as z:
        check(z.namelist()==['sksOSIPunkt.gpkg'],'ZIP');g=Path(z.extract('sksOSIPunkt.gpkg',d));rows,xy,_=getrows(g,args.boundary)
    a,v,ins,t,hashes=load_rasters(args.rasters,meta,args.boundary);data=summarize(a,v,ins,t,rows,xy)
    out={'status':STATUS,'osi_sha256':SHA,'boundary_sha256':sha(args.boundary),'raster_hashes':hashes,'native_epsg':3021,'point_epsg':3006,'boundary_epsg':4326,'cell_m':25,'candidate_definition':'2000 age/volume pair invalid, inside municipality, positive volume and valid age in at least one of 2005/2010. Later forest not evidence of earlier forest.','support':'Direct same native 25m cell; nearest point with own center missing 2000 (strict) or all eligible points (broad), distance 25/50/100m. Nominal cell area not stand area.','validation':'Later reference only. Hold out 20km blocks; remove different-block anchor assignments; compare geography-only vs same geography plus OSI features (mean or min/max age record per point), equal cell and equal source anchor. 2010 secondary also includes actual 2005 age and volume. No imputed 2000 values published.',**data};args.output.parent.mkdir(exist_ok=True,parents=True);args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
