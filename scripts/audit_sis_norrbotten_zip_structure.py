#!/usr/bin/env python3
"""Read official Norrbotten SIS ZIP central directories using bounded HTTP ranges.

Does not download full archives, extract rasters or publish source pixels.
"""
from __future__ import annotations
import argparse,datetime,io,json,urllib.parse,urllib.request,zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

FEEDS={
 "pine":("https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISTall.xml","sks_SISTall25.zip"),
 "spruce":("https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISGran.xml","sks_SISGran25.zip")}

def request(url,method="GET",headers=None):
    req=urllib.request.Request(url,method=method,headers={"User-Agent":"Research-SIS-metadata-check/1.0",**(headers or {})})
    return urllib.request.urlopen(req,timeout=40)

def source_url(feed,filename):
    with request(feed) as r:xml=r.read(3_000_000)
    root=ET.fromstring(xml)
    links=[e.attrib["href"] for e in root.iter()
           if e.tag.rsplit("}",1)[-1]=="link" and "href" in e.attrib]
    target=[url for url in links if urllib.parse.urlsplit(url).path.lower().endswith("/"+filename.lower())]
    if len(target)!=1:raise RuntimeError("Expected one exact official county ZIP link; found "+str(len(target)))
    return target[0]

class HTTPRangeFile(io.RawIOBase):
    def __init__(self,url):
        self.url=url;self.pos=0;self.bytes_read=0;self.requests=0
        with request(url,"HEAD") as r:
            length=r.headers.get("Content-Length")
        if not length or not length.isdecimal():raise RuntimeError("No verifiable Content-Length")
        self.length=int(length)
        if self.length<22:raise RuntimeError("Too small to be ZIP")
        self.limit=12_000_000
    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.pos
    def seek(self,offset,whence=0):
        self.pos=int(offset if whence==0 else self.pos+offset if whence==1 else self.length+offset)
        if self.pos<0:raise ValueError("Negative seek")
        return self.pos
    def readinto(self,b):
        data=self.read(len(b));n=len(data);b[:n]=data;return n
    def read(self,n=-1):
        if self.pos>=self.length:return b""
        if n<0:n=self.length-self.pos
        n=min(n,self.length-self.pos)
        if n==0:return b""
        if n>2_000_000 or self.bytes_read+n>self.limit:
            raise RuntimeError("Metadata range budget exceeded; not downloading archive")
        start=self.pos;end=start+n-1
        with request(self.url,headers={"Range":f"bytes={start}-{end}"}) as r:
            if r.status!=206:raise RuntimeError("Server did not honor HTTP Range")
            cr=r.headers.get("Content-Range","")
            if not cr.lower().startswith(f"bytes {start}-{end}/"):
                raise RuntimeError("Incorrect Content-Range")
            data=r.read(n+1)
        if len(data)!=n:raise RuntimeError("Incomplete HTTP range response")
        self.pos+=n;self.bytes_read+=n;self.requests+=1
        return data

def audit():
    out={"status":"OFFICIAL_NORRBOTTEN_SIS_ZIP_STRUCTURE_QA",
        "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_raster_crs_verified":False,"physical_units_verified":False,
        "raster_values_read":False,"historical_2003_2010_stock_estimated":False,
        "2025_age_used":False,"datasets":{}}
    for species,(feed,filename) in FEEDS.items():
        rec={"feed":feed,"expected_zip":filename,"status":"UNVERIFIED"}
        try:
            url=source_url(feed,filename)
            rec["source_url"]=url
            source=HTTPRangeFile(url)
            rec["remote_zip_bytes"]=source.length
            with zipfile.ZipFile(source) as z:
                entries=z.infolist()
                rec["entries"]=[{"filename":i.filename,"bytes_uncompressed":i.file_size,
                     "bytes_compressed":i.compress_size,"method":i.compress_type}
                    for i in entries[:60] if not i.is_dir()]
                rec["all_file_count"]=sum(not i.is_dir() for i in entries)
                rec["raster_candidate_count"]=sum(i.filename.lower().endswith(
                   (".tif",".tiff",".img",".asc")) for i in entries)
                rec["status"]="ZIP_CENTRAL_DIRECTORY_VERIFIED_NO_RASTER_PIXELS"
            rec["bytes_transferred"]=source.bytes_read
            rec["range_requests"]=source.requests
        except Exception as e:
            rec["status"]="ZIP_RANGE_OR_METADATA_FAILURE"
            rec["error"]=str(e)[:500]
        out["datasets"][species]=rec
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    o=audit();args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SIS_ZIP_STRUCTURE_QA",json.dumps({k:{"status":v["status"],
           "files":v.get("all_file_count"),"rasters":v.get("raster_candidate_count"),
           "bytes":v.get("bytes_transferred")} for k,v in o["datasets"].items()}))
if __name__=="__main__":main()
