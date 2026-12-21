import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const read=f=>fs.readFileSync(path.join(root,'docs',f),'utf8');
const data=f=>JSON.parse(read('data/'+f));
const whole=data('avverkning_rutnatsanalys_2003_2018.json');
const source=data('biomass_harvest_2003_2018_349.json');
const model=data('historical_model_decision_363.json');
const fixed=data('biomass_full_forest_locked_anchor_backcast_275.json');
const legacy=data('modelled_biomass_series_2000_2018.json');
const city=data('historical_forest_mask_gate_350.json');
const match=(arr,f)=>{const a=arr.filter(f);assert.equal(a.length,1);return a[0]};
const near=(a,b)=>assert.ok(Math.abs(a-b)<0.001,`Mismatch: ${a} vs ${b}`);
assert.equal(whole.crs,'EPSG:3006');
for(const x of [source,model,fixed,city]){assert.equal(x.analysis_crs,'EPSG:3006');assert.equal(x.cell_size_m,25)}
assert.equal(whole.cell_size_m,25);
assert.equal(whole.inside_boundary_cells,city.full_Lulea_target_grid_cells);
assert.equal(whole.cells_with_recorded_harvest,city.dated_harvest_spatial_union_cells_whole_municipal_grid);
assert.equal(source.fixed_unharvested_2003_2018_A0_A2_cells,fixed.locked_2003_2018_no_registered_harvest_cells);
assert.equal(source.source_harvest_events_measured_biomass_removed,false);
assert.equal(source.V2_proxy_can_be_added_to_fixed_A0_A2,false);
assert.equal(model.V2_V3_changed,false);
assert.equal(legacy.status,'EXPLORATORY_MODEL_NOT_A_VALIDATED_BIOMASS_TIMESERIES');
// Execute actual browser chart logic with a minimal DOM/Chart test double. No network or pixel rendering.
const elements=new Map();
const el=id=>{if(!elements.has(id))elements.set(id,{textContent:'',value:'',children:[],listeners:{},classList:{add(){}},addEventListener(k,f){this.listeners[k]=f},replaceChildren(){this.children=[]},appendChild(n){this.children.push(n)}});return elements.get(id)};
el('harvest293Anchor').value='2018';el('harvest293Scenario').value='central';el('harvest294Age').value='80';
let chart;
class Chart{constructor(canvas,o){this.data=o.data;chart=this}update(){}}
const env={document:{getElementById:el,createElement:n=>el(Symbol(n))},window:{Chart},Chart,fetch:async url=>({ok:true,json:async()=>JSON.parse(read(url))}),console};
vm.runInNewContext(read('biomass-harvest-versions-293.js'),env);
await new Promise(r=>setImmediate(r));
assert.ok(chart&&el('harvest293Anchor').listeners.change,el('harvest293Status').textContent);
const annual=[];
let comparisons=0,maxV3Diff=0;
for(const anchor of [2015,2018]){
 el('harvest293Anchor').value=String(anchor);
 for(const scenario of ['low','central','high']){
  el('harvest293Scenario').value=scenario;
  el('harvest293Scenario').listeners.change();
  assert.equal(chart.data.labels.length,anchor-2003+1);
  for(let i=0;i<chart.data.labels.length;i++){
   const year=chart.data.labels[i];
   const r=match(source.annual,x=>x.source_anchor===anchor&&x.target_year===year);
   const v=chart.data.datasets.map(d=>d.data[i]*1e6);
   const a=r.scenarios[scenario];
   near(v[0],a.unchanged_event_clear_illustrative_tTS);
   near(v[2],a.same_scenario_with_preharvest_cut_proxy_illustrative_tTS);
   near(v[2]-v[0],a.increment_from_cut_cell_proxy_tTS_not_observed);
   comparisons++;
   if(scenario!=='central')continue;
   const md=match(model.V3_existing_scenarios,x=>x.anchor===anchor&&x.year===year);
   assert.equal(md.cut_cells,r.registered_later_cut_cells);
   maxV3Diff=Math.max(maxV3Diff,Math.abs(v[3]-md.total_tTS_assumed.V3_80));
   near(md.total_tTS_assumed.V3_80-v[0],md.cut_tTS_assumed.V3_80);
   const w=year===anchor?0:match(whole.backcast_route_screening,x=>x.anchor_year===anchor&&x.target_year===year).dated_harvest_between_target_and_anchor_cells;
   assert.ok(w>=r.registered_later_cut_cells);
   assert.equal(r.registered_later_cut_area_ha,r.registered_later_cut_cells*.0625);
   annual.push({anchor,year,whole_dated_cells:w,whole_dated_ha:w*.0625,in_model_dated_cells:r.registered_later_cut_cells,in_model_dated_ha:r.registered_later_cut_area_ha,outside_model_dated_ha:(w-r.registered_later_cut_cells)*.0625,represented_pct:w?100*r.registered_later_cut_cells/w:null,V0_tTS_assumed:v[0],V1_tTS_assumed:v[1],V2_tTS_assumed:v[2],V3_80_chart_tTS_assumed:v[3],V3_80_decision_tTS_assumed:md.total_tTS_assumed.V3_80,V2_increment_tTS_assumed:v[2]-v[0],V2_increment_pct_of_V0:v[0]?100*(v[2]-v[0])/v[0]:null,V3_increment_tTS_assumed:v[3]-v[0]});
  }
 }
}
assert.equal(comparisons,87);
// Ensure main page provides the actual source routes. Raw/legacy and locked plots are not harvest-corrected totals.
for(const [f,s] of [['index.html','home-summary.js'],['index.html','home-age-sis.js'],['biomass-model-decision.html','biomass-harvest-versions-293.js'],['biomass-trend.html','biomass-trend-history.js']])assert.ok(read(f).includes(s),f+' lacks '+s);
const report={status:'PUBLISHED_CHART_CODE_RECONCILED_HARVEST_COVERAGE_372_NOT_FIELD_STOCK',analysis_crs:'EPSG:3006',cell_size_m:25,actual_chart_code_executed_with_test_double:true,live_page_render_tested:false,comparisons_V0_V2:comparisons,max_chart_V3_80_vs_363_abs_tTS:maxV3Diff,whole_2003_2018_dated_union_ha:city.dated_harvest_spatial_union_ha_whole_municipal_grid,whole_undated_cells:whole.cells_in_undated_harvest_polygon,whole_multiple_year_cells:whole.cells_in_more_than_one_recorded_year,locked_no_registered_harvest_cells:fixed.locked_2003_2018_no_registered_harvest_cells,legacy_common_cells:legacy.common_valid_cells,annual,limits:['Same target/anchor calendar window, undated cells excluded in both masks.','Outside-model area is registered event footprint, not measured felled biomass, not proof of forest extent or a missing stock at target date.','2018 strict forest and product validity change coverage. Gallring, unregistered events, 2000-2002, scan-date and regrowth gaps remain.','V3 cumulative mask differences identify the last registered event in the window, not the first for repeat-cut cells. No numerical changes.','V0–V3 are illustrative, not verified historical municipal stock.']};
const output=JSON.stringify(report,null,2)+'\n';
const target=path.join(root,'docs/data/published_harvest_audit_372.json');
if(process.argv.includes('--check')){assert.equal(fs.readFileSync(target,'utf8'),output);console.log('PASS: 87 V0/V2 chart rows and annual footprint reconciliation')}else{fs.writeFileSync(target,output);console.log('Generated 372 audit; V3 max absolute discrepancy:',maxV3Diff)}
