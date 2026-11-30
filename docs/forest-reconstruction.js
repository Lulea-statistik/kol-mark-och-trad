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
