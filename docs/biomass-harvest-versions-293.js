(()=>{'use strict';
const el=id=>document.getElementById(id);
const canvas=el('harvest293Chart'),status=el('harvest293Status');
const anchorSelect=el('harvest293Anchor'),scenarioSelect=el('harvest293Scenario'),ageSelect=el('harvest294Age'),tbody=el('harvest293Table');
if(!canvas||!status||!anchorSelect||!scenarioSelect||!ageSelect||!tbody)return;
const nf=(value,n=2)=>Number.isFinite(value)?Number(value).toLocaleString('sv-SE',{maximumFractionDigits:n,minimumFractionDigits:n}):'–';
const load=async path=>{
 const r=await fetch('data/'+path,{cache:'no-store'});
 if(!r.ok)throw Error('Källfilen kunde inte hämtas ('+r.status+'): '+path);
 return r.json();
};
Promise.all([
 load('biomass_full_city_historic_sensitivity_274.json'),
 load('biomass_full_forest_numeric_anchor_stock_271.json')
]).then(([history,stock])=>{
 if(!window.Chart)throw Error('Chart.js saknas');
 if(history.status!=='REAL_FULL_CITY_2015_2018_SOURCE_ANCHORED_NUMERIC_SENSITIVITY_274_NOT_CALIBRATED_GROWTH'||
    stock.status!=='REAL_FULL_CITY_2015_2018_NUMERIC_ANCHOR_STOCK_BY_HARVEST_271_NOT_HISTORICAL_GROWTH'||
    history.analysis_crs!=='EPSG:3006'||stock.analysis_crs!=='EPSG:3006'||
    history.cell_size_m!==25||stock.cell_size_m!==25||
    history.source_biomass_product_2015_2018_components_harmonized!==false)
   throw Error('Källdata är inte jämförbara med granskad version.');
 const sourceRows=new Map(stock.annual.map(x=>[x.anchor+'-'+x.target_year,x]));
 const blockRows=new Map();
 for(const x of stock.geographic_20km_blocks){
   const key=x.anchor+'-'+x.target_year;
   if(!blockRows.has(key))blockRows.set(key,[]);
   blockRows.get(key).push(x);
 }
 const series=history.annual;
 const chart=new Chart(canvas,{
   type:'line',
   data:{labels:[],datasets:[]},
   options:{
     responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},
     plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
       label:ctx=>ctx.dataset.label+': '+nf(ctx.parsed.y,3)+' miljoner ton TS (illustrativt)'
     }}},
     scales:{
       x:{title:{display:true,text:'År'}},
       y:{beginAtZero:false,title:{display:true,text:'Miljoner ton TS (villkorad modellkänslighet)'}}
     }
   }
 });
 function estimates(anchor,year,scenario){
   const key=anchor+'-'+year;
   const h=series.find(x=>x.anchor===anchor&&x.target_year===year);
   const s=sourceRows.get(key),blocks=blockRows.get(key);
   if(!h||!s||!blocks)return null;
   const v=h.scenarios[scenario];
   if(!v||s.no_registered_intervening_cut!==h.only_registered_event_clear_anchor_cells||
      s.registered_cut_between!==h.recorded_cut_cells_excluded)
     throw Error('Oförenlig källpopulation för '+key);
   const totalUncut=(v.model_raw_source_density_sum_lower+v.model_raw_source_density_sum_upper)/2;
   const rawUncut=s.raw_anchor_density_sum_no_registered_intervening_cut;
   const cityDensity=totalUncut/s.no_registered_intervening_cut;
   const factor=totalUncut/rawUncut;
   const cut=s.registered_cut_between;
   const cutCity=cut*cityDensity;
   let cutBlocks=0;
   for(const block of blocks){
     const n=block.registered_cut_between;
     if(!n)continue;
     const controls=block.no_registered_intervening_cut;
     const local=controls>=1000&&block.raw_anchor_density_sum_no_registered_intervening_cut>0;
     const blockMean=local?block.raw_anchor_density_sum_no_registered_intervening_cut/controls:rawUncut/s.no_registered_intervening_cut;
     cutBlocks+=n*blockMean*factor;
   }
   // V3: last future registered harvest year in the anchor window is identified
   // by successive cumulative event-mask differences. For repeated events this
   // is not the first event; no multi-event regrowth model is implemented.
   let priorCut=0;
   const assumedAge=Number(ageSelect.value);
   for(const block of blocks){
     let remaining=block.registered_cut_between;
     const id=block.east_block+'-'+block.north_block;
     for(let harvestYear=year+1;harvestYear<=anchor;harvestYear++){
       const future=(blockRows.get(anchor+'-'+harvestYear)||[]).find(q=>
         q.east_block+'-'+q.north_block===id);
       if(!future)throw Error('Saknat 20 km-block '+id+' år '+harvestYear);
       const newCut=remaining-future.registered_cut_between;
       if(newCut<0)throw Error('Avverkningsmaskerna är inte monotona för '+id);
       remaining=future.registered_cut_between;
       if(!newCut)continue;
       const h=series.find(q=>q.anchor===anchor&&q.target_year===harvestYear);
       const sH=sourceRows.get(anchor+'-'+harvestYear);
       if(!h||!sH)throw Error('Saknat avverkningsår '+harvestYear);
       const futureBlocks=blockRows.get(anchor+'-'+harvestYear);
       const uncutBlock=futureBlocks.find(q=>q.east_block+'-'+q.north_block===id);
       const control=uncutBlock.no_registered_intervening_cut;
       const ctrlMean=control>=1000&&uncutBlock.raw_anchor_density_sum_no_registered_intervening_cut>0?
         uncutBlock.raw_anchor_density_sum_no_registered_intervening_cut/control:
         sH.raw_anchor_density_sum_no_registered_intervening_cut/sH.no_registered_intervening_cut;
       const hvals=h.scenarios[scenario];
       const refH=(hvals.model_raw_source_density_sum_lower+hvals.model_raw_source_density_sum_upper)/2;
       const scaleH=refH/sH.raw_anchor_density_sum_no_registered_intervening_cut;
       const relativeAge=Math.max(1,assumedAge-(harvestYear-year))/assumedAge;
       priorCut+=newCut*ctrlMean*scaleH*relativeAge;
     }
     if(remaining!==0)throw Error('Avverkningsdatum är inte fullständigt klassificerade för '+id);
   }
   const area=.0625;
   const v0=area*totalUncut/1e6;
   const v1=area*(totalUncut+cutCity)/1e6;
   const v2=area*(totalUncut+cutBlocks)/1e6;
   const v3=area*(totalUncut+priorCut)/1e6;
   const totalRevision=v1?Math.abs(v2-v1)/v1:0;
   const cutRevision=cutCity?Math.abs(cutBlocks-cutCity)/cutCity:0;
   return {year,cut,cutArea:cut*area,v0,v1,v2,v3,totalRevision,cutRevision};
 }
 function render(){
   const anchor=Number(anchorSelect.value),scen=scenarioSelect.value;
   const rows=Array.from({length:anchor-2003+1},(_,i)=>estimates(anchor,2003+i,scen));
   if(rows.some(x=>!x))throw Error('Saknade scenarioår');
   chart.data.labels=rows.map(x=>x.year);
   const colors=['#8b919a','#2e799d','#b77736','#6e5088'],values=['v0','v1','v2','v3'];
   chart.data.datasets=values.map((name,i)=>({
     label:['V0 – enbart ej senare avverkade','V1 – avverkningsmodell, kommunmedel','V2 – avverkningsmodell, 20 km-block','V3 – ålderskänslighet, '+ageSelect.value+' år vid avverkning'][i],
     data:rows.map(r=>r[name]),
     borderColor:colors[i],backgroundColor:colors[i],borderWidth:i===0?2:3,
     borderDash:i===0?[5,4]:[],pointRadius:2,spanGaps:false,tension:0
   }));
   chart.update();
   tbody.replaceChildren();
   for(const x of rows.filter(x=>[2003,2005,2010,2015,2018].includes(x.year))){
     const values=[String(x.year),nf(x.cutArea,1),nf(x.v0,3),nf(x.v1,3),nf(x.v2,3),nf(x.v3,3),
       nf(100*x.totalRevision,2)+' %',nf(100*x.cutRevision,2)+' %'];
     const tr=document.createElement('tr');
     for(const value of values){const td=document.createElement('td');td.textContent=value;tr.appendChild(td);}
     tbody.appendChild(tr);
   }
   const changed=rows.filter(x=>x.cut>0);
   const stable=changed.filter(x=>x.totalRevision<.02&&x.cutRevision<.05);
   const maxTotal=Math.max(0,...changed.map(x=>x.totalRevision));
   const maxCut=Math.max(0,...changed.map(x=>x.cutRevision));
   status.textContent='V2 jämfört med V1: som mest '+nf(maxTotal*100,2)+' % ändring av scenariosumman och '+
     nf(maxCut*100,2)+' % av avverkningskomponenten. Båda trösklarna underskrids under '+
     stable.length+' av '+changed.length+' år med registrerad senare avverkning. '+
     'Detta mäter numerisk marginalförändring, inte modellens träffsäkerhet. V3:s antagna ålder vid avverkning är inte observerad och V3 är ännu inte biologiskt validerad.';
 }
 anchorSelect.addEventListener('change',render);
 scenarioSelect.addEventListener('change',render);
 ageSelect.addEventListener('change',render);
 render();
}).catch(e=>{status.textContent='Versionerad avverkningsmodell kan inte visas: '+e.message;
 anchorSelect.disabled=true;scenarioSelect.disabled=true;});
})();