/* Historical biomass trajectories, assumptions first; no 2010 target fitting.
 * Only actual version snapshots produced by build_versioned_biomass_backcast_185
 * are plotted as separate version lines. Unchanged patches are tracked as QA
 * evaluations but must not be presented as numerical model improvements.
 */
(()=>{
'use strict';
const byId=id=>document.getElementById(id);
const status=byId('backcastVersionsStatus');
const cohort=byId('backcastVersionsCohort');
const scenario=byId('backcastVersionsScenario');
const detail=byId('backcastVersionsDetail');
const historyBody=byId('backcastVersionsTable');
if(!status||!cohort||!scenario||!detail||!historyBody)return;
const registryURL='data/backcast_model_versions.json';
const keys={low:'Låg',central:'Bas',high:'Hög'};
const nf=new Intl.NumberFormat('sv-SE',{maximumFractionDigits:0});
const num=v=>Number.isFinite(v)?nf.format(v):'–';
const decimal=v=>Number(v).toLocaleString('sv-SE',{maximumFractionDigits:3});
const style=['#236f98','#bd6435','#647d39','#7e5ea4','#87664c','#24958c','#ad426c','#555f81'];
const years=Array.from({length:16},(_,i)=>2003+i);
const plots={};
let ledger=null;
let fallback=false;

function option(select,value,label){
  const element=document.createElement('option');
  element.value=value;element.textContent=label;select.appendChild(element);
}
function curveFromSource(src){
  // Fallback before the first version-registry publication. The official
  // Python builder, not the browser, is authoritative for archived versions.
  const curves={};
  for(const [name,group] of Object.entries(src.cohorts)){
    const series={};
    for(const [sk,row] of Object.entries(group.scenario_backcast)){
      for(const anchor of [2015,2018]){
        const mass=group.modeled_mass_tTS[String(anchor)];
        const inc=row.assumed_annual_net_gain_tTS;
        series[sk+'_from_'+anchor]={
          anchor_year:anchor,scenario:sk,
          years:years.filter(y=>y<=anchor),
          ton_ts:years.filter(y=>y<=anchor).map(y=>{
            const value=mass-(anchor-y)*inc;
            return value<0?null:Math.round(value*1000)/1000;
          })
        };
      }
    }
    curves[name]={source_cell_count:group.cell_count,source_area_ha:group.area_ha,
      archived_2010_model_reference_tTS:group.modeled_mass_tTS['2010'],
      series};
  }
  return {curves};
}
function loadJson(url){
  return fetch(url,{cache:'no-store'}).then(r=>{
    if(!r.ok)throw Error('HTTP '+r.status+' för '+url);
    return r.json();
  });
}
function makeChart(id){
  const el=byId(id);
  if(!el||typeof Chart==='undefined')throw Error('Chart.js saknas');
  return new Chart(el,{
    type:'line',
    data:{labels:years,datasets:[]},
    options:{
      responsive:true,maintainAspectRatio:false,
      interaction:{mode:'nearest',intersect:false},
      plugins:{
        legend:{position:'bottom',labels:{boxWidth:17}},
        tooltip:{callbacks:{
          label:context=>context.dataset.label+': '+num(context.parsed.y)+' ton TS',
          title:items=>'År '+items[0].label
        }}
      },
      scales:{
        x:{title:{display:true,text:'År'},ticks:{maxTicksLimit:9}},
        y:{title:{display:true,text:'Ton torrsubstans (illustrativt)'},
           ticks:{callback:value=>num(value)}}
      }
    }
  });
}
function pairedAnchorDelta(version,cohortName,scenarioKey){
  // Both anchors are separately modelled with their own source-year masses.
  // Compare only the *identical calendar years* 2003..2015.
  const from2015=readPoints(version,cohortName,scenarioKey+'_from_2015');
  const from2018=readPoints(version,cohortName,scenarioKey+'_from_2018');
  if(!from2015||!from2018)return null;
  const delta=Array(16).fill(null);
  for(let i=0;i<16;i++){
    const year=years[i],a=from2015[i],b=from2018[i];
    if(year>2015)continue;
    if(a!==null && b!==null && Number.isFinite(a) && Number.isFinite(b))
      delta[i]=b-a;
  }
  return delta;
}
function renderAnchorDisagreement(cohortName,scenarioKey){
  const versions=ledger.versions;
  const datasets=[];
  let latest=null;
  for(const [i,v] of versions.entries()){
    const data=pairedAnchorDelta(v,cohortName,scenarioKey);
    if(!data)continue;
    if(i===versions.length-1)latest=data;
    datasets.push({
      label:versionLabel(v)+': 2018-ankare minus 2015-ankare',
      data,borderColor:style[i%style.length],backgroundColor:style[i%style.length],
      borderWidth:i===versions.length-1?3:2,
      borderDash:i===versions.length-1?[]:[5,4],
      pointRadius:0,spanGaps:false,tension:0
    });
  }
  datasets.push({label:'Samma resultat från båda ankare (0)',
    data:years.map(y=>y<=2015?0:null),
    borderColor:'#727b7a',borderDash:[5,4],borderWidth:1,
    pointRadius:0,spanGaps:false});
  plots.anchor.data.datasets=datasets;
  plots.anchor.update();
  const status=byId('backcastAnchorDifferenceStatus');
  if(status){
    const finite=latest?.filter(Number.isFinite)||[];
    if(!finite.length){
      status.textContent='Inga gemensamt giltiga år för båda ankaren. Värden redovisas inte som noll.';
      return;
    }
    const a=latest[0],b=latest[2010-2003],end=latest[2015-2003];
    status.textContent='Senaste versionskurvans skillnad (2018-ankare minus 2015-ankare): '+
      'år 2003 '+num(a)+' ton TS, år 2010 '+num(b)+
      ' ton TS, år 2015 '+num(end)+' ton TS. '+
      'Detta är skillnad mellan två antagandebaserade scenarier på samma befintliga cellpopulation, inte valideringsfel mot verklig biomassa. '+
      'De ursprungliga scenariernas trädslagsvikter kommer från 2010-modellen och är inte oberoende av den osäkra referensen.';
  }
}
function renderRevisionConvergence(){
  const evaluations=ledger.evaluations||[];
  const byVersion=new Map(ledger.versions.map(v=>[v.id,v]));
  const labels=[],values=[],kinds=[];
  for(const entry of evaluations){
    labels.push(entry.pr?'PR #'+entry.pr:entry.commit.slice(0,7));
    let metric=entry.max_absolute_numeric_change_tTS;
    if(entry.status==='INITIAL_MODEL'){
      metric=null;
    }else if(entry.status==='UNCHANGED_NUMERIC_MODEL'){
      metric=0;
    }else if(entry.status==='CHANGED_NUMERIC_MODEL' && metric===undefined){
      // The first published version registry did not store this property:
      // reconstruct it only from an already archived numerical comparison.
      const current=byVersion.get(entry.plotted_version_id);
      metric=current?.changes_from_previous?.max_abs_tTS??null;
    }
    if(metric!==null && (typeof metric!=='number'||!Number.isFinite(metric)||metric<0))
      throw Error('Ogiltig versionsavvikelse i historiken');
    values.push(metric===undefined?null:metric);
    kinds.push(entry.status);
  }
  plots.convergence.data.labels=labels;
  plots.convergence.data.datasets=[{
    label:'Största absoluta förändring mot föregående version (ton TS)',
    data:values,
    borderColor:'#275a79',backgroundColor:'#275a79',
    spanGaps:false,pointRadius:5,pointHoverRadius:7,
    borderWidth:2,tension:0
  }];
  plots.convergence.options.plugins.tooltip.callbacks.title=items=>{
    const i=items[0].dataIndex;
    const descriptions={
      INITIAL_MODEL:'Startmodell – ingen tidigare jämförelse',
      UNCHANGED_NUMERIC_MODEL:'Oförändrade beräknade tidsserier',
      CHANGED_NUMERIC_MODEL:'Numeriskt förändrad modell',
    };
    return labels[i]+': '+(descriptions[kinds[i]]||'Okänd status');
  };
  plots.convergence.options.scales.x.title.text='Utvärderad PR / commit';
  plots.convergence.update();
  const note=byId('backcastConvergenceNote');
  if(note){
    const changed=kinds.filter(k=>k==='CHANGED_NUMERIC_MODEL').length;
    const unchanged=kinds.filter(k=>k==='UNCHANGED_NUMERIC_MODEL').length;
    note.textContent='Utvärderingar: '+evaluations.length+
      '. Numeriskt förändrade modeller: '+changed+
      '. Oförändrade tidsserier: '+unchanged+
      '. Startversionen saknar differens och visas därför inte som en konstgjord nolla. '+
      'Ej jämförbara cellpopulationer visas utan differensvärde. '+
      'Låga förändringar mäter numerisk stabilitet, inte biologisk riktighet.';
  }
}
function makeConvergenceChart(){
  const el=byId('backcastVersionsConvergence');
  if(!el||typeof Chart==='undefined')throw Error('Diagram för versionskonvergens saknas');
  return new Chart(el,{
    type:'line',
    data:{labels:[],datasets:[]},
    options:{
      responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:false},tooltip:{callbacks:{
        label:ctx=>ctx.parsed.y===null?'Saknar jämförbar avvikelse':
          num(ctx.parsed.y)+' ton TS'
      }}},
      scales:{
        x:{title:{display:true,text:'Utvärderad PR / commit'},ticks:{maxRotation:60,minRotation:0}},
        y:{beginAtZero:true,title:{display:true,text:'Största absoluta ändring i ton TS'},
           ticks:{callback:value=>num(value)}}
      }
    }
  });
}
function readPoints(version,cohortName,key){
  const item=version.model.curves[cohortName]?.series[key];
  if(!item)return null;
  const vals=Array(16).fill(null);
  for(let i=0;i<item.years.length;i++){
    const yr=item.years[i];
    if(yr<2003||yr>2018)throw Error('Felaktigt årsintervall i versionsfil');
    vals[yr-2003]=item.ton_ts[i];
  }
  return vals;
}
function makeReference(cohortName){
  const value=ledger.versions.at(-1).model.curves[cohortName].archived_2010_model_reference_tTS;
  const vals=Array(16).fill(null);vals[7]=value;
  return {label:'2010: äldre modell (osäker referens)',
    data:vals,borderColor:'#9b5267',backgroundColor:'#9b5267',
    showLine:false,pointRadius:6,pointHoverRadius:8,
    pointStyle:'rectRot',borderWidth:0};
}
function versionLabel(version){
  return version.id+(version.pr?' · PR #'+version.pr:' · '+version.commit.slice(0,7));
}
function updateChart(chart,datasets){
  chart.data.datasets=datasets;
  chart.update();
}
function render(){
  const c=cohort.value,s=scenario.value;
  const versions=ledger.versions;
  if(!versions.length)throw Error('Inga beräknade modellversioner finns');
  for(const anchor of [2015,2018]){
    const datasets=[];
    for(const [i,version] of versions.entries()){
      const values=readPoints(version,c,s+'_from_'+anchor);
      if(!values)continue;
      datasets.push({label:versionLabel(version),
        data:values,borderColor:style[i%style.length],
        backgroundColor:style[i%style.length],
        borderDash:i===versions.length-1?[]:[5,4],
        borderWidth:i===versions.length-1?3:2,
        pointRadius:0,pointHoverRadius:5,
        spanGaps:false,tension:0});
    }
    datasets.push(makeReference(c));
    updateChart(plots[anchor],datasets);
  }
  const last=versions.at(-1);
  const deltaData=[];
  const curveModel=last.model.curves[c];
  for(const anchor of [2015,2018]){
    const key=s+'_from_'+anchor;
    const d=last.changes_from_previous?.by_cohort?.[c]?.[key];
    if(d){
      const vals=Array(16).fill(null);
      d.years.forEach((y,i)=>{vals[y-2003]=d.delta_tTS[i];});
      deltaData.push({label:'Från '+anchor+' – senaste mot föregående',
        data:vals,borderColor:anchor===2015?'#236f98':'#bd6435',
        borderWidth:2,pointRadius:0,spanGaps:false,tension:0});
    }
  }
  deltaData.push({label:'Oförändrat (0 ton TS)',
    data:years.map(()=>0),borderColor:'#6f7877',
    borderDash:[5,5],borderWidth:1,pointRadius:0});
  updateChart(plots.delta,deltaData);
  renderRevisionConvergence();
  renderAnchorDisagreement(c,s);
  const unchanged=ledger.evaluations.filter(x=>x.status==='UNCHANGED_NUMERIC_MODEL').length;
  status.textContent=(fallback?'Förhandsvy utan publicerad versionshistorik. ':'')+
     versions.length+' numeriskt skilda modellversioner; '+
     unchanged+' utvärderade kodändringar utan förändring av beräknade kurvor. '+
     'Visar '+keys[s].toLowerCase()+'scenario, '+num(curveModel.source_area_ha)+
     ' ha på samma utvalda celler. Alla linjer är illustrativa, inte verifierad faktisk tillväxt.';
  const compared=last.changes_from_previous;
  detail.textContent=compared?
    'Senaste numeriska ändring mot föregående version: högsta absoluta årsavvikelse '+
    num(compared.max_abs_tTS)+' ton TS över jämförbara år och scenarier. '+
    'En liten skillnad visar modellkonvergens, men inte att modellen är biologiskt korrekt.':
    'Endast en numeriskt skild version finns. Skillnadsdiagrammet saknar föregående modell och visar därför enbart nollinjen. '+
    'När en senare metodändring ger en ny tidsserie visas den automatiskt här.';
  historyBody.replaceChildren();
  for(const version of versions){
    const tr=document.createElement('tr');
    const delta=version.changes_from_previous;
    const columns=[
      versionLabel(version),
      version.registered_utc?.slice(0,10)||'–',
      delta?num(delta.max_abs_tTS):'Första versionen',
      version.fingerprint.slice(0,10),
    ];
    for(const v of columns){const td=document.createElement('td');td.textContent=v;tr.appendChild(td);}
    historyBody.appendChild(tr);
  }
  for(const entry of ledger.evaluations.filter(x=>x.status==='UNCHANGED_NUMERIC_MODEL').slice(-5)){
    const tr=document.createElement('tr');
    for(const value of [
      (entry.pr?'PR #'+entry.pr:'Commit '+entry.commit.slice(0,7))+' (oförändrad)',
      entry.checked_utc?.slice(0,10)||'–','0',entry.fingerprint.slice(0,10)
    ]){const td=document.createElement('td');td.textContent=value;tr.appendChild(td);}
    historyBody.appendChild(tr);
  }
}
async function init(){
  if(!window.Chart)throw Error('Diagrammotorn kunde inte laddas');
  let data;
  try{
    data=await loadJson(registryURL);
    if(data.status!=='ILLUSTRATIVE_VERSIONED_BACKCAST_2003_2018_NOT_BIOLOGICALLY_CALIBRATED')
      throw Error('Okänd versionsstatus');
    if(data.analysis_crs!=='EPSG:3006'||data.analysis_cell_m!==25)
      throw Error('Avvikande koordinatsystem');
    if(!Array.isArray(data.versions)||!data.versions.length||!Array.isArray(data.evaluations))
      throw Error('Versionshistoriken är tom');
    if(data.no_artificial_biomass_2003_2010_published!==true)
      throw Error('Publiceringsspärr för historisk biomassa saknas');
    for(const v of data.versions){
      if(v.model['2010_reference_is_not_ground_truth']!==true ||
         v.model['2010_reference_not_used_as_model_anchor_or_fit']!==true)
        throw Error('2010-källan saknar referensspärr');
    }
  }catch(error){
    const src=await loadJson('data/bonitet_bakatrakning_scenarier.json');
    if(src.status!=='ILLUSTRATIVE_NOT_FIELD_CALIBRATED'||src.crs!=='EPSG:3006')
      throw Error('Kunde inte läsa en giltig scenariofil: '+error.message);
    fallback=true;
    data={versions:[{id:'Förhandsmodell',commit:'ej-registrerad',model:curveFromSource(src),
                     changes_from_previous:null}],
          evaluations:[]};
  }
  ledger=data;
  for(const name of Object.keys(ledger.versions.at(-1).model.curves)){
    const label={age_ge20:'Ålder ≥20 år',age_ge60:'Ålder ≥60 år',
                 age_ge80:'Ålder ≥80 år',age_ge100:'Ålder ≥100 år'}[name]||name;
    option(cohort,name,label);
  }
  for(const name of ['central','low','high'])option(scenario,name,keys[name]);
  cohort.value='age_ge20';scenario.value='central';
  plots[2015]=makeChart('backcastVersions2015');
  plots[2018]=makeChart('backcastVersions2018');
  plots.delta=makeChart('backcastVersionsDelta');
  plots.convergence=makeConvergenceChart();
  plots.anchor=makeChart('backcastAnchorDifferenceChart');
  cohort.addEventListener('change',render);
  scenario.addEventListener('change',render);
  render();
}
init().catch(error=>{status.textContent='Versionsdiagram kan inte visas: '+error.message;
 status.setAttribute('role','alert');});
})();
