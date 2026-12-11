(()=>{'use strict';
const byId=id=>document.getElementById(id);
const status=byId('harvest292Status'),plot=byId('harvest292Stock'),cutPlot=byId('harvest292Cut');
const scen=byId('harvest292Scenario'),table=byId('harvest292Rows');
if(!status||!plot||!cutPlot||!scen||!table)return;
const nf=(v,d=0)=>Number.isFinite(v)?Number(v).toLocaleString('sv-SE',{maximumFractionDigits:d,minimumFractionDigits:d}):'–';
const cellHa=.0625;
const colors={'2015':'#2876aa','2018':'#be7430'};
const read=async file=>{const r=await fetch('data/'+file,{cache:'no-store'});if(!r.ok)throw Error('Källfil saknas: '+file+' (HTTP '+r.status+')');return r.json();};
Promise.all([
 read('biomass_full_city_historic_sensitivity_274.json'),
 read('biomass_full_forest_numeric_anchor_stock_271.json'),
 read('biomass_full_forest_historical_harvest_270.json')
]).then(([history,stock,harvest])=>{
 if(!window.Chart)throw Error('Chart.js saknas.');
 if(history.status!=='REAL_FULL_CITY_2015_2018_SOURCE_ANCHORED_NUMERIC_SENSITIVITY_274_NOT_CALIBRATED_GROWTH'||
    stock.status!=='REAL_FULL_CITY_2015_2018_NUMERIC_ANCHOR_STOCK_BY_HARVEST_271_NOT_HISTORICAL_GROWTH'||
    harvest.status!=='REAL_FULL_CITY_2015_2018_HISTORICAL_HARVEST_BACKCAST_STRATA_270_NOT_BIOMASS'||
    [history,stock,harvest].some(x=>x.analysis_crs!=='EPSG:3006'||x.cell_size_m!==25)||
    stock.full_strict_NMD2018_forest_cells!==1425058 ||
    history.source_biomass_product_2015_2018_components_harmonized!==false)
    throw Error('Ej verifierad källversion, CRS, skogspopulation eller metodstatus.');
 const rows=new Map(stock.annual.map(x=>[x.anchor+'-'+x.target_year,x]));
 const events=new Map(harvest.annual.map(x=>[x.anchor+'-'+x.target_year,x]));
 const years=Array.from(new Set(history.annual.map(x=>x.target_year))).sort((a,b)=>a-b);
 const anchors=[2015,2018];
 if(years[0]!==2003||years.at(-1)!==2018)throw Error('Oväntade analysår.');
 for(const h of history.annual){
   const key=h.anchor+'-'+h.target_year, r=rows.get(key),ev=events.get(key);
   if(!r||!ev||r.no_registered_intervening_cut!==h.only_registered_event_clear_anchor_cells ||
      r.registered_cut_between!==h.recorded_cut_cells_excluded ||
      ev.registered_cut_between!==r.registered_cut_between ||
      ev.undated_unknown!==r.undated_unknown ||
      r.anchor_valid!==h.only_registered_event_clear_anchor_cells+h.recorded_cut_cells_excluded+h.undated_harvest_polygon_cells_excluded)
      throw Error('Oförenlig cellpopulation: '+key);
 }
 // Since source units are not mutually harmonized, each panel refers to its own model product.
 const mainOptions={
   responsive:true,maintainAspectRatio:false,spanGaps:false,
   interaction:{mode:'index',intersect:false},
   plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
     label:c=>c.dataset.label+': '+nf(c.parsed.y,3)+' miljoner ton TS (villkorad källdefinition)'
   }}},
   scales:{
     x:{title:{display:true,text:'År'}},
     y:{beginAtZero:false,title:{display:true,text:'Miljoner ton TS, preliminär omräkning från källraster'}}
   }
 };
 const cutOptions={
   responsive:true,maintainAspectRatio:false,spanGaps:false,
   plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
     label:c=>c.dataset.label+': '+nf(c.parsed.y,1)+' ha'
   }}},
   scales:{
     x:{title:{display:true,text:'Målår'}},
     y:{beginAtZero:true,title:{display:true,text:'ha med registrerad senare avverkning'}}
   }
 };
 const main=new Chart(plot,{type:'line',data:{labels:years,datasets:[]},options:mainOptions});
 const cuts=new Chart(cutPlot,{type:'line',data:{labels:years,datasets:[]},options:cutOptions});
 function rebuild(){
   const scenario=scen.value;
   main.data.datasets=[];cuts.data.datasets=[];table.replaceChildren();
   for(const anchor of anchors){
     const key=String(anchor), samples=new Map(history.annual.filter(r=>r.anchor===anchor).map(r=>[r.target_year,r]));
     const amounts=years.map(year=>{
       const item=samples.get(year);if(!item)return null;
       const s=item.scenarios[scenario];
       return s?cellHa*(s.model_raw_source_density_sum_lower+s.model_raw_source_density_sum_upper)/2/1e6:null;
     });
     const totals=years.map(year=>{
       if(year!==anchor)return null;
       const a=rows.get(anchor+'-'+year);
       // Original anchor valid cells partition into event clear, future cuts and undated.
       // This is a separate observed source-product anchor, not historical reconstructed biomass.
       return cellHa*(a.raw_anchor_density_sum_no_registered_intervening_cut+
        a.raw_anchor_density_sum_registered_cut_between+a.raw_anchor_density_sum_undated_unknown)/1e6;
     });
     const label=anchor===2015?'SLU2015':'SGD2 (2018)';
     main.data.datasets.push({label:label+' – scenario för celler utan senare registrerad avverkning',
       data:amounts,borderColor:colors[key],backgroundColor:colors[key],
       pointRadius:2,pointHoverRadius:6,tension:0,borderWidth:3});
     main.data.datasets.push({label:label+' – källproduktens biomassa vid ankaråret',
       data:totals,borderColor:colors[key],backgroundColor:colors[key],
       showLine:false,pointRadius:8,pointStyle:'rectRot'});
     cuts.data.datasets.push({label:label+' – senare registrerad avverkning',
       borderColor:colors[key],backgroundColor:colors[key],borderWidth:2,
       data:years.map(year=>{const e=events.get(anchor+'-'+year);return e?e.registered_cut_between*cellHa:null}),
       pointRadius:2,tension:0});
     for(const year of [2003,2010,2015,2018]){
       const h=samples.get(year);if(!h)continue;
       const e=events.get(anchor+'-'+year),a=rows.get(anchor+'-'+year);
       const scenRow=h.scenarios[scenario];
       const estimated=cellHa*(scenRow.model_raw_source_density_sum_lower+scenRow.model_raw_source_density_sum_upper)/2;
       const observed=year===anchor?cellHa*(a.raw_anchor_density_sum_no_registered_intervening_cut+
         a.raw_anchor_density_sum_registered_cut_between+a.raw_anchor_density_sum_undated_unknown):null;
       const tr=document.createElement('tr');
       for(const v of [label,String(year),nf(estimated,0),nf(e.registered_cut_between*cellHa,1),
          nf(h.only_registered_event_clear_anchor_cells*cellHa,1),
          observed===null?'Ej skattad':nf(observed,0)]){
         const td=document.createElement('td');td.textContent=v;tr.appendChild(td);
       }
       table.appendChild(tr);
     }
   }
   main.update();cuts.update();
   status.textContent='Verifierad källavstämning: '+nf(stock.full_strict_NMD2018_forest_cells,0)+
      ' skogsceller i NMD2018-referensen. Historiska totaler är EJ beräknade för avverkade bestånd.';
 }
 scen.addEventListener('change',rebuild);rebuild();
}).catch(e=>{status.textContent='Ingen godkänd total-/avverkningsöversikt kan visas: '+e.message;
 scen.disabled=true;});
})();