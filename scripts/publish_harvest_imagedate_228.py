#!/usr/bin/env python3
"""PR228 publish-gate: source-linked point-pilot, never validated SGD2_BIO dates."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
r=json.loads(a.source.read_text(encoding="utf-8"))
assert r["status"]=="REAL_OMDREV2_IMAGESERVER_UNIXDAY_VS_AVVDATUM_POINT_PILOT_NOT_SGD2_BIO_PROVENANCE"
assert r["sampling_crs"]=="EPSG:3006" and r["cell_size_m"]==25
assert r["service_mosaic_filter"]=="Omdrev=2"
assert r["source_SGD2_BIO_raster_is_same_product_version_as_service_verified"] is False
assert r["point_service_date_is_proven_historical_biomass_observation_date"] is False
assert r["publishable_physical_rest_biomass_tTS_ha"] is False
assert r["new_physical_backcast_created"] is False
assert r["service_is_3_1_while_reference_SGD2_BIO_is_SLU_original"]
assert set(r["years"])=={"2016","2017","2018"}
total=0
for yr,rec in r["years"].items():
    assert 0<=rec["sampled_spatially_distinct_2_5km_cells"]<=20
    counts=rec["counts"]
    assert sum(counts.values())==rec["sampled_spatially_distinct_2_5km_cells"]+counts.get("unique_harvest_day",0)
    # unique_harvest_day is a non-terminal counter and is excluded
    outcomes=sum(n for k,n in counts.items() if k!="unique_harvest_day")
    assert outcomes==rec["sampled_spatially_distinct_2_5km_cells"]
    identified=sum(n for k,n in counts.items() if k.startswith("service_") and
        k not in ("image_service_nodata","image_service_error"))
    total+=identified
assert total==r["successful_date_identifications"]
assert r["successful_date_identifications"]>=0
# A complete service outage is evidence of blocked access, not historical dates.
r["date_evidence_decision"]=(
    "SERVICE_SAMPLE_ACCESSIBLE_BUT_PRODUCT_LINEAGE_UNVERIFIED"
    if total else "SERVICE_POINT_DATE_ACCESS_NOT_VERIFIED")
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_IMAGESERVER_HARVEST_DAY_POINT_PILOT_228",total,r["date_evidence_decision"])
