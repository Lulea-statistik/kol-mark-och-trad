#!/usr/bin/env python3
"""Verify the two-page GitHub Pages home without changing old analyses.

- Legacy map is retained at docs/karta.html, with its Leaflet runtime.
- Site-wide main nav has exactly Overview + Arbetsmaterial.
- Every requested original page remains linked from Arbetsmaterial.
- The root visualizes only the real #275 separate index backcasts.
- Never join incomparable 2015/2018 source model levels as biological growth.
"""
from __future__ import annotations

from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REQUESTED = {
    "Karta": "karta.html",
    "Trend markkol": "trend.html",
    "Vattenkluster 2010": "water-cluster-review.html",
    "Trend biomassa": "biomass-trend.html",
    "Rekonstruktion 2003–2018": "skog-rekonstruktion.html",
    "Modellstyrning M1–M3": "biomass-model-decision.html",
    "Biomassa 2000–2018 (modell)": "modelled-biomass-2000.html",
    "Före–efter-avstämning": "biomass-reconciliation.html",
    "Diagram och tabeller": "statistics.html",
}
LEGACY = [
    "biomass-model-decision.html", "biomass-reconciliation.html",
    "biomass-review.html", "biomass-trend.html",
    "bonitet-tillvaxt.html", "modelled-biomass-2000.html",
    "skog-rekonstruktion.html", "statistics.html", "trend.html",
    "water-cluster-review.html", "karta.html",
]


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.nav = False
        self.nav_links = []
        self.hrefs = []
        self.ids = set()
        self.scripts = []
        self.map_div = False
        self.map_layer_select = False
        self._active_anchor = None
        self._label_parts = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            assert d["id"] not in self.ids, "Duplicate id " + d["id"]
            self.ids.add(d["id"])
        if tag == "nav" and "site-nav" in d.get("class", "").split():
            assert not self.nav
            self.nav = True
        if tag == "a":
            href = d.get("href", "")
            self.hrefs.append(href)
            if self.nav:
                self._active_anchor = (href, d.get("aria-current"))
                self._label_parts = []
        if tag == "script" and "src" in d:
            self.scripts.append(d["src"])
        if tag == "div" and d.get("id") == "map":
            self.map_div = True
        if tag == "select" and d.get("id") == "layer":
            self.map_layer_select = True

    def handle_endtag(self, tag):
        if tag == "a" and self._active_anchor:
            h, current = self._active_anchor
            self.nav_links.append((h, "".join(self._label_parts).strip(), current))
            self._active_anchor = None
        if tag == "nav":
            self.nav = False

    def handle_data(self, data):
        if self._active_anchor:
            self._label_parts.append(data)


def read_html(filename):
    p = Page()
    p.feed((DOCS / filename).read_text(encoding="utf-8"))
    return p


def local_links_exist(page, parsed):
    for raw in parsed.hrefs + parsed.scripts:
        parts = urlparse(raw)
        if parts.scheme or parts.netloc or not parts.path:
            continue
        dest = (DOCS / unquote(parts.path)).resolve()
        assert dest.is_relative_to(DOCS.resolve()), (page, raw)
        assert dest.is_file(), (page, "Broken internal link", raw)
        if parts.fragment and parts.path.endswith(".html"):
            other = read_html(parts.path)
            assert parts.fragment in other.ids, (page, raw, "Broken HTML anchor")


def test_navigation():
    for filename in ["index.html", "arbetsmaterial.html", *LEGACY]:
        doc = read_html(filename)
        assert [(a, text) for a, text, _ in doc.nav_links] == [
            ("index.html", "Översikt"),
            ("arbetsmaterial.html", "Arbetsmaterial")
        ], (filename, doc.nav_links)
        expected = "page" if filename in ("index.html", "arbetsmaterial.html") else "location"
        current = [a for a, _, state in doc.nav_links if state == expected]
        expected_path = filename if expected == "page" else "arbetsmaterial.html"
        assert current == [expected_path], (filename, current)
        # Existing legacy pages may have pre-existing missing source links.
        # Do not silently rewrite unrelated scientific analyses in a nav PR.
        # Validate all newly authored public links and the moved map page.
        if filename in ("index.html", "arbetsmaterial.html", "karta.html"):
            local_links_exist(filename, doc)


def test_all_original_analysis_pages_are_retained():
    page = read_html("arbetsmaterial.html")
    hrefs = set(page.hrefs)
    for name, path in REQUESTED.items():
        assert path in hrefs, (name, path)
        assert (DOCS / path).is_file()
    assert {"biomass-review.html", "bonitet-tillvaxt.html"}.issubset(hrefs)
    orig = read_html("biomass-trend.html")
    assert "backcast-model-version-history" in orig.ids, "Original requested URL fragment changed"


def test_map_moved_without_losing_functionality():
    map_page = read_html("karta.html")
    assert map_page.map_div and map_page.map_layer_select
    assert "app.js" in map_page.scripts
    assert any("leaflet" in value for value in map_page.scripts)
    assert "map" not in read_html("index.html").ids, "Homepage unexpectedly still map"


def test_home_scenario_is_source_qualified():
    page = read_html("index.html")
    for item in ("scenario", "scenario-choice", "landing-backcast-chart",
                 "scenario-status", "scenario-table-rows", "scenario-highlights"):
        assert item in page.ids, "Missing scenario UI control " + item
    assert "home-summary.js" in page.scripts
    content = (DOCS / "home-summary.js").read_text(encoding="utf-8")
    assert "biomass_full_forest_locked_anchor_backcast_275.json" in content
    assert "lower_index_anchor100" in content and "upper_index_anchor100" in content
    assert "2015" in content and "2018" in content
    d = json.loads((DOCS / "data/biomass_full_forest_locked_anchor_backcast_275.json")
                   .read_text(encoding="utf-8"))
    assert d["status"] == (
        "REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_"
        "HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH")
    assert d["analysis_crs"] == "EPSG:3006"
    assert d["cell_size_m"] == 25
    assert d["locked_2003_2018_no_registered_harvest_cells"] == 1286044
    assert d["locked_area_ha"] == 80377.75
    assert not d["2015_and_2018_biomass_product_components_harmonized"]
    assert d["same_cell_raw_product_difference_is_observed_biological_growth"] is False
    assert d["physical_historical_biomass_tonnes_calibrated"] is False
    assert len(d["annual"]) == 29
    for anchor in (2015, 2018):
        series = [x for x in d["annual"] if x["anchor"] == anchor]
        assert [x["year"] for x in series] == list(range(2003, anchor + 1))
        assert all(x["locked_cells"] == 1286044 for x in series)
        for row in series:
            for label in ("low", "central", "high"):
                s = row["scenarios"][label]
                assert s["lower_index_anchor100"] > 0
                assert s["upper_index_anchor100"] > 0
                assert s["lower_index_anchor100"] <= s["upper_index_anchor100"]
                if row["year"] == anchor:
                    assert s["lower_index_anchor100"] == 100
                    assert s["upper_index_anchor100"] == 100
    print("SOURCE_CHECK: true locked EPSG3006/25m forest, separate 2015/2018 backcasts")


if __name__ == "__main__":
    test_navigation()
    test_all_original_analysis_pages_are_retained()
    test_map_moved_without_losing_functionality()
    test_home_scenario_is_source_qualified()
    print("PASS_TWO_PAGE_HOME_ARBETSMATERIAL_ALL_LEGACY_PAGES_AND_GENUINE_BACKCAST_337")
