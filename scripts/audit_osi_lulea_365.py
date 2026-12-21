#!/usr/bin/env python3
"""Audit actual ÖSI GPKG; no cell biomass or population extrapolation."""
import argparse, collections, hashlib, json, math, sqlite3, struct, tempfile, zipfile
from pathlib import Path
import numpy as np
from pyproj import CRS, Transformer
from shapely import from_wkb, covers, points
from shapely.geometry import shape
from shapely.ops import transform

URL='https://geodpags.skogsstyrelsen.se/geodataport/data/sksOSIpunkt_gpkg.zip'
SHA='90cf9e709b7304690a5ce286a9b0436bc9f6c0736b961b3bae827e641217d7ac'
FIELDS=['ArealHektar','Alder','AlderIdag','VirkesforradHektar','Tall','Gran','Lov','Bok','Adellov','Diameter']
def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def counter(rows, field):
    return dict(sorted(collections.Counter(str(r[field]).strip() if r[field] is not None else 'NULL' for r in rows).items()))
def point(blob):
    if blob is None: return None
    if blob[:2]!=b'GP' or blob[2]!=0: raise ValueError('not GPKG geometry')
    flags=blob[3]; endian='<' if flags&1 else '>'
    if struct.unpack(endian+'i',blob[4:8])[0]!=3006: raise ValueError('geometry CRS')
    offset=8+{0:0,1:32,2:48,3:48,4:64}[(flags>>1)&7]
    g=from_wkb(blob[offset:]); return None if g.is_empty else (g.x,g.y)
def qstats(values):
    a=np.asarray(values,dtype=float)
    if not len(a):return None
    return {k:round(float(v),6) for k,v in zip(['min','p10','median','p90','max','mean'],[*np.quantile(a,[0,.1,.5,.9,1]),a.mean()])}
def numeric(rows,k):
    v=[r[k] for r in rows if r[k] is not None]; return {'n':len(v),'missing':len(rows)-len(v),'zero':sum(x==0 for x in v),'negative':sum(x<0 for x in v),'distribution':qstats(v)}
def sumarea(rows):return round(sum(r['ArealHektar'] for r in rows if r['ArealHektar'] is not None and r['ArealHektar']>0),6)
def weighted(rows,k, predicate):
    z=[r for r in rows if r['ArealHektar'] is not None and r['ArealHektar']>0 and r[k] is not None and predicate(r[k])]; a=sumarea(z)
    return {'records':len(z),'reported_area_ha':a,'area_weighted_raw_mean':round(sum(r[k]*r['ArealHektar'] for r in z)/a,6) if a else None}
def duplicates(rows, fields):
    c=collections.Counter(tuple(r[f] for f in fields) for r in rows);return {'groups':sum(v>1 for v in c.values()),'extra_rows':sum(v-1 for v in c.values())}
def repeated_point_sensitivity(f):
    groups=collections.defaultdict(list)
    for r in f:
        groups[r['xy'] if r['xy'] is not None else ('missing',r['fid'])].append(r)
    pairs=[rr for rr in groups.values() if len(rr)>1]
    def same(rr,k):return len({r[k] for r in rr})==1
    def scenario(key, reverse=False):
        selected=[sorted(rr,key=lambda r:(r[key] is not None,r[key] or 0,r['fid']),reverse=reverse)[0] for rr in groups.values()]
        return {'records':len(selected),'reported_area_ha':sumarea(selected),'age':weighted(selected,'Alder',lambda x:x>=0),'volume':weighted(selected,'VirkesforradHektar',lambda x:x>=0)}
    return {'repeated_groups':len(pairs),'group_sizes':dict(collections.Counter(str(len(rr)) for rr in pairs)),'same_inventory_year':sum(same(rr,'Inventeringar') for rr in pairs),'same_area':sum(same(rr,'ArealHektar') for rr in pairs),'same_age':sum(same(rr,'Alder') for rr in pairs),'same_volume':sum(same(rr,'VirkesforradHektar') for rr in pairs),'min_age_per_location':scenario('Alder'),'max_age_per_location':scenario('Alder',True),'min_volume_per_location':scenario('VirkesforradHektar'),'max_volume_per_location':scenario('VirkesforradHektar',True),'note':'Sensitivity only: identical point positions need not be identical stands; never use any scenario as verified unique hectares.'}
def summarize(rows):
    f=[r for r in rows if (r['Agoslag'] or '').strip()=='Produktiv skogsmark']
    sp=['Tall','Gran','Lov','Bok','Adellov']; closed=[r for r in f if all(r[k] is not None and 0<=r[k]<=10 for k in sp) and sum(r[k] for k in sp)==10]
    return {'records':len(rows),'land_class':counter(rows,'Agoslag'),'productive_records':len(f),'reported_productive_area_ha':sumarea(f),'inventory_year_records':counter(f,'Inventeringar'),'site_index_raw':counter(f,'Standortsindex'),'harvest_class_raw':counter(f,'Huggningsklass'),'numeric':{k:numeric(f,k) for k in FIELDS},'duplicate_source_id':duplicates(rows,['Id']),'duplicate_objectid':duplicates(rows,['OBJECTID']),'duplicate_incomplete_stand_key':duplicates(rows,['LanKod','KommunKod','Omrade','Faos','Skifte','AvdNr','Del']),'stand_key_missing_counts':{k:sum(r[k] is None or not str(r[k]).strip() for r in rows) for k in ['Omrade','Faos','Skifte','AvdNr','Del']},'duplicate_kartid1':duplicates(rows,['Kartid1']),'duplicate_coordinates':duplicates(rows,['xy']),'repeated_point_sensitivity':repeated_point_sensitivity(f),'age_today_implied_year':dict(collections.Counter(str(r['AlderIdag']-r['Alder']+r['Inventeringar']) if all(r[k] is not None for k in ['AlderIdag','Alder','Inventeringar']) else 'NULL' for r in f)), 'age_volume_zero_crosstab':dict(collections.Counter(('age_zero' if r['Alder']==0 else 'age_other')+'__'+('volume_zero' if r['VirkesforradHektar']==0 else 'volume_other') for r in f)), 'age_over_250':sum(r['Alder'] is not None and r['Alder']>250 for r in f),'age_over_300':sum(r['Alder'] is not None and r['Alder']>300 for r in f),'age_weighted_raw':weighted(f,'Alder',lambda x:x>=0),'age_weighted_0_250':weighted(f,'Alder',lambda x:0<=x<=250),'age_weighted_1_250':weighted(f,'Alder',lambda x:0<x<=250),'volume_weighted_nonnegative':weighted(f,'VirkesforradHektar',lambda x:x>=0),'volume_weighted_positive':weighted(f,'VirkesforradHektar',lambda x:x>0),'species_sum_10_records':len(closed),'species_sum_10_area_ha':sumarea(closed),'species_sum_10_dominance_raw':dict(collections.Counter('tie' if sum(r[k]==max(r[j] for j in sp) for k in sp)>1 else max(sp,key=lambda k:r[k]) for r in closed)), 'age_positive_and_volume_positive':sum(r['Alder'] is not None and r['Alder']>0 and r['VirkesforradHektar'] is not None and r['VirkesforradHektar']>0 for r in f)}
def audit(gpkg,boundary):
    b=json.loads(boundary.read_text()); assert b['type']=='FeatureCollection' and len(b['features'])==1
    assert b['crs']['properties']['name']=='EPSG:4326'
    g=shape(b['features'][0]['geometry']); assert g.is_valid and not g.is_empty
    g=transform(Transformer.from_crs(4326,3006,always_xy=True).transform,g); assert g.is_valid
    xmin,ymin,xmax,ymax=g.bounds
    c=sqlite3.connect('file:'+str(gpkg.resolve())+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
    assert tuple(c.execute('select table_name,column_name,geometry_type_name,srs_id,z,m from gpkg_geometry_columns').fetchone())==('OSIPunkt','geom','POINT',3006,0,0)
    srs=c.execute('select organization,organization_coordsys_id,definition from gpkg_spatial_ref_sys where srs_id=3006').fetchone(); assert srs[0]=='EPSG' and srs[1]==3006 and CRS.from_wkt(srs[2]).equals(CRS.from_epsg(3006),ignore_axis_order=True)
    # Union of actual two-part source code and indexed spatial candidates. Rtree bounding box only prefilters.
    code="LanKod='25' AND KommunKod='80'"
    query=f'''SELECT * FROM OSIPunkt WHERE {code} OR fid IN (SELECT id FROM rtree_OSIPunkt_geom WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?)'''
    allrows=[]
    for r in c.execute(query,(xmin,xmax,ymin,ymax)):
        d=dict(r);d['xy']=point(d.pop('geom'));allrows.append(d)
    valid=[r for r in allrows if r['xy'] is not None]; inside=covers(g,points(np.asarray([r['xy'] for r in valid]))); inside_ids={r['fid'] for r,v in zip(valid,inside) if v}
    bycode=[r for r in allrows if r['LanKod']=='25' and r['KommunKod']=='80']; spatial=[r for r in allrows if r['fid'] in inside_ids]; both=[r for r in bycode if r['fid'] in inside_ids]; onlycode=[r for r in bycode if r['fid'] not in inside_ids]; onlysp=[r for r in spatial if not(r['LanKod']=='25' and r['KommunKod']=='80')]
    assert len(bycode)==c.execute('select count(*) from OSIPunkt where '+code).fetchone()[0]
    return {'status':'REAL_OSI_POINT_AUDIT_HISTORICAL_STAND_SUPPORT_NOT_BIOMASS_VALIDATION','source_url':URL,'source_zip_sha256':SHA,'source_zip_bytes':299119346,'source_gpkg_sha256':sha(gpkg),'source_layer':'OSIPunkt','source_epsg':3006,'boundary_sha256':sha(boundary),'boundary_epsg':4326,'boundary_note':'Existing repository generalized boundary; spatial cross-check not legal cadastral inclusion','national_records':c.execute('select count(*) from OSIPunkt').fetchone()[0],'field_schema':[dict(r) for r in c.execute('pragma table_info(OSIPunkt)')],'municipality_code':'25+80','code_names':counter(bycode,'KommunNamn'),'code_missing_geometry':sum(r['xy'] is None for r in bycode),'by_code':summarize(bycode),'spatial':summarize(spatial),'both':summarize(both),'only_code':{'records':len(onlycode),'reported_area_ha':sumarea(onlycode)},'only_spatial':{'records':len(onlysp),'reported_area_ha':sumarea(onlysp),'source_municipality_names':counter(onlysp,'KommunNamn')},'units_note':'ArealHektar documented by field name; age, volume and species raw conventions not fully described; closure 10 diagnostic only. No present-day AlderIdag used for historical extrapolation.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--zip',type=Path,required=True);p.add_argument('--boundary',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if sha(a.zip)!=SHA or a.zip.stat().st_size!=299119346:raise ValueError('Unexpected public source version')
    with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(a.zip) as z:
        if z.namelist()!=['sksOSIPunkt.gpkg']:raise ValueError('Unexpected ZIP members')
        gpkg=Path(z.extract('sksOSIPunkt.gpkg',d)); result=audit(gpkg,a.boundary)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
