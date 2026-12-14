#!/usr/bin/env python3
"""PR319: query actual SLU NFI PxWeb 3.31c COUNTY age increment, compare with #318.

Always derive variable codes and value codes from the live official API.
No inferred county numbers, suppressed-value replacement, local annual
growth, carbon/dry-matter conversion or inferred independence.
"""
from __future__ import annotations
import argparse,datetime,json,math,re,time,unicodedata,urllib.request,urllib.error
from collections import defaultdict
from pathlib import Path

PX="https://skogsstatistik.slu.se/api/v1/sv/OffStat/ProduktivSkogsmark/Tillvaxt/PS_Tillvaxt_alder_tab.px"
PAGE="https://skogsstatistik.slu.se/pxweb/sv/OffStat/OffStat__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tab.px/"
AGE_STARTS=(0,21,41,61,81,101,121)
REGIONS=("norrbotten","vasterbotten","n_norrland")
PROTECTED=("excl","incl")
GROUPS=("age2010_0_39","age2010_40_79","age2010_80_119","age2010_120plus","unknown_model_age2010")
# Used only to identify possible overlaps, NEVER to assign a cell an age.
AGES_2010={
 "age2010_0_39":(0,40),
 "age2010_40_79":(40,80),
 "age2010_80_119":(80,120),
 "age2010_120plus":(120,300),
 "unknown_model_age2010":None,
}
REAL_AGE_BINS=((0,21,"0_20"),(21,41,"21_40"),(41,61,"41_60"),
               (61,81,"61_80"),(81,101,"81_100"),(101,121,"101_120"),
               (121,float("inf"),"121_plus"))
MAX_BYTES=6*1024*1024

def norm(s):
    t=unicodedata.normalize("NFKD",str(s)).casefold()
    return "".join(ch for ch in t if not unicodedata.combining(ch)).strip()

def request_json(url, payload=None):
    raw=None if payload is None else json.dumps(payload,ensure_ascii=False).encode("utf-8")
    headers={"User-Agent":"Lulea-statistik-SLU-PxWeb-county-increment-audit/1.0",
             "Accept":"application/json"}
    if raw is not None:headers["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=raw,headers=headers,method="POST" if raw else "GET")
    last=None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:
                body=r.read(MAX_BYTES+1)
                if len(body)>MAX_BYTES:raise ValueError("SLU response exceeds 6MB cap")
                data=json.loads(body)
                if not isinstance(data,dict):raise ValueError("Expected PxWeb JSON object")
                return data
        except (urllib.error.URLError,TimeoutError,ValueError) as e:
            last=e
            if attempt<2:time.sleep(3*(attempt+1))
    raise RuntimeError(f"Unable to read live SLU PxWeb API: {type(last).__name__}: {str(last)[:180]}")

def pick_variable(variables,kind):
    def suitable(v):
        label=norm(v.get("text",""));code=norm(v.get("code",""))
        if kind=="year":return "medel" in label and ("ar" in label or "year" in label) or code in ("tid","ar")
        if kind=="county":return "lan" in label or code=="lan"
        if kind=="age":return "aldersklass" in label or "age class" in label
        if kind=="protected":return "skyddade" in label or "protected" in label
        if kind=="contents":return code=="contentscode" or "tabellinnehall" in label or "table contents" in label
        return False
    matches=[v for v in variables if suitable(v)]
    if len(matches)!=1:raise ValueError(f"Expected exactly one PxWeb variable for {kind}; found {[v.get('code') for v in matches]}")
    v=matches[0]
    if not isinstance(v.get("values"),list) or not isinstance(v.get("valueTexts"),list) or len(v["values"])!=len(v["valueTexts"]):
        raise ValueError(f"Missing variable value codes or labels for {kind}")
    return v

def pick_county(code_text):
    found={}
    for code,label in code_text:
        n=norm(label)
        if "norrbottens lan" in n:
            which="norrbotten"
        elif "vasterbottens lan" in n:
            which="vasterbotten"
        elif re.search(r"(^|\s)n\s+norrland(\s|$)",n) or "norra norrland" in n:
            which="n_norrland"
        else:continue
        if which in found:raise ValueError("County appears twice: "+which)
        found[which]=code
    if set(found)!=set(REGIONS):raise ValueError(f"Missing Norrbotten, Vasterbotten or N Norrland in county field: {found}")
    return found

def pick_age(code_text):
    out={}
    for code,label in code_text:
        t=norm(label)
        if "alla" in t or "all age" in t or (t=="all"):key="all"
        else:
            m=re.match(r"^(0|21|41|61|81|101|121)\s*[-–]",t)
            if not m:continue
            v=int(m.group(1))
            j=AGE_STARTS.index(v)
            key=REAL_AGE_BINS[j][2]
        if key in out:raise ValueError("Repeated age class "+key)
        out[key]=code
    if len(out)!=8:raise ValueError(f"Expected 7 age bands plus all; got {out}")
    return out

def pick_protected(code_text):
    out={}
    for code,label in code_text:
        t=norm(label)
        if re.search(r"\bexkl",t) or "excl" in t:
            key="excl"
        elif re.search(r"\binkl",t) or "incl" in t:
            key="incl"
        else:continue
        if key in out:raise ValueError("Duplicate protection class "+key)
        out[key]=code
    if set(out)!=set(PROTECTED):raise ValueError(f"Expected protection categories Incl/Excl; {out}")
    return out

def parse_number(raw):
    if raw is None:return None
    t=str(raw).strip().replace("\u00a0","")
    if t in ("","..",".","...","-","N/A","null"):return None
    # PxWeb Swedish CSV may present decimal comma, while 'json' is dot.
    t=t.replace(",",".").replace(" ","")
    try:
        v=float(t)
    except ValueError:
        return None
    return v if math.isfinite(v) else None

def matched_age_bands(model_age_name):
    if model_age_name not in AGES_2010:raise ValueError("Unexpected PR318 age class "+model_age_name)
    src=AGES_2010[model_age_name]
    if src is None:return []
    lo,hi=src
    lo+=6;hi+=6  # explicit hypothetical 2016 projection from model age 2010
    return [label for left,right,label in REAL_AGE_BINS if lo<right and hi>left]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--prior318",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    prior=json.loads(opt.prior318.read_text(encoding="utf-8"))
    assert prior["status"]=="REAL_PR317_LOCKED_COHORT_2010_AGE_VS_N_NORRLAND_2014_2022_VOLUME_INCREMENT_REFERENCE_318_NOT_GROWTH"
    assert prior["analysis_crs"]=="EPSG:3006" and prior["cell_size_m"]==25
    assert prior["same_locked_2015_SGD2_biomass_cells"]==1286044
    assert prior["new_V4_authorized"] is False
    metadata=request_json(PX)
    variables=metadata.get("variables")
    if not isinstance(variables,list) or len(variables)<5:
        raise ValueError("Official SLU PxWeb variable schema missing")
    v={k:pick_variable(variables,k) for k in ("year","county","contents","protected","age")}
    counties=pick_county(zip(v["county"]["values"],v["county"]["valueTexts"]))
    ages=pick_age(zip(v["age"]["values"],v["age"]["valueTexts"]))
    protection=pick_protected(zip(v["protected"]["values"],v["protected"]["valueTexts"]))
    if len(v["contents"]["values"])!=1:raise ValueError("Ambiguous mean increment contents code")
    txt=norm(v["contents"]["valueTexts"][0])
    if not ("tillvaxt" in txt and "ha" in txt) and not ("increment" in txt and "ha" in txt):
        raise ValueError("Wrong volumetric mean annual increment contents code")
    yearcodes={}
    for code,label in zip(v["year"]["values"],v["year"]["valueTexts"]):
        if str(code).strip().isdigit() and str(label).strip()[:4].isdigit():
            yearcodes[int(str(label).strip()[:4])]=code
    if 2018 not in yearcodes or 2019 not in yearcodes or 2020 not in yearcodes:
        raise ValueError("Expected SLU published 2018–2020 mean growth years absent")
    selected_years=sorted(y for y in yearcodes if 2003<=y<=max(yearcodes))
    selected_codes={k:
         ([v[k]["values"][0]] if k=="contents" else
           [yearcodes[y] for y in selected_years] if k=="year" else
           list(counties.values()) if k=="county" else
           list(protection.values()) if k=="protected" else
           list(ages.values()))
           for k in v}
    query={"query":[{"code":v[k]["code"],"selection":{"filter":"item","values":selected_codes[k]}}
          for k in ("contents","year","county","protected","age")],
         "response":{"format":"json"}}
    payload=request_json(PX,query)
    data=payload.get("data");columns=payload.get("columns")
    if not isinstance(data,list) or not isinstance(columns,list) or not data:
        raise ValueError("SLU PxWeb response is not classic JSON with rows/columns")
    column_names=[x.get("code") for x in columns]
    print("PR319_ACTUAL_API_RESPONSE_DIMENSIONS",json.dumps({
      "columns":column_names,
      "number_columns":len(column_names),
      "number_key_items_in_first_row":len(data[0].get("key",[])),
      "number_values_in_first_row":len(data[0].get("values",[])),
      "first_row_keys":data[0].get("key",[]),
      "first_row_values":data[0].get("values",[])[:4]
    },ensure_ascii=False),flush=True)
    expected={v[k]["code"] for k in ("year","county","protected","age")}
    if not expected.issubset(column_names):
        raise ValueError(f"Response is missing expected dimensions: {expected-set(column_names)}")
    # Classic PxWeb JSON places the MEASURE as an extra 'columns' record
    # (e.g. code '0'). Its code does not appear in row 'key', only in values.
    # The four requested categorical variables alone index the response rows.
    dim_columns=[name for name in column_names if name in expected]
    if len(dim_columns)!=len(expected):
        raise ValueError("Nonunique requested categorical dimensions in official API")
    labels={
       "year":{code:yr for yr,code in yearcodes.items()},
       "county":{c:key for key,c in counties.items()},
       "protected":{c:key for key,c in protection.items()},
       "age":{c:key for key,c in ages.items()},
    }
    value_by_key={}
    raw_flags={}
    records=[]
    for z in data:
        keys=z.get("key");values=z.get("values")
        if not isinstance(keys,list) or len(keys)!=len(dim_columns) or not isinstance(values,list) or len(values)!=1:
            raise ValueError("Unexpected PxWeb row dimensionality")
        row=dict(zip(dim_columns,keys))
        try:
            year=labels["year"][row[v["year"]["code"]]]
            geo=labels["county"][row[v["county"]["code"]]]
            site=labels["protected"][row[v["protected"]["code"]]]
            age=labels["age"][row[v["age"]["code"]]]
        except KeyError as exc:
            raise ValueError("SLU API returned unexpected unrequested dimension code") from exc
        record=(year,geo,site,age)
        if record in value_by_key:raise ValueError("Duplicated PxWeb data row "+str(record))
        number=parse_number(values[0])
        if number is not None and number<0:raise ValueError("Negative forest volume increment is outside expected table")
        value_by_key[record]=number
        raw_flags[record]=str(values[0])
        records.append({"average_growth_year":year,"geography":geo,"protection":site,
            "age_class":age,"mean_increment_m3sk_ha_year":number,
            "source_missing_or_suppressed":number is None,
            "source_missing_marker":str(values[0]) if number is None else None})
    expected_count=len(selected_years)*len(REGIONS)*len(PROTECTED)*len(ages)
    if len(records)!=expected_count:raise ValueError(f"Original county-year-age rows incomplete {len(records)} != {expected_count}")
    latest=max(selected_years)
    profiles=[]
    for year in (2010,2015,2018,2019,latest):
        if year not in selected_years:continue
        for geo in REGIONS:
            for status in PROTECTED:
                sub=[r for r in records if r["average_growth_year"]==year and r["geography"]==geo and r["protection"]==status]
                profiles.append({
                  "average_growth_year":year,
                  "growth_year_start":year-4,
                  "growth_year_end":year+4,
                  "geography":geo,"protection":status,
                  "age_values_m3sk_ha_year":{r["age_class"]:r["mean_increment_m3sk_ha_year"] for r in sub},
                  "available_age_values":sum(r["mean_increment_m3sk_ha_year"] is not None for r in sub),
                  "is_annual_one_year_growth":False
                })
    # Reuse REAL #318 original model age classes without duplicating SIS maps.
    model_rows=[r for r in prior["by_2010_modeled_age_class_and_SIS_source"] if r["SIS_map"]=="pine"]
    if {r["age2010_model_class"] for r in model_rows}!=set(GROUPS):
        raise ValueError("Incomplete #318 age rows")
    if sum(r["cells"] for r in model_rows)!=1286044:raise ValueError("PR318 locked cohort changed")
    ages_compare=[]
    for year in (2018,2019,latest):
        for status in PROTECTED:
            for m in model_rows:
                group=m["age2010_model_class"]
                compatible=matched_age_bands(group)
                county_values=[value_by_key.get((year,"norrbotten",status,key)) for key in compatible]
                north_values=[value_by_key.get((year,"n_norrland",status,key)) for key in compatible]
                county_complete=bool(compatible) and all(z is not None for z in county_values)
                north_complete=bool(compatible) and all(z is not None for z in north_values)
                ages_compare.append({
                  "growth_average_year":year,
                  "growth_year_range":[year-4,year+4],
                  "protection":status,
                  "modeled_age_class_2010":group,
                  "2010_model_proxy_cells":int(m["cells"]),
                  "SGD2_minus_SLU2015_original_model_product_tTS_ha_not_growth":m["model_product_delta_mean_tTS_ha_not_growth"],
                  "compatible_2016_projected_age_reference_classes":compatible,
                  "norrbotten_age_specific_vol_increment_reference_minmax_if_complete":
                    [min(county_values),max(county_values)] if county_complete else None,
                  "north_norrland_age_specific_vol_increment_reference_minmax_if_complete":
                    [min(north_values),max(north_values)] if north_complete else None,
                  "county_age_class_reference_complete":county_complete,
                  "age_reference_is_a_true_biomass_change":False
                })
    out={
      "status":"VERIFIED_LIVE_SLU_PXWEB_NORRBOTTEN_COUNTY_AGE_VOLUME_INCREMENT_VS_PR318_BIOMASS_319_NOT_GROWTH",
      "source":{"api":PX,"ui":PAGE,"title":"SLU Riksskogstaxeringen 3.31c",
           "last_published_metadata_year":latest,"fetched_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "updated_in_ui":"2026-05-27","table_metadata_fields":[{"code":q["code"],"text":q["text"],"selected_count":len(selected_codes[k])} for k,q in v.items()],
           "protection_value_codes":protection,"county_value_codes":counties,
           "age_value_codes":ages,"unit":"m3sk/ha/year","increment_of_felled_trees_included":True,
           "statistics_include_formal_protection_choices":True,
           "years_are_centres_of_9yr_growth_periods":True,
           "years_available_from_2003_to_latest":selected_years,
           "latest_growth_years":[latest-4,latest+4],
           "is_official_statistics_from_SLU":True},
      "source_pr318_run":49238383040,
      "analysis_population_source_PR318":1286044,
      "analysis_crs":"EPSG:3006","cell_size_m":25,
      "sampled_2010_age_is_remote_sensing_model_not_field_measured":True,
      "Norrbotten_local_to_Lulea_transfer_verified":False,
      "all_age_specific_pxweb_values":records,
      "selected_profiles":profiles,
      "conditional_comparison_to_same_2010_model_age_populations":ages_compare,
      "missing_and_suppressed_source_values_not_filled":True,
      "region_northern_norrland_is_not_simple_arithmetic_mean_of_two_counties":True,
      "difference_from_PR318_vintage_may_reflect_update_or_protection_boundary":True,
      "source_increment_is_gross_tree_wood_volume_m3sk":True,
      "biomass_source_delta_is_not_field_observed_growth":True,
      "volume_to_tTS_conversion_applied":False,
      "any_annual_realized_Lulea_growth_calibrated":False,
      "physical_historical_growth_V4_authorized":False,
      "V2_V3_changed":False,
      "next_step":"Assess county sample uncertainty via companion SLU PxWeb standard-error table. Only then consider literature-verified age-H100-species stem growth and biomass component functions without retrofitting a correction to biomass-source difference."
    }
    assert len(records)==expected_count and len(selected_years)>=12
    assert all(r["growth_year_start"]==r["average_growth_year"]-4 for r in profiles)
    for yr in (2018,2019,latest):
        subset=[r for r in records if r["average_growth_year"]==yr and r["geography"]=="norrbotten"]
        if not subset:raise ValueError(f"Missing Norrbotten age distribution {yr}")
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PR319_META",json.dumps({"years":selected_years,"latest":latest,"countries":counties,"protection":protection,"ages":ages},ensure_ascii=False))
    for profile in profiles:
        if profile["average_growth_year"] in (2018,2019,latest) and profile["protection"]=="excl":
            print("PR319_VERIFIED_COUNTY_AGE_PROFILE",json.dumps(profile,ensure_ascii=False))
    print("PASS_REAL_SLU_OFFICIAL_NORRBOTTEN_PXWEB_AGE_INCREMENT_319",len(records))
if __name__=="__main__":
    main()
