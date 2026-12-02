(()=>{
'use strict';
const status=document.getElementById('ageSiReadinessStatus');
const tbody=document.getElementById('ageSiReadinessRows');
if(!status||!tbody)return;
const names={
 age2025_sgd2_pine:'Tallålder, SGD2 produkt 2025',
 age2025_sgd2_spruce:'Granålder, SGD2 produkt 2025',
 age2025_independent_pine:'Tallålder, separat produkt 2025',
 age2025_independent_spruce:'Granålder, separat produkt 2025',
 site_index_sgd2_pine:'Ståndortsindex tall, SGD2 SIS',
 site_index_sgd2_spruce:'Ståndortsindex gran, SGD2 SIS',
 historical_2015_height:'Höjdmodell 2015',
 historical_2015_diameter:'Diametermodell 2015',
 omdrev2_height:'Höjdmodell SGD2',
 omdrev2_diameter:'Diametermodell SGD2'
};
fetch('data/biomass_age_si_readiness_199.json',{cache:'no-store'}).then(async response=>{
 if(!response.ok)throw Error('Verifierad källkontroll saknas: HTTP '+response.status);
 const d=await response.json();
 if(d.status!=='REAL_AGE_SI_SOURCE_READINESS_NOT_HISTORICAL_STAND_GROWTH'||
    d['2025_modelled_age_is_observed_age_2018']!==false||
    d.source_pixel_values_matched_to_biomass_cohort!==false||
    d.SI_product_vintage_and_unit_independently_validated!==false||
    d.new_biomass_backcast_v2_created!==false)
   throw Error('Datans historiska användningsspärrar saknas');
 tbody.replaceChildren();
 let accessible=0;
 for(const [key,name] of Object.entries(names)){
   const r=d.sources[key];if(!r)throw Error('Källa saknas: '+name);
   const tr=document.createElement('tr');
   const values=[name,r.source_nominal_year??'Ej fastställt',
     r.metadata_header_accessible?'Metadata läsbar':'Metadata ej verifierad',
     'Nej – historisk modellkalibrering saknas'];
   for(const value of values){const td=document.createElement('td');td.textContent=value;tr.appendChild(td)}
   tbody.appendChild(tr);
   if(r.metadata_header_accessible)accessible++;
 }
 status.textContent='Originalkällor granskade: '+Object.keys(d.sources).length+
  '. Metadata kunde läsas för '+accessible+' av dessa. Metadataåtkomst verifierar inte observationstid, fysisk tillväxt eller biologisk användbarhet. Inga 2025-års åldrar används som 2015/2018-åldrar.';
}).catch(err=>{status.textContent='Källöversikt kan inte visas: '+err.message;status.setAttribute('role','alert');});
})();
