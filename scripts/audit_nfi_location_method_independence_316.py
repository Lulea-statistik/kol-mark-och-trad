#!/usr/bin/env python3
"""PR316: verify producer PDF description of NFI positioning.

The reported RTK navigation accuracy from 2024 does NOT validate
published historical plot-coordinate accuracy or independent holdout.
"""
import argparse,json,re,urllib.request
from pathlib import Path
from pypdf import PdfReader
from io import BytesIO

PDF="https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf"
def check(condition,message):
    if not condition:raise ValueError(message)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--prior315",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    prior=json.loads(opt.prior315.read_text(encoding="utf-8"))
    check(prior["status"]=="SOURCE_README_NFI_CRS_DATE_AND_ID_OVERLAP_AUDIT_315_NOT_INDEPENDENT_BIOMASS_VALIDATION","Unexpected #315 source")
    check(prior["both_coordinate_fields_explicitly_documented_as_sweref99_tm"] is True,"Original ReadMe did not establish both fields")
    check(prior["source_coordinate_crs_confirmed_for_workbook_from_readme"] is True,"CRS proof was not archived")
    check(not prior["source_coordinate_precision_or_displacement_verified"],"Published precision unexpectedly already verified")
    check(not prior["plot_training_overlap_with_2015_map_ruled_out"],"Unexpected independent 2015 plot evidence")
    check(not prior["plot_training_overlap_with_SGD2_map_ruled_out"],"Unexpected independent SGD2 plot evidence")
    check(prior["within_Lulea_working_boundary_rows_public_if_at_least10"]==241,"Changed #315 cohort")
    req=urllib.request.Request(PDF,headers={"User-Agent":"Lulea-statistik-nfi-position-provenance/1.0"})
    with urllib.request.urlopen(req,timeout=80) as response:
        data=response.read(12*1024*1024+1)
    check(data.startswith(b"%PDF") and len(data)<=12*1024*1024,"Official method PDF download failed")
    pages=PdfReader(BytesIO(data)).pages
    body=" ".join(" ".join((p.extract_text() or "").split()) for p in pages)
    normalized=" ".join(body.split())
    check("2007 to 2025" in normalized,"Exact source document not contemporary workbook years")
    check("Sweref 99TM" in normalized or "Sweref99TM" in normalized,"No SWEREF99 TM producer claim")
    check("Garmin GPS" in normalized,"Historical handheld Garmin navigation not documented")
    check("Emlid RS3 RTK GNSS" in normalized,"Post-2024 instrument change not documented")
    check(re.search(r"2\s*[-–]\s*5\s*cm",normalized),"Instrument accuracy wording changed")
    check("until 2023" in normalized and "From 2024" in normalized,"Date boundary differs")
    check("cannot be used to derive estimates of totals or mean values" in normalized,"Design restriction missing")
    check("temporary NFI plots" in normalized,"Temporary plot source qualifier missing")
    report={
      "status":"VERIFIED_NFI_PRODUCER_NAVIGATION_METHOD_GATES_316_NOT_INDEPENDENT_BIOMASS_ACCURACY",
      "source_pdf":PDF,"source_315_github_action_run":48801987308,
      "source_document_pdf_verified_live":True,
      "workbook_coordinate_field_crs":"EPSG:3006",
      "coordinate_reference_system_confirmed_from_315_readme":True,
      "producer_historical_navigation_through_year":2023,
      "producer_historical_navigation_instrument":"handheld Garmin GPS",
      "historical_plot_coordinate_metre_accuracy_stated":None,
      "producer_new_navigation_from_year":2024,
      "new_navigation_instrument":"Emlid RS3 RTK GNSS",
      "producer_claimed_new_navigation_accuracy_cm":[2,5],
      "post2024_rtkgps_accuracy_transferred_to_published_pre2024_coordinates":False,
      "published_coordinate_displacement_anonymization_and_accuracy_verified":False,
      "actual_vs_theoretical_plot_position_difference_verified":False,
      "map_pixel_cell_m":25,
      "plot_sampling_radius_m":7,
      "source_plot_observations_design_valid_for_city_total":False,
      "2015_workbook_candidate_plot_rows":prior["window_summaries"][0]["rows_public_if_at_least10"],
      "2018_workbook_candidate_plot_rows":prior["window_summaries"][1]["rows_public_if_at_least10"],
      "shared_plot_identities_between_windows_if_at_least10":prior["distinct_tract_plot_pairs_in_both_time_windows_public_if_at_least10"],
      "independent_of_SLU2015_kNN_training_verified":False,
      "independent_of_SGD2_training_verified":False,
      "training_reuse_zero_not_inferred_from_public_reference_label":True,
      "source_product_pixel_acquisition_dates_verified":False,
      "independent_field_biomass_is_directly_weighed":False,
      "plot_pixel_raster_join_performed":False,
      "physical_historical_growth_V4_authorized":False,
      "privacy_no_plot_positions_or_identifiers_exported":True,
      "producer_questions":[
        "Do downloadable NFI Easting/Northing denote theoretical, actual surveyed or privacy-displaced plot location? Supply typical and worst-case uncertainty for 2013-2020.",
        "Was any temporary NFI plot in the downloadable workbook used to train, model-select or validate SLU2015 Biomass_leaf.tif and SGD2_BIO.tif? Can a non-training holdout be flagged without revealing coordinates?",
        "What exact acquisition/reference dates and biomass component definitions apply to each biomass file and are they compatible with the plot-year window?",
        "Which plot support and spatial alignment rule is defensible for circular 7m plots against 25m EPSG3006 grid averages?"
      ],
      "decision":"No field-to-raster pixel accuracy estimates, independent bias estimates or new historic growth version until proven coordinate positional accuracy, plot source independence, time support and suitable spatial support. An accuracy claim for instrument newly used in 2024 is not retroactive to 2013-2020."
    }
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PR316_VERIFIED_OFFICIAL_NFI_GPS_HISTORY",json.dumps({"through_2023":report["producer_historical_navigation_instrument"],"from_2024":report["new_navigation_instrument"],"new_navigation_cm":report["producer_claimed_new_navigation_accuracy_cm"],"historical_accuracy_known":report["historical_plot_coordinate_metre_accuracy_stated"]},ensure_ascii=False))
    print("PASS_NFI_CRITICAL_LOCATION_AND_TRAINING_INDEPENDENCE_GATES_316")
if __name__=="__main__":main()
