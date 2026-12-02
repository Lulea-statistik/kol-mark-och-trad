#!/usr/bin/env python3
"""Verify audited 2015 standing biomass at later dated harvest locations.

This is a stock *reference*, not an estimate of actually felled or removed
biomass. The same source cell may receive multiple dated harvests.
"""
import argparse,json,math
from pathlib import Path
def make(d):
    assert d["status"]=="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT"
    assert d["analysis_crs"]=="EPSG:3006" and d["cell_size_m"]==25
    assert d["nmd_binary_classes_before_reprojection"] is True
    assert d["source_2010_biomass_species_or_age_used"] is False
    assert d["new_versioned_biomass_v2_created"] is False
    r=d["reference_stock_at_later_registered_harvest"]
    assert r["status"]=="MODELLED_2015_STANDING_STOCK_AT_LATER_REGISTERED_HARVEST_NOT_FELLED_MASS"
    for flag in ("source_is_2015_modelled_biomass","harvest_source_is_real_Avvdatum",
                 "multi_year_events_must_not_be_doubly_counted",
                 "unknown_within_year_acquisition_order",
                 "no_2011_to_2015_event_accepted_in_pre_reference_group",
                 "analysis_population_not_municipal_total"):
        assert r[flag] is True,flag
    for flag in ("estimate_felled_dry_biomass","source_2015_biomass_is_measured_pre_harvest_volume",
                 "estimated_stump_or_slash_removal"):
        assert r[flag] is False,flag
    event=r["events_2016_to_2018"]
    assert set(event)=={"2016","2017","2018"}
    c=d["counts"]["sample_registered_2016_2018_only"]
    multiplicity=r["unique_cell_event_multiplicity"]
    assert sum(multiplicity.get(str(i),0) for i in (1,2,3))==c
    assert sum(x["cells_with_event"] for x in event.values())==sum(
        i*multiplicity.get(str(i),0) for i in (1,2,3))
    for year,row in event.items():
        assert row["registered_harvest_year"]==int(year)
        assert row["pre_event_model_value_is_not_actual_felled_mass"] is True
        assert row["harvested_tTS_estimate"] is None
        assert math.isclose(row["area_ha"],row["cells_with_event"]*.0625,abs_tol=.001)
        for key in ("modelled_standing_2015_tTS_at_later_event_locations",
                    "modelled_standing_2018_tTS_at_same_locations"):
            assert math.isfinite(row[key]) and row[key]>=0
    return {
       "status":"VERIFIED_MODELLED_2015_STANDING_STOCK_IN_LATER_HARVEST_AREA_NOT_HARVESTED_BIOMASS",
       "source_year":2015,"event_years":[2016,2017,2018],
       "analysis_crs":"EPSG:3006","cell_size_m":25,
       "pilot_is_unbiased_municipal_sample":False,
       "biomass_2003_2010_estimated":False,
       "registered_harvest_biomass_calculated":False,
       "same_population_as_backcast_v1":False,
       "no_registered_2011_2015_events_in_group":True,
       "source_biomass_is_a_model_not_an_observation":True,
       "multiple_events_can_duplicate_2015_stock":True,
       "distinct_2016_2018_event_cells":c,
       "source_paired_cell_count":d["counts"]["sample_paired_forest_biomass_and_species_cells"],
       "event_multiplicity":multiplicity,
       "events":event,
       "note":"2015 modelled standing biomass at places later recorded harvested is not actual felled biomass, removed aboveground biomass, nor a bound. Stand growth, harvest intensity, losses, exact observation date and regrowth remain unknown."
    }
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    o=make(json.loads(a.source.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("PASS_REAL_LATER_HARVEST_2015_STANDING_STOCK_REFERENCE",o["distinct_2016_2018_event_cells"])
