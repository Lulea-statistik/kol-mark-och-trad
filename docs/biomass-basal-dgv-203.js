(()=>{
'use strict';
const status=document.getElementById('basalDgvStatus');
const tbody=document.getElementById('basalDgvRows');
if(!status||!tbody)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
const dec=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:2});
fetch('data/biomass_basal_dgv_same_cohort_203.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Verifierad strukturdata saknas: HTTP '+response.status);
 const d=await response.json();
 if(d.status!=='VERIFIED_MODEL_BASAL_AND_DGV_ON_EXACT_BIOMASS_COHORT_NO_STEMS'||
    d.analysis_crs!=='EPSG:3006'||d.cell_size_m!==25||d.base_cells!==183407||
    d.actual_stem_count_derived!==false||
    d.mean_DGV_equivalent_to_quadratic_mean_DBH_verified!==false||
    d.new_versioned_biomass_v2_created!==false)
       throw Error('Käll-, cell- eller modellbegränsning är inte verifierad');
 const names={basal_omdrev2:'Grundyta SGD2 omdrev 2',
              DGV_2015:'Modellerad DGV 2015',DGV_SGD2:'Modellerad DGV SGD2'};
 tbody.replaceChildren();
 for(const [key,name] of Object.entries(names)){
   const r=d.per_variable[key];if(!r||r.valid_cells+r.invalid_or_missing_cells!==d.base_cells)
       throw Error('Bristande gemensam cellavstämning');
   const tr=document.createElement('tr');
   for(const v of [name,r.valid_cells,r.invalid_or_missing_cells,r.mean_raw,r.std_raw]){
     const td=document.createElement('td');
     td.textContent=typeof v==='number'?(Number.isInteger(v)?nf.format(v):dec.format(v)):v;
     tr.appendChild(td);
   }
   tbody.appendChild(tr);
 }
 status.textContent='Grunddata sammanförda med '+nf.format(d.base_cells)+
   ' identiska skogsceller. Samtliga tre strukturvariabler är samtidigt giltiga på '+
   nf.format(d.joint_all_three_cells)+' celler. DGV:s definition som kvadratisk medeldiameter är inte verifierad: inga stamantal eller biomassavärden beräknas från den.';
}).catch(err=>{status.textContent='Strukturöversikt kan inte visas: '+err.message;
 status.setAttribute('role','alert')});
})();
