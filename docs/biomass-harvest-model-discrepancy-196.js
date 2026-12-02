(()=>{
'use strict';
const status=document.getElementById('harvestModelDifferenceStatus');
const tbody=document.getElementById('harvestModelDifferenceRows');
const canvas=document.getElementById('harvestModelDifferenceChart');
if(!status||!tbody||!canvas)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
const num=x=>Number.isFinite(x)?nf.format(x):'–';
fetch('data/biomass_harvest_model_discrepancy_196.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Verifierad jämförelsedata saknas: HTTP '+response.status);
 const d=await response.json();
 if(d.status!=='REAL_BIOMASS_PRODUCT_RATIO_DIAGNOSTIC_NOT_HARVEST_INTENSITY'||
    d.analysis_crs!=='EPSG:3006'||d.cell_size_m!==25||
    d.no_actual_harvested_tTS_derived!==true||
    d.matched_for_age_volume_site_quality_location!==false||
    d.not_a_new_backcast_v2!==true)
      throw Error('Källans metodspärrar eller CRS stämmer inte');
 const years=['2016','2017','2018'],series=[];
 tbody.replaceChildren();
 for(const year of years){
   const r=d.groups[year];
   if(!r)throw Error('Saknar avverkningsår '+year);
   const tr=document.createElement('tr');
   for(const v of [year,r.registered_event_cells,
      r.eligible_for_species_bin_control_cells,r.unmatched_event_cells,
      r.source_model2018_tTS_on_eligible_cells,
      r.counterfactual_if_control_product_ratio_applied_tTS,
      r.model_product_discrepancy_not_felled_mass_tTS]){
      const cell=document.createElement('td');
      cell.textContent=typeof v==='number'?num(v):v;tr.appendChild(cell);
   }
   tbody.appendChild(tr);
   series.push(r.model_product_discrepancy_not_felled_mass_tTS);
 }
 status.textContent='Kontrollgruppen omfattar '+num(d.sample_controls_without_recorded_2011_to_2018_harvest)+
  ' celler utan registrerad avverkning 2011–2018. Jämförelsen använder samma granandelsintervall 2015, '+
  'men kontrollerar ännu inte ålder, volym eller ståndortsindex. '+
  'Differensen är en skillnad mellan modellerade rasterprodukter – INTE avverkad mängd.';
 if(!window.Chart)throw Error('Chart.js saknas');
 new Chart(canvas,{type:'bar',data:{labels:years,datasets:[{
   label:'2018-modell minus artgruppsjusterad modellreferens (inte avverkad massa)',
   data:series,backgroundColor:series.map(v=>v<0?'#ab6049':'#26729c')
 }]},options:{responsive:true,maintainAspectRatio:false,
   plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
     label:ctx=>ctx.dataset.label+': '+num(ctx.parsed.y)+' ton TS'}}},
   scales:{y:{title:{display:true,text:'Skillnad mellan modellprodukter, ton TS'},
     ticks:{callback:value=>num(value)}}}
 }});
}).catch(error=>{status.textContent='Kan inte visa jämförelsen: '+error.message;status.setAttribute('role','alert');});
})();
