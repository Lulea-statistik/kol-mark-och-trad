# #243 – Verifiera laserskanningsdatum för omdrev 3, innan SGD3 används som tidsankare

## Redan genomförd källinventering – undvik dubbelarbete
- **#170–171, #198** har redan verifierat den officiella vektortjänsten för laserskanningens 2,5 km indexrutor. Exakt befintlig källa: `https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0/query`.
- **#170–171** och `scripts/audit_lulea_sks_scan_dates.py` har granskat fälten `ObjectId`, `Indexruta`, `Las_Namn`, `Datum`, `Lov_Avlov`, `Omdrev`. **#198** har rasteriserat `Omdrev 2` på 25 m EPSG:3006 till datumgrid. Detta behöver **inte** upprepas.
- **#242** har hämtat och arkiverat ett verkligt **SGD omdrev 3** biomassaraster för Luleå, men dess fil med ett biomassa-band innehåller inte automatiskt bildtjänstens **band 8 UnixDay**, och tidskälla för varje biomassapixel har därmed **inte** verifierats. [Releasen](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/biomass-sgd3-omdrev3-lulea-v1).

## Ny bekräftelse från Skogsstyrelsen

[Produktbeskrivningen, uppdaterad 2026-09-23](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-skogliga-grunddata---produktbeskrivning.pdf) anger att **ett separat GeoPackage (GPKG) med metadata per 2,5 km indexruta** tillhandahålls med:
- `Indexruta` – Lantmäteriets geografiska identifierare för skanningsrutan,
- `Las_Namn` – identifierar LAZ-källfilen och skanningsblocket,
- `Datum` – laserskanningsdatum; vid fler skanningar används det senaste,
- `Lov_Avlov` – bedömd lövad/avlövad skanning.

Produktbeskrivningen säger också att skattningarna främst beskriver skogen **vid laserskanningstillfället**, inte vid nedladdningsdatumet. Den gemensamma [tekniska Skogliga Grunddata 3.1-beskrivningen](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf) dokumenterar **band 8 UnixDay** i **mosaiktjänsten**. I #241 var just rastermosaikens REST-endpoints åtkomstblockerade med HTTP 401, men **den äldre separata vektorindexkällan är sedan tidigare verifierad och användbar**.

## Vad #243 gör

`scripts/audit_sgd3_lulea_scan_metadata_243.py` återanvänder *samma tidigare officiella 2,5 km-vektortjänst*, med nytt uttryckligt filter **`Omdrev = 'Omdrev 3'`**.

1. Kräver att rätt studiegräns läses från `docs/data/lulea_boundary.geojson` i **EPSG:4326** och transformerar hela Shapely-geometrin till **EPSG:3006**.
2. Läser verkliga indexpolygoner, `Datum`, `Indexruta` och `Las_Namn` för bara omdrev 3, med identifierar- och antalspaginering. Data från omdrev 1 eller 2 får aldrig räknas med.
3. Validerar originaldatum till läsbara ISO-datum från 2025–2026. Okända eller orimliga rader exkluderas och redovisas, inte tilldelas ett antaget 2025.
4. Klipper exakta indexpolygoner mot Luleås arbetsgräns och rasteriserar deras verkliga geometrier på samma förankrade **EPSG:3006/25m-grid** som i #198. Polygonöverlapp ges okänt datum i stället för godtyckligt val.
5. Publicerar antal **officiella omdrev-3-indexrutor**, faktiskt förekommande skanningsdatum, datum per kalenderår, antal daterade/odatade 25-metersceller och granskade källa-/CRS-fält som JSON. Det temporära datumrastret och rågeometrierna publiceras inte.
6. Om det **inte finns några omdrev 3-polygoner** i indexkällans geografiska urval publiceras noll daterade metadataindexrutor men **inte slutsatsen att biomassarastret saknar giltiga 2025-värden**. Det kan vara tidsförskjuten metadata eller annat metadataflöde.

## Vad #243 INTE visar

- Samstämmighet mellan indexrutan `Las_Namn` och exakt den rasterkälla som gav omdrev-3-biomassapixeln: kräver separat produkt-/rasterkällkoppling.
- Ännu **ingen** treankars-pixelöverlappning för #237:s 130 623 celler eller #239:s 109 651 celler. Antal dated 25m-indexceller är inte antal giltiga SGD3-biomassaceller.
- Inte att hela kommunens omdrev 3-biomassa observerades 2025; index kan innehålla 2025 och 2026.
- Inte att 2015, SGD2 och SGD3 använder jämförbar biomassa-komponent eller att någon produkt är oberoende fältmätt facit.
- Ingen biologiskt validerad framåt- eller bakåträkning och ingen ny fysisk biomassamodell v2.

## Nästa steg
När den verkliga metadata-rapporten är verifierad: maska det **redan arkiverade** SGD3-biomassarastret mot samma 25m-grid och korsklassa **faktiskt giltiga SGD3-biomassaceller** med omdrev-3-källindex samt kontrollera vilka av #237/#239-cellerna som har båda. Om indexets datum och rasterkällans identitet kan verifieras kan vi skapa en tidpunktsbaserad jämförelse mot 2015 och SGD2 och därefter pröva framåt- och bakåtförutsägelser.
