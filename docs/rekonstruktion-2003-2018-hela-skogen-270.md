# #270 – Hela Luleås skog: verkliga 2015/2018-ankare och registrerade avverkningar 2003–2018

## Huvuduppgift
Rekonstruera skogens historiska biomassaförråd **bakåt** mot år 2000, utan att förutsätta att SGD3/2025 är tillgänglig. #269 gav ett årsregister från tidigare pilotdata; här genomförs den efterfrågade **faktiska cellvisa kommunövergripande analysen**, inte en upprepning av pilotens siffror.

## Urval och verifierat koordinatsystem
- **EPSG:3006**, samma **25m** arbetsgrid och strikt NMD2018-skogsmask som #265: **1 425 058** skogsceller = **89 066,125 hektar**, verifieras maskinellt på originalrutnätet.
- NMD2018:s original **10m EPSG:3006** klassas på källgridet och omprojiceras i **hela 25m-rastergridet** före maskning. Vatten utesluts via originalets specifika klasskoder.
- Biomasstöd från separata modellerade originalklipp för **SLU2015 EPSG:3006/12,5m** och **SGD2/2018 EPSG:3006/10m**. Rasterna läses efter faktisk full rasterresampling till samma 25m-grid. Ursprungliga NoData och scaling kontrolleras. **Ingen SGD3, 2025-ålder, 2010-referens eller framtidsinformation används**.
- Skogsstyrelsens `Avvdatum` 2003–2018 rasteriseras från faktiskt auktoriserat GeoPackage, i EPSG:3006/25m. Rasterband 1 innehåller **16 bits**, bit 0 = 2003 genom bit 15 = 2018. Rasterband 2 redovisar **odaterade polygoner** separat. `Arendear` (ärendeår) används inte som avverkningsdatum.
- En cell redovisas som avverkningspåverkad för målåret **t** i relation till ett ankare **A** om ett registrerat år ligger i **(t,A]**. År då avverkningen skett hanteras alltså som ett möjligt skifte **inom kalenderåret**; årsstatus avser årets slut. Celler där en odaterad polygon berör masken hamnar separat som **okända**, inte i avverkningsfri klass.

## Leverans
`scripts/audit_full_city_historical_harvest_270.py` itererar **alla** 25m-rasterfönster, utan det gamla piloturvalet eller 2025-giltighet. Skriver `docs/data/biomass_full_forest_historical_harvest_270.json` efter verklig QA:

1. Antal och andel **giltiga biomassaproduktceller** 2015 och 2018 på full strikt NMD-skog, separat och tillsammans. Tidigare #266 visade **1 298 054** (2015) respektive **1 425 058** (2018); dessa fungerar endast som verifieringsvärden och inga 2025-raster ingår.
2. För respektive ankare och målår **2003–ankaret** separeras giltiga ankarsceller i: **inga registrerade mellanliggande avverkningar**, **minst en registrerad mellanliggande avverkning**, **okänt avverkningsdatum**. Ogiltiga ankarceller får egen bortfallskategori. Alla grupper sluter exakt för varje år.
3. Per ankare, år och geografiskt 20km-block samma klassantal för att möjliggöra senare spatialt separerad modell-/valideringsdesign.
4. Avverkningar är inte biomassa eller skadekvantitet. Det ingår **ingen fiktiv föravverkningsbiomassa, avverkad mängd eller antagen årlig fysisk tillväxt**.

### Bakåträkning efter färdig #270
- **Avverkningsfri enligt registret:** pröva relevant daterad beståndsstruktur och ålders-/SIS-funktion för separat 2015- och 2018-ankrad historisk utveckling. #235:s antagna takter får bara ligga kvar som känslighetsjämförelse, inte ersätta en validerad funktion.
- **Avverkad mellan målår och ankare:** det nuvarande ankaret kan avse *ett annat yngre bestånd*. Polygonen ger händelsetid men inte äldre förråd. Dessa celler kräver **historiskt beståndsunderlag och en föravverkningsmodell**; ingen invertering av det nyare beståndets biomassa över kalavverkningen.
- **2000–2002:** avverkningsunderlaget har ingen verifierad täckning; markera explicit okänt tills äldre källor kontrollerats. Ingen 2000-nivå publiceras automatiskt från 2003-kohorten.

## Publicering och QA
En särskild GitHub Action `full-city-historical-harvest-270.yml` hämtar **endast** verkliga äldre biomassakällor, NMD och avverkningspolygoner. Den använder inte otillgängliga 2025-/GSHHG-servrar och kör samma originaldataingångar som den tidigare pilotkedjan. Test på syntetiskt årbitsmönster plus verkliga avstämningar mot #265 och de verifierade 2015/2018-täckningsantal som uppmättes i #266. Fullt källindata- och urvalsflöde är auditerbart och publicerar inga råa privata geodata.

**Ingen biologiskt kalibrerad fysisk v2 godkänns i denna etapp.**
