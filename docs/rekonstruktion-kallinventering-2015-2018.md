# Källinventering och identifierbarhet för skogens biomassa 2010 och 2003

**Status 2026-12-01:** Källverifierad identifierbarhetsprövning för 25 m i EPSG:3006 implementerad. **Ingen biomassarekonstruktion är utförd**, och ingen fast minskningsprocent vid avverkning antas.

> **Nytt källbesked från SLU (2026-12-07):** Mats Nilsson bekräftar att SLU Skogskarta 2010 och 2015 använder kNN, men att Landsat/SPOT (t.o.m. 2010) ersätts av Sentinel-2 + Lantmäteriets 3D-ytmodell (2015) samtidigt som cellstorleken går från 25 till 12,5 m. Den separat nämnda **SLU Skogskarta 2018** innehåller enbart **trädslagsandelar** och ska inte förväxlas med **Skogliga grunddata omdrev 2 / `SGD2_BIO.tif`**. Läs [separat källpromemoria #233](rekonstruktion-slu-metodskillnader-2010-2015-2018-233.md). Ingen kvantifierad bias eller kNN-koppling till SGD2 har styrkts.

## Faktiskt verifierade produktfakta

| Källa | Faktiskt källlager i projektet | Upplösning / käll-CRS | Känd begränsning |
|---|---|---|---|
| 2010, äldre SLU Skogskarta | `biomass_2010` – `BIOMASS_XX_P_10.tif` | 25 m / EPSG:3021 | Bristfälligt dokumenterad historisk modell: **inte facit, inte träningsmål**. Har åldersinformation i en annan produktfil men ska inte okritiskt användas som sann ålder. |
| 2015, SLU Skogskarta | `biomass_2015_leaf` – `Biomass_leaf.tif` | 12,5 m / EPSG:3006 | SLU anger **inte beståndsålder som en variabel för 2015 års Skogskarta**. `leaf` i rasterfilnamn är **inte evidens för att lagret enbart avser lövträdsbiomassa**. Närmare dokumentation krävs för komponent, enhet och faktiskt bild-/fotodatum. |
| 2018, Skogliga grunddata omdrev 2 | `biomass` – `SGD2_BIO.tif` | 10 m / EPSG:3006 | 2018 års produkt och datum ska inte förväxlas med SLU Skogskarta 2015. Verkliga laserskanningsmetadata finns (2,5 km indexrutor 2018), men koppling till *exakt* beräknat raster och band 8 är inte färdigverifierad. |
| Registrerade avverkningar | SKS `Utförd avverkning`, `Avvdatum` | Polygoner / arbets-CRS EPSG:3006, rasteriserade 25 m | Registrerings-/upptäcktsdatum kan avvika från fysisk avverkning. Gallring och slutavverkning skiljs inte säkert genom polygonerna. |
| Ålder och ståndortsindex | Separata tänkbara raster, **ännu inte verifierade för 2015-/2018-källorna i det aktuella arbetsflödet** | Kontroll av käll-CRS krävs | Ingen åldersbaserad biomassaförändring eller bonitetsdriven tillväxt får beräknas som om dessa data redan vore verifierade. |

### Källor

- Projektreferens: `docs/data/preview/preview_layers.json` (precisa raster-URL:er, ursprungliga CRS/upplösningar).
- SLU, [SLU Skogskarta](https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/): listar skogskarteprodukterna och anger åldersskikt 2000, 2005 och 2010, **inte 2015**.
- Skogsstyrelsen, [Skogliga grunddata](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogliga-grunddata/): senare skogliga skattningar; skanningsåren varierar mellan geografier och generationer.
- `docs/data/rekonstruktion_kallhierarki_2010_2003.json`, PR #148: 2010 års äldre biomassa får inte vara facit.

## Verklig geografisk prövning – inte rekonstruktion

`scripts/screen_2010_2003_anchor_eligibility.py` läser **bara** två verifierade, arkiverade raster (2015 och 2018) samt registrerade avverkningsår 2003–2018. **Den läser aldrig det äldre 2010-rastret.**

1. Källrastren genomgår verifiering av originalfilernas SHA/proveniens och av respektive EPSG:3006, NoData, skala och upplösning i befintliga kontroller. Rasterna omsamplas med **full rasterreprojicering (WarpedVRT.average)** till exakt samma 25 m EPSG:3006-grid som händelserna. NoData jämställs aldrig med 0.
2. För målåren 2010 och 2003 undersöks separat om en giltig modellobservation finns 2015, 2018 eller båda, **och** om någon registrerad avverkning finns mellan målår och kandidatmodellens namnår.
3. Alla kommunrutor placeras i en av **sex exklusiva kategorier**: båda möjliga, endast 2015 möjlig, endast 2018 möjlig, registrerad mellanliggande avverkning som blockerar senare modellvärden, otillräcklig modell-/datatäckning, avverkningspolygon utan datum.
4. Redovisningen särhåller **antal potentiella modellankare** från **antal verkligt verifierade ankare**. Datum och produktkoppling saknas för den sistnämnda klassningen, så 2015-/2018-källorna är **provisoriska** kandidatankare.
5. Resultatet ger **ingen nivå för 2010 eller 2003 i ton TS eller m³sk**. Den tidigare PR #146:s procentuella modellförändring är inte en kalibrerad mängd borttagen biomassa.

## Viktiga metodgränser

- En avverkning efter ett målår bryter möjligheten att direkt bakåträkna ett efterföljande ungt bestånd till det vuxna bestånd som stod där tidigare. En tidigare modellobservation kan däremot vara möjlig om den är daterad **före** avverkningen.
- Året 2003 är första året i det registrerade avverkningsmaterialet: händelser före 2003 är ofullständigt observerbara.
- Att ingen avverkning finns registrerad är **inte bevis** för oförändrat bestånd.
- Analysen fördelar hela kommunrutnätet efter datatäckning, **inte enbart skogsmark**. Maskning med verifierad skogsmark och urval av giltig beståndsålder/trädslag kvarstår.
- SLU:s 2015-karta saknar angivet åldersraster, vilket kräver separat och oberoende daterad åldersinformation innan en biologisk tillväxtmodell kan skattas.
- Denna analys gör medvetet **ingen 2010-/2003-rekonstruktion** innan observatörsdatum, volym-/biomassaenheter och källidentitet är tillräckligt säkerställda.

## Nästa tekniska milstolpe

Utifrån faktiska klassantal väljs först bestånd som har **potentiellt kontinuerlig skogsgeneration** från 2010 till den senast relevanta observationen. För dessa behöver vi verifiera separata ålder/trädslag/bonitetsraster samt åldersberoende tillväxtmodell. För områden med senare avverkning krävs historisk beståndsinformation före avverkningen; annars måste historisk volym deklareras som **ej identifierbar** i stället för att gissas.
