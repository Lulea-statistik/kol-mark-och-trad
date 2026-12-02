(()=>{
'use strict';
const status=document.getElementById('harvestScanTimingStatus');
const tbody=document.getElementById('harvestScanTimingRows');
const canvas=document.getElementById('harvestScanTimingChart');
if(!status||!tbody||!canvas)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
const names={
 scan_before_event_nominal:'Laserskanning före registrerat avverkningsdatum',
 scan_after_event_nominal:'Laserskanning efter registrerat avverkningsdatum',
 within_30d_or_mixed:'Nära datum (±30 dagar) eller flera händelseflaggor',
 no_matching_timing_flag:'Saknar klassificerbar händelseflagga',
 missing_scan_metadata:'Saknar entydig skanningsmetadata'
};
fetch('data/biomass_harvest_scan_timing_198.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Verifierad datumjämförelse saknas: HTTP '+response.status);
 const d=await response.json();
 if(d.status!=='VERIFIED_LASER_METADATA_TIMING_ON_SAME_BIOMASS_CELLS_NOT_RASTER_ACQUISITION'||
    d.analysis_crs!=='EPSG:3006'||d.cell_size_m!==25||
    d.true_SGD2_biomass_raster_acquisition_day_verified!==false||
    d.raster_model_product_difference_is_harvested_mass!==false||
    d.not_a_new_backcast_v2!==true)
      throw Error('Datans proveniens eller vetenskapliga begränsningar är ogiltiga');
 const years=['2016','2017','2018'],keys=Object.keys(names);
 tbody.replaceChildren();
 const chartSeries=keys.map((key,i)=>({label:names[key],data:years.map(y=>d.groups[y].timing_classes[key].cells),
  backgroundColor:['#26729c','#41785c','#b76946','#999','#7867a1'][i]}));
 for(const year of years){
   const record=d.groups[year];if(!record)throw Error('Saknar år '+year);
   const tr=document.createElement('tr');
   for(const v of [year,record.event_cells,...keys.map(k=>record.timing_classes[k].cells)]){
     const td=document.createElement('td');
     td.textContent=typeof v==='number'?nf.format(v):v;tr.appendChild(td);
   }
   tbody.appendChild(tr);
 }
 status.textContent='Verklig cellbaserad jämförelse: '+nf.format(d.event_cells)+
   ' celler med registrerad avverkning 2016–2018. Datum avser Skogsstyrelsens 2,5 km laserskanningsmetadata för omdrev 2, INTE ett verifierat observationsdatum för biomassarastret.';
 if(!window.Chart)throw Error('Chart.js saknas');
 new Chart(canvas,{type:'bar',data:{labels:years,datasets:chartSeries},options:{
   maintainAspectRatio:false,responsive:true,
   plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
     label:ctx=>ctx.dataset.label+': '+nf.format(ctx.parsed.y)+' celler'}}},
   scales:{x:{stacked:true},y:{stacked:true,beginAtZero:true,
     title:{display:true,text:'Matchade 25-metersceller'},
     ticks:{callback:value=>nf.format(value)}}}
 }});
}).catch(error=>{status.textContent='Datumscreeningen kan inte visas: '+error.message;
 status.setAttribute('role','alert');});
})();
