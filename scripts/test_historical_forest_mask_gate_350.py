#!/usr/bin/env python3
"""PR350 source lineage regression: event years are not forest-cover transitions."""
import argparse,json,math
from pathlib import Path
from audit_historical_forest_mask_gate_350 import STATUS,SOURCES,run

def verify(doc,sources):
    assert doc==run(sources),"PR350 published result is not reproducible from upstream genuine sources"
    assert doc["status"]==STATUS
    assert doc["analysis_crs"]=="EPSG:3006" and doc["cell_size_m"]==25
    assert doc["analysis_start_year"]==2003 and doc["analysis_end_year"]==2018
    assert doc["full_Lulea_target_grid_cells"]==7926380
    assert doc["NMD2018_strict_forest_cells"]==1425058
    assert math.isclose(doc["NMD2018_strict_forest_ha"],89066.125)
    assert doc["anchor_2015_and_SGD2_joint_forest_valid_cells"]==1298054
    assert doc["fixed_A0_A2_without_registered_harvest_cells"]==1286044
    assert doc["dated_harvest_spatial_union_cells_whole_municipal_grid"]==236775
    assert doc["dated_harvest_events_in_multiple_years_cells"]==812
    assert doc["undated_harvest_event_cells_whole_municipal_grid"]==659
    for field in ("confirmed_2003_forest_ha","confirmed_2003_to_2018_forest_area_change_ha",
                  "forest_reforested_from_2003_ha","forest_converted_to_other_land_use_ha",
                  "annually_observed_forest_loss_or_gain_ha"):
        assert doc[field] is None,field
    for field in ("NMD2018_forest_is_2003_forest","historical_forest_2003_mask_source_verified",
                  "can_infer_2003_forest_from_2010_kNN_biomass_presence",
                  "dated_event_source_is_census_of_all_legal_and_unreported_cuts",
                  "source_modelled_biomass_is_measured_forest_cover",
                  "original_raster_reprojection_claimed_in_this_aggregate_only_audit",
                  "physical_V4_authorized","V2_V3_changed"):
        assert doc[field] is False,field
    assert doc["replanting_regeneration_event_cannot_be_proven_from_harvest_polygon"]
    assert doc["historical_mask_gate"]["not_a_zero_change_estimate"]
    assert doc["historical_mask_gate"]["decision"]=="NOT_IDENTIFIABLE_FROM_CURRENT_NMD2018_AND_HARVEST_DATA_ALONE"
    assert len(doc["historical_source_inventory"])>=10
    assert all(not x["is_independently_verified_2003_forest_vegetation_mask"]
               for x in doc["historical_source_inventory"])
    annual=doc["annual_registered_event_areas"]
    assert [r["year"] for r in annual]==list(range(2003,2019))
    assert math.isclose(sum(r["dated_registered_harvest_raster_ha"] for r in annual),
                        doc["annual_event_hectares_sum_with_possible_repeat_events"],abs_tol=1e-8)
    assert doc["annual_event_hectares_sum_with_possible_repeat_events"]>=doc["dated_harvest_spatial_union_ha_whole_municipal_grid"]
    assert all(not r["event_area_equals_annual_forest_loss_ha"] for r in annual)
    assert doc["decision"]=="2003_2018_REGISTERED_HARVEST_CONTEXT_ONLY_HISTORICAL_FOREST_AREA_CHANGE_NOT_ESTIMATED"
    print("PASS_REAL_SOURCE_350_FOREST_COVER_NO_FALSE_2003_TRANSITION")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in SOURCES:p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--report",required=True,type=Path)
    opt=p.parse_args()
    source={k:json.loads(getattr(opt,k).read_text(encoding="utf-8")) for k in SOURCES}
    verify(json.loads(opt.report.read_text(encoding="utf-8")),source)
