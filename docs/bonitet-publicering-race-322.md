# #322 – Säkra publicering av den verifierade bonitetskartan vid samtidiga GitHub-pushar

## Upptäckt efter mergad PR #321

PR #321 är **mergad**, och den tidigare PR-körningen **49271620948** verifierade bonitetskartan med **17 verkliga 20 km-block**, **1 286 044 låsta skogsceller** i EPSG:3006/25 m samt full återräkning till den ursprungliga GIS-analysen i #317.

**Men publiceringen efter merge gick inte igenom**: GitHub Actions **49275559786** beräknade och validerade korrekt filen `docs/data/bonitet_growth_reference_321.json` men försökte sedan göra `git push` från en äldre checkout av `main`. Servern avvisade uppdateringen som **non-fast-forward** eftersom en annan aktivitet hann uppdatera `main`. Det är en **Git-publiceringskonflikt**, inte ett SIS-/raster-/bonitetsfel. Första omkörningen stoppade på samma punkt och datafilen saknades i `main` vid denna granskning.

## Fix som inte förfalskar de numeriska resultaten

Nya `scripts/publish_verified_bonitet_map_322.sh` publicerar **endast redan verifierad** bonitet-/GIS-JSON efter att hela ursprungskedjan framgångsrikt har körts:

1. Säkrar en temporär kopia av den **färdigberäknade och godkända** JSON-filen.
2. Hämtar senaste `main` från origin, uppdaterar det tillfälliga Actions-arbetsträdet, lägger **enbart den validerade JSON-filen** tillbaka och försöker skapa/pusha en vanlig commit.
3. Om någon annan workflow ändrar `main` mellan fetch och push görs **högst fem** kontrollerade försök. Inget `git push --force` och ingen historik skrivs över.
4. Om filen redan har exakt samma innehåll på `main` markeras körningen som lyckad **utan ytterligare commit**.
5. Vid fem på varandra följande race-konflikter stoppar publiceringen i stället för att hävda att kartan har publicerats.

### Separat, automatiskt Git-test

`scripts/test_publish_verified_bonitet_map_322.sh` skapar en **syntetisk, lokal** Git-testmiljö med ett bare-remote och två konkurrerande lokala kloner. Testet låter den ena klonen ändra `README.md` i fjärrgrenen **efter** att den andra checkat ut och genererat en **syntetisk** JSON. Den nya publiceraren ska då behålla det konkurrerande commitens README-ändring och publicera JSON på senaste `main`. Ett andra anrop måste vara **idempotent**.

Detta test är uttryckligen en **syntetisk Git-konflikt**, **inte ett syntetiskt GIS-underlag**. De faktiska kartdatan fortsätter att komma från de verifierade Actions-artefakterna för PR #317 och PR #320.

### Geodatagrindar är oförändrade

- Käll-SIS och biomassaraster reprojiceras/omsamplas som **hela rastergrid** till EPSG:3006/25 m **innan** cellvisa beräkningar (PR #317).
- Kartans kvadratgeometrier från faktiska 20 km-block omprojiceras från **EPSG:3006 till EPSG:4326**, som vektordata för Leaflet/EPSG:3857.
- Kartan är blockaggregat, inte faktisk årstillväxt, juridisk kommungräns eller individuellt skogstäcke.
- Tall- och gran-SIS är **två beskrivningar av samma celler** och får inte dubbelräknas.
- Inga biomassakonverteringar, ingen V4 och inga ändringar i V2/V3.

**Nytt konkret acceptanskriterium:** `docs/data/bonitet_growth_reference_321.json` ska finnas på `main` efter ny `push`-körning från denna PR:s merge, och motsvarande webbplats `docs/bonitet-tillvaxt.html` ska kunna ladda filen utan 404. GitHub Actions `workflow_dispatch` kan också initiera en kontroll efter att ändringen finns på `main`, men den permanenta publiceringsgrinden gäller push till main.

## Fortsatt biologiskt modellarbete

Nästa separata metodetapp bör jämföra **dokumenterade svenska tillväxtfunktioner** med vilka faktiska tillståndsvariabler projektet innehåller. SLU:s Heurekasystem använder bland annat beståndsålder, ståndortsindex, grundyta och gallringshistorik; en fullständig trädvis modell kräver även provytor med inventerade enskilda träd. **En regional bonitetskarta eller tabell kan inte ensam leverera en fysisk, åldersberoende biomassatillväxtfunktion.**

Källor: [SLU Heurekasystemet](https://www.slu.se/heureka), [Heureka Wiki: Production Model](https://www.heurekaslu.se/wiki/ControlTable_Production_Model), [Fahlvik, Elfving & Wikström (2014), utvärdering av svenska tillväxtmodeller](https://doi.org/10.14214/sf.1013).
