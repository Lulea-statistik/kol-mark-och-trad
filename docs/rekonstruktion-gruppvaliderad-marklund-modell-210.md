# PR #210 – Första traktoroberoende jämförelsen av beståndsmodeller för Marklund-biomassa

## Validerat källäge efter PR #209

PR #209 är mergad och realdatagranskad. Det finns en gemensam uppsättning med faktisk tillgång till artspecifika stamantal, grundytevägda diametrar, höjd, ålder, ståndortsindex och biomassa beräknad med Marklunds funktioner:

| Inventeringsår | Öppna provyterader | Med samtliga undersökta variabler samtidigt |
|---|---:|---:|
| 2010 | 1 904 | 1 762 |
| 2015 | 2 674 | 2 171 |
| 2018 | 2 348 | 1 916 |

Fullt underlag: **43 892** provyterader från SLU:s Riksskogstaxering 2007–2025, där det publika urvalet inte är designviktat för Luleås skog. **DwStem** (stam med bark) och **DwBranch** (grenar inklusive barr, inte löv), båda i **kg torrsubstans/ha**, är enligt källan **redan beräknade enligt Marklund**. **DwRootStump** (under jord) ingår inte. Källans medeldiametrar anges i **mm** och är **grundytevägda Dgv**, inte Dq. Åldern **101** är toppkod för alla bestånd >100 år, inte exakt 101 år.

## Ny modellprövning på de riktiga provytorna

`scripts/pilot_nfi_grouped_marklund_proxy_210.py` använder samma officiella Excelkälla och gör en avgränsad, reproducerbar metodjämförelse:

1. **Målvariabel**: `(DwStem + DwBranch) / 1000` = ton torrsubstans per hektar **ovanför stubbskär**, alltså Marklund-**beräknad** biomassa. Detta är inte fältvägd och oberoende biomassasanning.
2. **Basmodell**: de fem trädslagsvisa volymerna samt beståndets `MeanHeight` och `MeanDbhAll`. Den beskriver det slags beståndsmedelvärden som även förekommer i GIS-modellerna. Volymernas enhet ska inte antas vara likadan som rasterprodukten utan särskild kontroll.
3. **Utökad strukturmodell**: samma basvariabler, plus fem artspecifika `NoStems*`, fem artspecifika `MeanDbh*`, fem artspecifika grundytor `Ba*`, samt `StandAge`, `SiteIndex`, `SISpecies`.
4. Identiska, dokumenterade algoritmer (histogrambaserad gradientboosting) och samma slumpfrö för båda modeller. Prediktionsmåtten är **MAE, RMSE och R² mot den Marklund-baserade målvariabeln**, inte mot verkligt invägd torrsubstans.
5. **Hela `TractID` hålls åtskilda mellan tränings- och testdata** genom gruppbaserad testdelning. Därmed kan provytor i en trakt inte hamna på båda sidor om delningen, även om samma trakt förekommer flera år.
6. Ett separat **tidsstresstest** tränar på övriga år, exkluderar hela **2018** från träningen och exkluderar dessutom **alla trakter som förekommer i 2018-testet** från träningen. Det testar tidsöverföring men är inte verifierad historisk biologisk tillväxt.
7. Endast **aggregerade resultat**, antal tränings- och testytor, antal trakter och de två modellernas kvalitetsmått publiceras; ingen provyterad, `TractID`, positionsuppgift, prediktionsvärde eller modellfil publiceras.
8. GitHub Actions registrerar datatillgångsfel explicit och stoppar på otillräcklig grupptäckning eller på överlappande trakter, utan att publicera syntetiska prediktionsresultat.

## Tolkning

Om den utökade modellen ger lägre fel än basmodellen har vi stöd för att **stamantal, fördelade medeldiametrar, ålder, SI och grundyta** har *prediktivt mervärde för en målstorhet som redan bygger på Marklund*. Det är ingen bekräftelse på att de individuella Marklundfunktionerna är korrekt applicerade på raster, att våra GIS-2015/SGD2 modeller är oberoende av provytorna eller att verklig tillväxt har mätts.

Ett lika gott eller bättre resultat för basmodellen är också ett vetenskapligt relevant utfall och ska inte döljas. Basmodellen innehåller redan **trädslagsvolym**, som kan förklara mycket av biomassaskattningen. För den framtida 2018-rastertillämpningen saknas ännu flera predictorvariabler, särskilt verifierade artspecifika stamantal och årsspecifik ålder.

**Ingen modell från #210 appliceras på Luleås 25m-raster. Ingen ny historisk biomassa 2003–2018, inget korrigerat kolförråd och ingen v2 skapas.**

## Vägen vidare

Efter granskad realdata- och gruppvalidering: jämför resultat för Norrbotten och relevant skogstypsgrupp, med tillräcklig data och utan lokalisering av enskilda provytor. Parallellt behöver vi identifiera en tillämpbar metod för stamantal/diameterstruktur på de **132 527** celler som har båda SIS-värdena samt verifiera samtidiga SIS+grundyta+DGV-raster; **deras gemensamma cellöverlappning är ännu inte beräknad**. Biologisk bakåträkning kräver fortfarande tidsanknuten ålder, diameter-/höjdtillväxt och avverkning och får inte bygga på utplottning av Marklundmodellen i stället för fältvalidering.
