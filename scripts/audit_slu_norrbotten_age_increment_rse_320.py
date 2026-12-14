#!/usr/bin/env python3
"""PR320: real SLU 3.31c relative standard errors joined to PR319 estimates.

Find variables and value codes from official live PxWeb metadata. Read
RELATIVE standard errors (%) only, then calculate descriptive marginal
SE=published rounded estimate*RSE/100. No tests comparing dependent
Norrbotten vs Northern Norrland or overlapping nine-year windows.
"""
from __future__ import annotations
import argparse,datetime,json,math,re,time,unicodedata,urllib.error,urllib.request
from collections import Counter
from pathlib import Path

API="https://skogsstatistik.slu.se/api/v1/sv/OffStat_medelfel/ProduktivSkogsmark/Tillvaxt/PS_Tillvaxt_alder_tabmf.px"
UI="https://skogsstatistik.slu.se/pxweb/sv/OffStat_medelfel/OffStat_medelfel__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tabmf.px/"
MEANS="https://skogsstatistik.slu.se/api/v1/sv/OffStat/ProduktivSkogsmark/Tillvaxt/PS_Tillvaxt_alder_tab.px"
AGES=("0_20","21_40","41_60","61_80","81_100","101_120","121_plus","all")
GEOS=("norrbotten","vasterbotten","n_norrland")
PROTECTION=("excl","incl")
LIMIT=6*1024*1024

def norm(value):
    t=unicodedata.normalize("NFKD",str(value)).casefold()
    return "".join(x for x in t if not unicodedata.combining(x)).strip()

def request_json(url, payload=None):
    raw=None if payload is None else json.dumps(payload,ensure_ascii=False).encode("utf-8")
    headers={"User-Agent":"Lulea-statistik-official-NFI-increment-uncertainty-audit/1.0",
             "Accept":"application/json"}
    if raw is not None: headers["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=raw,headers=headers,method="POST" if raw else "GET")
    last=None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:
                body=r.read(LIMIT+1)
                if len(body)>LIMIT:raise ValueError("SLU response too large")
                out=json.loads(body)
                if not isinstance(out,dict):raise ValueError("Expected PxWeb JSON object")
                return out
        except (urllib.error.URLError,TimeoutError,ValueError) as e:
            last=e
            if attempt<3:time.sleep(3*(attempt+1))
    raise RuntimeError(f"Unable to read official SLU PxWeb: {type(last).__name__} {str(last)[:180]}")

def get_var(variables,kind,optional=False):
    def is_match(v):
        label=norm(v.get("text",""));code=norm(v.get("code",""))
        if kind=="year":
            return "medel" in label and ("ar" in label or "year" in label) or code in ("tid","ar")
        if kind=="county":return "lan" in label or code=="lan"
        if kind=="age":return "aldersklass" in label or "age class" in label
        if kind=="protected":return "skyddade" in label or "protected" in label
        if kind=="contents":return code=="contentscode" or "tabellinnehall" in label or "table contents" in label
        return False
    matches=[v for v in variables if is_match(v)]
    if not matches and optional:return None
    if len(matches)!=1:
        raise ValueError(f"Expected one official PxWeb {kind} variable, found {[v.get('code') for v in matches]}")
    v=matches[0]
    if not isinstance(v.get("values"),list) or not isinstance(v.get("valueTexts"),list) or len(v["values"])!=len(v["valueTexts"]):
        raise ValueError(f"PxWeb {kind} variable lacks parallel codes and labels")
    return v

def pairs(v):
    return list(zip(v["values"],v["valueTexts"]))

def county_codes(v):
    out={}
    for code,label in pairs(v):
        t=norm(label)
        if "norrbottens lan" in t: k="norrbotten"
        elif "vasterbottens lan" in t:k="vasterbotten"
        elif "norra norrland" in t or re.search(r"(^|\s)n\s+norrland(\s|$)",t):k="n_norrland"
        else:continue
        if k in out:raise ValueError("Duplicate geographic code "+k)
        out[k]=code
    if set(out)!=set(GEOS):raise ValueError(f"Missing county or North Norrland from official medelfel table: {out}")
    return out

def age_codes(v):
    out={}
    prefixes={"0":"0_20","21":"21_40","41":"41_60","61":"61_80",
              "81":"81_100","101":"101_120","121":"121_plus"}
    for code,label in pairs(v):
        t=norm(label)
        if "alla" in t or "all age" in t:k="all"
        else:
            m=re.match(r"^(0|21|41|61|81|101|121)\s*[-–]",t)
            if not m:continue
            k=prefixes[m.group(1)]
        if k in out:raise ValueError("Duplicate age code "+k)
        out[k]=code
    if set(out)!=set(AGES):raise ValueError(f"Missing age categories from official medelfel table: {out}")
    return out

def protection_codes(v):
    if v is None:return {"excl":None}
    out={}
    for code,label in pairs(v):
        t=norm(label)
        if "exkl" in t or "excl" in t:k="excl"
        elif "inkl" in t or "incl" in t:k="incl"
        else:continue
        if k in out:raise ValueError("Duplicate protection class "+k)
        out[k]=code
    if not out or not set(out).issubset(PROTECTION) or "excl" not in out:
        raise ValueError("Could not verify official protected-forest subgroup: "+str(out))
    return out

def relative_error_code(v):
    possible=[]
    for code,label in pairs(v):
        t=norm(label)
        if ("medelfel" in t or "standard error" in t) and ("relativ" in t or "relative" in t):
            possible.append((code,label))
    if len(possible)!=1:
        raise ValueError(f"Exact relative standard error content code not unique; choices: {pairs(v)}")
    code,label=possible[0]
    # A relative standard error is in percent, not absolute m3sk per hectare.
    if "%" not in str(label) and "procent" not in norm(label):
        raise ValueError(f"Relative SE unit not supported as percent: {label}")
    if not ("tillvaxt" in norm(label) or "increment" in norm(label)):
        raise ValueError(f"Relative SE target not proven to be increment per hectare: {label}")
    return code,label

def year_codes(v,accepted):
    out={}
    for code,label in pairs(v):
        m=re.match(r"^\s*(\d{4})",str(label))
        if m and int(m.group(1)) in accepted:
            year=int(m.group(1))
            if year in out:raise ValueError("Repeated mean year")
            out[year]=code
    if not {2018,2019,2020}.issubset(out):
        raise ValueError("SLU age-class medelfel table lacks 2018, 2019, 2020")
    return out

def parse_number(raw):
    if raw is None:return None
    txt=str(raw).strip().replace("\u00a0","").replace(" ","")
    if txt in ("","..",".","...","-","N/A","null"):return None
    try:v=float(txt.replace(",","."))
    except (ValueError,TypeError):return None
    if not math.isfinite(v):return None
    if v<0:raise ValueError("Relative SE must not be negative")
    return v

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--prior319",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    opt=parser.parse_args()
    prior=json.loads(opt.prior319.read_text(encoding="utf-8"))
    if prior["status"]!="VERIFIED_LIVE_SLU_PXWEB_NORRBOTTEN_COUNTY_AGE_VOLUME_INCREMENT_VS_PR318_BIOMASS_319_NOT_GROWTH":
        raise ValueError("Require successful original PR319 official source")
    if prior["analysis_population_source_PR318"]!=1286044 or prior["analysis_crs"]!="EPSG:3006":
        raise ValueError("Changed original 2015-SGD2 cohort")
    if prior["source"]["api"]!=MEANS or prior["source"]["unit"]!="m3sk/ha/year":
        raise ValueError("Unexpected official source of matching means")
    means={(int(r["average_growth_year"]),r["geography"],r["protection"],r["age_class"]):r["mean_increment_m3sk_ha_year"]
          for r in prior["all_age_specific_pxweb_values"]}
    if len(means)!=len(prior["all_age_specific_pxweb_values"]) or len(means)<500:
        raise ValueError("PR319 mean source has missing or repeated keys")
    source_years=set(prior["source"]["years_available_from_2003_to_latest"])
    meta=request_json(API)
    variables=meta.get("variables")
    if not isinstance(variables,list):
        raise ValueError("Official error-table metadata does not contain table variables")
    v={k:get_var(variables,k,optional=(k=="protected")) for k in ("year","county","age","protected","contents")}
    protected=protection_codes(v["protected"])
    if v["protected"] is None and not ("utanför" in norm(meta.get("title","")) or "outside" in norm(meta.get("title",""))):
        raise ValueError("Cannot infer protection grouping from missing dimension")
    regions=county_codes(v["county"])
    ages=age_codes(v["age"])
    selected_years=year_codes(v["year"],source_years)
    content_code,content_label=relative_error_code(v["contents"])
    subset={k:([content_code] if k=="contents" else
                [selected_years[y] for y in sorted(selected_years)] if k=="year" else
                list(regions.values()) if k=="county" else
                list(protected.values()) if k=="protected" else
                list(ages.values())) for k in v if v[k] is not None}
    kinds=["contents","year","county"]+(["protected"] if v["protected"] is not None else [])+["age"]
    query={"query":[{"code":v[k]["code"],"selection":{"filter":"item","values":subset[k]}} for k in kinds],
           "response":{"format":"json"}}
    payload=request_json(API,query)
    data=payload.get("data");columns=payload.get("columns")
    if not isinstance(data,list) or not isinstance(columns,list) or not data:
        raise ValueError("Official relative standard-error response missing data or dimensions")
    dims={k:v[k]["code"] for k in kinds if k!="contents"}
    column_codes=[item.get("code") for item in columns]
    row_columns=[c for c in column_codes if c in set(dims.values())]
    if len(row_columns)!=len(dims) or len(set(row_columns))!=len(row_columns):
        raise ValueError(f"Unexpected returned dimension columns: {column_codes}")
    # As in PR319, classic PxWeb JSON columns includes an extra MEASURE
    # column '0' that is not part of row-key indices.
    inverse={
        "year":{code:year for year,code in selected_years.items()},
        "county":{code:label for label,code in regions.items()},
        "protected":{code:label for label,code in protected.items() if code is not None},
        "age":{code:label for label,code in ages.items()},
    }
    extracted={}
    for item in data:
        keys=item.get("key");values=item.get("values")
        if not isinstance(keys,list) or len(keys)!=len(row_columns) or not isinstance(values,list) or len(values)!=1:
            raise ValueError("Unexpected SLU PxWeb row dimensionality")
        d=dict(zip(row_columns,keys))
        try:
            yr=inverse["year"][d[dims["year"]]]
            geo=inverse["county"][d[dims["county"]]]
            age=inverse["age"][d[dims["age"]]]
            grp=inverse["protected"][d[dims["protected"]]] if "protected" in dims else "excl"
        except KeyError as exc:
            raise ValueError("Official API returned unsupported dimension code") from exc
        key=(yr,geo,grp,age)
        if key in extracted:raise ValueError(f"Duplicate relative standard error key {key}")
        extracted[key]=parse_number(values[0])
    expected=len(selected_years)*len(regions)*len(protected)*len(ages)
    if len(extracted)!=expected:
        raise ValueError(f"Unexpected official standard error cardinality {len(extracted)} != {expected}")
    records=[]
    coverage=Counter()
    for key in sorted(means):
        yr,geo,grp,age=key
        mean=means[key]
        available=key in extracted
        rse=extracted.get(key)
        comparable=available and mean is not None and rse is not None and (float(mean)>0)
        if not available:
            status="not_published_in_relative_error_table"
        elif mean is None:
            status="mean_missing_or_suppressed"
        elif rse is None:
            status="relative_standard_error_missing_or_suppressed"
        elif mean<=0:
            status="mean_zero_or_negative_not_eligible_for_relative_error_conversion"
        else:
            status="paired"
        if comparable:
            # Official RSE is % of its own estimate; an approximate, MARGINAL
            # 95% normal-reference interval, not published CI and not a test.
            abs_se=float(mean)*rse/100
            lo=float(mean)-1.96*abs_se
            hi=float(mean)+1.96*abs_se
            coverage[(yr,geo,grp,"paired")]+=1
            if rse>=20:coverage[(yr,geo,grp,"rse20plus")]+=1
            if rse>=30:coverage[(yr,geo,grp,"rse30plus")]+=1
        else:
            abs_se=lo=hi=None
            coverage[(yr,geo,grp,status)]+=1
        records.append({
            "mean_year":yr,
            "growth_years":[yr-4,yr+4],
            "geography":geo,"protection":grp,"age_class":age,
            "mean_volume_increment_m3sk_ha_year":mean,
            "published_relative_standard_error_percent":rse,
            "approximate_absolute_standard_error_m3sk_ha_year":abs_se,
            "marginal_approx_95pct_normal_reference_lower_m3sk_ha_year":lo,
            "marginal_approx_95pct_normal_reference_upper_m3sk_ha_year":hi,
            "data_status":status,
            "marginal_normal_interval_is_official_confidence_interval":False,
            "norrbotten_vs_n_norrland_difference_statistically_tested":False
        })
    # Confirm Norrbotten and N Norrland both present with valid recent data;
    # neither is statistically independent of the other (nested samples).
    recent=[r for r in records if r["mean_year"]==max(selected_years)
             and r["protection"]=="excl"]
    county=[r for r in recent if r["geography"]=="norrbotten"]
    region=[r for r in recent if r["geography"]=="n_norrland"]
    if len(county)!=8 or len(region)!=8:
        raise ValueError("Missing complete recent county and regional RSE rows")
    if sum(r["data_status"]=="paired" for r in county)<6:
        raise ValueError("Fewer than six county age-class mean/SE pairs")
    if sum(r["data_status"]=="paired" for r in region)<6:
        raise ValueError("Fewer than six northern region age-class mean/SE pairs")
    selected=[
        r for r in records
        if r["mean_year"] in (2018,2019,max(selected_years))
          and r["protection"]=="excl"
          and r["geography"] in ("norrbotten","n_norrland")
    ]
    n_missing_source=sum(r["data_status"]!="paired" for r in records)
    output={
      "status":"VERIFIED_LIVE_SLU_PXWEB_AGE_INCREMENT_RELATIVE_STANDARD_ERRORS_MATCHED_TO_PR319_320_NOT_SIGNIFICANCE_TEST",
      "source_mean_workflow_run":49266205906,
      "source_mean_table":MEANS,
      "source_relative_standard_error":{
         "api":API,"ui":UI,"table_title":meta.get("title"),
         "relative_error_unit":"percent_of_estimate",
         "relative_error_content_label_from_live_metadata":content_label,
         "source_metadata_variable_codes":{k:v[k]["code"] if v[k] is not None else None for k in kinds},
         "source_geography_value_codes":regions,
         "source_protection_value_codes":protected,
         "source_age_value_codes":ages,
         "published_years_requested":sorted(selected_years),
         "first_year":min(selected_years),"latest_year":max(selected_years),
         "retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
         "official_table_is_relative_se_not_absolute_m3sk":True,
         "publication_periods_are_overlapping_nine_year_means":True
      },
      "same_source_key_2018_2019_2020_verified":{y:y in selected_years for y in (2018,2019,2020)},
      "original_locked_biomass_grid_cells":1286044,
      "original_locked_analysis_crs":"EPSG:3006",
      "matching_mean_and_rse_by_same_year_county_protection_age":records,
      "recent_comparable_county_region_profiles":selected,
      "quality_counts":{"mean_values_total":len(means),"rse_source_values_total":len(extracted),
          "paired_mean_and_rse_count":sum(r["data_status"]=="paired" for r in records),
          "not_paired_count":n_missing_source,
          "pairs_latest_year_norrbotten_excl":sum(r["data_status"]=="paired" for r in county),
          "pairs_latest_year_n_norrland_excl":sum(r["data_status"]=="paired" for r in region)},
      "difference_of_county_vs_northern_region_is_correlated_nested_samples":True,
      "independent_sample_difference_test_appropriate":False,
      "formal_significance_or_difference_CI_calculated":False,
      "overlapping_time_periods_differences_tested":False,
      "sample_uncertainty_is_not_same_as_model_product_bias_uncertainty":True,
      "relative_SE_from_same_indicator_and_source_vintage":True,
      "unavailable_SLU_values_never_replaced_or_imputed":True,
      "same_cell_biomass_product_delta_is_observed_growth":False,
      "volume_increment_m3sk_converted_to_tTS":False,
      "physical_historical_growth_V4_authorized":False,
      "V2_V3_changed":False,
      "decision":"Use published RSE as uncertainty gate for absolute regional/county mean annual volume increment values, not for unpaired significance claims across nested counties or nine-year windows. Do not equate any volume-reference uncertainty with uncertainty of historical biomass in Lulea."
    }
    if output["quality_counts"]["paired_mean_and_rse_count"]<100:
        raise ValueError("Too few valid SLU mean and RSE pairs for a real quality audit")
    opt.output.parent.mkdir(exist_ok=True,parents=True)
    opt.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    print("PR320_SOURCE_METADATA",json.dumps({
       "title":meta.get("title"),"years":sorted(selected_years),"protection":protected,
       "contents":content_label,"join":output["quality_counts"]},ensure_ascii=False))
    for row in selected:
        print("PR320_RECENT_RELATIVE_SE",json.dumps({
           "year":row["mean_year"],"geo":row["geography"],"age":row["age_class"],
           "value":row["mean_volume_increment_m3sk_ha_year"],
           "rse_percent":row["published_relative_standard_error_percent"],
           "status":row["data_status"]},ensure_ascii=False))
    print("PASS_REAL_SLU_COUNTY_AGE_GROWTH_RELATIVE_MEDelfel_MATCHED_NO_SIGNIFICANCE_320")

if __name__=="__main__":
    main()
