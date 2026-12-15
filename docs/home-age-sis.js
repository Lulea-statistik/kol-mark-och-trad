/* Experimental real original GIS model comparison, not observed historical
 * biomass. Fail closed if QA report absent, changed or insufficient.
 */
(() => {
  "use strict";
  const anchorChoice=document.getElementById("a0a2-anchor");
  const scenarioChoice=document.getElementById("a0a2-scenario");
  const ageChoice=document.getElementById("a0a2-age");
  const status=document.getElementById("a0a2-status");
  const canvas=document.getElementById("a0a2-chart");
  const table=document.getElementById("a0a2-metrics");
  const years=document.getElementById("a0a2-years");
  const harvest=document.getElementById("a0a2-harvest");
  if(!anchorChoice||!scenarioChoice||!ageChoice||!status||!canvas||!table||!years||!harvest)return;
  const EXPECTED="REAL_LOCKED_PIXEL_A0_A1_A2_AGE_VOLUME_SIS_SPATIAL_DIAGNOSTIC_339_NOT_VALIDATED_BIOMASS_GROWTH";
  const MODELS=[
    {key:"A0_constant",label:"A0 · konstant nettoprocent",color:"#6b7584"},
    {key:"A1_age_volume",label:"A1 · ålder och virkesvolym",color:"#286955"},
    {key:"A2_pine_SIS",label:"A2 · tall-SIS",color:"#ae7039"},
    {key:"A2_spruce_SIS",label:"A2 · gran-SIS",color:"#74558e"}
  ];
  const fmt=(v,n=1)=>Number.isFinite(v)?Number(v).toLocaleString("sv-SE",
    {minimumFractionDigits:n,maximumFractionDigits:n}):"–";
  let source=null;
  let chart=null;
  function verify(d) {
    if(d.status!==EXPECTED||d.analysis_crs!=="EPSG:3006"||
       d.cell_size_m!==25||d.locked_same_cell_population!==1286044||
       d.locked_area_ha!==80377.75||!d.all_source_rasters_correctly_warped_entire_grid_to_epsg3006_25m||
       !d.each_20km_block_left_out_of_age_shape_source_only_normalization||
       d.source_2010_biomass_never_calibrates_any_model_parameter!==true||
       d.physical_historical_growth_V4_authorized!==false||d.V2_V3_changed!==false||
       d.independent_field_validation_completed!==false||
       d.confidence_intervals_statistically_calibrated!==false||
       !Array.isArray(d.annual)||d.annual.length!==29||
       !Array.isArray(d.annual_by_2010_modelled_age_group)||
       d.annual_by_2010_modelled_age_group.length!==145||
       d.age_groups_2010_are_remote_sensing_model_proxies_not_field_stand_ages!==true||
       !d.registered_harvest_separate_reference||
       d.registered_harvest_separate_reference.A0_A2_annual_and_V2_harvest_mass_CAN_BE_ADDED!==false) {
      throw new Error("Källstatus, metodgräns eller ursprungspopulation är inte verifierad.");
    }
    for(const a of [2015,2018]){
      const rows=d.annual.filter(r=>r.anchor===a);
      if(rows.length!==a-2003+1||rows.some(r=>r.locked_same_source_cells!==1286044||
          !MODELS.every(m=>r.models[m.key]&&
              ["low","central","high"].every(k=>
                  Number.isFinite(r.models[m.key][k].index_to_own_anchor_100))))) {
        throw new Error("Årsvärden saknas i den verifierade rapporten.");
      }
    }
    return d;
  }
  function metricsFor(anchor) {
    return source.blockwise_diagnostic_2010[String(anchor)]||
      source.blockwise_diagnostic_2010[anchor];
  }
  function render() {
    if(!source)return;
    const anchor=Number(anchorChoice.value);
    const sc=scenarioChoice.value;
    const group=ageChoice.value;
    if(![2015,2018].includes(anchor)||!["low","central","high"].includes(sc)||
       !["all","0_39","40_79","80_119","120plus","unknown"].includes(group))return;
    const rows=(group==="all"?source.annual:
      source.annual_by_2010_modelled_age_group.filter(r=>r.model_age2010_group===group))
      .filter(r=>r.anchor===anchor).sort((a,b)=>a.year-b.year);
    const metrics=metricsFor(anchor);
    const n=metrics.different_2010_model_reference_valid_comparison_cells;
    const reliability=metrics.eligible_geographical_20km_blocks_min1000cells;
    table.replaceChildren();
    for(const m of MODELS){
      const metric=metrics.model_summary[m.key];
      const tr=document.createElement("tr");
      const cells=[
        m.label,
        fmt(metric.MAE_tTS_ha_against_2010_model_product_not_field,2),
        fmt(metric.RMSE_tTS_ha_against_2010_model_product_not_field,2),
        metric.relative_MAE_reduction_vs_A0==null?"Referens":
           fmt(metric.relative_MAE_reduction_vs_A0*100,1)+" %",
        metric.blocks_with_better_MAE_than_A0==null?"–":
           metric.blocks_with_better_MAE_than_A0+" av "+reliability,
        metric.diagnostic_screen_5pct_and_60pct_blocks_not_physical?"Ja (enbart raster)":"Nej"
      ];
      for(let j=0;j<cells.length;j++){
        const el=document.createElement(j===0?"th":"td");
        if(j===0)el.scope="row";
        el.textContent=cells[j];
        tr.appendChild(el);
      }
      table.appendChild(tr);
    }
    years.replaceChildren();
    for(const yr of [2003,2005,2010,2015,2018]){
      if(yr>anchor)continue;
      const row=rows.find(x=>x.year===yr);
      const tr=document.createElement("tr");
      for(const [j,label] of [yr,...MODELS.map(m=>
        fmt(row.models[m.key][sc].index_to_own_anchor_100,1))].entries()){
        const el=document.createElement(j===0?"th":"td");
        if(j===0)el.scope="row";
        el.textContent=String(label);
        tr.appendChild(el);
      }
      years.appendChild(tr);
    }
    const cut=source.registered_harvest_separate_reference.annual.find(
      x=>x.anchor===anchor&&x.year===2003);
    const c=cut.scenarios[sc];
    harvest.textContent="Separat avverkningsanalys #293 för år 2003: "+
      fmt(c.event_free_only_tTS_illustrative/1e6,3)+" miljoner antagna ton TS på "+
      "årsvis avverkningsfria celler och "+
      fmt(c.with_later_registered_cut_cells_V2_preharvest_proxy_tTS_illustrative/1e6,3)+
      " miljoner ton TS inklusive rumsligt imputerad biomassa på "+
      fmt(cut.later_registered_harvest_cells,0)+" senare registrerat avverkade celler. "+
      "Detta är en ANNAN årsvis population och får inte adderas till A0–A2:s fasta urval.";
    if(!window.Chart){
      status.textContent="Verkliga årsresultat lästa. Diagramkomponenten kunde inte laddas; kontrollera tabellen.";
      return;
    }
    if(!chart){
      chart=new Chart(canvas,{
        type:"line",data:{labels:[],datasets:[]},
        options:{
          responsive:true,maintainAspectRatio:false,
          interaction:{mode:"index",intersect:false},
          plugins:{
            legend:{position:"bottom",labels:{usePointStyle:true,padding:13}},
            tooltip:{callbacks:{
              label:x=>x.dataset.label+": "+fmt(x.parsed.y,1)+" (index, eget ankare = 100)"
            }}
          },
          scales:{
            x:{title:{display:true,text:"År (separat biomassankare)"},ticks:{maxTicksLimit:9,maxRotation:0}},
            y:{title:{display:true,text:"Index · eget ankare = 100"}}
          }
        }
      });
    }
    chart.data.labels=rows.map(r=>String(r.year));
    chart.data.datasets=MODELS.map(m=>({
      label:m.label,backgroundColor:m.color,borderColor:m.color,
      borderDash:m.key==="A0_constant"?[6,3]:[],
      pointRadius:rows.map(r=>r.year===anchor?5:1.5),
      pointHoverRadius:5,tension:0,
      data:rows.map(r=>r.models[m.key][sc].index_to_own_anchor_100)
    }));
    chart.update();
    const nCells=rows[0].same_locked_original_group_cells??
      rows[0].locked_same_source_cells;
    status.textContent="Verkliga GIS-indata verifierade för "+fmt(nCells,0)+
      " celler i det valda urvalet. Åldersgrupper är från 2010 års MODELL, inte fältålder. "+
      "Årsserier är scenarier, inte observerad biomassa. MAE-tabellen gäller HELA "+
      "skogsurvalet, "+fmt(n,0)+" jämförbara celler mot en annan modellerad 2010-källa.";
  }
  fetch("data/biomass_a0_a2_locked_experiment_339.json",{cache:"no-store"})
    .then(res=>{if(!res.ok)throw new Error("Numerisk originaldatakörning saknas (HTTP "+res.status+").");return res.json()})
    .then(data=>{
      source=verify(data);
      anchorChoice.addEventListener("change",render);
      scenarioChoice.addEventListener("change",render);
      ageChoice.addEventListener("change",render);
      render();
    })
    .catch(error=>{
      status.textContent="A0–A2 är ännu inte verifierad och visas därför inte: "+error.message;
      anchorChoice.disabled=true;
      scenarioChoice.disabled=true;
      ageChoice.disabled=true;
    });
})();
