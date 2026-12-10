(()=>{'use strict';
const status=document.getElementById('newAnchorStatus');
const rmseCanvas=document.getElementById('newAnchorRMSE');
const scenarioCanvas=document.getElementById('newAnchorScenarios');
const selector=document.getElementById('newAnchorScenarioSelect');
if(!status||!rmseCanvas||!scenarioCanvas||!selector)return;
if(!window.Chart){status.textContent='Diagramfunktionen kunde inte laddas.';return;}
const sv=(n,d=2)=>Number.isFinite(n)?Number(n).toLocaleString('sv-SE',{maximumFractionDigits:d,minimumFractionDigits:d}):'–';
const sourceRMSE={
  SLU2015:{cells:934876,values:[16.3721,16.3892,16.0965]},
  SGD2:{cells:935200,values:[23.0153,6.9544,6.8435]}
};
const colors={SLU2015:'#2876aa',SGD2:'#be7430'};
const mlabels=['M1: höjd','M2: höjd + diameter','M3: höjd + diameter + ålder 2010 + SIS'];
new Chart(rmseCanvas,{type:'bar',data:{labels:mlabels,datasets:Object.entries(sourceRMSE).map(([name,v])=>({
 label:name+' ('+sv(v.cells,0)+' celler)',data:v.values,backgroundColor:colors[name]}))},
 options:{responsive:true,maintainAspectRatio:false,plugins:{tooltip:{callbacks:{
 label:c=>c.dataset.label+': '+sv(c.parsed.y,3)+' RMSE'}}},
 scales:{y:{beginAtZero:true,title:{display:true,text:'Blockvaliderad RMSE, råproduktvärde'}}}}});
fetch('data/biomass_full_forest_locked_anchor_backcast_275.json',{cache:'no-store'}).then(async r=>{
 if(!r.ok)throw Error('Källdata #275 kan inte hämtas ('+r.status+').');
 const d=await r.json();
 if(d.status!=='REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH'||
    d.locked_2003_2018_no_registered_harvest_cells!==1286044||
    d['2015_and_2018_biomass_product_components_harmonized']!==false)
   throw Error('Källdata matchar inte den granskade källversionen.');
 const chart=new Chart(scenarioCanvas,{type:'line',data:{labels:[],datasets:[]},options:{
  responsive:true,maintainAspectRatio:false,spanGaps:false,
  plugins:{tooltip:{callbacks:{label:c=>c.dataset.label+': '+sv(c.parsed.y,2)+' råvärde/cell (antagandescenario)'}}},
  scales:{y:{title:{display:true,text:'Råproduktvärde per cell (ej harmoniserad biomassa)'}},
          x:{title:{display:true,text:'Scenarioår'}}}}});
 function draw(){
  const scenario=selector.value;
  const years=Array.from(new Set(d.annual.map(x=>x.year))).sort((a,b)=>a-b);
  chart.data.labels=years;
  chart.data.datasets=[2015,2018].map(anchor=>{
   const rows=new Map(d.annual.filter(x=>x.anchor===anchor).map(x=>[x.year,x]));
   return {label:anchor===2015?'SLU2015-ankare':'SGD2-ankare (produktår 2018)',
    data:years.map(year=>{
      const row=rows.get(year);
      if(!row||!row.scenarios[scenario])return null;
      const v=row.scenarios[scenario];
      return (v.lower_raw_product_mean+v.upper_raw_product_mean)/2;
    }),borderColor:colors[anchor===2015?'SLU2015':'SGD2'],backgroundColor:colors[anchor===2015?'SLU2015':'SGD2'],
    pointRadius:2,spanGaps:false,tension:0};
  });
  chart.update();
 }
 selector.addEventListener('change',draw);
 draw();
 status.textContent='Diagrammen visar verifierade källbaserade resultat från #275 och körning #288. Antagandescenarierna är inte fysisk historisk biomassa.';
}).catch(err=>{status.textContent='Scenariodiagrammet kan inte visas: '+err.message;selector.disabled=true;});
})();