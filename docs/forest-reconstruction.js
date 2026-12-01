/* Public display of verified model aggregates and distinctly marked illustrative backcasts. */
(() => {
"use strict";
const $=id=>document.getElementById(id);
const fmt=(x,n=1)=>Number(x).toLocaleString("sv-SE",{minimumFractionDigits:n,maximumFractionDigits:n});
const mass=x=>fmt(x/1e6,2)+" mn ton TS";
let chart=null;
fetch("data/bonitet_bakatrakning_scenarier.json",{cache:"no-store"})
.then(r=>{if(!r.ok)throw Error("publicerad scenariodata saknas");return r.json();})
.then(data=>{
 if(data.status!=="ILLUSTRATIVE_NOT_FIELD_CALIBRATED"||
    !data.cohorts?.age_ge20||data.crs!=="EPSG:3006")
     throw Error("felaktig metodmärkning eller CRS");
 const core=data.cohorts.age_ge20;
 $("recon-area").textContent=fmt(core.area_ha,0)+" ha";
 $("recon-2010").textContent=mass(core.modeled_mass_tTS["2010"]);
 $("recon-2018").textContent=mass(core.modeled_mass_tTS["2018"]);
 const selector=$("recon-scenario");
 const render=()=>{
  const scen=selector.value;
  const s=core.scenario_backcast[scen];
  if(!s)return;
  const v15=s["2010_backcast_from_2015_tTS"]/1e6;
  const v18=s["2010_backcast_from_2018_tTS"]/1e6;
  const v10=core.modeled_mass_tTS["2010"]/1e6;
  $("recon-scenario-status").textContent="Observera: "+({low:"låg",central:"bas",high:"hög"}[scen])+
    " är ett antaget scenario. Nivåerna nedan är inte fältkalibrerade 2010-värden.";
  $("recon-scenario-table").innerHTML=
  '<table class="recon-table"><caption class="recon-sr-only">Bakåträknad biomassamängd i milj ton TS</caption>'+
  '<thead><tr><th>Jämförelse</th><th>Miljoner ton TS</th></tr></thead><tbody>'+
  [["2010 enligt originalmodell",v10],["2010 räknat bakåt från 2015",v15],
  ["2010 räknat bakåt från 2018",v18]].map(([l,v])=>
  "<tr><td>"+l+"</td><td>"+fmt(v,2)+"</td></tr>").join("")+'</tbody></table>';
  if(typeof Chart==="undefined")return;
  if(chart)chart.destroy();
  chart=new Chart($("recon-scenario-chart"),{type:"bar",
   data:{labels:["Original 2010","Från 2015","Från 2018"],
     datasets:[{label:"Miljoner ton TS",data:[v10,v15,v18],
       backgroundColor:["#455b58","#3d8b73","#bd9057"],borderRadius:6}]},
   options:{responsive:true,maintainAspectRatio:false,
     plugins:{legend:{display:false},tooltip:{callbacks:{
       label:ctx=>fmt(ctx.parsed.y,2)+" miljoner ton TS"}}},
     scales:{y:{beginAtZero:true,title:{display:true,text:"Miljoner ton torrsubstans"}}}}});
 };
 selector.addEventListener("change",render);
 render();
})
.catch(e=>{
 $("recon-area").textContent="Ej tillgängligt";
 $("recon-2010").textContent="Ej tillgängligt";
 $("recon-2018").textContent="Ej tillgängligt";
 $("recon-scenario-status").textContent="Scenarier kunde inte visas: "+e.message;
});
})();
// Source-verified real SKS harvested areas; only display if a real, validated
// aggregate file was published. Never silently substitute scenario or zeroes.
(async()=>{
 const status=document.getElementById("recon-real-harvest-status");
 const summary=document.getElementById("recon-real-harvest-summary");
 const table=document.getElementById("recon-real-harvest-table");
 if(!status||!summary||!table)return;
 try{
  const response=await fetch("data/utford_avverkning_lulea_2003_2018.json",{cache:"no-store"});
  if(!response.ok)throw Error("Källverifierad sammanställning är ännu inte publicerad.");
  const d=await response.json();
  if(d.status!=="SOURCE_VERIFIED_REGISTERED_HARVEST_NOT_ALL_ACTUAL_HARVEST"||
     d.area_calculation_crs!=="EPSG:3006"||!Array.isArray(d.annual)||d.annual.length!==16||
     !(d.total_distinct_covered_area_ha>0)||!d.annual.every((x,i)=>x.year===2003+i&&x.union_area_ha>=0))
    throw Error("Källdata kunde inte kvalitetskontrolleras.");
  const n=(v,dig=0)=>Number(v).toLocaleString("sv-SE",{maximumFractionDigits:dig});
  const total=d.annual.reduce((s,x)=>s+x.recorded_polygons,0);
  status.textContent="Källa: Skogsstyrelsen, utförda avverkningar. Bearbetade geografiska uppgifter, inte officiell totalstatistik.";
  summary.innerHTML=
   '<div class="recon-metric"><span>Registrerade polygoner 2003–2018</span><strong>'+n(total)+'</strong></div>'+
   '<div class="recon-metric"><span>Unik registrerad yta</span><strong>'+n(d.total_distinct_covered_area_ha,1)+' ha</strong></div>'+
   '<div class="recon-metric"><span>Polygoner utan användbart datum</span><strong>'+n(d.intersecting_undated_polygons)+'</strong></div>';
  summary.hidden=false;
  const chartWrap=document.getElementById("recon-real-harvest-chart-wrap");
  const chartCanvas=document.getElementById("recon-real-harvest-chart");
  if(chartWrap&&chartCanvas&&typeof Chart!=="undefined"){
    chartWrap.hidden=false;
    new Chart(chartCanvas,{type:"bar",
      data:{labels:d.annual.map(x=>String(x.year)),datasets:[{
        label:"Registrerad avverkningsareal (ha)",
        data:d.annual.map(x=>x.union_area_ha),backgroundColor:"#397969",borderRadius:3
      }]},
      options:{responsive:true,maintainAspectRatio:false,
        plugins:{legend:{display:false},tooltip:{callbacks:{
          label:ctx=>n(ctx.parsed.y,1)+" ha registrerad avverkningsareal"
        }}},
        scales:{y:{beginAtZero:true,title:{display:true,text:"Hektar (ha)"}},
          x:{title:{display:true,text:"Avverkningsår enligt Skogsstyrelsen"}}}}});
  }
  table.innerHTML='<table class="recon-table"><caption>Årliga registrerade avverkningar i Luleå, 2003–2018</caption>'+
   '<thead><tr><th>År</th><th>Antal polygoner</th><th>Registrerad yta (ha)</th></tr></thead><tbody>'+
    d.annual.map(x=>'<tr><td>'+x.year+'</td><td>'+n(x.recorded_polygons)+'</td><td>'+n(x.union_area_ha,1)+'</td></tr>').join('')+
    '</tbody></table>';
 }catch(error){status.textContent=error.message+" Vi visar inga uppskattade ersättningsvärden."}
})();

// Real 25-metre SKS rasterized coverage; no fabricated data or per-cell
// observed biomass. Source-verified JSON is published only on successful main run.
(async()=>{
 const $=id=>document.getElementById(id);
 const status=$("recon-cell-harvest-status"),summary=$("recon-cell-harvest-summary");
 const table=$("recon-cell-harvest-table"),year=$("recon-target-year"),anchor=$("recon-anchor-year");
 if(!status||!summary||!table||!year||!anchor)return;
 const fmt=v=>Number(v).toLocaleString("sv-SE",{maximumFractionDigits:0});
 try{
   const response=await fetch("data/avverkning_rutnatsanalys_2003_2018.json",{cache:"no-store"});
   if(!response.ok)throw Error("Den cellbaserade analysen har ännu inte publicerats.");
   const d=await response.json();
   if(d.status!=="REGISTERED_HARVEST_EVENT_TIMELINE_NOT_GROUND_TRUTH"||
       d.crs!=="EPSG:3006"||d.cell_size_m!==25||
       !Array.isArray(d.backcast_route_screening)||d.backcast_route_screening.length!==27||
       !(d.inside_boundary_cells>0))
     throw Error("Den cellbaserade analysen klarade inte källkontrollen.");
   status.textContent="Verifierad analys av registrerade avverkningspolygoner, 25-metersceller i EPSG:3006.";
   summary.innerHTML='<div class="recon-metric"><span>Rutor inom kommungränsen</span><strong>'+fmt(d.inside_boundary_cells)+'</strong></div>'+
     '<div class="recon-metric"><span>Rutor med registrerad avverkning 2003–2018</span><strong>'+fmt(d.cells_with_recorded_harvest)+'</strong></div>'+
     '<div class="recon-metric"><span>Rutor med flera avverkningsår</span><strong>'+fmt(d.cells_in_more_than_one_recorded_year)+'</strong></div>';
   summary.hidden=false;
   for(let y=2003;y<2018;y++){
     const opt=document.createElement("option");opt.value=String(y);opt.textContent=String(y);
     year.appendChild(opt);
   }
   year.value="2010";
   const render=()=>{
      const a=Number(anchor.value),target=Number(year.value);
      for(const opt of year.options)opt.disabled=Number(opt.value)>=a;
      if(target>=a){year.value=String(a-1);}
      const r=d.backcast_route_screening.find(x=>x.anchor_year===a&&x.target_year===Number(year.value));
      if(!r){table.textContent="Ingen verifierad klassning för detta årspar.";return}
      const count=d.inside_boundary_cells;
      const rows=[
       ["Inga registrerade händelser och inga odaterade polygoner",r.no_recorded_event_and_no_undated_cells],
       ["Registrerad avverkning mellan mål- och referensår",r.dated_harvest_between_target_and_anchor_cells],
       ["Polygon med okänt avverkningsdatum",r.undated_polygon_cells]
      ];
      table.innerHTML='<table class="recon-table"><caption>Rutnätsklasser för '+r.target_year+' till '+a+'</caption>'+
       '<thead><tr><th>Typ av ruta</th><th>Antal 25-metersrutor</th><th>Andel (%)</th></tr></thead><tbody>'+
        rows.map(([l,n])=>'<tr><td>'+l+'</td><td>'+fmt(n)+'</td><td>'+
           (100*n/count).toLocaleString("sv-SE",{maximumFractionDigits:1})+'</td></tr>').join('')+
        '</tbody></table>';
   };
   anchor.addEventListener("change",render);year.addEventListener("change",render);render();
 }catch(e){status.textContent=e.message+" Underlag från syntetiska tester visas inte som faktiska rutor."}
})();

// Source-verifiable REAL Skogsstyrelsen Omdrev2 scan metadata, not SLU forest
// mapping dates or a verified original SGD2 ImageServer band8 export.
(async()=>{
 const $=id=>document.getElementById(id);
 const status=$("recon-sgd2-dates-status"),summary=$("recon-sgd2-dates-summary"),
       chartWrap=$("recon-sgd2-scan-coverage-chart"),canvas=$("recon-sgd2-scan-chart");
 if(!status||!summary)return;
 const fmt=n=>Number(n).toLocaleString("sv-SE",{maximumFractionDigits:0});
 try{
   const res=await fetch("data/sgd2_omdrev2_skanningsdatum_2018_qa.json",{cache:"no-store"});
   if(!res.ok)throw Error("Verifierade skanningsdatum är ännu inte publicerade.");
   const d=await res.json();
   if(d.status!=="REAL_SKS_SGD2_OMDREV2_VECTOR_DATES_COVERAGE_NOT_MODEL_ANCHOR"||
     d.source_crs!=="EPSG:3006"||d.target_crs!=="EPSG:3006"||
     d.grid_cell_size_m!==25||d.inside_boundary_25m_cells!==7926380||
     !(d.dated_25m_cells>0)||d.dated_25m_cells+
        d.overlap_ambiguous_25m_cells+d.undated_or_uncovered_25m_cells!==d.inside_boundary_25m_cells)
     throw Error("Skanningsdatumen klarade inte källkontrollen.");
   const percent=100*d.dated_25m_cells/d.inside_boundary_25m_cells;
   status.textContent="Källa: Skogsstyrelsens faktiska metadataindex, Omdrev 2; 25-metersanalys i EPSG:3006.";
   summary.innerHTML=
     '<div class="recon-metric"><span>Indexrutor med verifierat omdrev 2</span><strong>'+fmt(d.dated_omdrev2_tiles_intersecting_lulea)+'</strong></div>'+
     '<div class="recon-metric"><span>Skanningsperiod</span><strong>'+d.earliest_scan_date+' – '+d.latest_scan_date+'</strong></div>'+
     '<div class="recon-metric"><span>Analyserade rutor med skanningsdatum</span><strong>'+fmt(d.dated_25m_cells)+'</strong><span>'+percent.toLocaleString("sv-SE",{maximumFractionDigits:1})+' % av kommunrutorna</span></div>'+
     '<div class="recon-metric"><span>Rutor utan daterat omdrev 2-underlag</span><strong>'+fmt(d.undated_or_uncovered_25m_cells)+'</strong></div>'+
     '<div class="recon-metric"><span>Rutor med överlappande indexdatum</span><strong>'+fmt(d.overlap_ambiguous_25m_cells)+'</strong></div>';
   summary.hidden=false;
   if(chartWrap&&canvas&&typeof Chart!=="undefined"){
      chartWrap.hidden=false;
      new Chart(canvas,{type:"bar",
        data:{labels:["Med omdrev 2-datum","Utan datum","Överlappande datum"],
          datasets:[{label:"Antal 25-metersrutor",
           data:[d.dated_25m_cells,d.undated_or_uncovered_25m_cells,d.overlap_ambiguous_25m_cells],
           backgroundColor:["#286b55","#8b9895","#d9a153"],borderRadius:3}]},
        options:{responsive:true,maintainAspectRatio:false,
          plugins:{legend:{display:false},tooltip:{callbacks:{
            label:context=>fmt(context.parsed.y)+" rutor"
          }}},scales:{y:{beginAtZero:true,title:{display:true,text:"Antal 25-metersrutor"}}}}});
   }
 }catch(e){status.textContent=e.message+" Inga antagna skanningsdatum visas."}
})();
