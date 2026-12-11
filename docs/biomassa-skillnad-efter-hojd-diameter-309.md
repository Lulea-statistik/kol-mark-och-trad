# #309 – Skillnad SLU2015 kontra SGD2 på samma celler per höjd, diameter och geografiskt block

## Syfte
PR #307 verifierade den ursprungliga skillnaden **+8,725 %** mellan SLU2015 `Biomass_leaf` och SGD2 `SGD2_BIO` på **exakt samma 1 286 044 låsta skogsceller** i EPSG:3006 25 m. PR #308 visade att barr-/lövkomponenter, tidslinje och exakta 3m-nollregler fortfarande inte är fullt metodharmoniserade. Detta steg delar därför upp **samma parvisa differens** efter skogsstruktur och geografi, inte efter olika skogspopulationer.

## Verkliga data och reproducerbar metod
Återanvänd samma inlästa originalklipp och källaudit som #276 samt samma låsta urval som #275:
- NMD2018 10m, faktisk avverkningstidslinje 2003–2018 och samtliga originalraster reprojecterade/omsamplade **som hela grid** till EPSG:3006/25m innan pixelvis analys.
- Biomassa SLU2015 (ursprungsupplösning 12,5m), SGD2 (10m) och höjd/diameter från **vardera** produktfamiljen (original 12,5 respektive 10m).
- För exakt de ursprungliga skogscellerna utan registrerad avverkning 2003–2018 klassificeras varje cell efter varje strukturrasters **ursprungliga modellvärde**. Höjdklassning är råvärde under100 / 100–149 / 150–199 / minst200; diameter under10 / 10–14 / 15–19 / 20–29 / minst30. Höjdprodukternas fysiska skalning är **inte självständigt fältvaliderad**; klasserna benämns därför med råvärde och inte godtyckligt meter.
- Varje strukturklass × strukturkälla 2015/2018 × 20 km-block får **båda biomassakällornas medelvärde, medeldifferens och relativa differens** från exakt samma celler. Gruppstorlek redovisas alltid; block med minst 1000 celler kan prioriteras.
- Summering över alla grupper måste återskapa exakt den strukturvariabelns giltiga celler, som redan kontrollerats i #276. Saknad/icke-positiv struktur får aldrig behandlas som giltig klass eller dold nollbiomassa.

## Viktiga metodgränser
- Gruppering efter 2018 års modellhöjd eller -diameter använder **samma modellfamiljs prediktorer som SGD2-BIO**. Korrelation kan därför vara mekanisk eller modellskapad, inte ett oberoende stöd för faktisk tillväxt.
- 2015 och SGD2 har delvis olika metod/underlag, höjdtrösklar, pixelobservationstid och eventuell barr-/lövbehandling (#308). Ålders- eller trädslagsändringar härleds inte ur differens.
- Detta steg avgränsas till höjd och diameter, där arkiverade och verifierade källraster redan finns. **Virkesvolym och trädslag är ännu inte gemensamt verifierade i detta exakta 1 286 044-cellssnitt** och ersätts inte med ett annat, mindre urval under samma rubrik.
- Inga standardfel eller konfidensintervall skapas från miljontals spatialt korrelerade celler som om de vore oberoende.
- Ingen ny V4, ingen falsk biomassakorrigering och inga påståenden om biologisk nettotillväxt.

## Beslut
Värdera först om produktavvikelsen är strukturellt systematisk eller särskilt stor i höga/täta bestånd och i vilka geografiska block. Om differensmönster följer ett av källornas strukturmodeller kan de vara metodberoende. Det kan motivera en mycket precis fråga till SLU/Skogsstyrelsen om allometrisk modell och 3m-gränsen – men det bevisar inte metodfel. **Behåll V2 som referens och V3 som känslighetsanalys.**
