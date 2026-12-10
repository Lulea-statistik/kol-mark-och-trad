# #273 – Beslutsstyrt modellval för historisk biomassa 2000–2018

## Verkliga data från mergade #271 och #272
Kommunens **1 425 058** strikt NMD2018-klassade skogsceller har originalproduktankare 2015 respektive 2018 i EPSG:3006/25m. Bakåt mot målåret 2003 är **1 294 522** giltiga 2015-ankarceller och **1 413 272** giltiga 2018-ankarceller utan *registrerad* mellanliggande avverkning. För dessa grupper har skogsålder 2000, 2005 och 2010 hämtats från ursprungliga EPSG:3021/25m-källor och **hela rastergridet korrekt omprojicerats** till EPSG:3006/25m, inte bara bounding box.

På #272:s avverkningsscreenade kohorter:

| Mått | 2015-ankare | 2018-ankare |
|---|---:|---:|
| Giltig ålder alla tre historiska år | 1 097 877 | 1 198 342 |
| 2000–2005: medelavvikelse från +5 år | −14,745 år | −14,147 år |
| 2000–2005: MAE från +5 år | 24,491 år | 24,559 år |
| 2000–2005: RMSE från +5 år | 31,252 år | 31,344 år |
| 2005–2010: medelavvikelse från +5 år | +10,876 år | +10,983 år |
| 2000–2010: RMSE från +10 år | 24,077 år | 24,268 år |

Modellerade åldersprodukter är **inte uppmätt biologisk tillväxt**. På 2018-kohortens 2000/2005-gemensamma celler är 757 086 av 1 198 544 (**63,2 %**) lägre ålder i den senare produkten. Det kan inte mekaniskt användas som årlig åldersökning eller beståndsidentitet. En del verkliga avverkningar kan saknas i registret, och historiskt NMD2018-urval är inte ett självständigt bevis för skog år 2000.

## Vad PR #273 gör, utan nya fjärrnedladdningar
`scripts/decide_historic_growth_model_273.py` återberäknar **faktiska täckningsandelar och tidskonsistensgrindar** ur verifierade `docs/data/biomass_full_forest_numeric_anchor_stock_271.json` och `docs/data/biomass_full_forest_historic_age_272.json`, med all statistik uppdelad per ankare.

Beslutsgrindens **öppet deklarerade screeningregler** (inte statistiska konfidensgränser) är: medelabsolut åldersavvikelse högst 10 år, minst 70 % av parvisa celler inom ±10 år från förväntad förfluten tid och högst 10 % med minskad ålder. Samtliga tre tidspar måste godkännas för att direkt regressionskalibrering mot skillnader i åldersprodukterna ens ska kunna **prövas**. De verifierade resultaten visar att källprodukterna underkänns i denna användning. Resultatfilen innehåller också täckning och diagnostik per geografiskt 20km-block och numeriska ursprungsankare från #271.

Det är **inte** ett bevis för att alla åldersvärden är felaktiga; däremot är **skillnaden mellan årgångarna** inte godkänd som faktisk biologisk tillväxt. 2010-åldern kan eventuellt ingå som en **daterad modellproxy** efter separat validering av källans beståndsidentitet och representativitet. Ålder 2000 kan inte användas som facit för 2000-års skog utan händelser för 2000–2002.

## Konkreta modeller och beslut
**M0 – ankare utan påstådd historik:** visa faktiska 2015- och 2018-produktvärden, separata metod-/produktserier. Dessa är *inte* resultat för 2003/2000.

**M1 – prioriterad nästa fysiska modellprövning:** beräkna strukturell bakåträkning från respektive ankare genom **beståndsstruktur och specificerad tillväxtfunktion**. Kandidatvariabler: åldersproxy där tidsmässigt lämplig, trädslag, diameter, höjd, grundyta och eventuellt SIS (först efter verifierad produktproveniens, tidsrelevans, enheter och täckning). Kräver kontroll på exakt samma pixlar och minst geografiskt blinda 20km-block. Jämför mot M0 och tidigare antagna känslighetsscenarier; inga fria konstanter skapas i #273.

**M2 – mer komplex modell endast vid mätbar marginalnytta:** komplettera med validerat historiskt beståndsunderlag/oberoende provytor, inte en regressionsmodell tränad på skillnaden mellan inkompatibla ålderskartor eller framtida 2025-kovariater.

**Registrerad avverkning efter målår:** rekonstruera *äldre bestånd* separat, med historiska pre-event-uppgifter. Biomassan i ankaret efter en avverkning får inte backas genom skiftet utan en modell för tidigare förråd.

**2000–2002:** avverkningsunderlaget täcker dessa år ännu inte och historisk biomassa får i bästa fall en **tydligt märkt extrapolations-/känslighetsnivå**, aldrig ett verifierat avverkningskontrollerat totalvärde.

## Stoppregler
Ingen fysisk årsserie, val mellan 2015 och 2018 eller deras medelvärde, och ingen ny fysisk biomassaversion accepteras innan ursprungsprodukternas **biomassakomponenter**, modellens historiska struktur, valideringsdata och rumslig robusthet är klarlagda. Nästa tekniska PR bör vara en första **beräknande** M1-kandidat med godkända tidsrelevanta variabler, inte en ny 2025-modell.

En GitHub Action kör detta beslutssteg utan remote rasterhämtning och publicerar `docs/data/biomass_historical_growth_model_decision_273.json` först efter QA.
