# PR #234 – Känslighetsanalys för SLU Skogskarta 2010 och 2015: metodgenerationer

## Frågeställning
Har **samma skogsceller** systematiskt olika placeringar i biomassafördelningen hos 2010 års SLU Skogskarta jämfört med 2015 års Skogskarta? Skiljer sig sambanden efter **2015 års granandel**, modellerad **2015 års totalvolym**, registrerade avverkningar och geografisk position? Blir de mer stabila efter att analyseras i större arealenheter (50 m i stället för 25 m)?

Bakgrund: Mats Nilsson vid SLU uppgav 2026-12-07 att båda Skogskarta-generationerna använder kNN, men att underliggande bilder övergår från **Landsat/SPOT** (t.o.m. 2010) till **Sentinel-2 + Lantmäteriets 3D-ytmodell** (2015) och ursprunglig cellstorlek från **25 m** till **12,5 m**. Den separata SLU-trädslagsprodukten 2018 är **inte** `SGD2_BIO.tif`; se [källpromemorian #233](rekonstruktion-slu-metodskillnader-2010-2015-2018-233.md).

## Exakt källurval – återanvändning i stället för dubbla analyser
Skriptet `scripts/audit_slu_method_generation_234.py` är integrerat i redan etablerade `scripts/pilot_same_cells_2015_species_biomass_189.py`. Det använder **exakt samma selektion som #225–226**:

- Verifierad NMD2018-skogmask, avverkningsmask och gemensamma 2015/SGD2-produkter.
- Fem samtidiga strukturella variabler, vars sammanfallande pilotpopulation består av **132 527 systematiskt utvalda** EPSG:3006 25-metersceller (8 282,94 ha).
- Av dessa har **116 935 celler** giltig ursprunglig 2010-biomassa enligt tidigare #225. Den nya realkörningen **måste** återfinna exakt detta antal på samma cohort; annars stoppas publicering.
- Ursprunglig **2010-biomassa EPSG:3021/25 m** och ursprunglig **2015-biomassa EPSG:3006/12,5 m** reprojiceras via befintlig `WarpedVRT` över hela rastergridet med giltig NoData-hantering till samma EPSG:3006/25 m-celler. Ingen geometri härleds endast från bounds eller omtransformerade hörn.
- 2015 års volym och granandel är modellerade **2015-egenskaper**, inte direkta observationer av skogstillståndet 2010. De kan vara påverkade av händelser 2011–2015. Vi testar en statistisk stratifiering och **inte** en historiskt obetingad effekt.

## Hur resultaten beräknas

Eftersom **identiska fysiska enheter och biomassakomponenter inte verifierats för det äldre 2010-rastret**, gör #234 **inga direkta differenser i ton TS/ha**. I stället:

1. Rangordna **2010 respektive 2015** oberoende på exakt samma valida celler till percentilranker mellan 0 och 1. Identiska råvärden får ett gemensamt midrank-värde.
2. Beräkna den parade rangförändringen: `percentilrank_2015 − percentilrank_2010`.
3. Redovisa Spearman-rangkorrelation, medelvärdet av den **absoluta** rangförändringen, median samt p10/p50/p90 för rangförändringarna över alla celler.
4. Redovisa samma statistik för granandelsintervall `0–20, 20–40, 40–60, 60–80, 80–100 %`, och för volymintervall definierade i **2015-produktens råskala**. Undvik att kalla de senare intervallen verifierade m³sk/ha.
5. Separera registrerade avverkningar `2011–2015`, `2016–2018`, båda perioderna respektive **ingen registrerad avverkning 2011–2018**. Den senare klassen är **inte** ”garanterat oavverkad”.
6. Redovisa regionala 20 km-block utan att publicera detaljerade cellkoordinater. Blocken är spatiala beskrivningar och **inte** oberoende fältvalidering.
7. Samla 25 m-celler till **fullständiga 2×2-rutor = 50×50 m** i den verkliga analysgriden; endast rutor med samtliga **fyra giltiga celler** i pilotkohorten får jämföras. Rangordna båda modellprodukternas 50 m-medelvärden **var för sig** och jämför rangkorrelation/rangförändring. Detta testar skalstabilitet men kan inte återskapa samma ursprungliga bilddata, och 50 m-populationen är en **delmängd** av 25 m-urvalet.
8. Samtliga statistiska resultat märks uttryckligen som **modellproduktens ordinala känslighet**, *inte* faktisk fysisk biomassa, en rekonstruerad tillväxt, en avverkningseffekt, en kNN-generationsorsak eller en ny biomassamodell v2.

### Vad ett utslag skulle betyda
Om äldre och granrika bestånd tappar placering i 2015-produktens biomassaordning relativt 2010 kan det bero på verklig händelsehistorik, förändrad skog, metod-/sensorförändring, datatäckning, modelleringsfel eller senare 2015-strata. **Ingen av dessa orsaker isoleras kausalt av en tvåtidpunktsjämförelse.** Om båda produkterna har hög rangkorrelation visar det endast stabil rangordning, inte att deras fysiska storlek eller enhet är jämförbar.

**Motargument:** 3D-data kan ha förbättrat precisionen i strukturella skogsskattningar. Därför vore det förhastat att automatiskt ”korrigera ner” eller ”korrigera upp” 2010-biomassan mot 2015.

## Reproducerbarhet och leverans

- Ny metodkod: `scripts/audit_slu_method_generation_234.py`.
- Befintlig real rasteranalys: `scripts/pilot_same_cells_2015_species_biomass_189.py --slu-method-sensitivity-234`.
- Kvalitetsspärr och publicering: `scripts/publish_slu_method_generation_234.py`.
- Befintlig workflow: `.github/workflows/pilot-same-cell-species-biomass-189.yml`, `quick` med syntetiska kontroller, `real` med originalraster, gamla etablerade dataflöden och en **ny separerad publiceringsspärr**.
- Rapport först efter verkligt godkänd körning: [`data/biomass_slu_model_generation_234.json`](data/biomass_slu_model_generation_234.json). Inga förhandsifyllda resultat eller syntetiska utfallsserier får checkas in.

## Begränsningar och nästa steg
1. Kontrollera biomassekomponenter, källornas fysiska enhet, definition av `Biomass_leaf.tif` och historiskt relevanta valideringsdata hos SLU innan vi tolkar produktdifferenser i ton TS/ha.
2. Upprepa rangtestet på **samma cellsupport** efter att urvalet avgränsats till händelsemässigt rimlig skog utan registrerade 2011–2015-avverkningar, och analysera sensitivity för 2010-bortfall. Ny output bör tydligt markera att den avgränsningen är en annan population.
3. Om möjligt jämför med oberoende 2010/2015-provytor, helst objekt där biomassakomponenter och provytetid verifierats.
4. **Jämför separat** med SGD2 omdrev2, med egen producent- och skanningsproveniens; använd inte Mats uppgift om SLU Skogskarta 2018:s trädslagsandelar för att likställa med SGD2-biomassa.
