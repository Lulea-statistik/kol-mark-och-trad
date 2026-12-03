#!/usr/bin/env python3
"""Read only public SLU NFI workbook ReadMe and column headings; never plot records.

This is SOURCE DOCUMENTATION, not a verification of variable physical units.
The output includes no data rows, sample positions, plot IDs, or tree-level data.
"""
from __future__ import annotations
import argparse,datetime,io,json,re,urllib.request
from pathlib import Path
import openpyxl
from audit_slu_nfi_plot_columns_206 import SOURCE,LIMIT

FIELD_PATTERN=re.compile(r"(?i)\\b(?:MeanDbh(?:All|Pine|Spruce|Birch|Contorta|OtherDec)|MeanHeight|PlotArea|Year|SISpecies|MeanAge|StandAge|BasalArea|Stems|StemCount|TreesHa)\\b")
TOPICS=re.compile(r"(?i)mean\\s*(?:dbh|diameter|height|age)|br[oö]sth[oö]jdsdiameter|dbh|stand\\s*age|site\\s*index|diameter|stems|plots?|inventory|variables?|forest|units?|measurement|weight")
LIMIT_README_ROWS=250
LIMIT_README_COLS=18
LIMIT_TEXT_CHARS=240

def strip(value):
    if not isinstance(value,str):return None
    t=" ".join(value.strip().split())
    if not t or len(t)>LIMIT_TEXT_CHARS*3:return None
    return t[:LIMIT_TEXT_CHARS]

def summarize(wb):
    if "ReadMe" not in wb.sheetnames or "2007-2025" not in wb.sheetnames:
        raise ValueError("Missing official source documentation or measurements sheet")
    data=wb["2007-2025"]
    data.reset_dimensions()
    header=next(data.iter_rows(values_only=True))
    names=[str(x).strip() if x is not None else "" for x in header]
    if len([n for n in names if n])<30:raise ValueError("Unexpected NFI plot header")
    if len(set(names))!=len(names):raise ValueError("Duplicate column names")
    if not {"Year","MeanDbhAll","MeanDbhPine","MeanDbhSpruce","MeanHeight"}.issubset(names):
        raise ValueError("Unexpected version of source mean DBH fields")
    # Field names are public schema, not records. Exclude coordinate-like
    # names from grouped diagnostics, but listing schema is source metadata.
    candidates=[name for name in names if FIELD_PATTERN.search(name)]
    docs=wb["ReadMe"]
    docs.reset_dimensions()
    evidence=[]
    notes=[]
    for i,row in enumerate(docs.iter_rows(values_only=True),1):
        if i>LIMIT_README_ROWS:break
        parts=[strip(x) for x in row[:LIMIT_README_COLS]]
        parts=[x for x in parts if x]
        if not parts:continue
        line=" | ".join(parts)[:500]
        if FIELD_PATTERN.search(line):
            evidence.append({"readme_row":i,"text":line})
        elif TOPICS.search(line):
            notes.append({"readme_row":i,"text":line})
    return {"columns_in_measurements_sheet":len(names),
        "data_sheet_column_names":names,
        "field_names_matching_research_variables":candidates,
        "explicit_readme_mentions_of_research_variables":evidence[:80],
        "other_method_or_unit_notes":notes[:55],
        "readme_rows_scanned":min(i if 'i' in locals() else 0,LIMIT_README_ROWS),
        "readme_text_proves_physical_dbh_unit":False,
        "readme_text_proves_Dq_or_Dgv_definition":False,
        "readme_text_proves_individual_tree_data":False,
        "plot_values_or_coordinates_exported":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    o={"status":"REAL_SLU_NFI_README_AND_SCHEMA_NOT_PHYSICAL_UNIT_CERTIFICATION",
       "source_url":SOURCE,
       "generated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "source_access_verified":False,
       "workbook_readme_scanned":False,
       "physical_units_or_weighting_certified":False,
       "mean_dbh_equal_DGV_or_Dq_proven":False,
       "individual_tree_records_verified":False,
       "stems_per_ha_or_DBH_class_counts_estimated":False,
       "lulea_population_estimated":False,
       "no_plot_rows_or_coordinates_published":True}
    try:
        req=urllib.request.Request(SOURCE,headers={"User-Agent":"Lulea-nfi-source-definitions/1.0"})
        with urllib.request.urlopen(req,timeout=80) as r:
            length=r.headers.get("Content-Length")
            if length and int(length)>LIMIT:raise ValueError("Official file exceeds download cap")
            raw=r.read(LIMIT+1)
        if len(raw)>LIMIT or not raw.startswith(b"PK"):
            raise ValueError("Official file failed XLSX/cap checks")
        wb=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        o["source_access_verified"]=True
        o["schema_and_readme"]=summarize(wb)
        o["workbook_readme_scanned"]=True
        wb.close()
    except Exception as e:
        o["status"]="SLU_NFI_README_OR_SCHEMA_NOT_VERIFIED"
        o["error"]=str(e)[:320]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print("SLU_NFI_README_SOURCE_QA",json.dumps({
      "status":o["status"],
      "fields":len(o.get("schema_and_readme",{}).get("data_sheet_column_names",[])),
      "readme_explicit_mentions":len(o.get("schema_and_readme",{}).get("explicit_readme_mentions_of_research_variables",[]))}))
if __name__=="__main__":main()
