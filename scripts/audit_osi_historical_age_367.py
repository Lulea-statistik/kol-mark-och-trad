#!/usr/bin/env python3
"""Test incremental ÖSI information beyond earlier SLU anchors on held-out blocks.
Reference is later SLU model, not measured forest age or biomass.
Optional dated harvest overlay is descriptive and never an input to predictions.
"""
import argparse, collections, json, math, re, tempfile, zipfile
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from pyproj import Transformer
from shapely.geometry import mapping
from audit_osi_lulea_365 import sha, SHA
from audit_osi_slu2000_366 import getrows, choices, stats, cv, native_boundary, check, rounded, block_improvement

YEARS=(2000,2005,2010)
STATUS='REAL_OSI_INCREMENTAL_HISTORICAL_SLU_AGE_367_NOT_FIELD_VALIDATION'
def sample(sources,meta,boundary,xy):
    a=[];t=None;sh=None;provenance={}
    for y in YEARS:
        for k in ('age','vol'):
            key=k+str(y);m=meta[key];p=sources/m['original_source_name'];check(sha(p)==m['sha256'],'hash '+key)
            with rasterio.open(p) as ds:
                check(ds.crs.to_epsg()==3021 and ds.count==1 and ds.res==(25.,25.) and ds.nodata==-9999 and ds.scales==(1.,) and ds.offsets==(0.,),'metadata '+key)
                if t is None:t=ds.transform;sh=ds.shape
                check(ds.shape==sh and np.allclose(tuple(ds.transform),tuple(t),rtol=0,atol=1e-7),'native grid '+key)
                a.append(ds.read(1).astype('float32'));provenance[key]=m['sha256']
    arr=np.stack(a).reshape(3,2,*sh);del a
    inside=geometry_mask([mapping(native_boundary(boundary,3021))],out_shape=sh,transform=t,invert=True)
    valid=np.all(np.isfinite(arr)&(arr>=0),axis=1)&inside
    x,y=Transformer.from_crs(3006,3021,always_xy=True).transform(xy[:,0],xy[:,1]); col,row=(~t)*(x,y);col=np.floor(col).astype(int);row=np.floor(row).astype(int)
    result={}
    for width in (1,3):
        n=np.zeros((3,len(row)),dtype=int);s=np.zeros((3,2,len(row)),dtype=float)
        for dy in range(-(width//2),width//2+1):
            for dx in range(-(width//2),width//2+1):
                rr=row+dy;cc=col+dx;idx=np.flatnonzero((rr>=0)&(cc>=0)&(rr<sh[0])&(cc<sh[1]))
                for i in range(3):
                    ii=idx[valid[i,rr[idx],cc[idx]]];n[i,ii]+=1;s[i,:,ii]+=arr[i,:,rr[ii],cc[ii]]
        out=np.full_like(s,np.nan)
        for i in range(3):
            use=n[i]>=math.ceil(width*width/2);out[i][:,use]=s[i][:,use]/n[i,use]
        result[str(width)]=out
    return result,provenance

def history_features(rows,xy):
    get=lambda k:np.array([r[k] if r[k] is not None else np.nan for r in rows],dtype=float)
    year=get('Inventeringar');age=get('Alder');vol=get('VirkesforradHektar');area=get('ArealHektar');sp=np.array([get(k) for k in ('Tall','Gran','Lov','Bok','Adellov')]).T;closure=np.all((sp>=0)&(sp<=10),axis=1)&(sp.sum(axis=1)==10)
    sis=[re.fullmatch(r'([A-Z])(\d+)',str(r['Standortsindex']).strip()) for r in rows];si=np.array([float(m[2]) if m else 0 for m in sis]);st=np.array([m[1] if m else '?' for m in sis]);
    check(np.all(np.isfinite(age)&np.isfinite(vol)&np.isfinite(year)&np.isfinite(area)&(age>=0)&(vol>=0)&(area>0)),'OSI input missing')
    base=np.column_stack((xy[:,0]/1000,xy[:,1]/1000,year));osi=np.column_stack((age+2000-year,vol,si,st!='?',*(st==s for s in ('T','G','B','C')),np.where(closure,sp[:,0]/10,0),np.where(closure,sp[:,1]/10,0),closure,np.log1p(area)))
    mult,_,_=choices(rows,xy);w=1/mult;blocks=np.floor(xy[:,0]/20000).astype(int)*10000+np.floor(xy[:,1]/20000).astype(int)
    return base,osi,w,blocks,area

def timeline_data(path,xy):
    with rasterio.open(path) as ds:
        check(ds.crs.to_epsg()==3006 and ds.res==(25.,25.) and ds.count==4 and ds.tags().get('YEAR_ZERO')=='2003' and ds.tags().get('YEAR_FIELD')=='Avvdatum (NOT Arendear)','timeline contract')
        a=np.array(list(ds.sample(xy,indexes=(1,2,3))),dtype='uint32');inside=a[:,2]==1;bits=np.where(inside,a[:,0],0);unknown=(a[:,1]>0)&inside
        first=np.full(len(xy),9999,dtype=int)
        for y in range(2003,2019):first=np.where((bits&(1<<(y-2003)))!=0,np.minimum(first,y),first)
        return bits,unknown,first,inside

def metric_set(y,preds,mask,w,blocks):
    same=mask&np.logical_and.reduce([np.isfinite(z) for z in preds.values()]);n=int(same.sum());r={'eligible_rows':int(mask.sum()),'evaluated_rows':n,'evaluated_point_weight':rounded(w[same].sum()),'blocks':len(set(blocks[same]))}
    r['metrics']={k:stats(y[same],v[same],w[same]) for k,v in preds.items()};return r,same

def compute(rows,xy,supports,events=None):
    base,osi,w,blocks,area=history_features(rows,xy);res={};harvest={}
    for name,arr in supports.items():
        valid=np.isfinite(arr[:,0])&np.isfinite(arr[:,1]);s={'valid_rows_by_year':{str(y):int(valid[i].sum()) for i,y in enumerate(YEARS)},'common_all_years_rows':int(valid.all(axis=0).sum()),'comparisons':{}};h={}
        for ti in (1,2):
            target=YEARS[ti];y=arr[ti,0];v=arr[ti,1]
            for prior in ([(0,)] if ti==1 else [(0,),(1,),(0,1)]):
                key=f'{target}_from_'+ '_'.join(str(YEARS[i]) for i in prior);mask=valid[ti]&np.logical_and.reduce([valid[i] for i in prior]);X=np.column_stack((base,*[arr[i].T for i in prior]));XO=np.column_stack((X,osi))
                # Identical target support, weights and held-out locations within comparison.
                pp={'physical_age_progression':arr[prior[-1],0]+target-YEARS[prior[-1]],'slu_prior_calibrated':cv(y,X,mask,w,blocks),'slu_prior_plus_osi':cv(y,XO,mask,w,blocks),'osi_only':cv(y,np.column_stack((base,osi)),mask,w,blocks)}
                pp['equal_blend']=.5*(pp['slu_prior_calibrated']+pp['slu_prior_plus_osi'])
                q,same=metric_set(y,pp,mask,w,blocks);check(same.sum()==mask.sum(),'incomplete common OOF '+key);q['block_comparison_plus_vs_without_osi']=block_improvement(y,pp['slu_prior_calibrated'],pp['slu_prior_plus_osi'],same,w,blocks)
                q['volume_secondary'],_=metric_set(v,{'slu_prior_calibrated':cv(v,X,mask,w,blocks),'slu_prior_plus_osi':cv(v,XO,mask,w,blocks)},mask,w,blocks)
                # Cross-year matched population is explicitly separate from larger year-specific one.
                q['all_years_common'],_=metric_set(y,pp,mask&valid.all(axis=0),w,blocks);s['comparisons'][key]=q
                if events is not None:
                    bits,unknown,first,inside=events;priorbit=(1<<(target-2003))-1;prior_event=(bits&priorbit)!=0;same_year=(bits&(1<<(target-2003)))!=0
                    # Same-year event cannot be ordered relative to raster scan; keep separate.
                    strata={'no_recorded_prior_or_same_year':inside&~prior_event&~same_year&~unknown,'recorded_strictly_before_target':inside&prior_event&~same_year&~unknown,'event_same_year':inside&same_year&~unknown,'unknown_date':unknown,'outside_timeline_cell_center':~inside}
                    h[key]={'strata':{k:metric_set(y,pp,mask&m,w,blocks)[0] if (mask&m).sum()>=10 else {'eligible_rows':int((mask&m).sum()),'suppressed_small_group':True} for k,m in strata.items()}}
                    # No target after the cutting year is used for modelled pre-cut age.
                    if prior==(0,) and target in (2005,2010):
                        years=range(2006,2011) if target==2005 else range(2011,2019)
                        hh={}
                        for cy in years:
                            m=mask&(first==cy)&~unknown
                            if m.sum()<10:hh[str(cy)]={'eligible_rows':int(m.sum()),'suppressed_small_group':True};continue
                            hh[str(cy)]=metric_set(y+cy-target,{k:z+cy-target for k,z in pp.items()},m,w,blocks)[0]
                        h[key]['first_event_proxy_age']=hh
            # Explicit opportunity: later valid age/vol but SLU2000 absent. Train/evaluate ONLY that population.
            missing=valid[ti]&~valid[0];p0=cv(y,base,missing,w,blocks);p1=cv(y,np.column_stack((base,osi)),missing,w,blocks);q,ms=metric_set(y,{'geography_year_only':p0,'geography_year_plus_osi':p1},missing,w,blocks);q['reported_area_ha_row_sum_not_unique']=rounded(area[missing].sum());q['block_comparison']=block_improvement(y,p0,p1,ms,w,blocks);s['comparisons'][f'{target}_missing_2000']=q
        res[name]=s
        if events is not None:harvest[name]=h
    return res,harvest

def main():
    p=argparse.ArgumentParser();p.add_argument('--zip',type=Path,required=True);p.add_argument('--boundary',type=Path,required=True);p.add_argument('--source353',type=Path,required=True);p.add_argument('--rasters',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--timeline',type=Path);p.add_argument('--timeline-report',type=Path);p.add_argument('--harvest-output',type=Path);a=p.parse_args()
    check(sha(a.zip)==SHA,'OSI source');meta=json.loads(a.source353.read_text())['native_source_product_crs_resolution_sha256']
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(a.zip) as z:
        check(z.namelist()==['sksOSIPunkt.gpkg'],'ZIP');g=Path(z.extract('sksOSIPunkt.gpkg',d));rows,xy,count=getrows(g,a.boundary)
    supports,hashes=sample(a.rasters,meta,a.boundary,xy);events=timeline_data(a.timeline,xy) if a.timeline else None
    res,h=compute(rows,xy,supports,events);metaout={'status':STATUS,'osi_zip_sha256':SHA,'boundary_sha256':sha(a.boundary),'raster_hashes':hashes,'native_epsg':3021,'point_epsg':3006,'boundary_epsg':4326,'eligible_productive_code_inside_rows':len(rows),'source_productive_rows':count,'support_note':'Paired age and volume valid within each nominal year; center (1x1) or at least 5/9 native cells (3x3); different years may have different support. No field or biomass validation.','cv_note':'OOF leave-one-20km-block-out; point weight 1/m; calibrated earlier SLU vs calibrated earlier SLU plus OSI vs equal blend. Same target rows per comparison; no harvest/target data in features. Physical progression is conditional no-disturbance benchmark.'}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps({**metaout,'supports':res},ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    if events is not None:
        check(a.harvest_output is not None and a.timeline_report is not None,'harvest output and provenance required');qa=json.loads(a.timeline_report.read_text());check(qa['date_field']=='Avvdatum' and qa['first_year']==2003 and qa['last_year']==2018,'harvest provenance')
        bits,unknown,first,inside=events;out={**metaout,'status':'REAL_REGISTERED_HARVEST_STRATA_367_NOT_MEASURED_CUT_AGE','timeline_sha256':sha(a.timeline),'timeline_source':qa['source'],'timeline_filter':qa['where'],'timeline_candidate_ids':qa['candidate_ids'],'timeline_verified_ids':qa['verified_ids'],'timeline_source_counts':qa['polygon_counts'],'timeline_area_ha_by_year':qa['rasterized_area_ha_by_year'],'point_rows_with_recorded_event':int((bits!=0).sum()),'point_rows_undated_overlap':int(unknown.sum()),'point_rows_outside_timeline_cell_center':int((~inside).sum()),'note':'Point sampled in native 25m EPSG3006 event grid; not entire bestånd. No detected event is not evidence of no harvest. Ages at first registered event are modelled pre-event anchor ages plus elapsed years, not actual cutting age.','supports':h};a.harvest_output.parent.mkdir(parents=True,exist_ok=True);a.harvest_output.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
