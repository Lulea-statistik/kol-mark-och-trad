(()=>{
'use strict';
const status=document.getElementById('preharvestReferenceStatus');
const tbody=document.getElementById('preharvestReferenceRows');
const canvas=document.getElementById('preharvestReferenceChart');
if(!status||!tbody||!canvas)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
fetch('data/biomass_preharvest_reference_195.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Verifierad realdata-JSON är ännu inte publicerad: HTTP '+response.status);
 const d=await response.json();
 if(d.status!=='VERIFIED_MODELLED_2015_STANDING_STOCK_IN_LATER_HARVEST_AREA_NOT_HARVESTED_BIOMASS'||
   d.analysis_crs!=='EPSG:3006'||d.cell_size_m!==25||
   d.registered_harvest_biomass_calculated!==false||
   d.source_biomass_is_a_model_not_an_observation!==true||
   d.same_population_as_backcast_v1!==false)
   throw Error('Metodspärrar eller referens-CRS är ogiltiga');
 const years=['2016','2017','2018'],tot=[];
 tbody.replaceChildren();
 for(const y of years){
   const r=d.events[y],tr=document.createElement('tr');
   for(const value of [y,r.cells_with_event,r.area_ha,
      r.modelled_standing_2015_tTS_at_later_event_locations]){
     const td=document.createElement('td');
     td.textContent=typeof value==='number'?nf.format(value):value;
     tr.appendChild(td);
   }
   tbody.appendChild(tr);
   tot.push(r.modelled_standing_2015_tTS_at_later_event_locations);
 }
 status.textContent='Piloturval: '+nf.format(d.distinct_2016_2018_event_cells)+
   ' unika celler med registrerad avverkning 2016–2018 och modellerad biomassa 2015. '+
   'Summan av årsvärden kan dubbelräkna celler med flera avverkningstillfällen. '+
   'Siffrorna är stående 2015-förråd på senare avverkningsplatser – inte faktiskt avverkade ton.';
 if(typeof Chart==='undefined')throw Error('Chart.js saknas');
 new Chart(canvas,{type:'bar',data:{labels:years,datasets:[{
   label:'Modellerat stående 2015-förråd på platser med senare avverkning, ton TS',
   data:tot,backgroundColor:'#26729c'}]},options:{
   maintainAspectRatio:false,responsive:true,
   plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
     label:ctx=>ctx.dataset.label+': '+nf.format(ctx.parsed.y)}}},
   scales:{y:{beginAtZero:true,title:{display:true,text:'Ton TS (modellerat förråd 2015)'},
     ticks:{callback:value=>nf.format(value)}}}
 }});
}).catch(error=>{status.textContent='Kan inte visa modellen: '+error.message;status.setAttribute('role','alert');});
})();
