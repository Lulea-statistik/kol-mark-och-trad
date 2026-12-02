/* Model-factor status and registered harvest historical eligibility.
 * Draw only a real audit JSON (not modelled harvested mass or growth).
 */
(()=>{
'use strict';
const status=document.getElementById('biomassFactorAnnualStatus');
const selector=document.getElementById('biomassFactorAnchor');
const tbody=document.getElementById('biomassFactorAnnualRows');
const canvas=document.getElementById('biomassFactorAnnualChart');
if(!status||!selector||!tbody||!canvas)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
let dataset=null;let plot=null;
function render(){
  const anchor=selector.value;
  const rows=dataset.event_year_mask[anchor];
  if(!Array.isArray(rows))throw Error('Hittar inte vald ankarkohort');
  tbody.replaceChildren();
  for(const entry of rows){
    const tr=document.createElement('tr');
    for(const v of [entry.target_year,entry.not_blocked_by_registered_event_cells,
                      entry.blocked_by_registered_event_cells,entry.not_blocked_area_ha]){
      const cell=document.createElement('td');
      cell.textContent=typeof v==='number'?nf.format(v):v;
      tr.appendChild(cell);
    }
    tbody.appendChild(tr);
  }
  plot.data.labels=rows.map(x=>String(x.target_year));
  plot.data.datasets=[
    {label:'Utan registrerad mellanliggande avverkning',
      data:rows.map(x=>x.not_blocked_by_registered_event_cells),
      backgroundColor:'#26729c',borderColor:'#26729c'},
    {label:'Med registrerad mellanliggande avverkning',
      data:rows.map(x=>x.blocked_by_registered_event_cells),
      backgroundColor:'#b76946',borderColor:'#b76946'}
  ];plot.update();
  status.textContent='Verkligt matchat piloturval: '+nf.format(dataset.source_cells)+
    ' celler ('+nf.format(dataset.source_area_ha)+' ha), ankare '+anchor+
    '. För varje historiskt år prövas registrerad avverkning efter året och till och med ankarsåret. '+
    'Inga avverkade volymer eller biologisk återväxt har beräknats.';
}
async function run(){
  const resp=await fetch('data/biomass_annual_harvest_eligibility_194.json',{cache:'no-store'});
  if(!resp.ok)throw Error('Årskontrollen är ännu inte publicerad: HTTP '+resp.status);
  const data=await resp.json();
  if(data.status!=='VERIFIED_REAL_ANNUAL_REGISTERED_HARVEST_ELIGIBILITY_NOT_BIOMASS'||
     data.analysis_crs!=='EPSG:3006'||data.cell_size_m!==25||
     data.pilot_is_unbiased_municipal_sample!==false||
     data.model_v1_population_reproduced!==false||
     data.biomass_2003_2010_estimated!==false||
     data.registered_harvest_volume_calculated!==false||
     data.actual_forest_growth_modelled!==false)
    throw Error('Datans metodspärrar eller CRS stämmer inte');
  dataset=data;
  for(const year of ['2015','2018']){
    if(!Array.isArray(data.event_year_mask[year]))throw Error('Saknar ankarsår '+year);
    const option=document.createElement('option');
    option.value=year;option.textContent='Bakåt från '+year;selector.appendChild(option);
  }
  if(!window.Chart)throw Error('Diagrammotorn kunde inte laddas');
  plot=new Chart(canvas,{type:'bar',data:{labels:[],datasets:[]},options:{
    responsive:true,maintainAspectRatio:false,
    plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
      label:ctx=>ctx.dataset.label+': '+nf.format(ctx.parsed.y)+' celler'}}},
    scales:{x:{stacked:true,title:{display:true,text:'Historiskt målår'}},
            y:{stacked:true,beginAtZero:true,title:{display:true,text:'Antal identiska 25m-celler'},
               ticks:{callback:value=>nf.format(value)}}}
  }});
  selector.value='2018';selector.addEventListener('change',render);render();
}
run().catch(error=>{status.textContent='Årsvis avverkningskontroll kan inte visas: '+error.message;
 status.setAttribute('role','alert');});
})();
