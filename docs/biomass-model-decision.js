(()=>{'use strict';
const byId=id=>document.getElementById(id);
const sv=(n,d=2)=>Number.isFinite(n)?Number(n).toLocaleString('sv-SE',{minimumFractionDigits:d,maximumFractionDigits:d}):'–';
const cell=(row,v)=>{const td=document.createElement('td');td.textContent=v;row.appendChild(td);};
const status=byId('decisionStatus'),content=byId('decisionContent');
fetch('data/biomass_model_decision_248.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Resultatfil saknas ännu (HTTP '+response.status+').');
 const d=await response.json();
 if(d.status!=='REAL_FIXED_M1_M2_M3_SGD3_PRODUCT_LOBO_BENCHMARK_NOT_BIOLOGICAL_GROWTH'||d.original_matched_cells!==75423)throw Error('Data har inte verifierad analysstatus.');
 const names={M1:'M1 – SGD2 oförändrad',M2:'M2 – Biomassa + SIS',M3:'M3 – Biomassa + SIS + ålder/trädslag'};
 const anchor=d.overall_oof.M1;
 const tr=document.createElement('tr');
 [sv(anchor.mean_source_anchor_2015),sv(anchor.mean_source_anchor_SGD2),sv(anchor.source_mean_SGD3),
  sv(d.original_matched_cells,0),sv(d.sample_area_ha,1)].forEach(v=>cell(tr,v));
 byId('anchorRows').appendChild(tr);
 for(const id of ['M1','M2','M3']){
  const v=d.overall_oof[id],t=document.createElement('tr');
  [names[id],d.model_definitions[id].inputs.join(', '),sv(v.mean_source_anchor_2015),
   sv(v.mean_source_anchor_SGD2),sv(v.predicted_mean_2025),
   sv(v.rmse),sv(v.mae),sv(v.signed_bias_pred_minus_SGD3),
   id==='M3'?'Endast retrospektiv – ålder 2025':'Blocktest – inte fysisk tillväxtmodell'].forEach(x=>cell(t,x));
  byId('modelRows').appendChild(t);
 }
 for(const fold of d.blocks){
  const t=document.createElement('tr');
  [fold.block_east_20km+'/'+fold.block_north_20km,sv(fold.test_cells,0),
   sv(fold.metrics.M1.rmse),sv(fold.metrics.M2.rmse),sv(fold.metrics.M3.rmse)].forEach(x=>cell(t,x));
  byId('foldRows').appendChild(t);
 }
 const c=d.comparison;
 const labels={M1:'M1',M2:'M2',M1_M2_50_50_ensemble:'50/50-medel av M1 och M2'};
 byId('decisionChoice').textContent='Val enligt förregistrerade kriterier: '+(labels[d.recommended_diagnostic_choice]||d.recommended_diagnostic_choice)+
  '. M2 förbättrar RMSE relativt M1 med '+sv(100*c.M2_RMSE_relative_improvement_over_M1,1)+' % och vinner i '+
  c.block_wins_over_M1.M2+' av '+d.blocks.length+' block. '+
  (d.incremental_gain_is_small_not_proof_of_accuracy?'Den prövade extra komplexiteten visar låg marginalnytta enligt den förregistrerade gränsen. ':'')+
  'Detta är ett modellval för diagnostisk prediktion av SGD3-produkten och INTE ett godkännande av biologisk tillväxtmodell eller historisk v2.';
 if(window.Chart){
  const canvas=byId('decisionChart');
  new Chart(canvas,{type:'bar',data:{labels:['SGD3 faktisk källprodukt','M1','M2','M3 – retrospektiv'],datasets:[{
   label:'Ton TS/ha, samma matchade testceller',backgroundColor:['#596779','#3473a6','#318575','#a57d45'],
   data:[anchor.source_mean_SGD3,...['M1','M2','M3'].map(m=>d.overall_oof[m].predicted_mean_2025)]}]},
   options:{responsive:true,plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>sv(c.parsed.y)+' ton TS/ha'}}},
    scales:{y:{beginAtZero:true,title:{display:true,text:'Modellerad biomassa, ton TS/ha'}}}}});
 }
 content.hidden=false;
 status.textContent='Verifierad resultatfil: '+sv(d.original_matched_cells,0)+' identiska 25 m-celler i '+d.blocks.length+' geografiska block.';
}).catch(err=>{status.textContent='Ingen godkänd jämförelse kan visas ännu: '+err.message+' PR #248 måste först klara realdatatester och publicera resultatfilen.';});
})();