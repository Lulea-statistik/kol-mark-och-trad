/* Source-verifiable PR149 actual municipality-cell eligibility, NOT modeled biomass. */
(() => {
 "use strict";
 const $=id=>document.getElementById(id);
 const fmt=n=>Number(n).toLocaleString("sv-SE",{maximumFractionDigits:0});
 const keys=[
 "both_anchor_models_no_registered_intervening_cut",
 "only_2015_model_no_registered_intervening_cut",
 "only_2018_model_no_registered_intervening_cut",
 "neither_model_with_valid_coverage_but_registered_intervening_cut",
 "neither_model_due_to_missing_biomass_coverage",
 "missing_date_harvest_polygons"];
 const validStatuses=new Set(["REAL_2010_2003_ANCHOR_ELIGIBILITY_SCREEN_NOT_BIOMASS_RECONSTRUCTION"]);
 const status=$("recon-eligibility-status"),yearSelect=$("recon-eligibility-year");
 if(!status||!yearSelect)return;
 fetch("data/rekonstruktion_identifierbarhet_2003_2010.json",{cache:"no-store"})
 .then(r=>{if(!r.ok)throw Error("Datafilen kunde inte hämtas");return r.json()})
 .then(d=>{
  if(!validStatuses.has(d.status)||d.crs!=="EPSG:3006"||d.cell_size_m!==25||
     d.forest_mask_applied!==false||d.biomass_reconstructed!==false||
     d.use_2010_as_truth!==false||d.verified_qa.inside_boundary_cells!==7926380)
    throw Error("Felaktig käll-/metodmetadata för identifierbarheten");
  for(const year of ["2010","2003"]){
   if(keys.reduce((n,k)=>n+d.targets[year][k],0)!==d.verified_qa.inside_boundary_cells)
    throw Error("Ofullständig klassindelning för "+year);
  }
  let chart;
  const render=()=>{
   const year=yearSelect.value,records=d.targets[year];
   if(!records)throw Error("Okänt målår");
   const eligible=keys.slice(0,3).reduce((n,k)=>n+records[k],0);
   const blocked=records[keys[3]];
   $("recon-eligibility-summary").innerHTML=
    '<div class="recon-metric"><span>Potentiella modellankare '+year+
    '</span><strong>'+fmt(eligible)+'</strong></div>'+
    '<div class="recon-metric"><span>Blockerade av registrerad avverkning</span><strong>'+
    fmt(blocked)+'</strong></div>'+
    '<div class="recon-metric"><span>Celler i hela kommunens analysrutnät</span><strong>'+
    fmt(d.verified_qa.inside_boundary_cells)+'</strong></div>';
   const tbody=keys.map(k=>'<tr><td>'+d.class_labels[k]+'</td><td>'+
      fmt(records[k])+'</td><td>'+fmt(records[k]*0.0625)+'</td></tr>').join("");
   $("recon-eligibility-table").innerHTML='<table class="recon-table"><caption>'+
       'Källverifierad klassificering av hela kommunrutnätet för '+year+
       ' – inte enbart skogsmark</caption><thead><tr><th>Typ av underlag</th>'+
       '<th>Celler</th><th>Rutyta, ha</th></tr></thead><tbody>'+tbody+'</tbody>'+
       '<tfoot><tr><th>Totalt</th><th>'+fmt(d.verified_qa.inside_boundary_cells)+
       '</th><th>'+fmt(d.verified_qa.inside_boundary_cells*0.0625)+'</th></tr></tfoot></table>';
   if(typeof Chart!=="undefined"){
    if(chart)chart.destroy();
    chart=new Chart($("recon-eligibility-chart"),{
     type:"bar",data:{labels:keys.map(k=>d.class_labels[k]),
       datasets:[{label:"Antal 25-metersceller",data:keys.map(k=>records[k]),
         backgroundColor:["#276b55","#579a7b","#8bc3ab","#b55b40","#8997a2","#d7aa55"]}]},
     options:{indexAxis:"y",responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:false},tooltip:{callbacks:{
       label:ctx=>fmt(ctx.parsed.x)+" celler ("+fmt(ctx.parsed.x*0.0625)+" ha rutyta)"}}},
      scales:{x:{ticks:{callback:v=>fmt(v)}}}}
    });
   }
   status.textContent="Resultat från verklig källdatakörning #149. Detta är ett urval av "+
     "potentiella modellankare, inte rekonstruerad biomassa eller verifierad skogsareal.";
  };
  yearSelect.addEventListener("change",render);
  render();
 }).catch(err=>{status.textContent="Underlaget kunde inte verifieras: "+err.message;});
})();
