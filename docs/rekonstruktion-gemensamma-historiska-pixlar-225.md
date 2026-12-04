# PR #225 – Faktisk pixelvis datatäckning mellan 2010, 2015 och SGD2

## Varför
Källkontrollen i #224 verifierade geometri/NoData för **10 av 14** rasterkällor. Fyra andra SLU-url:er (SIS och 2025-års ålder) gav HTTP 404. Åtkomstfel bevisar inte att tillgängliga alternativa filer saknas: tidigare #214 har redan granskat SIS från **Skogsstyrelsens riktiga läns-ZIP**, som fortsatt används i #225.

PR #225 går därför från **endast källheaders** till **verkliga pixelvärden** på gemensamt rastergrid i projektets redan fungerande realdata-workflow. Den bygger vidare på #189, #214 och #221 och ändrar inte befintliga populationsdefinitioner, modellval eller skogsavgränsning.

## Faktisk samkörning
Målgriden är exakt samma som avverkningstidslinjen, **EPSG:3006 med 25 m-pixel**. Den ursprungliga NMD2018-skogmasken klassas i **10 m käll-CRS** före arealvägd reprojicering till målgrid, med minst 50 % skog och minst 99 % känd täckning. Samma rumsligt systematiska piloturval (`--stride 3`) gäller som i #189–221: detta är **inte en kommunövergripande totalinventering**.

Realdataflödet läser därutöver:
- **Biomassa 2010**: originalbaserat, byteverifierat kommunutsnitt från SLU 2010 i **EPSG:3021 (RT90)**, inläst på rätt originalgrid och fullständigt omprojicerat till EPSG:3006/25 m med GDAL WarpedVRT. Originalenheten och komponentavgränsningen är ännu **inte certifierade**; data används **endast för giltighet/NoData**, aldrig som biomassa-facit eller för tonjämförelser.
- **HGV 2015**: verklig originalprodukt 12,5 m, EPSG:3006.
- **SGD2 totalvolym samt HGV**: verkliga ursprungsraster 10 m, EPSG:3006; omdrev2 har **inte** ett gemensamt kalenderår 2018 utan kräver separat skanningstidsgranskning.
- Befintliga #189–221-läsare ger redan **2015 total/tall/gran/lövvolym**, **DGV2015 och DGV_SGD2**, **SGD2 rågrundyta**, tall- och gran-SIS från officiella källfiler, biomassaprodukter 2015/2018, avverkningstidslinje och NMD2018-skog.

## Utdata: tre nästlade geografiska grupper
1. Samtliga ingående och giltiga NMD2018-skogsceller i piloturvalet, exklusive de som har odaterad avverkningssignal.
2. Celler med både modellerade biomassaprodukter 2015/2018 och kompletta 2015-trädslagsvolymer.
3. De **132 527** celler där också alla fem strukturvariabler från #214 har giltiga värden (DGV2015, DGV_SGD2, SGD2 rågrundyta samt båda SIS); ingen skillnad från tidigare population tillåts.

För varje grupp publiceras faktiska **antal giltiga, nollvärden, positiva värden och överlapp** mellan de fyra nytillagda rastretiketterade variablerna. Samtidigt rapporteras hektar som cellantal × 0,0625 ha; resultaten avser endast denna provtagning. NoData, noll och positivt värde är tre separata situationer. Negativa källvärden räknas inte som giltiga.

Rapport: `docs/data/biomass_historical_common_pixels_225.json`. GitHub Actions `quick` testar med explicita syntetiska 2×2-celler **endast för koden**. `real` hämtar och bearbetar faktisk NMD, avverkningstidslinje, två byteverifierade modellerade biomassaprodukter, 2010-originalutdraget och ursprungliga volym-/höjd-/grundyte-/SIS-raster. Färdig publicering kräver kontroll mot befintlig 132 527-cellskohort och incheckning före PR-merge.

## Kända avgränsningar och nästa etapp
- Faktiskt pixelöverlapp mellan *olika nominella produktår* bevisar **inte** att samma skogsbestånd har samma observationsdatum eller jämförbar biomassa.
- 2010 EPSG:3021-rastret är ett **modellerat, enhetsosäkert referenslager**. Ett giltigt 2010-värde betyder inte att den fysiska biomassan kan summeras eller jämföras med 2015/2018.
- 2003 är **inte med som oberoende källraster**. Ingen faktisk 2003-observation utlovas, och avsaknad av direkt källraster i denna prövning är inte bevis att andra källor saknas.
- Åldersrastren 2025 används inte som ålder 2015/2018. Höjd är inte ålder.
- Inget av detta är årlig biologisk nettoökning, effekten av avverkning eller kalibrering mot oberoende fältbiomassa.
- **Detta är inte en full inventering av alla Luleåceller.** För en färdig historisk modell behövs därefter fullständig sammaskning över skogspopulationen med verkliga skanningsdatum och verifierade källenheter, följt av extern validering. En full upplösnings- och CRS-korrekt rasterreprojicering måste göras före varje kartvisualisering, särskilt i EPSG:3857.

## Kontroll före merge
Det räcker inte att `quick` är grön. `real` måste ha lyckats, den publicerade JSON:en på PR-grenen måste innehålla verkliga, sammanhängande pixelräkningar och alla kvalitetsflaggor måste vara oförändrade. **Ingen regressionsmodell-v2 eller fysisk 2003–2018-biomassarekonstruktion skapas.**
