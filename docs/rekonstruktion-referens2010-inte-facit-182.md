# PR #182 – Blind 2010-modelljämförelse får inte användas som facit

## Verifierat efter PR #181

PR #181, verklig Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46842984314, godkändes i båda jobben. Direkta originalraster -> 50m och original -> 25m -> 50m gav, i fyra nästlade rutfaser och identiska målblock, **medianavvikelse 0** och **90:e percentilen av absolut skillnad högst 9,54×10⁻⁷ råenheter**. Därför är det rimligt att prioritera andra osäkerheter än rasteromsamplingsvägen.

Däremot är **källvärdenas fysiska enhet och omdrevens modelljämförbarhet inte verifierade**. Bildtjänsten kan inte användas som oberoende numerisk kontroll utan separat behörighet (HTTP 401).

## Huvudrisk för rekonstruktion av 2003–2010

Projektet har sedan tidigare ett blindtest: `benchmark_2010_blind_backcast.py` predikterar 2010 ur **modellvärdena för 2015 och 2018**, och använder ursprungligt **SLU-modellvärde 2010** enbart för att mäta numerisk skillnad efteråt. Originalet 2010 är emellertid redan känt för flera kvalitetsavvikelser (bl.a. orimliga höga vatten-/icke-skogsvärden och variation i täckning). Att en kandidat överensstämmer väl med *detta modellraster* är **inte evidens för att dess historiska biomassa är korrekt**.

En viktig falsifieringsrisk är att en metod som korrigerar faktiska bias i 2010-produkten *ser sämre ut* i ett test som använder den avvikande 2010-produkten som facit. Därför får inte lägsta MAE mot 2010 direkt välja metod för bakåträkning.

## Ny verklig kontroll

`scripts/audit_2010_model_reference_only_182.py`:

1. Läser verklig, QA-kontrollerad JSON från befintlig blindbenchmark, aldrig kodtestets syntetiska exempel.
2. Kräver att **2010 inte använts vid prediktion eller kalibrering**, att alla tre källornas CRS deklareras **2010 EPSG:3021, 2015/2018 EPSG:3006**, och att jämförelsen skett på korrekt transformerat 25m EPSG:3006-grid. NoData hanteras enligt tidigare benchmark.
3. Kontrollerar exakt **samma jämförbara celler** för de tre kandidatmetoderna inom var och en av grupperna:
   - utan registrerade 2011–2018-avverkningar,
   - samt striktare undergrupp utan registrerade 2003–2010-avverkningar heller.
4. Redovisar de tre kandidaternas MAE, RMSE och systematiska råvärdesavvikelse mot **2010-modellreferensen**, aldrig mot påstått sant observerat biomassalager.
5. Ger en *diagnostisk* sortering efter referens-MAE, men förhindrar uttryckligen att denna ordning betecknas som verifiering av historisk tillväxt eller väljs som biologiskt bäst modell.
6. Lägger till kodtest och verklig GitHub Actions-kontroll. Om verkliga källraster, avverkningshistorik eller blindbenchmark misslyckas måste realjobbet fortfarande misslyckas.

## Begränsningar och nästa faktiska modellsteg

- En 2010-modell är **inte en oberoende fältmätning** av biomassan; kontroller mot den ger bara överensstämmelse mellan olika modellprodukter.
- Den befintliga blindbenchmarkens matematiska kandidater (`2015 oförändrad`, `2018 oförändrad`, respektive linjär 2015–2018-extrapolation med golv 0) är **inte biologiskt kalibrerade tillväxtfunktioner**. De är diagnostiska jämförelser.
- En cell utan registrerad avverkningspolygon kan ha gallrats eller avverkats ändå; åren 2015/2018 för olika modeller behöver inte sammanfalla med exakta laserskanningstider.
- Ingen hektar- eller kommunskattning härleds från pilotens icke-representativa utvalda fönster; inte heller påstås lägsta fel mot 2010-modellen vara en verklig skattning av tillväxtprecision.
- SLU-biomassans fysiska enhet, trädkomponenter, olikheter i metod mellan produkter och ålders-/ståndortsindexbehov måste fortfarande beaktas.
- **Ingen ny historisk 2010- eller 2003-biomassa publiceras, och ingen kandidat väljs som definitiv produktionsmodell.**

**Metodbeslut:** använd 2010-modelljämförelsen enbart som diagnostisk varningssignal. Nästa modelleringsetapp kräver en oberoende daterad inventering, fältkalibrering eller noga validerad art-/ståndorts- och åldersberoende tillväxtmodell, i kombination med kontrollerade avverkningar.
