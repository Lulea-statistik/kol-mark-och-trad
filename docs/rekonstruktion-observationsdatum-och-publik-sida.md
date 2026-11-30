# Observationsdatum och publik redovisning för rekonstruktion 2003–2018

**Metodstatus 30 november 2026:** Implementerad, reproducerbar hantering av **lokala observationsdatum** för två separata kartprodukter, samt en ny publik sida `docs/skog-rekonstruktion.html`. **Inga faktiska avverknings- eller observationsdatum för Luleå har ännu sammanförts och kontrollerats cellvis. Inga 2003–2010-värden har rekonstruerats.**

## Kritisk distinktion: modellår, observationstidpunkt och avverkningsdatum

Ett raster som heter 2015 eller 2018 är inte nödvändigtvis en skattning av skogen vid årsskiftet 2015 respektive 2018. Bakåträkning ska ske från **rätt observationsdatum per cell och modellprodukt** och skall omfatta faktisk förfluten tid och tillväxtsäsonger.

### SLU Skogskarta 2015

Enligt **SLU Skogskarta 2015 – produktbeskrivning** (Skogsstyrelsen, version 1.2, 2021-01-12) motsvarar skattningarna tillståndet vid flygfotograferingstidpunkten. Metadataskiktet redovisas per **2,5 × 2,5 km** och innehåller:
- `Datum_fran`: flygfotodatum, YYYYMMDD, **senaste datum** om flera tillfällen förekommit;
- `Flygfotoar`: flygfotoår;
- `S2_datum`: datum för Sentinel-2-bild;
- `Ruta_foto`, `Ruta_las`: ruta-/källidentifiering.

Fotograferingen kan avse flera år (i produktbeskrivningen nämns **2014, 2015, 2016**). Ett enskilt `Datum_fran` är således inte säkert första/enda fotografidatumet i en indexruta, och `S2_datum` ska inte förväxlas med den strukturella ytmodellens flygfototidpunkt. Skattningarna har rasterupplösning **12,5 m** och käll-CRS **EPSG:3006**, men produkten analyseras efter *full rasteromprojektion/omsampling* på projektets verifierade 25-metersgrid.

Källa: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-slu-skogskarta---produktbeskrivning.pdf (s. 3, 5, 8–9).

### Skogliga grunddata (SGD) omdrev 2

**Skogsstyrelsens tekniska specifikation för Skogliga grunddata** anger att band **8 = UnixDay**, det vill säga antal dagar sedan 1970-01-01. Rasterinnehållet motsvarar huvudsakligen tillståndet vid laserskanning, och omdrev 2 pågår **2018 och senare**. En fil benämnd ”2018” får inte automatiskt antas representera **hela** Luleå vid samma datum. Rätt omdrev och källa måste kontrolleras; publika karttjänster kan visa senaste omdrev i överlagring.

Källor:
- https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf (band 8, version 3.1)
- https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogliga-grunddata/

**Observera:** Metadata för SGD omdrev 2 får endast paras ihop med det faktiska SGD2-biomassarastret, inte som en generell observationstid för en *annan* produkt 2018. Både ursprunglig och faktisk CRS, korrekt omdrev och bandordning måste verifieras.

## Tidsklassning: innan, efter eller osäkert

För varje giltig cell finns ett **observationsintervall** med undre och övre gräns. Varje **avverkningspolygon med Skogsstyrelsens `Avvdatum`** rasteriseras och jämförs med just den cellens intervall:
- `Avvdatum < lägsta möjliga observationsdatum`: registrerad avverkning **före observationen**;
- `Avvdatum > högsta möjliga observationsdatum`: registrerad avverkning **efter observationen**;
- datum inom intervallet (inklusive gränser): **tidsmässigt osäker**, får inte med säkerhet placeras före/efter;
- saknat `Avvdatum`: **odaterat**, även om `Arendear` finns;
- inget polygonöverlapp: **ingen registrerad avverkning**, inte bevis för orörd skog.

Celler kan ha **flera händelseklasser samtidigt**, exempelvis avverkning före *och* efter fotografering. Datumet som Skogsstyrelsen registrerar kan vara satellitupptäckt eller härlett, inte exakt dag då skogsbruksåtgärden skedde. Ett avverkningsintervall eller extra datummarginal ska användas där precisionen inte är verifierad.

## Implementerad kod

1. `scripts/build_biomass_observation_dates.py`: Ger ett tvåbandsraster i EPSG:3006 och 25-metersgrid. Band 1 = tidigaste möjliga observationsdatum och band 2 = senaste möjliga observationsdatum, **Unix-dagar**. För SLU2015 läser det metadata-värdet `Datum_fran` per polygon och kan applicera osäkerhetsmarginal i dagar. Överlappande metadatarutor med flera datum flaggas som okända i stället för att tilldelas arbiträrt datum. För SGD2 läser det rätt källrasters **band 8** och omsamplar **hela rastergridet**, inte bara gränser eller hörn.
2. `scripts/classify_harvest_vs_observation.py`: Läser avverkningspolygoner ur behörig GeoPackage, kontrollerar källans CRS och klassar dem per cell med bitflaggor: **1 = före, 2 = efter, 4 = observationstidsosäker, 8 = odaterad**. En separat bandmask visar var giltigt observationsdatum finns. Flera flaggor kan samexistera.
3. `docs/skog-rekonstruktion.html`: En ny fristående webbplatsvy anpassad för kommun och medborgare. Den visar redan **verifierade modelljämförelser**, **tydligt märkta scenarier** och metodens framsteg. Inget framtida 2003–2018-resultat antyds finnas innan det faktisk körts. Originalraster ersätts inte.

### Kommandoexempel (lokala behöriga källfiler)

```bash
python scripts/build_biomass_observation_dates.py \
  --product slu2015 \
  --grid /lokal/lulea_25m_epsg3006.tif \
  --metadata /lokal/slu2015_index_metadata.shp \
  --date-field Datum_fran \
  --uncertainty-days 180 \
  --output metadata/slu2015_obs_dates.tif \
  --report metadata/slu2015_obs_dates.json

python scripts/build_biomass_observation_dates.py \
  --product sgd2 \
  --grid /lokal/lulea_25m_epsg3006.tif \
  --source /lokal/sgd2_correct_omdrev_with_band8.tif \
  --band 8 \
  --uncertainty-days 30 \
  --output metadata/sgd2_obs_dates.tif \
  --report metadata/sgd2_obs_dates.json

python scripts/classify_harvest_vs_observation.py \
  --dates metadata/slu2015_obs_dates.tif \
  --harvest /lokal/sksUtfordAvverk.gpkg \
  --layer VERIFIERAT_LAGERNAMN \
  --output metadata/slu2015_harvest_timing.tif \
  --report metadata/slu2015_harvest_timing.json
```

**180 respektive 30 dagar ovan är illustrativa marginaler, inte källverifierad datumprecision.** De ska bestämmas utifrån ursprungsmetadata/insamlingsintervall. Om 2015-rutans `Datum_fran` enbart avser **sista** fotodatum kan inte ett godtyckligt ±-intervall automatiskt garantera att alla underliggande observationer ingår.

## Metodiska spärrar före publik historisk rekonstruktion

- Kontrollera vilka data som faktiskt representerar 2015 respektive SGD2-rastret 2018 per cell; 2018 års SGD2 påstås inte automatiskt vara SLU Skogskarta 2018.
- Sammanför datum, avverkningshistorik, beståndsålder och trädslag **på samma 25 m EPSG:3006-grid**; märk luckor.
- Beräkna virkesvolym från verkliga observationsdatum till valt målår med verifierad bonitet och åldersberoende tillväxt/avgång. Avverkning före respektive efter observationen måste hanteras efter ordningsföljd. En **polygon innebär inte en uppmätt avverkningsvolym**.
- Skatta biomassa från rekonstruerad volym med jämförbar definition per trädslag/ålder.
- Visa separat resultat från 2015- och 2018-ankare, spatial täckningsgrad, osäkerhetsintervall och jämförelse mot oberoende fältreferens.
- Bevara 2010 års originalvärden och övriga originalmodeller. När kvalitetskontrollen är godkänd kan alternativa modellerade värden väljas i webbgränssnittet, men inga alternativ används automatiskt som observerad sanning.

**Publik sida efter merge:** https://lulea-statistik.github.io/kol-mark-och-trad/skog-rekonstruktion.html
