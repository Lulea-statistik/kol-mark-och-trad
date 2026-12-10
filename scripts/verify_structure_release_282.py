#!/usr/bin/env python3
"""PR282: immutable four-source structural clip release manifest and verification.

All four original SLU2015/SGD2 Lulea clips are already produced by
fetch_locked_forest_structure_276.py, which checks native CRS and NoData.
Checksums prevent accidentally mixing modified releases and sources.
"""
import argparse,hashlib,json
from pathlib import Path
import rasterio
from fetch_and_compare_biomass_native import matches_expected_crs

LAYERS={
 "height2015":(3006,12.5),
 "diameter2015":(3006,12.5),
 "height2018":(3006,10.0),
 "diameter2018":(3006,10.0),
}
TAG="lulea-forest-structure-2015-sgd2-v1"
SCHEMA=1

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for buf in iter(lambda:f.read(4*1024*1024),b""):
            h.update(buf)
    return h.hexdigest()

def validate_file(path,epsg,res):
    if not path.is_file() or path.stat().st_size==0 or path.stat().st_size>=2_000_000_000:
        raise ValueError(f"Missing, empty or over GitHub release 2GB asset limit: {path}")
    with rasterio.open(path) as ds:
        if not matches_expected_crs(ds.crs,epsg) or ds.count!=1:
            raise ValueError(f"Unexpected native CRS/band: {path}")
        if any(abs(float(z)-res)>.05 for z in ds.res):
            raise ValueError(f"Unexpected native pixel resolution: {path}")
        if ds.nodata is None or ds.scales[0]!=1 or ds.offsets[0]!=0:
            raise ValueError(f"Missing NoData or unexpected source scaling: {path}")
        return {"source_epsg":epsg,"resolution_m":res,
                "width":ds.width,"height":ds.height,
                "nodata":float(ds.nodata),
                "sha256":sha(path),"size_bytes":path.stat().st_size}

def run(folder,verify):
    manifest_path=folder/"structure_release_manifest_282.json"
    if verify:
        doc=json.loads(manifest_path.read_text(encoding="utf-8"))
        if doc.get("tag")!=TAG or doc.get("schema_version")!=SCHEMA or set(doc.get("assets",{}))!=set(LAYERS):
            raise ValueError("Wrong immutable structural release manifest")
        for layer,(epsg,res) in LAYERS.items():
            current=validate_file(folder/(layer+".tif"),epsg,res)
            if current!=doc["assets"][layer]:raise ValueError("Asset or metadata changed: "+layer)
        print("PASS_VERIFIED_REUSABLE_GITHUB_RELEASE_STRUCTURE_282",TAG)
        return
    assets={name:validate_file(folder/(name+".tif"),epsg,res)
            for name,(epsg,res) in LAYERS.items()}
    manifest={"schema_version":SCHEMA,"tag":TAG,
              "native_crs":"EPSG:3006",
              "geographic_scope":"Lulea source-CRS boundary-clipped files; NOT full national rasters",
              "historical_context":"2015 SLU Forest Map and SGD2 Omdrev2, NOT confirmed 2018 scanner year",
              "source_fetcher":"scripts/fetch_locked_forest_structure_276.py",
              "original_source_product_2015":"SLU Forest Map 2015 HGV_leaf DGV_leaf",
              "original_source_product_sgd2":"SGD2_HGV SGD2_DGV",
              "2025_data_used":False,
              "physical_units_beyond_native_source_metadata_independently_verified":False,
              "assets":assets}
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    run(folder,True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--verify",action="store_true")
    a=p.parse_args()
    run(a.directory,a.verify)
if __name__=="__main__":main()
