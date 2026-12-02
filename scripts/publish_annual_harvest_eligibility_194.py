#!/usr/bin/env python3
"""Extract a verified annual harvest eligibility audit from the real raster run.

This exports only yearwise membership, not biomass or estimated harvest volume.
"""
import argparse,json
from pathlib import Path
def make(d):
    assert d["status"]=="REAL_SAME_CELL_2015_SPECIES_AND_2015_2018_BIOMASS_FOREST_PILOT"
    assert d["analysis_crs"]=="EPSG:3006" and d["cell_size_m"]==25
    assert d["nmd_binary_classes_before_reprojection"] is True
    assert d["source_2010_biomass_species_or_age_used"] is False
    assert d["new_versioned_biomass_v2_created"] is False
    annual=d["annual_historical_eligibility"]
    assert annual["status"]=="REAL_REGISTERED_HARVEST_YEARWISE_COHORT_FILTER_NOT_BIOMASS_CHANGE"
    assert all(annual[k] is True for k in (
        "based_on_real_avvdatum_yearbits","missing_record_does_not_prove_no_harvest",
        "not_a_growth_or_mortality_model","not_a_calculated_harvested_volume",
        "population_is_pilot_not_v1"))
    n=d["counts"]["sample_paired_forest_biomass_and_species_cells"]
    assert n>1000
    assert set(annual["anchored_annual_series"])=={"2015","2018"}
    for year,rows in annual["anchored_annual_series"].items():
        anchor=int(year)
        assert [x["target_year"] for x in rows]==list(range(2003,anchor))
        old=0
        for row in rows:
            assert row["anchor_year"]==anchor
            assert row["same_valid_source_cells"]==n
            a=row["not_blocked_by_registered_event_cells"]
            b=row["blocked_by_registered_event_cells"]
            assert a+b==n and a>=old
            old=a
            assert abs(a*.0625-row["not_blocked_area_ha"])<.001
            assert abs(b*.0625-row["blocked_area_ha"])<.001
    return {
       "status":"VERIFIED_REAL_ANNUAL_REGISTERED_HARVEST_ELIGIBILITY_NOT_BIOMASS",
       "source_workflow":"Real same-cell 2015 species and 2015-2018 forest biomass pilot",
       "analysis_crs":"EPSG:3006","cell_size_m":25,
       "pilot_is_unbiased_municipal_sample":False,
       "model_v1_population_reproduced":False,
       "biomass_2003_2010_estimated":False,
       "registered_harvest_volume_calculated":False,
       "actual_forest_growth_modelled":False,
       "source_cells":n,
       "source_area_ha":n*.0625,
       "event_year_mask":annual["anchored_annual_series"],
       "explanation":"A blocked cell has a registered Avvdatum event between history year exclusive and anchor year inclusive. Unblocked cells are not proven undisturbed. Counts do not infer harvested volume or historical biomass."}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    o=make(json.loads(a.source.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PASS_REAL_YEARWISE_HARVEST_ELIGIBILITY",o["source_cells"],{k:len(v) for k,v in o["event_year_mask"].items()})
