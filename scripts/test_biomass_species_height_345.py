#!/usr/bin/env python3
"""PR345 independent QA of real pairwise aggregations and no false unit claims."""
import argparse,json,math
from pathlib import Path
from audit_biomass_species_height_345 import (
    STATUS, species_class,height_class,
)
import numpy as np

EXPECTED=("species2015_volume","height2015_raw","height2018_raw",
          "species2015_x_age2010","species2015_x_block",
          "height2018_raw_x_age2010","height2018_raw_x_block")


def verify(report):
    assert report["status"]==STATUS
    assert report["analysis_crs"]=="EPSG:3006" and report["cell_size_m"]==25
    assert report["locked_population_cells"]==1286044
    assert report["locked_population_matches_pr344"] is True
    assert report["raster_grids_fully_reprojected_to_actual_working_grid"] is True
    for field in ("HGV_raw_to_metre_scale_independently_verified",
                  "tree_species_field_observed","height_field_observed",
                  "product_differences_are_biological_growth",
                  "field_accuracy_estimated","A0_A1_A2_physical_ranking_authorized",
                  "V4_authorized","V2_V3_changed"):
        assert report[field] is False,field
    prior=json.loads(Path("docs/data/paired_biomass_product_strata_344.json").read_text())
    assert prior["status"]=="REAL_PAIRED_SLU2015_SGD2_STRATIFIED_SOURCE_PRODUCT_DIAGNOSTICS_344_NO_FIELD_TRUTH"
    baseline=prior["overall"]; actual=report["overall"]
    for field in ("n","mean_SLU2015_tTS_ha","mean_SGD2_tTS_ha",
                  "mean_SGD2_minus_SLU2015_tTS_ha",
                  "mean_absolute_product_difference_tTS_ha_not_field_MAE",
                  "root_mean_square_product_difference_tTS_ha_not_field_RMSE"):
        assert math.isclose(actual[field],baseline[field],rel_tol=1e-8,abs_tol=1e-6),field
    assert set(report["groups"])==set(EXPECTED)
    for name in EXPECTED:
        rows=report["groups"][name]
        assert rows and sum(r["metric"]["n"] for r in rows)==1286044,name
        for year in ("2015","SGD2"):
            fld="mean_SLU2015_tTS_ha" if year=="2015" else "mean_SGD2_tTS_ha"
            assert math.isclose(
                sum(r["metric"][fld]*r["metric"]["n"] for r in rows),
                baseline[fld]*1286044,rel_tol=1e-9,abs_tol=.2),name+" "+year
        for r in rows:
            m=r["metric"]
            assert m["n"]>0
            assert m["SGD2_higher_cell_count"]+m["SLU2015_higher_cell_count"]+m["equal_cell_count"]==m["n"]
            assert m["mean_absolute_product_difference_tTS_ha_not_field_MAE"]>=0
            assert math.isclose(m["mean_SGD2_minus_SLU2015_tTS_ha"],
                                m["mean_SGD2_tTS_ha"]-m["mean_SLU2015_tTS_ha"],
                                abs_tol=1e-8)
    print("PASS_REAL_PAIRED_SPECIES_HEIGHT_345_NUMERICAL_QA")


def preflight():
    s=species_class(np.array([10,10,10,10,10,np.nan]),
                    np.array([7,1,1,4,9,1]),
                    np.array([2,8,1,3,9,1]),
                    np.array([1,1,8,3,9,1]))
    assert s.tolist()==[0,1,2,3,4,4],s.tolist()
    h=height_class(np.array([0.,69.,70.,100.,150.,200.,np.nan,-1.]))
    assert h.tolist()==[0,0,1,2,3,4,5,5],h.tolist()
    print("PASS_ONLY_SYNTHETIC_345_CLASSIFICATION_UNIT_TEST")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--preflight",action="store_true")
    p.add_argument("--report",type=Path)
    opt=p.parse_args()
    preflight()
    if not opt.preflight:
        assert opt.report is not None
        verify(json.loads(opt.report.read_text()))
