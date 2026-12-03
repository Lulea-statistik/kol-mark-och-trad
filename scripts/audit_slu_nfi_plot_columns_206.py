#!/usr/bin/env python3
"""Real SLU NFI temporary plot XLSX source audit, headers ONLY.

Do not publish plot coordinates, rows, plot identifiers or individual-tree data.
Do not infer per-tree DBH/stems from stand averages. Download limit 125 MiB.
Source workbook metadata is NOT consent for mapping exact permanent plots.
"""
from __future__ import annotations
import argparse,datetime,io,json,re,urllib.request
from pathlib import Path
import openpyxl

SOURCE="https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/swe_nfi_plotdata2.xlsx"
SOURCE_PAGE="https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/"
LIMIT=125*1024*1024
CATEGORIES={
 "stem_count":("stamantal","stammar","antal träd","tradantal","stem count","stems/ha","stems per hectare","nha"),
 "diameter":("diameter","dbh","brösthöjd","brosthojd","dgv","dgm","dq"),
 "diameter_distribution":("diameterklass","diameter class","diameter distribution","dbh class","dbhclass"),
 "basal_area":("grundyta","basal area"),
 "stand_age":("beståndsålder","bestandsalder","stand age","alder","ålder"),
 "tree_species":("trädslag","tradslag","tree species","species"),
 "plot_year":("inventeringsår","inventory year","year","ar","år"),
 "height":("medelhöjd","mean height","height","höjd"),
}
def detect_headings(rows):
    # Labels only: never copy any row value not selected as a likely heading.
    ret=[]
    for index,row in enumerate(rows,1):
        strings=[v.strip() for v in row if isinstance(v,str) and v.strip()]
        nonempty=sum(v is not None and str(v).strip()!="" for v in row)
        if len(strings)>=2 and len(strings)>=nonempty*.65:
            ret.append((index,strings))
    return ret
def audit(data):
    wb=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=True)
    results=[]
    for sheet in wb.worksheets:
        # Some producer workbooks carry incorrect declared dimensions.
        sheet.reset_dimensions()
        rows=[]
        for i,row in enumerate(sheet.iter_rows(values_only=True),1):
            if i>18:break
            rows.append(tuple(row[:160]))
        candidates=detect_headings(rows)
        best=max(candidates,key=lambda x:len(x[1])) if candidates else None
        headers=best[1] if best else []
        # Avoid disclosing even header text of arbitrary/unrecognized columns;
        # report only recognized category labels with exact original spelling.
        seen={}
        for cat,words in CATEGORIES.items():
            matching=[h[:100] for h in headers if any(
                word.lower() in h.lower() for word in words)]
            seen[cat]=matching[:15]
        results.append({
            "sheet_name":sheet.title[:100],"heading_row_candidate":best[0] if best else None,
            "heading_candidates_found":len(candidates),
            "candidate_header_count":len(headers),
            "recognized_field_categories":seen,
            "contains_individual_tree_rows_verified":False,
            "plot_level_coordinates_published":False,
            "individual_measurement_rows_published":False,
            "sample_is_unbiased_municipal_total":False,
        })
    wb.close()
    return results
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--source",default=SOURCE)
    a=p.parse_args()
    if a.source!=SOURCE:raise ValueError("Only fixed official SLU source allowed")
    output={"status":"REAL_SLU_NFI_TEMPORARY_PLOT_XLSX_HEADER_AUDIT",
      "source_url":SOURCE,"source_page":SOURCE_PAGE,
      "retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "download_ok":False,"workbook_headers_inspected":False,
      "plot_coordinates_extracted":False,"tree_measurements_published":False,
      "per_tree_DBH_or_stem_density_verified":False,
      "valid_for_municipal_totals":False,"independent_of_GIS_training_plots_verified":False,
      "calibrated_growth_function":False,
      "remarks":["Official SLU plot data is a selection for remote sensing validation, not a design-weighted municipal sample.",
                 "Header presence alone does not prove availability of individual tree lists or representativeness.",
                 "Specific exact coordinates, records and IDs are intentionally excluded from the generated report."],
      "worksheets":[]}
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-biomass-NFI-source-headers/1.0"})
        with urllib.request.urlopen(req,timeout=70) as stream:
            length=stream.headers.get("Content-Length")
            if length and int(length)>LIMIT:raise ValueError("Dataset exceeds approved download limit")
            raw=stream.read(LIMIT+1)
        if len(raw)>LIMIT:raise ValueError("Streaming download exceeded cap")
        if not raw.startswith(b"PK"):raise ValueError("Downloaded file is not an XLSX ZIP container")
        output["download_ok"]=True
        output["source_file_bytes"]=len(raw)
        output["worksheets"]=audit(raw)
        output["workbook_headers_inspected"]=bool(output["worksheets"])
        if not output["workbook_headers_inspected"]:raise ValueError("No accessible worksheets")
    except Exception as e:
        output["status"]="SLU_NFI_XLSX_ACCESS_OR_FORMAT_NOT_VERIFIED"
        output["error"]=str(e)[:320]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SLU_NFI_PUBLIC_PLOT_HEADER_AUDIT",json.dumps({
      "status":output["status"],"download_ok":output["download_ok"],
      "tabs":len(output["worksheets"])}))
if __name__=="__main__":main()
