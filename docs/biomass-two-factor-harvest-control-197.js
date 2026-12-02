(()=>{
'use strict';
const status=document.getElementById('twoFactorHarvestControlStatus');
const tbody=document.getElementById('twoFactorHarvestControlRows');
const canvas=document.getElementById('twoFactorHarvestControlChart');
if(!status||!tbody||!canvas)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
const fmt=x=>Number.isFinite(x)?nf.format(x):'–';
fetch('data/biomass_two_factor_harvest_controls_197.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Verifierat realdataaggregat saknas (HTTP '+response.status+')');
 const d=await response.json();
 if(d.status!=='REAL_SPECIES_AND_2015_TOTAL_VOLUME_CONTROL_DIAGNOSTIC_NOT_CAUSAL'||
    d.analysis_crs!=='EPSG:3006'||d.cell_size_m!==25||
    d.not_measured_felled_biomass_or_wood_removal!==true||
    d.stand_age_and_site_index_controlled!==false||
    d.new_versioned_biomass_v2_created!==false)
   throw Error('Ogiltiga metodspärrar eller referens-CRS');
 const years=['2016','2017','2018'],series1=[],series2=[];
 tbody.replaceChildren();
 for(const year of years){
   const r=d.groups[year];if(!r)throw Error('År '+year+' saknas');
   const row=document.createElement('tr');
   for(const v of [year,r.registered_event_cells,r.two_factor_control_supported_event_cells,
      r.unmatched_event_cells,r.species_only_model_product_discrepancy_on_same_event_cells_not_harvested_tTS,
      r.two_factor_model_product_discrepancy_not_harvested_tTS]){
      const cell=document.createElement('td');
      cell.textContent=typeof v==='number'?fmt(v):v;row.appendChild(cell);
   }
   tbody.appendChild(row);
   series1.push(r.species_only_model_product_discrepancy_on_same_event_cells_not_harvested_tTS);
   series2.push(r.two_factor_model_product_discrepancy_not_harvested_tTS);
 }
 status.textContent='Referenspopulation: '+fmt(d.control_population_cells)+
   ' celler utan registrerad avverkning 2011–2018. Endast granandel och modellerad totalvolym 2015 används för tvådimensionell matchning. '+
   'Enskilda celler utan kontrollstöd utesluts från båda jämförelsealternativen. Differenserna är INTE uppmätt eller skattad avverkad mängd.';
 if(!window.Chart)throw Error('Chart.js saknas');
 new Chart(canvas,{type:'bar',data:{labels:years,datasets:[
   {label:'Enbart granandel – modellproduktdifferens',data:series1,backgroundColor:'#26729c'},
   {label:'Granandel och 2015-volym – modellproduktdifferens',data:series2,backgroundColor:'#b76946'}
 ]},options:{responsive:true,maintainAspectRatio:false,
   plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
     label:ctx=>ctx.dataset.label+': '+fmt(ctx.parsed.y)+' ton TS'}}},
   scales:{y:{title:{display:true,text:'Skillnad mellan modellprodukter, ton TS'},
     ticks:{callback:value=>fmt(value)}}}
 }});
}).catch(error=>{status.textContent='Kontrolldiagrammet kan inte visas: '+error.message;
 status.setAttribute('role','alert');});
})();
