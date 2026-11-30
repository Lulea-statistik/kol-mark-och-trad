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