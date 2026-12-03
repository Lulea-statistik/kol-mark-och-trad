'use strict';
(async function () {
  const selector=document.getElementById('harvest'), status=document.getElementById('status');
  const body=document.getElementById('rows'), chart=document.getElementById('chart');
  const fmt=(n,d=1)=>n===null||n===undefined||!Number.isFinite(n)?'–':new Intl.NumberFormat('sv-SE',{minimumFractionDigits:d,maximumFractionDigits:d}).format(n);
  const el=(name,attrs={},value)=>{const n=document.createElementNS('http://www.w3.org/2000/svg',name);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));if(value!==undefined)n.textContent=value;return n};
  const label=r=>r.G_raw_upper_exclusive===null?'≥'+r.G_raw_lower:r.G_raw_lower+'–'+r.G_raw_upper_exclusive;
  let data;
  try {
    const response=await fetch('data/biomass_basal_vs_biomass_same_cells_215.json',{cache:'no-cache'});
    if(!response.ok)throw new Error('HTTP '+response.status);
    data=await response.json();
    if(data.analysis_crs!=='EPSG:3006'||data.matched_cells!==132527||data.new_model_v2_created!==false||!Array.isArray(data.rows)||data.rows.reduce((s,r)=>s+r.cells,0)!==data.matched_cells)throw new Error('Källfilens population eller metodmarkörer kan inte verifieras');
  }catch(error){status.textContent='Kunde inte visa verifierade resultat: '+error.message;return}
  function render(){
    const rows=data.rows.filter(r=>r.harvest_class===selector.value);
    const sum=rows.reduce((s,r)=>s+r.cells,0);
    status.textContent=fmt(sum,0)+' celler · '+fmt(sum*0.0625,2)+' ha i vald avverkningskategori. Endast klassmedel, inte cellvärden.';
    body.replaceChildren();
    rows.forEach(r=>{const tr=document.createElement('tr');[label(r),fmt(r.cells,0),fmt(r.area_ha,2),fmt(r.mean_G_raw,2),fmt(r.mean_biomass2015_source_density,2),fmt(r.mean_biomass2018_source_density,2),fmt(r.mean_2018_minus_2015_model_product_difference_density,2)].forEach(s=>{const td=document.createElement('td');td.textContent=s;tr.append(td)});body.append(tr)});
    const width=920,height=370,left=74,right=26,top=32,bottom=70;
    const plotW=width-left-right,plotH=height-top-bottom;
    const valid=rows.filter(r=>r.cells>0);
    const values=valid.flatMap(r=>[r.mean_biomass2015_source_density,r.mean_biomass2018_source_density]).filter(Number.isFinite);
    const ymax=Math.max(10,...values)*1.12;
    const x=i=>left+(i+.5)*plotW/8;
    const y=v=>top+plotH-(v/ymax)*plotH;
    const svg=el('svg',{viewBox:'0 0 '+width+' '+height,role:'img','aria-label':'Modellerad biomassatäthet för valda grundyteklasser 2015 och 2018'});
    [0,.25,.5,.75,1].forEach(t=>{const yy=top+plotH*(1-t);svg.append(el('line',{x1:left,y1:yy,x2:width-right,y2:yy,stroke:'#dce4e2'}));svg.append(el('text',{x:left-12,y:yy+4,'text-anchor':'end',fill:'#334d47','font-size':13},fmt(ymax*t,0)))});
    rows.forEach((r,i)=>{svg.append(el('text',{x:x(i),y:height-bottom+24,'text-anchor':'middle',fill:'#334d47','font-size':13},label(r)))});
    [['mean_biomass2015_source_density','#236b62'],['mean_biomass2018_source_density','#b26c35']].forEach(([key,color])=>{
      let segment=[];
      const flush=()=>{if(segment.length>1)svg.append(el('polyline',{points:segment.map(v=>v.join(',')).join(' '),fill:'none',stroke:color,'stroke-width':3}));segment=[]};
      rows.forEach((r,i)=>{const v=r[key];if(r.cells===0||!Number.isFinite(v)){flush();return}segment.push([x(i),y(v)]);svg.append(el('circle',{cx:x(i),cy:y(v),r:4.5,fill:color}))});flush();
    });
    svg.append(el('text',{x:left,y:15,fill:'#334d47','font-size':13},'Modellproduktens biomassatäthetsvärde'));
    chart.replaceChildren(svg);
  }
  selector.addEventListener('change',render);render();
})();
