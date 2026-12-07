#!/usr/bin/env python3
"""PR227: gate original raster harvest timing/species density results for publication."""
import argparse,json,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
q=json.loads(a.source.read_text(encoding="utf-8"))
x=q.get("postharvest_modelled_biomass_227")
assert x is not None
assert x["status"]=="REAL_SGD2_MODELLED_BIOMASS_AT_REGISTERED_HARVEST_SITES_STRATIFIED_BY_LIDAR_METADATA_NOT_VERIFIED_POSTHARVEST_MASS"
assert x["analysis_crs"]=="EPSG:3006" and x["cell_size_m"]==25
assert x["minimum_reportable_stratum_cells"]==20
assert x["skanningsmetadata_are_2_5km_index_not_actual_raster_pixel_acquisition"]
assert x["postharvest_residual_tTS_ha_physically_calibrated"] is False
assert x["true_SGD2_raster_after_harvest_day_verified"] is False
assert x["retained_fraction_or_removed_wood_mass_estimated"] is False
assert x["physical_biomass_backcast_v2_created"] is False
for year,n,after,ambiguous in ((2016,17,17,0),(2017,193,193,0),(2018,1002,22,980)):
    record=x["years"][str(year)]
    assert record["registered_event_summary"]["cells"]==n
    summary=record["timing_groups"]
    assert sum(v["summary"]["cells"] for v in summary.values())==n
    assert summary["scan_after_event_nominal"]["summary"]["cells"]==after
    if ambiguous:assert summary["within_30d_or_mixed"]["summary"]["cells"]==ambiguous
    for timing,v in summary.items():
        t=v["summary"]["cells"]
        assert v["post_event_SGD2_raster_timestamp_confirmed"] is False
        for feat,detail in v["strata"].items():
            assert sum(b["cells"] for b in detail["rows"])+detail["unclassified_cells"]==t
            for b in detail["rows"]:
                assert b["small_cohort_detail_suppressed"]==(b["cells"]<20)
                if b["comparison"] is not None:
                    assert b["comparison"]["cells"]>=20
                    for k in ("mean_model2015_source_density","mean_model_SGD2_source_density"):
                        assert math.isfinite(b["comparison"][k]) and b["comparison"][k]>=0
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
print("PASS_REAL_REGISTERED_HARVEST_MODEL_PRODUCT_DENSITY_STRATA_227")
