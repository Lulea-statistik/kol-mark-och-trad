# #303 – Korrigering av SIS-källgrinden efter officiell produktbeskrivning 2026

## Officiell primärkälla och vad den faktiskt säger

**Skogsstyrelsen/SLU: Skogliga grunddata – Ståndortsindex SIS**, dokumentdatum **2026-10-02**.
Källa: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-skogligagrunddata-standortsindexsis---produktbeskrivning.pdf

Produktbeskrivningen, s. 3, 5–7, ger:

1. **Definition:** SIS är skattat ståndortsindex enligt ståndortsfaktorer, uttryckt som **övre höjd i meter vid 100 års grundytevägd medelålder (H100)** för tall respektive gran. Det är alltså **inte** uppmätt årlig virkesvolymtillväxt och **inte** en åldersmätning.
2. **Två kartor:** separat SIS för tall respektive gran. Den **ståndortsvisande arten behöver inte vara beståndets dominerande art**. #300:s klassificering tall/gran enligt ≥60 % av modellerad 2010-volym bestämmer därför inte automatiskt vilket SIS-raster som är ekologiskt korrekt.
3. **Teknik:** EPSG:3006, 10×10 m, GeoTIFF, signerade 16-bitars heltal; utebliven skattning anges som **−1** (inte 0 eller en giltig bonitet).
4. **Tidsrelevans:** SIS beskrivs som en **relativt stabil ståndortsegenskap** som normalt inte ändras nämnvärt av skogliga ingrepp. Detta stödjer att pröva historiska 2015–2025-avverkningsceller med senare SIS som en **platsegenskap**, men bevisar inte att den aktuella modellskattningen är oberoende av senare bestånd/laserskanning.
5. **Kvalitet:** rapporterad relativ RMSE **10,9 % för tall och 8,64 % för gran**, validerat mot Riksskogstaxeringens tillfälliga provytor. Dessa mått gäller provytenivå och **inte precision i varje enskild cell**.
6. **Källvillkor:** produktbeskrivningen anger **CC BY 4.0**, med krav på korrekt källangivelse.

## Befintlig GIS-verifiering och återstående skillnad

PR #200 verifierade GIS-rasterhuvud för Norrbottensarkiven:
- `sks_SISTall25.zip`, raster `sks_SISTall25.tif`
- `sks_SISGran25.zip`, raster `sks_SISGran25.tif`

Arkivrastrens EPSG:3006 och 10m stämmer med beskrivningen. Men **att cellstorlek, CRS och produktnamn liknar varandra bevisar inte att arkivets filversion är identisk med dokumentets beskriva release**. Tidigare dokumentation #200 lämnade därför fysisk tolkning/källår öppna. Nu är **den övergripande produktdefinitionen H100 i meter verifierad**, medan **värdeskalning/NoData, filidentitet, modellversion, observationstid/laserperiod och samplingsbias för just länsarkiven** återstår att kontrollera.

## Fortsatt beslutsstyrning

Lämplig nästa uppgift efter #303:
- läsa de verkliga länsrastren på **exakt de 98 398 åldersgiltiga cellerna från #299/#300**;
- kontrollera faktisk bandtyp, skala/offset, NoData = −1 eller annan korrekt källdefinition, värdefördelning, täckning samt källversion;
- göra en deskriptiv jämförelse mellan åldersgrupper och SIS-H100, men **inte** införa ny biologisk granparameter eller anta att dominant trädslag är ståndortsvisande;
- vid granskning av fysiska årstidsförändringar hålla isär uppskattad markpotential från beståndets verkliga utveckling.

Källstödet räcker alltså nu för en tydligare SIS-metod, men inte för att härleda en ny validerad slutavverkningsålder eller historisk biomassatillväxt.
