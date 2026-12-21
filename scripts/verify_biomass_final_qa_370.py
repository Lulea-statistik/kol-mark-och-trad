"""Final biomass web QA; no raster downloads or model changes."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from math import isclose
from pathlib import Path
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SOURCE = DOCS / "data/species_stability_2005_2010.json"
# Original successful run 45352239518, artifact 14901865742 (PR #72).
# ZIP SHA256 4ac8e77d48a6cdc8ab1a9a0c1fda76da6c5f360694900f369fa0f1a2598bd2b9
assert sha256(SOURCE.read_bytes()).hexdigest() == "c1a584be6de61518eee7afa94f528d56881bee402500d161053487128f1f169c"
j = json.loads(SOURCE.read_text())
assert j["status"] == "VERIFIED_SOURCE_PAIRED_SPECIES_VOLUMES_NOT_A_BIOMASS_CHANGE"
assert j["raster_crs"] == "EPSG:3006" and j["cell_size_m"] == 25
assert j["baseline_cells"] == 2316804 and j["baseline_area_ha"] == 144800.25
assert len(j["source_clips"]) == 8
assert all(x["source_crs"] == "EPSG:3021" and x["native_m"] == [25., 25.] and len(x["sha256_clip"]) == 64 for x in j["source_clips"].values())
s = j["dominance_stability"]
assert len(s) == 8 and s["all_2005_ages"]["cells"] == j["baseline_cells"]
for key, x in s.items():
    t = x["transition_counts"]
    assert len(t) == 6 and all(len(r) == 6 for r in t)
    assert all(type(v) is int and v >= 0 for r in t for v in r)
    n = sum(map(sum, t))
    e = sum(sum(r[:5]) for r in t[:5])
    assert n == x["cells"] and e == x["eligible_cells"]
    assert x["area_ha"] == n * 0.0625 and x["eligible_area_ha"] == e * 0.0625
    assert isclose(x["eligible_share"], e/n)
    assert isclose(x["same_dominant_class_fraction"], sum(t[i][i] for i in range(5))/e)
    for i, name in [(0,"pine"),(1,"spruce")]:
        denom = sum(t[i][:5])
        assert isclose(x[f"dominant_{name}_stays_{name}_fraction"], t[i][i]/denom)
assert s["age_2005_0_20"]["cells"] + s["age_2005_20_plus"]["cells"] == j["baseline_cells"]
assert sum(s[k]["cells"] for k in ("age_2005_20_40","age_2005_40_60","age_2005_60_plus")) == s["age_2005_20_plus"]["cells"]

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.refs = []
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids.append(d["id"])
        for attr in ("href","src"):
            if d.get(attr):
                self.refs.append(d[attr])

pages = ["index.html","arbetsmaterial.html","biomass-trend.html","biomass-model-decision.html","biomassa-historiskt-modellbeslut-363.html"]
# Also verify #369 after it is merged; this QA PR can run independently of it.
summary = "biomassa-historiskt-slutbeslut-369.html"
if (DOCS / summary).is_file():
    pages.append(summary)
    for name in ("biomass-trend.html","biomass-model-decision.html","biomassa-historiskt-modellbeslut-363.html"):
        assert f'href="{summary}"' in (DOCS/name).read_text(), name
else:
    print("NOTE: #369 not yet on this branch; summary verified after merge.")
for name in pages:
    path = DOCS / name
    p = Page()
    p.feed(path.read_text())
    duplicate_ids = [k for k,c in Counter(p.ids).items() if c > 1]
    assert not duplicate_ids, (name,duplicate_ids)
    for ref in p.refs:
        u = urlsplit(ref)
        if u.scheme or u.netloc or not u.path:
            continue
        target = (path.parent / unquote(u.path)).resolve()
        assert target.is_file() or target.is_dir(), (name,ref)
html = (DOCS/"biomass-trend.html").read_text()
assert 'href="data/species_stability_2005_2010.json"' in html
assert 'src="species-stability-2005-2010.js"' in html
assert "Aktuell källstatus:" in html and "ej tillämpligt på verifierat 2010-band" in html
assert "2010 års division med (1 + r) är inte motiverad" in html
assert "biomassan 2010 innefattar även underjordiska delar" not in html
assert "SLU:s kNN-biomassa 2010 omfattar biomassa både ovan och under mark" not in html
assert "inget lokalt raster har ännu hämtats eller analyserats" not in html
assert "faktiska avverkningspolygoner har ännu inte bearbetats" not in html
print(f"PASS: restored original artifact, 8 transition matrices, {len(pages)} pages, relative assets, unique IDs and current source caveats.")
