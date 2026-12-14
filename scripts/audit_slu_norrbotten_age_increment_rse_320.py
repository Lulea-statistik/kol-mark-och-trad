#!/usr/bin/env python3
"""PR320 official SLU relative medelfel (RSE %) via its real PxWeb UI CSV export.

The public v1 API lists ONLY db OffStat and rejects OffStat_medelfel (400);
SLU's official ASP.NET PxWeb UI offers a reproducible server-generated
tab-separated CSV export instead. GET official variable page, POST selected
source values with ASP.NET __VIEWSTATE, GET official TSV export. Use
only real source codes/labels and verify every year/county/status/age key.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import io
import json
import math
import re
from collections import Counter
from pathlib import Path

import requests
from bs4 import BeautifulSoup

UI = ("https://skogsstatistik.slu.se/pxweb/sv/OffStat_medelfel/"
      "OffStat_medelfel__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tabmf.px")
SOURCE_MEAN_API = ("https://skogsstatistik.slu.se/api/v1/sv/OffStat/"
                   "ProduktivSkogsmark/Tillvaxt/PS_Tillvaxt_alder_tab.px")
GEOS = ("norrbotten", "vasterbotten", "n_norrland")
PROTECTION = ("excl", "incl")
AGES = ("0_20", "21_40", "41_60", "61_80", "81_100", "101_120", "121_plus", "all")
AGE_START = {"0_20": "0-", "21_40": "21-", "41_60": "41-",
             "61_80": "61-", "81_100": "81-", "101_120": "101-",
             "121_plus": "121-", "all": "Alla åldersklasser"}
MAX_RESPONSE = 4 * 1024 * 1024

def assert_source(condition, message):
    if not condition:
        raise ValueError(message)

def number_or_null(value):
    if value is None:
        return None
    text = str(value).strip().replace("\u00a0", "").replace(" ", "")
    if text in ("", ".", "..", "...", "-", "N/A", "null"):
        return None
    try:
        x = float(text.replace(",", "."))
    except ValueError:
        return None
    if not math.isfinite(x):
        return None
    if x < 0:
        raise ValueError("SLU relative medelfel must not be negative")
    return x

def options_of(select):
    return [(x.get("value"), x.get_text(" ", strip=True))
            for x in select.select("option")]

def find_label(choices, identifier):
    if identifier == "norrbotten":
        matched = [x for x in choices if "Norrbottens län" in x[1]]
    elif identifier == "vasterbotten":
        matched = [x for x in choices if "Västerbottens län" in x[1]]
    elif identifier == "n_norrland":
        matched = [x for x in choices if "N Norrland" in x[1]]
    elif identifier == "excl":
        matched = [x for x in choices if x[1].startswith("Exkl. formellt skyddade")]
    elif identifier == "incl":
        matched = [x for x in choices if x[1].startswith("Inkl. formellt skyddade")]
    elif identifier in AGE_START:
        matched = [x for x in choices if x[1] == AGE_START[identifier]]
    else:
        raise ValueError(f"Unknown selection key {identifier}")
    assert_source(len(matched) == 1, f"SLU table missing or ambiguous {identifier}: {matched}")
    return matched[0]

def get_official_csv(years, mean_counties):
    """GET/POST/GET with SLU's own form; no undocumented scraped value guesses."""
    assert_source(len(years) >= 3 and {2018, 2019, 2020}.issubset(years),
                  "Missing required matching SLU growth reference years")
    session = requests.Session()
    session.headers.update({"User-Agent": "Lulea-statistik-official-SLU-relative-medelfel-audit/1.0"})
    initial = session.get(UI, timeout=50)
    initial.raise_for_status()
    assert_source(len(initial.content) < MAX_RESPONSE, "Unexpectedly large official variable page")
    soup = BeautifulSoup(initial.content, "html.parser")
    select = soup.select("select[multiple]")
    assert_source(len(select) == 5,
                  "Official SLU web form no longer has 5 standard PxWeb category selectors")
    allchoices = [options_of(s) for s in select]
    assert_source(len(allchoices[0]) == 1
                  and allchoices[0][0][1] == "Relativt medelfel för medeltillväxt per ha (%)",
                  "SLU medelfel target unit/indicator changed")
    label = allchoices[0][0][1]
    year_by_label = {txt: val for val, txt in allchoices[1]}
    assert_source(set(map(str, years)).issubset(year_by_label),
                  "Official SE table lacks some years from matching mean table")
    selected_years = {yr: year_by_label[str(yr)] for yr in sorted(years)}
    selected_geos = {name: find_label(allchoices[2], name) for name in GEOS}
    selected_protection = {name: find_label(allchoices[3], name) for name in PROTECTION}
    selected_age = {name: find_label(allchoices[4], name) for name in AGES}
    for geo in GEOS:
        expected_code = str(mean_counties[geo])
        assert_source(selected_geos[geo][0] == expected_code,
                      f"SLU medelfel region code differs from source mean for {geo}")
    # Original page's category codes come directly from SLU, not local lookup.
    fields = [(node["name"], node.get("value") or "")
              for node in soup.select("input[type=hidden][name]")]
    groupvalues = [
        [allchoices[0][0][0]],
        list(selected_years.values()),
        [selected_geos[k][0] for k in GEOS],
        [selected_protection[k][0] for k in PROTECTION],
        [selected_age[k][0] for k in AGES]
    ]
    for selector, values in zip(select, groupvalues):
        for value in values:
            fields.append((selector["name"], value))
    submit = soup.find("input", id=re.compile(r"ButtonViewTable$"))
    assert_source(submit is not None, "SLU PxWeb form submit control missing")
    fields.append((submit["name"], submit.get("value", "Fortsätt")))
    result = session.post(UI, data=fields, timeout=90,
                          headers={"Referer": UI})
    result.raise_for_status()
    assert_source(result.url.endswith("/table/tableViewLayout2/"),
                  "SLU did not return official table results page")
    result_page = BeautifulSoup(result.content, "html.parser")
    table = result_page.find("table", id=re.compile(r"DataTable$"))
    assert_source(table is not None, "Official server-side table not found")
    assert_source(label in table.get_text(" ", strip=True),
                  "Result table does not represent relative medelfel")
    export_url = result.url + "?downloadfile=FileTypeCsvWithHeadingAndTabulator"
    download = session.get(export_url, timeout=90,
                           headers={"Referer": result.url})
    download.raise_for_status()
    assert_source(len(download.content) < MAX_RESPONSE and download.content,
                  "Missing or excessive official SLU medelfel CSV export")
    # Verified as Windows-1252/Latin-1 for this official export (å -> 0xe5).
    decoded = download.content.decode("cp1252")
    output_rows = list(csv.reader(io.StringIO(decoded), delimiter=chr(9)))
    assert_source(len(output_rows) >= len(years) * len(GEOS) + 3,
                  "SLU export has too few data rows")
    title = output_rows[0][0]
    assert_source("Tabell 3.31c - Medelfel" in title,
                  "Wrong SLU official export title")
    assert_source(len(output_rows[1]) == 0,
                  "Unexpected PxWeb export header spacing")
    header = output_rows[2]
    assert_source(header[:2] == ["År (Medelvärde)", "Län"],
                  "SLU exported geographic/year header changed")
    expected = {}
    for status in PROTECTION:
        for age in AGES:
            name = f"{label} {selected_protection[status][1]} {selected_age[age][1]}"
            expected[name] = (status, age)
    assert_source(set(header[2:]) == set(expected)
                  and len(header) == 2 + len(expected),
                  "SLU exported medelfel column age/protection labels changed")
    columns = [expected[column] for column in header[2:]]
    geo_by_label = {selected_geos[key][1]: key for key in GEOS}
    record_map = {}
    for row in output_rows[3:]:
        assert_source(len(row) == len(header),
                      f"Incorrect SLU exported row columns: {len(row)} vs {len(header)}")
        yr_text, county_label = row[:2]
        assert_source(yr_text.isdigit() and int(yr_text) in years,
                      f"Unexpected SLU exported year {yr_text}")
        assert_source(county_label in geo_by_label,
                      f"Unexpected SLU exported county {county_label}")
        year, geo = int(yr_text), geo_by_label[county_label]
        for (status, age), raw in zip(columns, row[2:]):
            key = (year, geo, status, age)
            assert_source(key not in record_map, f"Duplicate SLU medelfel export key {key}")
            record_map[key] = number_or_null(raw)
    count_expected = len(years) * len(GEOS) * len(PROTECTION) * len(AGES)
    assert_source(len(record_map) == count_expected,
                  f"SLU exported RSE groups did not close ({len(record_map)} != {count_expected})")
    result_note = soup.get_text(" ", strip=True)
    metadata = {
        "source_table_url": UI,
        "source_title": title,
        "retrieval_method": "official ASP.NET PxWeb variable form and server generated TSV export",
        "public_api_v1_database_available": False,
        "source_relative_standard_error_content_label": label,
        "source_unit": "percent_of_estimate",
        "original_variable_codes": {
            "year": selected_years,
            "geography": {k: v[0] for k, v in selected_geos.items()},
            "protection": {k: v[0] for k, v in selected_protection.items()},
            "age": {k: v[0] for k, v in selected_age.items()},
        },
        "year_count": len(years),
        "export_rows": len(output_rows) - 3,
        "source_relative_standard_error_OSU_assumption_documented_in_ui": (
            "Medelfel skattade under antagande om OSU" in result_note),
        "api_access_limitation": (
            "SLU /api/v1/sv advertises OffStat only; OffStat_medelfel is "
            "available through official public web form + download instead.")
    }
    return record_map, metadata

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prior319", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prior = json.loads(args.prior319.read_text(encoding="utf-8"))
    assert_source(
        prior["status"] ==
        "VERIFIED_LIVE_SLU_PXWEB_NORRBOTTEN_COUNTY_AGE_VOLUME_INCREMENT_VS_PR318_BIOMASS_319_NOT_GROWTH",
        "Require genuine successful PR319 original SLU source result")
    assert_source(prior["source"]["api"] == SOURCE_MEAN_API
                  and prior["source"]["unit"] == "m3sk/ha/year",
                  "Wrong mean table")
    assert_source(prior["analysis_population_source_PR318"] == 1286044
                  and prior["analysis_crs"] == "EPSG:3006"
                  and prior["cell_size_m"] == 25,
                  "Original locked biomass cohort mismatch")
    mean_source = prior["all_age_specific_pxweb_values"]
    means = {(int(r["average_growth_year"]), r["geography"],
              r["protection"], r["age_class"]): r["mean_increment_m3sk_ha_year"]
             for r in mean_source}
    assert_source(len(means) == len(mean_source) == 864,
                  "PR319 mean source has missing or repeated keys")
    years = set(prior["source"]["years_available_from_2003_to_latest"])
    assert_source(years == set(range(2003, 2021)),
                  "PR319 published growth-reference year set changed")
    counties = prior["source"]["county_value_codes"]
    assert_source(set(counties) == set(GEOS), "PR319 expected three source regions")
    medelfel, source = get_official_csv(years, counties)
    records = []
    coverage = Counter()
    for year, geo, status, age in sorted(means):
        key = (year, geo, status, age)
        estimate = means[key]
        rse = medelfel.get(key)
        assert_source(key in medelfel, "Official relative medelfel missing source key")
        if estimate is None:
            code = "mean_missing_or_suppressed"
        elif rse is None:
            code = "relative_standard_error_missing_or_suppressed"
        elif estimate <= 0:
            code = "zero_mean_not_eligible_for_relative_error_conversion"
        else:
            code = "paired"
        if code == "paired":
            se = estimate * rse / 100
            low, high = estimate - 1.96 * se, estimate + 1.96 * se
        else:
            se = low = high = None
        coverage[code] += 1
        records.append({
            "mean_year": year, "growth_years": [year - 4, year + 4],
            "geography": geo, "protection": status, "age_class": age,
            "mean_volume_increment_m3sk_ha_year": estimate,
            "published_relative_standard_error_percent": rse,
            "approximate_absolute_standard_error_m3sk_ha_year": se,
            "marginal_approx_95pct_normal_reference_lower_m3sk_ha_year": low,
            "marginal_approx_95pct_normal_reference_upper_m3sk_ha_year": high,
            "data_status": code,
            "normal_reference_interval_is_official_confidence_interval": False,
            "county_vs_region_difference_statistically_tested": False
        })
    last = max(years)
    recent = [r for r in records if r["mean_year"] == last
              and r["protection"] == "excl"]
    county = [r for r in recent if r["geography"] == "norrbotten"]
    region = [r for r in recent if r["geography"] == "n_norrland"]
    assert_source(len(county) == len(region) == 8,
                  "Latest growth year missing county/region age reference")
    assert_source(sum(r["data_status"] == "paired" for r in county) >= 6,
                  "Insufficient official county age-specific mean and RSE pairs")
    assert_source(sum(r["data_status"] == "paired" for r in region) >= 6,
                  "Insufficient official Northern Norrland age-specific mean and RSE pairs")
    selected = [r for r in records if r["mean_year"] in (2018, 2019, last)
                and r["protection"] == "excl"
                and r["geography"] in ("norrbotten", "n_norrland")]
    report = {
        "status": "VERIFIED_OFFICIAL_SLU_PXWEB_WEB_EXPORT_NORRBOTTEN_AGE_RELATIVE_SE_320_NOT_SIGNIFICANCE_TEST",
        "official_source_workflow_run_319": 49266205906,
        "source_mean_table": SOURCE_MEAN_API,
        "source_relative_standard_error": source,
        "actual_mean_and_medelfel_source_years": sorted(years),
        "original_locked_biomass_grid_cells": 1286044,
        "original_locked_analysis_crs": "EPSG:3006",
        "original_locked_analysis_cell_size_m": 25,
        "matching_mean_and_rse_by_exact_year_county_protection_age": records,
        "recent_comparable_county_region_profiles": selected,
        "quality_counts": {
            "mean_source_rows": len(means),
            "medelfel_source_rows": len(medelfel),
            "paired_mean_and_rse": coverage["paired"],
            "unpaired_or_suppressed": len(records) - coverage["paired"],
            "paired_latest_year_norrbotten_excl": sum(r["data_status"] == "paired" for r in county),
            "paired_latest_year_n_norrland_excl": sum(r["data_status"] == "paired" for r in region),
        },
        "relative_medelfel_is_percent_not_absolute_m3sk": True,
        "marginal_normal_interval_is_only_an_approximation": True,
        "county_and_region_estimates_have_nested_sample_overlap": True,
        "county_vs_region_difference_significance_tested": False,
        "overlapping_9yr_growth_periods_are_independent": False,
        "sample_medelfel_is_not_biomass_model_uncertainty": True,
        "suppressed_values_preserved_without_imputation": True,
        "volume_m3sk_to_biomass_tTS_conversion_performed": False,
        "physical_historical_growth_V4_authorized": False,
        "V2_V3_changed": False,
        "decision": (
            "Use SLU's official age-specific relative medelfel to flag "
            "uncertain county-level growth benchmarks. Do NOT calculate "
            "statistical tests of Norrbotten vs nested Norra Norrland "
            "or overlapping year averages without their covariance, "
            "and do not treat survey sampling SE as raster model bias.")
    }
    assert_source(report["quality_counts"]["paired_mean_and_rse"] >= 100,
                  "Insufficient real source mean/SE matches")
    assert_source(len(records) == len(means) == len(medelfel) == 864,
                  "Official source cohort closure failed")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False,
                                      allow_nan=False) + "\n", encoding="utf-8")
    print("PR320_OFFICIAL_MEDelfel_SOURCE_META", json.dumps(source, ensure_ascii=False))
    print("PR320_OFFICIAL_MEDelfel_COUNTS", json.dumps(report["quality_counts"], ensure_ascii=False))
    for row in selected:
        print("PR320_OFFICIAL_MEDelfel_AGE_REFERENCE",
              json.dumps({"year": row["mean_year"], "region": row["geography"],
                          "age": row["age_class"],
                          "increment_m3sk_ha_year": row["mean_volume_increment_m3sk_ha_year"],
                          "relative_SE_percent": row["published_relative_standard_error_percent"],
                          "status": row["data_status"]}, ensure_ascii=False))
    print("PASS_REAL_SLU_COUNTY_AGE_MEDelfel_SOURCE_EXPORT_NO_FALSE_SIGNIFICANCE_320")

if __name__ == "__main__":
    main()
