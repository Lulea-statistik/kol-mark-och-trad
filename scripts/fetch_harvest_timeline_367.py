#!/usr/bin/env python3
"""Fetch only the 2003-2018 or undated official harvest records, build temporary native 3006 timeline.
No raw geometries are persisted in Git or published. Fail closed on missing IDs.
"""
import argparse,collections,concurrent.futures,datetime,json,math,time,urllib.parse,urllib.request
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize,geometry_mask
from rasterio.transform import from_origin
from shapely.geometry import shape,mapping
from shapely.ops import transform
from pyproj import Transformer
from audit_osi_slu2000_366 import native_boundary,check
URL='https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogsbruk/MapServer/6/query'
WHERE="(Avvdatum >= DATE '2003-01-01' AND Avvdatum < DATE '2019-01-01') OR Avvdatum IS NULL"
def request(params):
    body=urllib.parse.urlencode(params).encode();last=None
    for i in range(5):
        try:
            req=urllib.request.Request(URL,data=body if i%2==0 else None,headers={'Accept':'application/json','User-Agent':'Lulea-statistik-historical-age-367/1.0'}) if i%2==0 else urllib.request.Request(URL+'?'+body.decode(),headers={'Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=60) as f:j=json.load(f)
            if 'error' in j:raise RuntimeError(str(j['error']))
            return j
        except Exception as e:last=e;time.sleep(2*(i+1))
    raise RuntimeError(f'SKS request failed: {last}')
def page(ids):
    j=request({'objectIds':','.join(map(str,ids)),'outFields':'OBJECTID,Avvdatum','returnGeometry':'true','outSR':'4326','f':'geoJSON'})
    ff=j.get('features',[]);check({f['properties']['OBJECTID'] for f in ff}==set(ids) and len(ff)==len(ids),'incomplete SKS page');return ff
def build(boundary,output,report):
    b=native_boundary(boundary,3006);xmin,ymin,xmax,ymax=b.bounds;t=from_origin(math.floor(xmin/25)*25,math.ceil(ymax/25)*25,25,25);width=math.ceil((xmax-t.c)/25);height=math.ceil((t.f-ymin)/25);sh=(height,width)
    env=json.dumps({'xmin':xmin,'ymin':ymin,'xmax':xmax,'ymax':ymax,'spatialReference':{'wkid':3006}})
    j=request({'where':WHERE,'geometry':env,'geometryType':'esriGeometryEnvelope','inSR':'3006','spatialRel':'esriSpatialRelIntersects','returnIdsOnly':'true','f':'json'});ids=sorted(set(j.get('objectIds') or []));check(0<len(ids)<200000,'missing harvest IDs');print('candidate IDs',len(ids),flush=True)
    groups=collections.defaultdict(list);counts=collections.Counter();to3006=Transformer.from_crs(4326,3006,always_xy=True).transform
    chunks=[ids[i:i+150] for i in range(0,len(ids),150)];done=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for ff in pool.map(page,chunks):
            for f in ff:
                if not f.get('geometry'):counts['missing_geometry']+=1;continue
                raw=shape(f['geometry']);check(-180<=raw.bounds[0]<=raw.bounds[2]<=180 and -90<=raw.bounds[1]<=raw.bounds[3]<=90,'unexpected GeoJSON CRS')
                g=transform(to3006,raw)
                if not g.is_valid:
                    from shapely import make_valid
                    g=make_valid(g)
                g=g.intersection(b)
                if g.is_empty:counts['outside']+=1;continue
                v=f['properties']['Avvdatum'];y=datetime.datetime.fromtimestamp(v/1000,datetime.timezone.utc).year if isinstance(v,(int,float)) else (int(str(v)[:4]) if v and str(v)[:4].isdigit() else None)
                check(y is None or 2003<=y<=2018,'date filter mismatch');key=str(y) if y is not None else 'undated';groups[key].append(g);counts[key]+=1
            done+=len(ff)
            if done%1500==0 or done==len(ids):print('verified IDs',done,flush=True)
    check(done==len(ids),'incomplete pages');inside=geometry_mask([mapping(b)],out_shape=sh,transform=t,invert=True);bits=np.zeros(sh,dtype='uint32');unknown=np.zeros(sh,dtype='uint32');areas={}
    for key in [str(y) for y in range(2003,2019)]+['undated']:
        geoms=groups[key];mask=rasterize(((mapping(g),1) for g in geoms),out_shape=sh,transform=t,fill=0,dtype='uint8').astype(bool)&inside if geoms else np.zeros(sh,bool)
        if key=='undated':unknown[mask]=1
        else:bits[mask]|=np.uint32(1<<(int(key)-2003));areas[key]=float(mask.sum()*.0625)
    distinct=np.zeros(sh,dtype='uint32')
    for i in range(16):distinct+=(bits>>i)&1
    with rasterio.open(output,'w',driver='GTiff',height=height,width=width,count=4,dtype='uint32',crs='EPSG:3006',transform=t,tiled=True,compress='deflate') as ds:
        for i,v in enumerate((bits,unknown,inside.astype('uint32'),distinct),1):ds.write(v,i)
        ds.update_tags(YEAR_ZERO=2003,YEAR_FIELD='Avvdatum (NOT Arendear)',SOURCE=URL)
    r={'status':'REAL_REGISTERED_HARVEST_EVENT_TIMELINE_FILTERED_367','source':URL,'where':WHERE,'date_field':'Avvdatum','first_year':2003,'last_year':2018,'candidate_ids':len(ids),'verified_ids':done,'polygon_counts':dict(counts),'rasterized_area_ha_by_year':areas,'cells_with_recorded_harvest':int(np.count_nonzero(bits)),'unknown_cells':int(np.count_nonzero(unknown))};report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r,flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--boundary',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();build(a.boundary,a.output,a.report)
if __name__=='__main__':main()
