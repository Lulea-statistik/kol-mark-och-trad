/* Visualise real same-cell 2010 vs 2015 species weighting SENSITIVITY.
 * This is not biological growth or a new numerical v2 registered on v1 cells.
 * Values are read only from a successfully audited, public aggregate JSON file.
 */
(()=>{
'use strict';
const byId=id=>document.getElementById(id);
const status=byId('speciesWeightSensitivityStatus');
const kind=byId('speciesWeightSensitivityHarvest');
const scenario=byId('speciesWeightSensitivityScenario');
const detail=byId('speciesWeightSensitivityDetails');
if(!status||!kind||!scenario||!detail)return;
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
const pf=new Intl.NumberFormat('sv-SE',{minimumFractionDigits:2,maximumFractionDigits:2});
const fmt=x=>Number.isFinite(x)?nf.format(x):'–';
const pct=x=>Number.isFinite(x)?pf.format(x*100)+' %':'–';
const years=Array.from({length:16},(_,i)=>2003+i);
const classes={
  no_registered_2011_2018:'Ingen registrerad avverkning 2011–2018',
  registered_2011_2015_only:'Registrerad 2011–2015',
  registered_2016_2018_only:'Registrerad 2016–2018',
  registered_both_2011_2015_and_2016_2018:'Registrerad båda perioderna'
};
let result,rawChart,changeChart;
const color={old:'#a65447',new:'#26729c'};
function option(element,value,label){
  const node=document.createElement('option');
  node.value=value;node.textContent=label;element.appendChild(node);
}
function baseChart(id,ytitle){
  const canvas=byId(id);
  if(!canvas||!window.Chart)throw Error('Diagram eller Chart.js saknas');
  return new Chart(canvas,{
    type:'line',data:{labels:years,datasets:[]},
    options:{
      responsive:true,maintainAspectRatio:false,
      plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
        label:ctx=>ctx.dataset.label+': '+fmt(ctx.parsed.y)+' ton TS',
        title:items=>'År '+items[0].label
      }}},
      scales:{
        x:{title:{display:true,text:'År'},ticks:{maxTicksLimit:9}},
        y:{title:{display:true,text:ytitle},ticks:{callback:v=>fmt(v)}}
      }
    }
  });
}
function valueAt(anchor,mass,g,year){
  if(year>anchor)return null;
  const estimate=mass-(anchor-year)*g;
  return estimate>=0?estimate:null;
}
function makeSeries(anchor,mass,g){
  return years.map(y=>valueAt(anchor,mass,g,y));
}
function draw(){
  const h=kind.value,s=scenario.value;
  const group=result.species_weight_sensitivity_same_cells[h];
  if(!group)throw Error('Saknar jämförbar avverkningsgrupp');
  const current=group.illustrative_only[s];
  if(!current)throw Error('Saknar scenario');
  const oldG=current.assumed_annual_gain_old_2010_species_tTS;
  const newG=current.assumed_annual_gain_new_2015_species_tTS;
  const lines=[],deltas=[];
  for(const anchor of [2015,2018]){
    const mass=group['same_cell_biomass_anchor_'+anchor+'_tTS'];
    const a=makeSeries(anchor,mass,oldG);
    const b=makeSeries(anchor,mass,newG);
    for(const [which,arr] of [['old',a],['new',b]]){
      lines.push({label:'Ankare '+anchor+' · '+(which==='old'?'2010 års artandel':'2015 års artandel'),
        data:arr,borderColor:color[which],backgroundColor:color[which],
        borderDash:anchor===2015?[6,4]:[],
        borderWidth:anchor===2018?3:2,pointRadius:0,spanGaps:false,tension:0});
    }
    const ds=years.map((y,i)=>a[i]===null||b[i]===null?null:b[i]-a[i]);
    deltas.push({label:'Från '+anchor+': 2015-andel minus 2010-andel',
      data:ds,borderColor:anchor===2015?'#26729c':'#a65447',
      backgroundColor:anchor===2015?'#26729c':'#a65447',
      borderWidth:2,pointRadius:0,spanGaps:false,tension:0});
  }
  rawChart.data.datasets=lines;rawChart.update();
  changeChart.data.datasets=[
    ...deltas,{label:'Ingen skillnad',data:years.map(()=>0),
      borderColor:'#777',borderDash:[5,5],borderWidth:1,
      pointRadius:0,spanGaps:false}];
  changeChart.update();
  const gdelta=newG-oldG;
  const a15=current.backcast_sensitivity_same_anchor_same_cells['2015'];
  const a18=current.backcast_sensitivity_same_anchor_same_cells['2018'];
  status.textContent='Urval: '+fmt(group.cells)+' gemensamma celler ('+
    fmt(group.area_ha)+' ha). Granandel från 2010 års modell: '+
    pct(group.mean_old_2010_model_spruce_share)+'; från 2015 års modell: '+
    pct(group.mean_new_2015_model_spruce_share)+'.';
  detail.textContent='Förändring av antagen årlig nettoökning när enbart artandelen byts: '+
    fmt(gdelta)+' ton TS/år. Skillnad i bakåträknat scenario år 2003: '+
    fmt(a15.difference_new_minus_old_2003_tTS)+' ton TS (2015-ankare) och '+
    fmt(a18.difference_new_minus_old_2003_tTS)+' ton TS (2018-ankare). '+
    'Negativa beräknade biomassanivåer visas som saknade. '+
    '2010 års trädslagsmodell är en osäker historisk referens, aldrig facit. '+
    'Urvalet är inte samma som v1 och skillnaderna får inte tolkas som ny validerad v2 eller uppmätt skogstillväxt.';
}
async function run(){
  const response=await fetch('data/biomass_species_weight_sensitivity_190.json',{cache:'no-store'});
  if(!response.ok)throw Error('Aggregatet är ännu inte publicerat (HTTP '+response.status+').');
  result=await response.json();
  if(result.status!=='REAL_SAME_CELL_2010_VS_2015_SPECIES_ASSUMPTION_SENSITIVITY_NOT_GROWTH'||
     result.analysis_crs!=='EPSG:3006'||result.cell_size_m!==25||
     result.scenario_comparable_with_v1_original_population!==false||
     result['2010_biomass_used_as_calibration_or_target']!==false||
     result.new_versioned_biomass_v2_created!==false)
    throw Error('Saknad metod- eller säkerhetsdeklaration i datakällan');
  const groups=result.species_weight_sensitivity_same_cells;
  for(const [code,label] of Object.entries(classes))if(groups[code]?.cells>0)option(kind,code,label);
  for(const [code,label] of [['central','Bas'],['low','Låg'],['high','Hög']])option(scenario,code,label);
  if(!groups.no_registered_2011_2018)throw Error('Huvudgruppen utan registrerad avverkning saknas');
  kind.value='no_registered_2011_2018';scenario.value='central';
  rawChart=baseChart('speciesWeightSensitivityLines','Ton TS (endast illustrativ beräkning)');
  changeChart=baseChart('speciesWeightSensitivityDelta','Skillnad ton TS (2015-andel minus 2010-andel)');
  kind.addEventListener('change',draw);scenario.addEventListener('change',draw);
  draw();
}
run().catch(error=>{
  status.textContent='Känslighetsdiagram kan ännu inte visas: '+error.message;
  status.setAttribute('role','alert');
});
})();
