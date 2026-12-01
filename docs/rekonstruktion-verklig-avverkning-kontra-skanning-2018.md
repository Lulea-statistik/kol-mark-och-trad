# Datumsatt jämförelse: verkliga avverkningar mot SGD2-skanningen 2018

**Status:** Metod och körning för verkliga källdata är implementerade. **Inga faktiska klassningsantal publiceras innan GitHub Actions har genomfört och verifierat källkörningen.**

## Syfte

Jämför Skogsstyrelsens registrerade avverkningar 2003–2018 (`Avvdatum`) med datum för **omdrev 2** i Skogsstyrelsens 2,5 km laserskanningsmetadata (`Datum`, `Omdrev`), som för Luleå motsvarar 12 juli–1 september 2018.

Samma kommungräns i EPSG:4326 transformeras korrekt till EPSG:3006. Två verkliga underlag läses i EPSG:3006 på *exakt samma* 25-metersrutnät. Rastermetadata och den faktiska affina transformen kontrolleras; enbart koordinatbounds används **inte** som rasterreprojektion.

## Klassificering per cell

En cell inom kommunen med giltigt skanningsmetadata får bitflaggor för en eller flera registrerade polygonhändelser:

- **1:** registrerat `Avvdatum` före skanningsdatum minus 30 dagar.
- **2:** registrerat `Avvdatum` efter skanningsdatum plus 30 dagar.
- **4:** registrerat `Avvdatum` inom ±30 dagar (tidsmässigt känsligt).
- **8:** registrerad avverkningspolygon som saknar `Avvdatum`.
- **0:** ingen registrerad avverkning 2003–2018, **inte** verifierat avverkningsfri skog.

**±30 dagar är endast ett känslighetsval**, inte en källverifierad säkerhetsmarginal för satellitupptäckt och faktisk avverkning. Bitflaggor kan förekomma samtidigt vid fler händelser på samma cell. De summerade gruppantal som rapporteras från flaggor kan därför **inte adderas**; de 16 exklusiva bitkombinationerna ger korrekt uppdelning.

Celler utan skanningsdatum redovisas separat. Detta innebär en kommuntäckande första klassning; **endast celler med giltiga skogsmodellvärden och verifierad matchning till just SGD2:s skanning** kan ingå i en framtida tillväxt-/volymrekonstruktion.

## Tekniskt genomförande

- `scripts/build_real_sgd2_scan_date_coverage.py`: hämtar och rasteriserar samtliga relevanta omdrev 2-indexrutor från en riktig publikt åtkomlig metadatakälla.
- `scripts/fetch_real_harvest_grid_2003_2018.py`: hämtar avverkningspolygoner till tillfällig GPKG.
- `scripts/analyze_real_harvest_vs_sgd2_scan_dates.py`: lägger avverkningspolygonerna på **fönsteravgränsade** delar av datumrastret och klassar mot varje cells skanningsdatum. Detta undviker att rasterisera varje polygon över hela kommunrutnätet.
- `.github/workflows/real-harvest-versus-scan-2018.yml`: hämtar verkliga data från båda tjänsterna, verifierar EPSG:3006, exakt 25m-transform, tidigare verifierad skanningstäckning (5 391 169 daterade rutor) och publicerar **endast en sammanfattande rapport som artefakt**.

**Metodgräns:** Skanningsdatumet kommer från indexmetadata, inte från SGD2-rastrets band 8 (den rastertjänsten gav HTTP 401). Ingen koppling till SLU Skogskarta 2015 eller 2018 är påvisad. Avverkningspolygonerna är inte en fullständig avverkningslogg och innehåller inga volymuttag.

## Källor

- Skogsstyrelsen, skanningsmetadata: `https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0`
- Skogsstyrelsen, Utförd avverkning: `https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogsbruk/MapServer/6`
