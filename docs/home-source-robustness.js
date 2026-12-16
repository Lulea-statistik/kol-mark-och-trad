/* PR341. Källkvalitet is evidence, not a weighted model score.
 * The panel fails closed unless all six prior real-source numeric audits passed.
 */
(() => {
  "use strict";
  const status=document.getElementById("source-quality-status");
  const table=document.getElementById("source-quality-rows");
  const facts=document.getElementById("source-quality-facts");
  const decision=document.getElementById("source-quality-decision");
  if(!status||!table||!facts||!decision)return;
  const EXPECTED="REAL_SOURCE_PRODUCT_BIOMASS_ROBUSTNESS_2010_2015_SGD2_341_NO_FIELD_GROUND_TRUTH";
  const labels={
    SLU_SKOGSKARTA_2010:"SLU Skogskarta 2010",
    SLU_SKOGSKARTA_2015:"SLU Skogskarta 2015",
    SGD2_OMDREV2_BIOMASS:"Skogliga grunddata 2 (SGD2)"
  };
  const nfmt=(x,n=0)=>Number(x).toLocaleString("sv-SE",{
    minimumFractionDigits:n,maximumFractionDigits:n
  });
  const safe=(root,tag,text,className)=>{
    const el=document.createElement(tag);
    if(className)el.className=className;
    el.textContent=String(text);
    root.appendChild(el);
    return el;
  };
  function verify(d) {
    if(d.status!==EXPECTED||d.analysis_crs!=="EPSG:3006"||
       d.raster_working_cell_m!==25||
       !d.based_only_on_source_verified_public_original_numeric_records||
       d.assumed_source_quality_weights!==null||
       d.numeric_product_accuracy_weights_empirically_validated!==false||
       d.independent_spatial_field_validation_accuracy_available!==false||
       d.selected_historical_growth_model!==null||
       d.model_A0_selected_as_historically_most_accurate!==false||
       d.model_A1_A2_rejected_as_biologically_inaccurate!==false||
       d["2010_reference_can_be_sole_model_selection_criterion"]!==false||
       d.new_physical_V4_authorized!==false||d.V2_V3_changed!==false||
       !Array.isArray(d.source_product_quality_evidence)||
       d.source_product_quality_evidence.length!==3||
       Object.keys(d.source_input_provenance||{}).length!==6) {
      throw new Error("Kvalitetskällor eller beslutsspärr är inte verifierade.");
    }
    const a=d.source_validity_and_cross_product_disagreement;
    if(a.locked_same_cell_stand_without_registered_2003_2018_harvest!==1286044||
       a["2010_model_product_reference_valid_on_locked_cells"]!==1204333||
       a["2010_model_product_reference_missing_on_locked_cells"]!==81711||
       a["2015_vs_SGD2_same_locked_source_product_levels"].this_difference_cannot_be_labelled_2015_2018_observed_growth!==true) {
      throw new Error("Ursprungspopulation eller källskillnader har ändrats.");
    }
    for(const src of d.source_product_quality_evidence){
      if(!labels[src.id]||
         src.local_independently_field_validated_rmse_tTS_ha!==null||
         src.local_independently_field_validated_bias_tTS_ha!==null||
         src.exact_component_equivalence_with_both_new_products_confirmed!==false) {
        throw new Error("Källornas oberoende kvalitet är ännu inte styrkt.");
      }
    }
    return d;
  }
  function render(d) {
    table.replaceChildren();
    for(const p of d.source_product_quality_evidence){
      const tr=document.createElement("tr");
      safe(tr,"th",labels[p.id]).scope="row";
      safe(tr,"td",p.original_crs+" · "+nfmt(p.native_cell_m,Number.isInteger(p.native_cell_m)?0:1)+" m");
      safe(tr,"td",p.estimator);
      safe(tr,"td",p.known_quality_concerns[0]);
      safe(tr,"td","Okänd – ingen oberoende lokal RMSE");
      table.appendChild(tr);
    }
    const a=d.source_validity_and_cross_product_disagreement;
    const old=a.source2010_missingness_systematic_pilot_not_generalizable;
    const paired=a["2015_vs_SGD2_same_locked_source_product_levels"];
    facts.replaceChildren();
    const figures=[
      {
        title:"2010 saknar värde på låsta celler",
        value:nfmt(a["2010_model_product_reference_missing_on_locked_cells"])+" celler",
        detail:nfmt(100*a["2010_model_product_reference_missing_fraction_of_locked"],2)+
          " % av den låsta populationen; MAE mot 2010 gäller endast 1 204 333 celler."
      },
      {
        title:"2010-bortfall i äldre systematiskt urval",
        value:nfmt(100*old["2010_missing_fraction_of_systematic_sample"],2)+" %",
        detail:"15 592 av 132 527 celler. Detta urval är inte representativt för hela Luleå."
      },
      {
        title:"SGD2 jämfört med SLU2015",
        value:"+"+nfmt(paired["SGD2_div_2015_minus_1_source_product_percent"],2)+" %",
        detail:"Skillnad i modellproduktnivå på identiska celler, inte observerad biologisk tillväxt."
      }
    ];
    for(const f of figures){
      const card=safe(facts,"article","","landing-scenario-highlight");
      safe(card,"span",f.title);
      safe(card,"strong",f.value);
      safe(card,"small",f.detail);
    }
    const d15=old.differences_in_later_modelled_biomass_when_2010_missing.SLU_SKOGSKARTA_2015;
    const d18=old.differences_in_later_modelled_biomass_when_2010_missing.SGD2_OMDREV2_BIOMASS;
    const sample=document.getElementById("source-quality-selection");
    if(sample)sample.textContent=
      "I det systematiska piloturvalet hade celler där 2010 saknar biomassa "+
      nfmt(Math.abs(d15.missing_minus_valid_tTS_ha_source_diagnostic),2)+
      " ton TS/ha lägre SLU2015-biomassa och "+
      nfmt(Math.abs(d18.missing_minus_valid_tTS_ha_source_diagnostic),2)+
      " lägre SGD2-biomassa än celler där 2010 har ett giltigt värde. "+
      "Det antyder systematiskt bortfall i piloten, inte uppmätt 2010-bias i kommunen.";
    const model=d.a0a2_reference_dependence_diagnostics.by_anchor_2010_cross_product_diagnostic;
    const maetext=["2015","2018"].map(y=>{
      const mm=model[y].model_diagnostics;
      return y+": A0 "+nfmt(mm.A0_constant["2010_cross_product_MAE_tTS_ha_not_true_error"],2)+
        ", A1 "+nfmt(mm.A1_age_volume["2010_cross_product_MAE_tTS_ha_not_true_error"],2);
    }).join(" · ");
    decision.textContent="MAE mot den andra MODELLPRODUKTEN från 2010 ("+maetext+
      ", ton TS/ha) är lägre för A0, men ingen av kartorna är oberoende facit. "+
      "Vi har därför INTE valt A0 eller underkänt A1/A2 som fysisk tillväxtmodell. "+
      "Ingen produkt har en här verifierad lokal oberoende felmarginal.";
    status.textContent="Granskningen bygger på sex tidigare verifierade dataanalyser. "+
      "Kända metodskillnader, täckning och modellproduktavvikelser redovisas separat. "+
      "Ingen källa har tilldelats en påhittad kvalitetsvikt.";
  }
  fetch("data/biomass_source_robustness_341.json",{cache:"no-store"})
    .then(res=>{
      if(!res.ok)throw new Error("Verifierad källrobusthetsrapport saknas (HTTP "+res.status+").");
      return res.json();
    })
    .then(verify).then(render)
    .catch(e=>{
      status.textContent="Källrobusthet kan ännu inte redovisas automatiskt: "+e.message;
      decision.textContent="2010 är inte fältfacit. Inget A0–A2-modellval görs utan källgranskning och oberoende data.";
    });
})();
