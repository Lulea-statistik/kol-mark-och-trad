(()=>{'use strict';
const status=document.getElementById('qa298Status');
const ageCanvas=document.getElementById('qa298AgeChart');
const volCanvas=document.getElementById('qa298VolumeChart');
const summary=document.getElementById('qa298Summary');
if(!status||!ageCanvas||!volCanvas||!summary)return;
fetch('data/biomass_same_cell_age_volume_297_focus_298.json',{cache:'no-store'})
.then(r=>{if(!r.ok)throw Error('Källfil HTTP '+r.status);return r.json();})
.then(data=>{
 if(!window.Chart)throw Error('Chart.js saknas');
 if(data.status!=='VERIFIED_SAME_CELL_297_FOCUS_2016_2018_DISPLAY_298_NOT_BIOLOGICAL_GROWTH'
    || data.source_run_id!==48754589042 || data.analysis_crs!=='EPSG:3006'
    || data.source_age_volume_crs!=='EPSG:3021'
    || data.same_cell_triple_age_and_volume!==7428
    || data.recorded_cut_cells!==8187
    || data.values.length!==3
    || data.source_product_not_field_measurement!==true
    || data.physical_biomass_growth_estimated!==false)
    throw Error('Oförväntad källversion eller populationsavgränsning');
 const rows=data.values;
 const fmt=v=>Number(v).toLocaleString('sv-SE',{maximumFractionDigits:1,minimumFractionDigits:1});
 const chart=(canvas,label,values,unit,color)=>new Chart(canvas,{
   type:'line',
   data:{labels:rows.map(r=>String(r.year)),datasets:[{
     label,data:values,borderColor:color,backgroundColor:color,
     borderWidth:3,pointRadius:5,pointHoverRadius:7,tension:0
   }]},
   options:{
     responsive:true,maintainAspectRatio:false,
     plugins:{legend:{display:false},tooltip:{callbacks:{
       label:ctx=>label+': '+fmt(ctx.parsed.y)+' '+unit
     }}},
     scales:{
       x:{title:{display:true,text:'Källproduktens år'}},
       y:{beginAtZero:false,title:{display:true,text:label+' ('+unit+')'}}
     }
   }
 });
 chart(ageCanvas,'Modellerad medelålder',rows.map(r=>r.mean_age),'år','#2876aa');
 chart(volCanvas,'Modellerat medelvolymvärde',rows.map(r=>r.mean_volume_source_units),'källproduktvärde','#b77736');
 const ageDiff=rows[1].mean_age-rows[0].mean_age;
 const ageDiff2=rows[2].mean_age-rows[1].mean_age;
 const ageAbs=fmt(data.age_2005_2010_mae_departure_from_five_years);
 summary.textContent='Exakt samma '+data.same_cell_triple_age_and_volume.toLocaleString('sv-SE')+
   ' skogsceller har ålder och volym alla tre år. Medelåldern ändras '+fmt(ageDiff)+
   ' år (2000–2005) och +'+fmt(ageDiff2)+' år (2005–2010). Den genomsnittliga absoluta avvikelsen från fem års åldersökning mellan 2005 och 2010 är '+
   ageAbs+' år. Volymkällvärdet 2010/2005 är '+fmt((data.volume_2005_2010_source_ratio-1)*100)+' % högre.';
 status.textContent='Källkontrollerat: PR #297, godkänd GitHub Actions-körning #'+data.source_run_id+
   '. Åldrar och volymer är modellerade historiska rasterprodukter – INTE observerad tillväxt eller harmoniserad biomassa.';
}).catch(err=>{status.textContent='Källdata kunde inte verifieras: '+err.message;});
})();