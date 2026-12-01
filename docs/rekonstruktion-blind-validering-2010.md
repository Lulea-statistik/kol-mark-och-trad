# Blind kontroll av biomassabakåträkning 2010 före 2003

**Status 1 december 2026:** Ny körning med riktiga modellraster och faktisk SKS-avverkningshistorik är implementerad. Redovisa inga numeriska modellfel innan riktig GitHub Actions-analys godkänts. Detta är **inte en färdig biologisk rekonstruktion**.

## Varför 2010 först?

Målet är att bestämma om en modell som förutsäger 2010 utan att se dess raster har bättre överensstämmelse med **2010 års befintliga modell** än mycket enkla jämförelser. Detta är en kontroll mot en separat modellskattning, **inte mot fältuppmätt facit**. En liten differens kan bero på gemensamma modellbias och är inte automatiskt mer korrekt biomassa.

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

## Acceptanskriterier innan 2003-modell

- En riktigt källdatabaserad körning måste gå igenom GitHub Actions-kontrollerna; annars finns inga giltiga numeriska slutsatser.
- Jämför på **samma giltiga celler** och redovisa antal, MAE, RMSE och bias per stratum.
- Använd inte 2010 vid prediktion eller kalibrering. Om senare kalibrering görs, behövs en **separat spatial holdout** och tydlig separation mellan anpassning och test.
- Om en enkel trendmodell är sämre än oförändrat 2015-värde, avvisa den som förbättring.
- För områden avverkade **efter 2010** krävs beståndshistorik: det äldre beståndet kan inte rekonstrueras från låg biomassa i 2018 års ungskog.
- Skatta inte värden för **2003** eller använd en obestyrkt fast reducering på 85–90 %. Nästa steg är verklig tillväxtmodell, trädslag, ålder, bonitet, daterade observationer och separat hantering av avverkade bestånd.

## Källor / spårbarhet

- `scripts/benchmark_2010_blind_backcast.py`
- `.github/workflows/benchmark-2010-blind-backcast.yml`
- Realdatafiler från GitHub Release `biomass-source-clips-lulea-v1`, integritetskontrollerade i `scripts/verify_biomass_release.py`.
- SKS registrerade avverkningar via `scripts/fetch_real_harvest_grid_2003_2018.py`.
