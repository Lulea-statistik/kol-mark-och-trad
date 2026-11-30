#!/usr/bin/env python3
"""Verify PR141 REAL cellwise harvest stats before allowing public display."""
import argparse,json,math
from pathlib import Path
def run(a):
    s=json.loads(a.source.read_text(encoding="utf-8"))
    i=json.loads(a.import_qa.read_text(encoding="utf-8"))
    if s.get("status")!="REGISTERED_HARVEST_EVENT_TIMELINE_NOT_GROUND_TRUTH":
        raise ValueError("Source is not approved real rasterized harvest report")
    if i.get("status")!="REAL_SKS_SOURCE_GPKG_EPHEMERAL":
        raise ValueError("Import provenance is not real SKS geometry")
    if not (s.get("crs")=="EPSG:3006" and s.get("cell_size_m")==25 and
            i.get("geometry_output_crs")=="EPSG:3006" and i.get("grid_cell_m")==25):
        raise ValueError("Invalid source or target CRS, or wrong cell size")
    if i.get("examined")!=i.get("id_count") or i.get("id_count")!=21043:
        raise ValueError("Incomplete real source query")
    expected={2003:271,2004:253,2005:222,2006:273,2007:240,2008:311,2009:190,2010:248,
              2011:325,2012:162,2013:189,2014:121,2015:185,2016:196,2017:228,2018:265}
    pc=s.get("polygon_counts",{})
    if any(int(pc.get(str(y),-1))!=n for y,n in expected.items()):
        raise ValueError("PR141 source counts do not match independently published real annual polygon counts")
    if sum(expected.values())!=3679:raise ValueError("Bad expected source total")
    for x,n in (("inside_boundary_cells",7926380),("cells_with_recorded_harvest",236775),
                ("cells_in_more_than_one_recorded_year",812),
                ("cells_in_undated_harvest_polygon",659)):
        if s.get(x)!=n:raise ValueError(f"{x} does not match verified source result")
    routes=s.get("backcast_route_screening")
    if not isinstance(routes,list) or len(routes)!=27:raise ValueError("Wrong number of backcast routes")
    expected_routes={(a,t) for a in (2015,2018) for t in range(2003,a)}
    if {(r["anchor_year"],r["target_year"]) for r in routes}!=expected_routes:
        raise ValueError("Missing or repeated route")
    for r in routes:
        v=[r.get(x) for x in ("no_recorded_event_and_no_undated_cells",
            "dated_harvest_between_target_and_anchor_cells","undated_polygon_cells")]
        if not all(isinstance(z,int) and z>=0 for z in v):
            raise ValueError("Bad class count")
        if sum(v)!=s["inside_boundary_cells"]:
            raise ValueError("Non-exclusive or incomplete route classification")
    if any(not math.isfinite(v) or v<0 for v in s["rasterized_area_ha_by_year"].values()):
        raise ValueError("Nonnumeric or negative raster areas")
    # Keep only verified public aggregate data. The source GPKG and output raster
    # never leave ephemeral GitHub Actions runner.
    s["provenance"]={
      "source":"Skogsstyrelsen Utförd avverkning ArcGIS REST MapServer/6",
      "verified_source_run_id":46451175224,
      "verified_artifact_id":15394613393,
      "source_geometry_epsg":3006,
      "publication_note":"Annual polygons and cells are source-derived; not exhaustive harvest, not estimated felled volume or biomass."
    }
    # Don't expose ephemeral filename or extra unknown source fields.
    s.pop("source_file",None)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(s,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("SOURCE_VERIFIED_REAL_RASTERIZATION",s["cells_with_recorded_harvest"],"cells and",len(routes),"routes")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--import-qa",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    run(p.parse_args())
