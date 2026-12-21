#!/usr/bin/env python3
"""Historical ÖSI vs archived SLU 2000 on the native common RT90 grid.
Product concordance and out-of-block predictive utility, not field validation.
"""
import argparse, collections, json, math, re, sqlite3, tempfile, zipfile
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from pyproj import CRS, Transformer
from shapely import covers, points
from shapely.geometry import shape, mapping
from shapely.ops import transform
from audit_osi_lulea_365 import sha, point, SHA

KEYS=('age2000','vol2000','height2000','pine2000','spruce2000','birch2000','otherdeciduous2000','contorta2000','oak2000')
SPEC=('Tall','Gran','Lov','Bok','Adellov')
STATUS='REAL_OSI_SLU2000_MATCHED_NATIVE_GRID_366_NOT_PHYSICAL_BIOMASS_VALIDATION'
def check(ok,msg):
    if not ok: raise ValueError(msg)
def rounded(v):return round(float(v),6) if np.isfinite(v) else None
def mean(v,w):return float(np.average(v,weights=w))
def stats(y,p,w):
    if not len(y):return {'n':0}
    e=p-y; ym=mean(y,w); pm=mean(p,w); var=mean((y-ym)**2,w); pv=mean((p-pm)**2,w)
    return {'n':len(y),'weight_sum':rounded(w.sum()),'reference_mean':rounded(ym),'comparison_mean':rounded(pm),'bias_comparison_minus_reference':rounded(mean(e,w)),'mae':rounded(mean(abs(e),w)),'rmse':rounded(math.sqrt(mean(e*e,w))),'r':rounded(mean((y-ym)*(p-pm),w)/math.sqrt(var*pv)) if var>0 and pv>0 else None,'r2_vs_reference_mean':rounded(1-mean(e*e,w)/var) if var>0 else None}
def native_boundary(boundary,epsg):
    b=json.loads(boundary.read_text());check(b['crs']['properties']['name']=='EPSG:4326' and len(b['features'])==1,'boundary CRS')
    g=shape(b['features'][0]['geometry']);check(g.is_valid and not g.is_empty,'boundary topology')
    return transform(Transformer.from_crs(4326,epsg,always_xy=True).transform,g)
def getrows(gpkg,boundary):
    c=sqlite3.connect('file:'+str(gpkg.resolve())+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
    check(tuple(c.execute('select table_name,column_name,geometry_type_name,srs_id,z,m from gpkg_geometry_columns').fetchone())==('OSIPunkt','geom','POINT',3006,0,0),'GPKG schema')
    srs=c.execute('select organization,organization_coordsys_id,definition from gpkg_spatial_ref_sys where srs_id=3006').fetchone();check(srs[0]=='EPSG' and srs[1]==3006 and CRS.from_wkt(srs[2]).equals(CRS.from_epsg(3006),ignore_axis_order=True),'GPKG CRS')
    rows=[dict(r) for r in c.execute("select * from OSIPunkt where LanKod='25' and KommunKod='80' and trim(Agoslag)='Produktiv skogsmark' order by fid")];check(len(rows)==27190,'PR365 count')
    xy=np.array([point(r['geom']) for r in rows]); inside=covers(native_boundary(boundary,3006),points(xy));return [r for r,z in zip(rows,inside) if z],xy[inside],len(rows)
def sample(sources,meta,boundary,xy):
    a=[]; t=None;sh=None;provenance={}
    for k in KEYS:
        m=meta[k];p=sources/m['original_source_name'];check(sha(p)==m['sha256'],'source hash '+k)
        with rasterio.open(p) as ds:
            check(ds.crs.to_epsg()==3021 and ds.count==1 and ds.res==(25.,25.) and ds.nodata==-9999 and ds.scales==(1.,) and ds.offsets==(0.,),'source metadata '+k)
            if t is None:t=ds.transform;sh=ds.shape
            check(ds.transform==t and ds.shape==sh,'native grid '+k)
            v=ds.read(1).astype('float32');a.append(v);provenance[k]={'sha256':m['sha256'],'file':p.name}
    arr=np.stack(a);del a
    # All products share exactly the same verified grid, so no resampling needed.
    valid=np.all(np.isfinite(arr)&(arr>=0),axis=0)&geometry_mask([mapping(native_boundary(boundary,3021))],out_shape=sh,transform=t,invert=True)
    x,y=Transformer.from_crs(3006,3021,always_xy=True).transform(xy[:,0],xy[:,1]); col,row=(~t)*(x,y);col=np.floor(col).astype(int);row=np.floor(row).astype(int)
    result={}
    for width in (1,3,7):
        n=np.zeros(len(row),dtype=int);s=np.zeros((len(KEYS),len(row)),dtype=float)
        for dy in range(-(width//2),width//2+1):
            for dx in range(-(width//2),width//2+1):
                rr=row+dy;cc=col+dx;idx=np.flatnonzero((rr>=0)&(cc>=0)&(rr<sh[0])&(cc<sh[1]));idx=idx[valid[rr[idx],cc[idx]]]
                n[idx]+=1;s[:,idx]+=arr[:,rr[idx],cc[idx]]
        use=n>=math.ceil(width*width/2);out=np.full_like(s,np.nan);out[:,use]=s[:,use]/n[use]
        result[str(width)]={'values':out,'n':n,'matched':use}
    return result,provenance

def choices(rows,xy):
    groups=collections.defaultdict(list)
    for i,(x,y) in enumerate(xy):groups[(x,y)].append(i)
    multiplicity=np.ones(len(rows)); minage=np.zeros(len(rows),bool); maxage=minage.copy()
    for rr in groups.values():
        multiplicity[rr]=len(rr)
        q=sorted(rr,key=lambda i:(rows[i]['Alder'],rows[i]['fid']));minage[q[0]]=True;maxage[q[-1]]=True
    return multiplicity,minage,maxage

def cv(y, X, mask, weights, blocks, train_restriction=None):
    # Block-held-out folds, fit/normalize on training only. Fit simple OLS with intercept.
    pred=np.full(len(y),np.nan); training=mask if train_restriction is None else mask&train_restriction
    for b in sorted(set(blocks[mask])):
        te=mask&(blocks==b);tr=training&(blocks!=b)
        if tr.sum()<max(20,X.shape[1]*3): continue
        x=X[tr];w=weights[tr];mu=np.average(x,axis=0,weights=w);sd=np.sqrt(np.average((x-mu)**2,axis=0,weights=w));sd[sd<1e-10]=1
        xx=np.column_stack((np.ones(tr.sum()),(x-mu)/sd));z=np.sqrt(w)
        coef=np.linalg.lstsq(xx*z[:,None],y[tr]*z,rcond=1e-10)[0]
        pred[te]=np.maximum(0,np.column_stack((np.ones(te.sum()),(X[te]-mu)/sd))@coef)
    return pred

def block_improvement(y,p0,p1,mask,w,blocks):
    deltas=[]
    for b in sorted(set(blocks[mask])):
        m=mask&(blocks==b);d=mean(abs(y[m]-p0[m])-abs(y[m]-p1[m]),w[m]);deltas.append(d)
    return {'blocks':len(deltas),'blocks_improved':sum(d>0 for d in deltas),'median_block_mae_reduction':rounded(np.median(deltas)) if deltas else None,'min_block_mae_reduction':rounded(min(deltas)) if deltas else None,'max_block_mae_reduction':rounded(max(deltas)) if deltas else None}
def evaluate(rows,xy,supports):
    N=len(rows); get=lambda k:np.array([r[k] if r[k] is not None else np.nan for r in rows],dtype=float)
    year=get('Inventeringar');age=get('Alder');vol=get('VirkesforradHektar');area=get('ArealHektar');agehyp=age+2000-year
    sp=np.array([get(k) for k in SPEC]).T; spsum=sp.sum(axis=1);closure=np.all((sp>=0)&(sp<=10),axis=1)&(spsum==10)
    sis=np.array([re.fullmatch(r'([A-Z])(\d+)',str(r['Standortsindex']).strip()) for r in rows],dtype=object);sisnum=np.array([float(m[2]) if m else np.nan for m in sis]);sistype=np.array([m[1] if m else '?' for m in sis])
    mult,minage,maxage=choices(rows,xy);w=1/mult;ones=np.ones(N);blocks=(np.floor(xy[:,0]/20000).astype(int)*10000+np.floor(xy[:,1]/20000).astype(int));
    valid_osi=np.isfinite(age)&np.isfinite(vol)&np.isfinite(year)&(age>=0)&(vol>=0)&(year>=1981)&(year<=1993)
    common=np.logical_and.reduce([d['matched'] for d in supports.values()])&valid_osi
    base=np.column_stack((xy[:,0]/1000,xy[:,1]/1000,year)); core=np.column_stack((base,agehyp,vol)); extended=np.column_stack((core,np.nan_to_num(sisnum,nan=0),np.isfinite(sisnum),*(sistype==x for x in ('T','G','B','C')),np.where(closure,sp[:,0]/10,0),np.where(closure,sp[:,1]/10,0),closure,np.log1p(area)))
    compare={};
    for k,d in supports.items():
        a,v,h,pine,spruce,birch,other,contorta,oak=d['values'];matched=d['matched']&valid_osi;strict=matched&(age>0)&(vol>0)&(age<=250)
        slu_sp=np.column_stack((pine+contorta,spruce,birch+other+oak));sumsp=slu_sp.sum(axis=1);species_ok=matched&closure&(v>0)&(sumsp>0)&(abs(sumsp-v)<=np.maximum(1,.05*v));osi3=np.column_stack((sp[:,0],sp[:,1],sp[:,2]+sp[:,3]+sp[:,4])); unique_dominance=lambda z:(z==z.max(axis=1,keepdims=True)).sum(axis=1)==1
        dom=species_ok&unique_dominance(osi3)&unique_dominance(slu_sp); od=np.argmax(osi3,axis=1);sd=np.argmax(slu_sp,axis=1)
        def pair(mask,weights):return {'age_hypothetical_2000':stats(a[mask],agehyp[mask],weights[mask]),'raw_volume_1981_93':stats(v[mask],vol[mask],weights[mask]),'reported_area_ha_row_sum':rounded(area[mask].sum()),'age_reference_below_hypothesis_20years':int(np.sum(mask&(a<agehyp-20)))}
        populations={'all_rows':pair(matched,ones),'equal_point_weight':pair(matched,w),'common_all_supports_equal_point_weight':pair(common,w),'positive_age_volume_1_250':pair(strict,w),'single_locations':pair(matched&(mult==1),w),'repeated_locations':pair(matched&(mult>1),w),'one_min_age_per_location':pair(matched&minage,ones),'one_max_age_per_location':pair(matched&maxage,ones),'age_zero':pair(matched&(age==0),w),'volume_zero':pair(matched&(vol==0),w)}
        strata={}
        for name,mask in [('1981_1985',year<=1985),('1987_1989',(year>=1987)&(year<=1989)),('1990_1993',year>=1990),('SIS_T',sistype=='T'),('SIS_G',sistype=='G'),('SIS_B',sistype=='B'),('SIS_missing',~np.isfinite(sisnum))]:
            strata[name]=pair(matched&mask,w)
        cvout={}
        for name,y in [('age',a),('volume',v)]:
            preds={'geography_year_baseline':cv(y,base,matched,w,blocks),'core_osi':cv(y,core,matched,w,blocks),'extended_osi':cv(y,extended,matched,w,blocks),'core_train_single_only':cv(y,core,matched,w,blocks,mult==1),'core_train_positive_only':cv(y,core,matched,w,blocks,(age>0)&(vol>0)&(age<=250))}
            same=matched&np.logical_and.reduce([np.isfinite(p) for p in preds.values()]);check(same.sum()==matched.sum(),'incomplete out-of-block predictions')
            cvout[name]={'all_evaluation_same_rows':{p:stats(y[same],z[same],w[same]) for p,z in preds.items()},'repeated_evaluation_same_rows':{p:stats(y[same&(mult>1)],z[same&(mult>1)],w[same&(mult>1)]) for p,z in preds.items()},'zero_age_or_volume_evaluation_same_rows':{p:stats(y[same&((age==0)|(vol==0))],z[same&((age==0)|(vol==0))],w[same&((age==0)|(vol==0))]) for p,z in preds.items()},'common_all_supports_same_rows':{p:stats(y[common],z[common],w[common]) for p,z in preds.items()},'block_comparisons':{p:block_improvement(y,preds['geography_year_baseline'],z,same,w,blocks) for p,z in preds.items() if p!='geography_year_baseline'},'blocks':len(set(blocks[same]))}
        compare[k]={'matched_rows':int(matched.sum()),'matched_unique_points':rounded(w[matched].sum()),'matched_rows_with_missing_center':int(np.sum(matched&~supports['1']['matched'])),'matched_area_reported_ha':rounded(area[matched].sum()),'common_support_count':int(common.sum()),'matched_support_cell_counts':dict(collections.Counter(str(x) for x in d['n'][matched])),'populations':populations,'strata':strata,'dominance':{'closure_matched':int(species_ok.sum()),'uniquely_dominant_both':int(dom.sum()),'agree_count':int(np.sum(dom&(od==sd))),'agreement_weighted':rounded(mean((od[dom]==sd[dom]).astype(float),w[dom])) if dom.any() else None,'reference_majority_share_weighted':rounded(max(mean((sd[dom]==j).astype(float),w[dom]) for j in range(3))) if dom.any() else None,'matrix_osi_rows_slu_columns_pine_spruce_deciduous':[[int(np.sum(dom&(od==i)&(sd==j))) for j in range(3)] for i in range(3)]},'blocked_cv':cvout}
    return {'eligible_code_and_inside_rows':N,'unique_locations':rounded(w.sum()),'duplicate_rows':int((mult>1).sum()),'source_reported_area_ha_not_unique':rounded(area.sum()),'common_all_supports_rows':int(common.sum()),'supports':compare}

def main():
    p=argparse.ArgumentParser();p.add_argument('--zip',type=Path,required=True);p.add_argument('--boundary',type=Path,required=True);p.add_argument('--source353',type=Path,required=True);p.add_argument('--rasters',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    check(sha(a.zip)==SHA,'OSI source');meta=json.loads(a.source353.read_text())['native_source_product_crs_resolution_sha256']
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(a.zip) as z:
        check(z.namelist()==['sksOSIPunkt.gpkg'],'OSI ZIP');g=Path(z.extract('sksOSIPunkt.gpkg',d));rows,xy,count=getrows(g,a.boundary)
    supports,provenance=sample(a.rasters,meta,a.boundary,xy)
    result={'status':STATUS,'osi_zip_sha256':SHA,'boundary_sha256':sha(a.boundary),'native_crs':3021,'point_crs':3006,'boundary_crs':4326,'cell_m':25,'native_same_grid':True,'raster_hashes':provenance,'source_code_productive_rows':count,'support_rule':'All 9 raster values valid nonnegative; inside municipal boundary; at least half the 1x1, 3x3 or 7x7 cells; same native grid. Point is not stand polygon.','age_hypothesis':'Alder + 2000 - Inventeringar conditional on undisturbed same stand; not actual 2000 age.','volume_note':'Raw inventory volume per hectare vs later SLU raw volume; no unit certification or growth inference.','cv_note':'20km leave-one-block-out, geography+year baseline versus core age+volume and extended SIS/species/area; duplicate location weights 1/m; comparison on same held-out rows. SLU product target, not physical accuracy.','method_note':'No exact locations published; all model values are exploratory, no changes to V3.',**evaluate(rows,xy,supports)}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
