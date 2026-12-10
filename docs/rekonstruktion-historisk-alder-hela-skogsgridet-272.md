# #272 – Historisk skogsålder 2000, 2005, 2010 på hela 2015-/2018-ankarbeståndet

## Varför den här etappen behövs
Efter mergad #271 har Luleå verkliga numeriska biomassaproduktankare på **1 425 058** strikt NMD2018-klassade skogsceller, där avverkningsstatus mellan målår och respektive 2015/2018-ankare har fastställts via **Skogsstyrelsens Avvdatum**. Det räcker fortfarande inte för en biologisk bakåträkning – tillväxt kräver historiskt relevant ålder, beståndsstruktur och kalibrerad funktion.

Den tidigare tredelade åldersanalysen #256 testade endast en mycket smal population **75 423 celler selekterade också efter 2025-produkter**. Där var den modellberäknade åldersutvecklingen från 2000 till 2005 på 59 302 gemensamma celler i genomsnitt **14,91 år lägre** än femårsförväntan, med RMSE **30,67 år**. Det är en allvarlig konsistensvarning men inte ett representativt kommunresultat.

## Verklig #272-kontroll utan SGD3 och 2025
Nytt `scripts/audit_full_city_historic_age_272.py`:

1. Återskapar exakt #270:s **EPSG:3006/25m** fulla NMD2018-skogsmask från **native EPSG:3006/10m** och samma faktiska avverknings-GPKG som #270. Exakt **1 425 058** skogsceller krävs.
2. Läser verifierade originala modellerade SLU-åldersraster för **2000/2005/2010**, alla **EPSG:3021/25m**, från befintliga GitHub Releases. Verifierar källfiler med SHA256. Gör korrekt **fullständig omprojektion av hela rastergridet** till analysens verkliga **EPSG:3006/25m**, med `Resampling.nearest`. Ingenbart bbox-/hörntransformation tillåts.
3. Läser biomassankare SLU2015 EPSG:3006/12,5m och SGD2 2018 EPSG:3006/10m, korrekt helt reprojicerade till EPSG:3006/25m före urval.
4. Redovisar för **målår 2003** separata grupper per ankare: inga **registrerade** avverkningar efter 2003 fram till ankaret, registrerad mellanliggande avverkning och odaterad polygon. Den första gruppen ska vara exakt **1 294 522** respektive **1 413 272** celler från #270, inte den äldre pilotens urval.
5. För varje grupp räknas hur många celler som har giltiga modellerade åldersvärden i 2000, 2005 och 2010, samt **verkligt överlapp** över alla tre åren. På parvis giltiga celler testas differenserna `ålder 2005−ålder 2000−5`, `ålder 2010−ålder 2005−5` och `ålder 2010−ålder 2000−10`: medelavvikelse, MAE, RMSE, minskad ålder och andel inom ±10 år.
6. För avverkningsfria kandidatgrupper redovisas också fördelningen på **20km-geografiska block**, med exakt sluten blocksumma mot kommunvärden för samtliga ålders- och differensmått.

Verklig körning i **`.github/workflows/full-city-historic-age-272.yml`** publicerar JSON `docs/data/biomass_full_forest_historic_age_272.json` först efter QA. Råa källraster och event-geometrier publiceras inte. Inga SGD3-/2025-källor eller GSHHG används.

## Vad som fortfarande INTE går att slå fast
- Modellerad skogsålder från olika rasterår kan skilja sig på grund av metodversion, definition, avverkningshistorik eller faktiskt bestånd. Även samma cell utan **registrerad** avverkning kan ha störningar. **Modellprodukternas åldersdifferens är inte uppmätt tillväxt.**
- Åldern 2000 ligger före avverkningskällans startår 2003 och kan därför avse annan skog än efterföljande ankare även om registermasken från 2003 är tom.
- Originalprodukternas råa biomassa 2015 och 2018 är ännu inte harmoniserade till en enhetlig biomassakomponent. Allometriska Marklund-/Petersson-funktioner tillåter inte en sådan harmonisering utan korrekta historiska träd-/beståndsdata och tillväxtmodell.

## Beslut efter verifierad #272
Om åldersprodukter uppvisar systematiska diskontinuiteter även över den breda 2015-/2018-avverkningsscreenade kohorten ska vi **inte** använda en enkel åldersframskrivning eller regressionskalibrering mot skillnaden i åldersraster. Välj i stället mellan:
- verifierad historiskt tidsrelevant SIS-/beståndsstrukturmodell med oberoende provytor, eller
- tydligt avgränsade känslighetsscenarier och ett explicit **okänt** resultat där historiska uppgifter saknas.

**Ingen ny fysisk v2 eller uppmätt biomassa 2000 godkänns i #272.**
