#!/usr/bin/env python3
"""PR349: independently repeat source aggregation and enforce no false total stock."""
import argparse,json,math
from pathlib import Path
from audit_biomass_harvest_reconciliation_349 import run,STATUS

def verify(doc,src):
    assert doc==run(*src),"Published event/year scenario data not reproduced by real source"
    assert doc["status"]==STATUS
    assert doc["analysis_start_year"]==2003 and doc["analysis_end_year"]==2018
    assert doc["analysis_crs"]=="EPSG:3006" and doc["cell_size_m"]==25
    assert doc["full_NMD2018_strict_forest_cells"]==1425058
    assert doc["joint_2015_2018_valid_cells"]==1298054
    assert doc["fixed_unharvested_2003_2018_A0_A2_cells"]==1286044
    assert doc["joint_valid_later_registered_harvest_cells"]==11976
    assert doc["joint_valid_undated_harvest_cells"]==34
    assert len(doc["annual"])==29
    for key in ("source_harvest_events_measured_biomass_removed",
                "V2_proxy_can_be_added_to_fixed_A0_A2",
                "total_Lulea_historical_biomass_verified",
                "missing_source_cells_implicitly_zero_filled",
                "unregistered_harvest_automatically_detected",
                "physical_growth_V4_authorized","V2_V3_changed"):
        assert doc[key] is False,key
    assert doc["2000_2002_harvest_history_not_covered"]
    assert doc["historical_2003_forest_mask_not_independently_verified"]
    assert doc["both_anchors_retained_separately"]
    for row in doc["annual"]:
        assert 2003<=row["target_year"]<=row["source_anchor"]<=2018
        assert row["source_anchor"] in (2015,2018)
        assert sum((row["anchor_product_missing_cells"],row["anchor_product_valid_cells"]))==1425058
        assert sum((row["undated_harvest_cells_excluded"],row["registered_later_cut_cells"],
                    row["no_registered_later_cut_cells_in_anchor_valid"]))==row["anchor_product_valid_cells"]
        assert row["recorded_cut_not_a_measured_stock_or_removed_mass"]
        assert math.isclose(row["registered_later_cut_area_ha"],row["registered_later_cut_cells"]*.0625)
        for scenario in ("low","central","high"):
            v=row["scenarios"][scenario]
            assert not v["measured_harvest_biomass"]
            assert math.isclose(
              v["same_scenario_with_preharvest_cut_proxy_illustrative_tTS"]
              -v["unchanged_event_clear_illustrative_tTS"],
              v["increment_from_cut_cell_proxy_tTS_not_observed"],abs_tol=.001)
    assert doc["decision"]=="PUBLISH_EVENT_COVERAGE_AND_ASSUMPTION_BASED_V2_PROXY_ONLY_NOT_FULL_MUNICIPAL_STOCK"
    print("PASS_ANNUAL_REAL_HARVEST_EVENT_RECONCILIATION_349_NO_PHYSICAL_TOTAL")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--prior270",type=Path,required=True)
    p.add_argument("--prior339",type=Path,required=True)
    p.add_argument("--prior348",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    src=[json.loads(path.read_text(encoding="utf-8"))
         for path in (a.prior270,a.prior339,a.prior348)]
    verify(json.loads(a.report.read_text(encoding="utf-8")),src)
