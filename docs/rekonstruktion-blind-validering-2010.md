# Blind kontroll av biomassabakåträkning 2010 före 2003

**Status 1 december 2026:** PR #147:s verkliga källdatakörning godkänd (Actions 46604635831). **2010-modellen är inte facit**. Dess dokumentation och äldre biomassaberäkningsmetod är ifrågasatta. Felmåtten MAE/RMSE visar endast numerisk överensstämmelse med just 2010-modellens värden och är **inte ett beslutsmått för vilken historisk biomassarekonstruktion som är mest korrekt**.

## Varför 2010 först?

PR #147:s diagnostik undersöker hur två enkla förutsägelser från 2015/2018 samvarierar med **2010 års befintliga, osäkra modell**. Det är inte en oberoende validering av biomassa 2010. Den äldre källan har bristande dokumentation och äldre beräkningsmetodik, och kända potentiella artefakter i bland annat vatten-/icke-skogsmarksceller. En modell med lägre MAE mot 2010 kan **överanpassas mot just den äldre modellens fel**.

**Ny styrande princip:** rekonstruera med bästa tillgängliga senare källor och verifierade registrerade avverkningar och skogsbiologiska data; granska 2010 *efteråt* som en separat historisk rimlighetsindikator där källdatan bedöms användbar. Ingen parameter eller modellvariant får väljas enbart för att minimera felet mot 2010.

## Inhämtning och koordinatsystem

- 2010 källraster: **EPSG:3021**.
- 2015 källraster: **EPSG:3006**.
- 2018 källraster: **EPSG:3006**. Källa **SLU/SGD2**; skanningsmetadata från 2018 får inte överföras till annan produkt utan verifierad källkoppling.
- SKS avverkning 2003–2018: verifierat `Avvdatum`, 25 m **EPSG:3006**.
- Alla tre biomassakällor läses via **full WarpedVRT-omprojektion** till samma 25 m EPSG:3006 som det avverkningskodade rastret. Identiska pixelcentrum används.
- NoData är alltid exkluderat. Riktiga nollvärden behålls. Enheterna i releasearkivet är inte verifierade; ange **källans råa modellvärden**, inte ton torrsubstans per hektar.

## Modeller som jämförs

Låt `B15` och `B18` vara modellvärdet vid samma cell 2015 och 2018.

1. **Nollmodell:** `B2010 = B15`.
2. **Trendmodell (matematisk kontroll, inte biologisk tillväxt):** `B2010 = max(0, B15 − (5/3) × (B18 − B15))`.
3. **Ytterligare nollmodell:** `B2010 = B18`.

**Inget 2010-värde används i prognosformeln.** 2010 läses först när prediktionen jämförs med kontrollrastret och MAE, RMSE och medelfel beräknas.

**Observera:** Ett matematiskt golv `max(0, …)` för negativa extrapolationer är en beräkningsteknisk spärr; det är **inte ett antagande att avverkad biomassa blir noll**. Modellerna appliceras endast diagnostiskt på bestånd med registrerad avverkning 2011–2018; sådana celler är inte accepterade historiska rekonstruktioner. Ej registrerad avverkning är heller inget bevis för orörd skog.

## Urval efter registrerad avverkning 2011–2018

Fyra exklusiva klasser:
- Ingen registrerad avverkning under 2011–2018.
- Registrerad avverkning **2011–2015**, inte 2016–2018.
- Registrerad avverkning **2016–2018**, inte 2011–2015.
- Registrerade avverkningar under **båda** perioderna.

Den första delas också i celler **med respektive utan registrerad avverkning 2003–2010**. Polygoner utan datum tas inte med. Grupperna bygger på endast registrerade händelser och inga exakta observationstider.

## Reviderade acceptanskriterier inför 2010/2003

- En riktigt källdatabaserad körning måste gå igenom GitHub Actions-kontrollerna; annars finns inga giltiga numeriska slutsatser.
- Jämför på **samma giltiga celler**; redovisa MAE/RMSE/bias mot 2010 **endast som produktavvikelse**. För prognosval krävs mer oberoende kontroller: fältdata/Riksskogstaxeringen på aggregerad nivå, produktmetadata, skogstillväxt, avverkningshistorik och separata observationsdatum.
- Använd inte 2010 vid prediktion eller kalibrering. Om senare kalibrering görs, behövs en **separat spatial holdout** och tydlig separation mellan anpassning och test.
- Om en enkel trendmodell är sämre än oförändrat 2015-värde **mot just 2010-modellen**, konstatera bara detta diagnostiska faktum. Det bevisar inte vilken metod som är mest korrekt i verkligheten.
- För områden avverkade **efter 2010** krävs beståndshistorik: det äldre beståndet kan inte rekonstrueras från låg biomassa i 2018 års ungskog.
- Skatta inte värden för **2003** eller använd en obestyrkt fast reducering på 85–90 %. Nästa steg är verklig tillväxtmodell, trädslag, ålder, bonitet, daterade observationer och separat hantering av avverkade bestånd.

## Källor / spårbarhet

- `scripts/benchmark_2010_blind_backcast.py`
- `.github/workflows/benchmark-2010-blind-backcast.yml`
- Realdatafiler från GitHub Release `biomass-source-clips-lulea-v1`, integritetskontrollerade i `scripts/verify_biomass_release.py`.
- SKS registrerade avverkningar via `scripts/fetch_real_harvest_grid_2003_2018.py`.

## Ny trestegsprövning utan 2010 som facit

1. **Observation och källidentitet:** verifiera separata observationstidpunkter/produkter för SGD2 2018 respektive SLU Skogskarta 2015. Behåll rasters ursprungliga CRS tills fullständig omprojektion till gemensam 25m EPSG:3006. Separera verkligt nollvärde från NoData, strand-/vattenartefakter och skogsmask.
2. **Processbaserad rekonstruktion:** dela celler utifrån registrerad avverkningshistorik och skogsbeståndets ålder, trädslag och bonitet. Vid avverkning används en **okänd men skattbar restnivå**, inte ett godtyckligt fast biomassafall eller noll. Om beståndet avverkades efter målåret kan biomassan före avverkningen **inte** återskapas ur efterföljande ungskog utan kompletterande beståndsdata.
3. **Oberoende kontroll och osäkerhet:** använd fältbaserade aggregat när de är geografiskt/definitionellt kompatibla, kontrollera biologiskt rimliga volymförändringar, redovisa enhets- och modellskillnader. Jämför med 2010 som *tredje, lägre tillförlitlighetsklass*, aldrig som sanningsmått.

**2003:** osäkerheten ökar med tidsavstånd från ankaret och antalet avverknings-/återväxtcykler. Ange intervall och klasser för ej identifierbar tidigare beståndsvolym. Låt även publicera ett resultat med breda/osäkra intervall där förutsättningar saknas, snarare än att uppfinna numerisk precision.
