// Builds a static decision summary from already published source aggregates.
// No new raster/model run, source data change or external dependency.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = (file) => JSON.parse(readFileSync(resolve(root, 'docs/data', file), 'utf8'));
const d = read('historical_model_decision_363.json');
const a = read('preharvest_age_weight_357.json');
const o = read('osi_historical_age_367.json');
const g = read('osi_gap_support_368.json');
const require = (ok, message) => { if (!ok) throw new Error(message); };
const close = (x,y,t=1e-8) => Number.isFinite(x) && Number.isFinite(y) && Math.abs(x-y)<=t;
require(d.status==='HISTORICAL_MODEL_DECISION_AND_OPPORTUNITY_COST_363_NOT_NEW_V4' && !d.physical_V4_authorized && !d.V2_V3_changed, 'Unexpected #363 source');
require(a.status==='REAL_TIME_STAND_AGE_WEIGHT_AND_V3_TRANSFER_SENSITIVITY_357_NOT_FIELD_VALIDATED' && !a.field_accuracy_verified && !a.physical_V4_authorized && a.analysis_crs==='EPSG:3006' && a.full_grid_warp, 'Unexpected #357 source');
require(o.status==='REAL_OSI_INCREMENTAL_HISTORICAL_SLU_AGE_367_NOT_FIELD_VALIDATION' && g.status==='REAL_OSI_GAP_SUPPORT_368_NOT_IMPUTED_FOREST_OR_BIOMASS', 'Unexpected ÖSI source');
require(o.native_epsg===3021 && g.native_epsg===3021 && o.point_epsg===3006 && g.point_epsg===3006 && g.cell_m===25 && o.osi_zip_sha256===g.osi_sha256 && o.boundary_sha256===g.boundary_sha256, 'Unmatched source and CRS');
require(Object.entries(o.raster_hashes).every(([k,v])=>g.raster_hashes[k]===v), 'Unmatched raster hashes');
require(d.decision.keep_V3_unchanged && d.decision.age_summary_primary==='B' && d.decision.age_summary_sensitivity.includes('F') && d.decision.historical_level_primary_diagnostic==='S1' && d.decision.historical_trend_primary_diagnostic==='S1_common3' && d.decision.pause_unvalidated_physical_model_iterations, 'Decision changed: reassess');
require(d.historical_level_sensitivity.map(x=>x.year).join(',')==='2000,2005,2010' && a.annual.map(x=>x.year).join(',')===Array.from({length:16},(_,i)=>2003+i).join(','), 'Unexpected years');
for (const x of d.historical_level_sensitivity) require(x.S0_available<=x.S1_available && x.S1_available<=x.S2_available && x.S1_common<=x.S1_available && x.S1_missing_area_ha>=0, 'Inconsistent populations');
const max = key => Math.max(...d.V3_existing_scenarios.map(x=>x[key]).filter(Number.isFinite));
require(close(max('max_total_fraction_vs_80'),d.max_total_fraction_vs_V3_80) && close(max('max_cut_fraction_vs_80'),d.max_cut_fraction_vs_V3_80) && d.max_total_fraction_vs_V3_80<d.pragmatic_total_threshold && d.max_cut_fraction_vs_V3_80<d.pragmatic_cut_threshold, 'Reconsider V3 margin');
for (const x of d.V3_existing_scenarios) {
  const maxRelative = (s) => Math.max(...Object.entries(s).filter(([k])=>k!=='V3_80').map(([,v])=>Math.abs(v-s.V3_80)/s.V3_80));
  require(close(maxRelative(x.total_tTS_assumed), x.max_total_fraction_vs_80), 'V3 total mismatch');
  require(x.cut_tTS_assumed.V3_80===0 ? x.max_cut_fraction_vs_80===null : close(maxRelative(x.cut_tTS_assumed),x.max_cut_fraction_vs_80), 'V3 cut mismatch');
}
require(close(g.gap_with_positive_later_volume*g.cell_m*g.cell_m/10000,g.gap_positive_later_area_ha), 'Candidate area mismatch');
for (const x of Object.values(g.scenarios)) require(x.cells<=g.gap_with_positive_later_volume && close(x.cells*g.cell_m*g.cell_m/10000,x.nominal_ha) && close(100*x.cells/g.gap_with_positive_later_volume,x.percent_of_candidate,1e-5), 'Support area mismatch');
require(g.scenarios.direct_cell.cells===g.osi_candidate_direct_unique_cells, 'Direct support mismatch');
const c = o.supports['1'].comparisons;
const direct = g.scenarios.direct_cell;
const noRef = g.historical_gap_without_later_positive_reference;
require(close(noRef.unique_native_cells*g.cell_m*g.cell_m/10000,noRef.nominal_exact_cell_ha_not_verified_forest), 'Separate historical support mismatch');
const f = (v, digits=2) => v==null ? '–' : new Intl.NumberFormat('sv-SE',{minimumFractionDigits:digits,maximumFractionDigits:digits}).format(v);
const n = v => f(v,0);
const m = v => f(v/1e6);
const p = (v,digits=2) => f(100*v,digits)+' %';
const row = cells => '<tr>'+cells.map((v,i)=>i===0?'<th scope="row">'+v+'</th>':'<td>'+v+'</td>').join('')+'</tr>';
const table = (heads, rows, label) => '<div class="scroll"><table aria-label="'+label+'"><thead><tr>'+heads.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row).join('')+'</tbody></table></div>';
const s1 = d.historical_level_sensitivity;
const change = (i,j,k)=>p(s1[j][k]/s1[i][k]-1);
const rebound = d.hypothetical_rebound_sensitivity.filter(x=>x.scope==='no_registered');
const age = a.annual.map(x=>[x.year,...['B','E','F_time_only','F'].map(k=>f(x.same_support[k].mean_modelled_age_years,1)),n(x.same_support.B.cells)]);
const v3 = (anchor) => d.V3_existing_scenarios.filter(x=>x.anchor===anchor).map(x=>[x.year,...['V3_80','B','E','F'].map(k=>m(x.total_tTS_assumed[k])),p(x.max_total_fraction_vs_80,4)]);
const levels = s1.map(x=>[x.year,m(x.S0_available),m(x.S1_available),m(x.S2_available),m(x.S1_common),n(x.S1_missing_area_ha)]);
const full = s1.map(x=>[x.year,m(x.S1_available),m(x.S1_half_class_mean),m(x.S1_full_class_mean)]);
const supportKeys = [['Direkt, samma cell','direct_cell'],['Strikt ≤25 m','strict_gap_anchor_25m'],['Strikt ≤50 m','strict_gap_anchor_50m'],['Strikt ≤100 m','strict_gap_anchor_100m'],['Bred ≤25 m','any_osi_anchor_25m'],['Bred ≤50 m','any_osi_anchor_50m'],['Bred ≤100 m','any_osi_anchor_100m']];
const coverage = supportKeys.map(([name,key])=>{const x=g.scenarios[key];return [name,n(x.cells),f(x.nominal_ha),f(x.percent_of_candidate)+' %']});
function maeRow(name,x,base,plus,weight) {
  const b=x.metrics[base].mae, z=x.metrics[plus].mae;
  require(b>0 && Number.isFinite(z),'MAE missing');
  return [name,n(weight),f(b),f(z),p((b-z)/b)];
}
const general = [['2005 från 2000','2005_from_2000'],['2010 från 2000','2010_from_2000'],['2010 från 2005','2010_from_2005'],['2010 från 2000 och 2005','2010_from_2000_2005']].map(([label,key])=>maeRow(label,c[key],'slu_prior_calibrated','slu_prior_plus_osi',c[key].evaluated_rows));
const gap = [['2005 utan 2000','2005_age'],['2010 utan 2000','2010_age'],['2010 med SLU 2005','2010_age_with_2005_anchor']].map(([label,key])=>{const x=direct.reference_tests[key].equal_cell;return maeRow(label,x,'baseline','osi_mean',x.evaluated_cells)});
const html = [
'<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Historisk biomassa – samlat modellbeslut</title>',
'<style>:root{font:16px/1.55 system-ui,sans-serif;color:#17364a;background:#f4f7f9}body{max-width:1120px;padding:1.2rem;margin:auto}h1{line-height:1.15;font-size:clamp(1.7rem,4vw,2.4rem)}h2{font-size:1.35rem;margin-top:0}section{background:white;border:1px solid #d6e1e9;border-radius:12px;padding:1.15rem;margin:1.2rem 0}a{color:#08669b}a:focus-visible,summary:focus-visible{outline:2px solid #08669b;outline-offset:3px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:right;border-bottom:1px solid #dce5eb;padding:.55rem .65rem}th:first-child{text-align:left}tbody th{font-weight:500;white-space:nowrap}thead{background:#edf3f7}.warn{border-left:4px solid #b77c3e;background:#fff9ef;padding:.75rem}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.8rem}.metric{border:1px solid #cedce4;padding:.8rem;border-radius:8px}.metric strong{display:block;font-size:1.65rem;line-height:1.2}.note{color:#486270}summary{cursor:pointer;font-weight:600;margin:.6rem 0}nav{display:flex;flex-wrap:wrap;gap:.45rem 1rem}@media(max-width:600px){body{padding:.75rem}section{padding:.8rem}table{font-size:.87rem}}</style></head><body>',
'<nav aria-label="Huvudnavigation"><a href="index.html">Översikt</a><a href="biomass-trend.html">Biomassatrend</a><a href="biomass-model-decision.html">Modelljämförelser</a><a href="biomassa-historiskt-modellbeslut-363.html">Detaljerat beslut #363</a></nav>',
'<h1>Historisk biomassa – samlat modellbeslut</h1><p>Luleå kommun · 2000–2018 · sammanställning av tidigare numeriska kontroller, inte en ny skattning.</p>',
'<section><h2>Beslut efter #348–368</h2><p><strong>Behåll V3 oförändrad. Pausa generell fysisk V4-utveckling.</strong> Detta är ett arbetsbeslut om modell och redovisning, inte ett bevis för att V3 är närmast det verkliga historiska kolförrådet.</p><div class="cards">',
'<div class="metric"><strong>'+p(d.max_total_fraction_vs_V3_80,4)+'</strong>Största skillnaden i V3-total från prövade åldersalternativ</div>',
'<div class="metric"><strong>'+p(d.max_cut_fraction_vs_V3_80)+'</strong>Största skillnaden i V3:s avverkningskomponent</div>',
'<div class="metric"><strong>'+p(direct.cells/g.gap_with_positive_later_volume)+'</strong>Direkt ÖSI-stöd i definierade luckceller</div></div>',
'<p>Avverkningsålder: B (median av giltiga tidsframräknade ålderskällor) är huvudmåttet; E, F-tid och F är känsligheter. Befintliga V3-scenarier med 80-årsreferens behålls. A0 är referens för jämförelsen av A0–A2, inte verifierad fysisk vinnare. V2 och övriga publicerade modellvärden ändras inte.</p><p>Historiska nivåer: S1 som bredare stödscenario, S0 och S2 som urvalskänsligheter; samma giltiga treårsceller vid förändringsjämförelser. ÖSI behålls som separat historiskt punktstöd, inte som en generell utfyllnad.</p></section>',
'<section><h2>Historiska nivåer: markpopulation och bortfall</h2><p>Miljoner m³sk enligt källkonventionen, inte ton TS. S0 = strikt skog enligt NMD2018; S1 = även övrig trädtäckning och tillfälligt trädlös skog; S2 = dessutom historiskt positiv ålder och volym på annan/blandad mark. S2:s extra stöd varierar med år. Detta är inte verifierad historisk marktäckeklassning.</p>',
table(['År','S0','S1','S2','S1 samma celler','S1 saknad volym, ha'],levels,'Historiska virkesvolymer'),
'<p>På S1 är produktförändringen 2000–2005 '+change(0,1,'S1_available')+' i tillgängliga delsummor, mot '+change(0,1,'S1_common')+' på samma celler. För 2000–2010 är motsvarande '+change(0,2,'S1_available')+' och '+change(0,2,'S1_common')+'. Skillnaden kan bero på både täckning och produktmetodik. Ingen av serierna mäter i sig biologisk tillväxt.</p>',
'<details><summary>Alternativkostnad av saknad volym: klassmedelfyllning</summary><p>Hypotetiska scenarier med noll, halvt eller helt klassmedel för saknade celler; giltiga nollvärden kvarstår. Inte intervall för sann volym, inte huvudestimat.</p>',
table(['År','Tillgänglig delsumma','Halvt klassmedel','Helt klassmedel'],full,'Hypotetisk bortfallskänslighet'),'</details>',
'<p><a href="biomassa-historiska-scenarier-359.html">Fysisk biomassareferens och trädslagskänslighet #359</a> · <a href="biomassa-historisk-volym-tackning-360.html">Täckning #360</a></p></section>',
'<section><h2>Avverkningar, 2005 års metodbrott och åldersval</h2><p>Utförda registrerade avverkningar från 2003 beaktas (Avvdatum, inte ärendeår). Äldre eller oregistrerade ingrepp och lokala skanningsdatum är osäkra. Volymfall och samtidigt åldersomslag stödjer beståndsbyte, men återgång 2010 kan även peka på tillfällig produktavvikelse.</p><p>Hypotetisk återföring av 0/50/100 % av bruttominskningen på celler utan registrerad avverkning och med samtidig återgång i ålder och volym ger:</p>',
table(['Återförd andel','Hypotetisk volym 2005, milj. m³sk','Förändring 2000–2005'],rebound.map(x=>[p(x.fraction,0),m(x.hypothetical_2005_common_volume),f(x.hypothetical_change_pct)+' %']),'Hypotetisk återgångskänslighet'),
'<p>Inte en korrigering eller ett konfidensintervall. F dämpar avvikande senare källor utan att utesluta giltiga åldrar. 2006 är särskilt känsligt; B och F skiljer sig men ingen är fältverifierad. Nedan är medel av de respektive cellvisa metodskattningarna på samma stöd.</p>',
'<details><summary>Åldersskattningar 2003–2018, år</summary>',table(['Avverkningsår','B','E','F-tid','F','Giltiga celler'],age,'Avverkningsålder på matchat stöd'),'</details>',
'<p><a href="biomassa-avverkningsalder-viktning-357.html">Avverkningsålder #357</a> · <a href="biomassa-historisk-avverkning-volym-361.html">Avverkningsöverlapp #361</a> · <a href="biomassa-historisk-alder-volym-362.html">Åldersomslag #362</a></p></section>',
'<section><h2>V3: befintliga årsserier och marginalnytta</h2><p>Miljoner antagna ton TS i tidigare centrala V3-scenario. 2015 och 2018 är olika referensankare med respektive stöd; inte direkt jämförbara som kommunala totaler och inte jämförbara med S1:s virkesvolym ovan. Faktorer från åldersanalysen överförs per block och avverkningsår, inte med exakt cellmatchning.</p><p>Prövade åldersalternativ håller sig under tidigare pragmatiska marginalgränser '+p(d.pragmatic_total_threshold,0)+' för totalen och '+p(d.pragmatic_cut_threshold,0)+' för avverkningskomponenten. Det är beslutströsklar, inte validerade felgränser.</p>',
'<details open><summary>2018 som referensankare</summary>',table(['År','V3 80 år','B','E','F','Största totalavvikelse*'],v3(2018),'V3 med 2018-ankare'),'</details>',
'<details><summary>2015 som referensankare</summary>',table(['År','V3 80 år','B','E','F','Största totalavvikelse*'],v3(2015),'V3 med 2015-ankare'),'</details><p class="note">* Inkluderar även F-tid, se #363. Miljontal avrundade till två decimaler; den lilla skillnaden syns i procentkolumnen. Inga nya modellvärden eller sammanslagna ankare.</p></section>',
'<section><h2>ÖSI: inkludera information där den tillför något</h2><p>MAE är genomsnittlig absolut avvikelse i år mot senare modellerad SLU-ålder, inte mot observerad skogsålder. Testerna håller ute 20 km-block och jämför samma teststöd inom respektive rad.</p><h3>SLU finns redan (#367, punktposter)</h3>',
table(['Referens','Poster','Utan ÖSI','Med ÖSI','Minskad MAE'],general,'ÖSI marginalnytta med tidigare SLU'),
'<h3>SLU 2000 saknas (#368, direkt cellstöd)</h3>',
table(['Referens','Celler','Utan ÖSI','Med ÖSI','Minskad MAE'],gap,'ÖSI marginalnytta i dataluckor'),
'<p>ÖSI tillför signal när äldre SLU saknas, men när SLU 2005 redan finns kan tillägget öka felet. ÖSI:s historiska inventeringar är inte samtidiga med 2000; upprepade punkter, okänd beståndsgräns och senare ingrepp begränsar användningen.</p>',
'<p>Av '+n(g.gap_with_positive_later_volume)+' kandidatceller ('+f(g.gap_positive_later_area_ha)+' nominella ha) utan giltigt par ålder/volym 2000 och med senare positivt stöd:</p>',
table(['Stödscenario','Unika celler','Nominella ha','Andel'],coverage,'ÖSI täckning utan dubbelräkning'),
'<p>Strikt = källpunkt ligger själv i en 2000-lucka; bred = även punkter med giltig 2000-cell. Grannavstånd bevisar inte gemensamt bestånd. Utanför kandidatpopulationen finns dessutom '+n(noRef.unique_native_cells)+' unika celler med historisk punkt utan senare positivt stöd ('+f(noRef.nominal_exact_cell_ha_not_verified_forest)+' nominella ha). Bevara separat; inte verifierad historisk skogsareal.</p>',
'<p class="warn"><strong>Avvägning:</strong> att utesluta ÖSI helt förlorar dokumenterad historisk signal. Att använda 100 m eller summera rapporterad beståndsareal riskerar däremot felaktig tilldelning och dubbelräkning. Behåll direkt punktstöd och pröva strikt 25–50 m diagnostiskt, ingen automatisk fyllning. Bred 100 m är endast extrapolationskänslighet.</p>',
'<p><a href="https://github.com/Lulea-statistik/kol-mark-och-trad/blob/main/docs/biomassa-osi-lulea-365.md">ÖSI-källkontroll #365</a> · <a href="https://github.com/Lulea-statistik/kol-mark-och-trad/blob/main/docs/biomassa-osi-slu2000-366.md">SLU 2000 #366</a> · <a href="https://github.com/Lulea-statistik/kol-mark-och-trad/blob/main/docs/biomassa-osi-historisk-alder-367.md">Inkrementell marginalnytta #367</a> · <a href="https://github.com/Lulea-statistik/kol-mark-och-trad/blob/main/docs/biomassa-osi-dataluckor-368.md">Riktad täckning #368</a></p></section>',
'<section><h2>När ska beslutet öppnas igen?</h2><ul><li>Daterade oberoende fält- eller beståndsdata med känt ursprung, komponenter, enhet, geometri och målpopulation. Prioritera kommunens ursprungliga historiska inventeringar och Riksskogstaxeringens möjliga oberoende provytor.</li><li>Historiska ÖSI-beståndsgränser eller originalkartor kan ge geografiskt säkrare täckning; först då prövas ett arealbaserat scenario, utan automatisk fysisk kalibrering.</li><li>Fördefinierade geografiska testblock, jämförbarhet av biomassakomponenter, tidslinje och träningsoberoende. Jämför både fel och bortfall/alternativkostnad på samma stöd; visa robust nettoförbättring innan modell eller huvudvärden ändras.</li></ul><p>Stoppregeln gäller nya generella ovaliderade modellvarianter – inte insamling av nytt underlag, kvalitetskontroll eller redovisning av känsligheter. <a href="https://github.com/Lulea-statistik/kol-mark-och-trad/blob/main/docs/biomassa-oberoende-kallinventering-364.md">Källinventering och dataförfrågan #364</a> · <a href="biomassa-modellbeslut-stoppregel-348.html">Produktbeslut #348</a>.</p></section>',
'<footer><p class="note">Byggd från <a href="data/preharvest_age_weight_357.json">#357</a>, <a href="data/historical_model_decision_363.json">#363</a>, <a href="data/osi_historical_age_367.json">#367</a> och <a href="data/osi_gap_support_368.json">#368</a>. Historiska rasteranalyserna #357/#363 använder EPSG:3006, 25 m; #367/#368 använder SLU:s native EPSG:3021 och transformerade punkter. Inga nya geografiska beräkningar eller kartor i denna sammanställning.</p></footer></body></html>'
].join('\n')+'\n';
const output = resolve(root,'docs/biomassa-historiskt-slutbeslut-369.html');
if(process.argv.includes('--check')) require(readFileSync(output,'utf8')===html,'Decision page not reproducible; regenerate and review');
else writeFileSync(output,html);
console.log('Historical decision #369: source status, hashes, age methods, V3 margins, area closure and HTML verified.');
