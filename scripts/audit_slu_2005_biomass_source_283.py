#!/usr/bin/env python3
"""#283: read-only discovery of official SLU 2005 biomass raster candidates.

Only inspect official directory indexes and HTTP headers. Never interpret a guessed
name, a 2005 volume raster, or a redirect as verified original biomass data.
"""
import argparse
import html.parser
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = "https://gis.slu.se/data/slu_forest_map/2005/Data/"
DIRECTORIES = [
    ROOT,
    ROOT + "Raster/",
    ROOT + "Raster/Rt90/",
    ROOT + "knn.gdb/",
    ROOT + "SegmentShape/",
]
KEYWORDS = ("biomass", "biomassa", "bio_", "bio-", "biom")

class Links(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

def inspect(url, timeout):
    request = urllib.request.Request(
        url, headers={"User-Agent": "Lulea-forest-source-audit-283/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            final = response.geturl()
            body = response.read(2_000_000)
            content_type = response.headers.get("Content-Type", "")
            if not final.startswith("https://gis.slu.se/data/slu_forest_map/2005/"):
                return {"url": url, "status": "REDIRECT_OUTSIDE_OFFICIAL_TREE", "final_url": final}
            if "html" not in content_type.lower() and not body.lstrip().startswith(b"<"):
                return {"url": url, "status": "NON_DIRECTORY_RESPONSE", "content_type": content_type}
            parser = Links()
            parser.feed(body.decode("utf-8", errors="replace"))
            links = sorted(set(
                urllib.parse.urljoin(final, href) for href in parser.links
                if href and not href.startswith(("#", "?"))
            ))
            links = [x for x in links if x.startswith(ROOT) and x != url]
            candidates = [x for x in links
                          if any(k in urllib.parse.unquote(x).lower().split("/")[-1] for k in KEYWORDS)]
            return {"url": url, "status": "LISTED", "link_count": len(links),
                    "candidate_urls": candidates,
                    "directory_names": [urllib.parse.unquote(x.rsplit("/", 2)[-2]) for x in links if x.endswith("/")],
                    "files_sample": [urllib.parse.unquote(x.rsplit("/", 1)[-1]) for x in links if not x.endswith("/")][:100]}
    except urllib.error.HTTPError as error:
        return {"url": url, "status": "HTTP_ERROR", "http_code": error.code}
    except Exception as error:
        return {"url": url, "status": "NETWORK_ERROR", "detail": str(error)[:250]}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--timeout", type=int, default=25)
    args = parser.parse_args()
    checks = [inspect(url, args.timeout) for url in DIRECTORIES]
    candidates = sorted({url for check in checks for url in check.get("candidate_urls", [])})
    report = {
        "audit": 283, "checked_utc": datetime.now(timezone.utc).isoformat(),
        "source": "official SLU 2005 published directory listing",
        "directory_checks": checks,
        "discovered_biomass_name_candidates": candidates,
        "verified_original_biomass_raster": False,
        "note": "Filename matches are NOT verified biomass rasters. Verify native file, CRS, units, NoData, year, licensing, and source provenance before any archive or model use.",
        "status": "CANDIDATES_REQUIRE_NATIVE_VALIDATION" if candidates else "ORIGINAL_2005_BIOMASS_NOT_LOCATED",
    }
    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
        file.write("\n")
    print("SLU2005_SOURCE_AUDIT_283", report["status"])
    for check in checks:
        print(check["status"], check["url"], "candidates", len(check.get("candidate_urls", [])))
    # Directory downtime is not a reason to fabricate source data. Emit audit and succeed.
if __name__ == "__main__":
    main()
