#!/usr/bin/env python3
"""Archive two genuine 2010 source-CRS (EPSG3021/25m) species raster crops."""
import json
from pathlib import Path
from shapely.geometry import shape
from fetch_and_compare_biomass_native import crop_source
def main():
    boundary=json.loads(Path("docs/data/lulea_boundary.geojson").read_text())
    assert boundary["type"]=="FeatureCollection" and len(boundary["features"])==1
    geom=shape(boundary["features"][0]["geometry"])
    assert geom.is_valid and not geom.is_empty
    root=Path("/tmp/species2010-300")
    root.mkdir(exist_ok=True,parents=True)
    for label,field in (("pine","PINEVOL"),("spruce","SPRUCEVOL")):
        url=f"https://gis.slu.se/data/slu_forest_map/2010/Data/Raster/Rt90/{field}_XX_P_10.tif"
        target=root/f"{label}_2010_source_crs_clip.tif"
        report={"sources":{}}
        crop_source(url,"2010",geom,target,report)
        assert target.is_file() and target.stat().st_size>10000
        print("PASS_REAL_ORIGINAL_2010_SPECIES_RASTER",label,report["sources"]["2010"]["source_resolution_m"])
if __name__=="__main__":main()
