(()=>{
'use strict';
const status=document.getElementById('sisSameCohortStatus');
const tbody=document.getElementById('sisSameCohortRows');
const canvas=document.getElementById('sisSameCohortChart');
if(!status||!tbody||!canvas)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
const one=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:2});
fetch('data/biomass_sis_same_cohort_201.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Verifierat SIS-aggregat ännu inte publicerat: HTTP '+response.status);
 const d=await response.json();
 if(d.status!=='VERIFIED_NORRBOTTEN_SIS_RAW_PIXELS_ON_EXACT_BIOMASS_COHORT_NOT_GROWTH'||
    d.analysis_crs!=='EPSG:3006'||d.cell_size_m!==25||
    d.unit_and_source_year_verified!==false||d.modelled_SIS_is_realized_growth!==false||
    d.v2_created!==false||d.base_cells!==183407)
    throw Error('Verifierad SIS-källproveniens eller cellkohort stämmer inte');
 tbody.replaceChildren();
 const rows=[];
 for(const [key,name] of [['pine','Tall'],['spruce','Gran']]){
   const r=d.raw_values[key];if(!r||r.valid_cells+r.missing_or_invalid_cells!==d.base_cells)
       throw Error('Ofullständig gemensam SIS-kohort');
   const tr=document.createElement('tr');
   for(const v of [name,r.valid_cells,r.missing_or_invalid_cells,r.mean_raw_value,r.std_raw_value]){
     const td=document.createElement('td');
     td.textContent=typeof v==='number'?(Number.isInteger(v)?nf.format(v):one.format(v)):'–';
     if(typeof v==='string')td.textContent=v;
     tr.appendChild(td);
   }
   tbody.appendChild(tr);rows.push(r);
 }
 status.textContent='Exakt samma ursprungliga '+nf.format(d.base_cells)+
   ' giltiga skogsceller som biomassajämförelsen. Både tall- och gran-SIS är samtidigt giltiga på '+
   nf.format(d.joint_valid_cells)+' celler. Värdena visas i råskala – fysisk SIS-enhet och källans observationstid är ännu inte verifierade.';
 if(!window.Chart)throw Error('Chart.js saknas');
 new Chart(canvas,{type:'bar',data:{labels:['0–5','5–10','10–15','15–20','20–25','25–30','30–40','≥40'],
   datasets:[
     {label:'Tall-SIS (råvärden)',data:rows[0].raw_bin_counts,backgroundColor:'#26729c'},
     {label:'Gran-SIS (råvärden)',data:rows[1].raw_bin_counts,backgroundColor:'#b76946'}
   ]},options:{responsive:true,maintainAspectRatio:false,
     plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
       label:ctx=>ctx.dataset.label+': '+nf.format(ctx.parsed.y)+' celler'}}},
     scales:{x:{title:{display:true,text:'Källrastervärden (inte verifierad fysisk enhet)'}},
       y:{beginAtZero:true,title:{display:true,text:'Antal giltiga 25m-celler'},
         ticks:{callback:value=>nf.format(value)}}}
 }});
}).catch(error=>{status.textContent='SIS-diagrammet kan inte visas: '+error.message;
 status.setAttribute('role','alert');});
})();
