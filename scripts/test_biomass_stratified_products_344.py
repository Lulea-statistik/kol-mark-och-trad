#!/usr/bin/env python3
"""PR344 independently checks aggregate output against locked PR275 evidence."""
import argparse
import json
import math
from pathlib import Path

STATUS="REAL_PAIRED_SLU2015_SGD2_STRATIFIED_SOURCE_PRODUCT_DIAGNOSTICS_344_NO_FIELD_TRUTH"
GROUPS=("age2010_model","biomass2015","block","block_age2010_model")


def verify(report,prior):
    assert report["status"]==STATUS
    assert prior["status"]=="REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH"
    assert report["analysis_crs"]=="EPSG:3006" and report["cell_size_m"]==25
    assert report["full_original_raster_grid_reprojection"] is True
    assert report["locked_population_cells"]==1286044
    assert report["forest_growth_estimated"] is False
    assert report["field_accuracy_estimated"] is False
    assert report["stand_year_age_independently_observed"] is False
    assert report["model_decision"]=="NO_A0_A1_A2_RANKING_NO_V4_V2_V3_UNCHANGED"
    assert set(report["not_run_without_verified_source"])=={"tree_species","tree_height","true_product_bias"}
    avg=report["overall"]
    assert avg["n"]==1286044 and math.isclose(avg["area_ha"],80377.75,abs_tol=1e-10)
    assert math.isclose(avg["mean_SLU2015_tTS_ha"],prior["locked_2015_model_product_raw_mean"],abs_tol=.00001)
    assert math.isclose(avg["mean_SGD2_tTS_ha"],prior["locked_2018_model_product_raw_mean"],abs_tol=.00001)
    assert math.isclose(avg["mean_SGD2_minus_SLU2015_tTS_ha"],
                        avg["mean_SGD2_tTS_ha"]-avg["mean_SLU2015_tTS_ha"],abs_tol=1e-9)
    assert math.isclose(avg["relative_difference_of_means_pct"],8.725206017537612,abs_tol=.00001)
    assert avg["SGD2_higher_cell_count"]+avg["SLU2015_higher_cell_count"]+avg["equal_cell_count"]==1286044
    for group in GROUPS:
        rows=report["strata"][group]
        assert rows and sum(row["metric"]["n"] for row in rows)==1286044,group
        assert math.isclose(sum(row["metric"]["mean_SLU2015_tTS_ha"]*row["metric"]["n"] for row in rows),
                            prior["locked_2015_model_product_raw_sum"],abs_tol=.1)
        assert math.isclose(sum(row["metric"]["mean_SGD2_tTS_ha"]*row["metric"]["n"] for row in rows),
                            prior["locked_2018_model_product_raw_sum"],abs_tol=.1)
        for row in rows:
            m=row["metric"]
            assert m["n"]>0 and m["mean_absolute_product_difference_tTS_ha_not_field_MAE"]>=0
            assert m["root_mean_square_product_difference_tTS_ha_not_field_RMSE"]>=0
            assert m["SGD2_higher_cell_count"]+m["SLU2015_higher_cell_count"]+m["equal_cell_count"]==m["n"]
            assert math.isclose(m["mean_SGD2_minus_SLU2015_tTS_ha"],m["mean_SGD2_tTS_ha"]-m["mean_SLU2015_tTS_ha"],abs_tol=1e-7)
    assert len(report["strata"]["block"])==17
    assert len([r for r in report["strata"]["block"] if r["metric"]["n"]>=1000])==15
    for item in prior["geographic_20km_blocks"]:
        code=str(item["east_block"]*1000+item["north_block"])
        found=next(x for x in report["strata"]["block"] if x["code"]==code)
        assert found["metric"]["n"]==item["cells"]
        assert math.isclose(found["metric"]["mean_SLU2015_tTS_ha"]*item["cells"],item["sum2015"],abs_tol=.1)
        assert math.isclose(found["metric"]["mean_SGD2_tTS_ha"]*item["cells"],item["sum2018"],abs_tol=.1)
    print("PASS_REAL_PAIRED_SOURCE_STRATA_344",avg["n"])


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--preflight",action="store_true")
    p.add_argument("--report",type=Path)
    opt=p.parse_args()
    prior=json.loads(Path("docs/data/biomass_full_forest_locked_anchor_backcast_275.json").read_text())
    assert prior["status"]=="REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH"
    assert prior["analysis_crs"]=="EPSG:3006" and prior["cell_size_m"]==25
    assert prior["locked_2003_2018_no_registered_harvest_cells"]==1286044
    if opt.preflight:
        print("PASS_344_REAL_SOURCE_PREFLIGHT")
        return
    assert opt.report is not None
    verify(json.loads(opt.report.read_text()),prior)


if __name__=="__main__":
    main()
