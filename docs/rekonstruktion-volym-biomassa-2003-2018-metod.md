# Rekonstruktion av virkesvolym och biomassa 2003–2018 – metod och första datasteg

**Status 30 november 2026:** Implementerad, testbar tidsklassning av Skogsstyrelsens *registrerade* utförda avverkningar, men **inte en färdig historisk volym- eller biomassarekonstruktion**. För faktisk Luleåstatistik krävs källans geopackage (eller motsvarande verifierad vektorexport), de faktiska 2015/2018-ankarrastren och en dokumenterad bonitets- och tillväxtmodell.

## Varför året 2003 är möjligt – och osäkert

Skogsstyrelsen har använt satellitbaserad skillnadsanalys för utförda avverkningar **sedan 2003**. Det är den tidigaste ordinarie detektionsperioden för denna datakälla, **inte en garanti för fullständig, cellprecis historik**. Materialet täcker inte alla små eller oanmälda avverkningar, och skillnader i detektionsmetod/kvalitet (särskilt från 2022) måste beaktas. Det är därför fel att kalla celler utan polygon *orörd skog*.

Källor:
- [Skogsstyrelsen, utförd avverkning – produktbeskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf), daterad 2026-01-13.
- [Skogsstyrelsen, Utförd avverkning – Atom-nedladdning](https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=UtfordAvverk.xml), rikstäckande `sksUtfordAvverk_gpkg.zip`, EPSG:3006.
- [Skogsstyrelsen ArcGIS REST lager 6](https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogsbruk/MapServer/6) med fälten `Avvdatum`, `Arendear`, `Kalladatum`, `Arealha`.

**Datumhantering:** `Avvdatum` är fältet som beskriver datum för utförd avverkning; `Arendear` är **registreringsår för anmälan/ansökan** och får inte ersätta saknat avverkningsdatum. `Kalladatum` anger datumets källa och ska behållas som kvalitetsindikator. En satellitupptäckt avverkning kan ha tidsmässig osäkerhet mellan före-/efterbilderna; uppgifterna ska därför inte betraktas som exakt avverkningsdag.

## Modellkedja: först volym, sedan biomassa

| Steg | Beräkningsfråga | Status |
|---|---|---|
| 1. Historiska händelsepolygoner 2003–2018 | Var och när har en *registrerad* utförd avverkning identifierats? | **Implementerad för lokal GPKG** – ännu ej körd på verkliga Luleåpolygoner |
| 2. Gemensam geometri | Vilka 25-metersceller i Luleå har giltiga data, och vilken del överlappar händelser? | Kod finns för full rasterisering till EPSG:3006 och explicit kommunmask |
| 3. Två volymankare | Hur stor modellerad volym finns 2015 respektive 2018 vid samma cell? | Befintlig modellkälla finns i projektet; kräver validerad cellvis sammanställning |
| 4. Bonitet + trädslag + ålder | Hur stor **nettoförändring i stående virkesvolym** kan förväntas varje år? | **Ej kalibrerad**. SI Tall/Gran är identifierade men faktiska lokala rastervärden och tillväxtfunktion saknas |
| 5. Utan registrerad störning | Rekonstruera volym från båda ankare bakåt med ålders-/bonitetsfunktion | Planerat efter validering |
| 6. Med registrerad störning | Rekonstruera tidigare **före avverkning** med explicita antaganden om uttag och återväxt | Planerat; polygonen visar inte avverkad volym och ger inte ensam ett entydigt förflutet |
| 7. Biomassa | Omvandla rekonstruerad volym med ålders- och trädslagsspecifika funktioner till identiska biomassakomponenter | Planerat efter metadata- och modellkontroll |
| 8. Oberoende kontroll | Jämför två rekonstruktioner, fältreferenser och originalmodellerna 2005/2010 | Behövs innan ersättningsvärden kan tas i bruk |

**Viktig matematik:** Bakåt från referensår `A` till målår `t` gäller

`V(t) = V(A) - summa_årlig_nettotillväxt(t..A) + summa_uttagen_volym(t..A) + andra_förluster(t..A)`.

Volym i m³sk per hektar och faktiska avverkningsmängder måste först definieras konsekvent. Om en avverkning saknar uppgift om uttagen volym kan vi inte bestämma föregående bestånds volym från senare raster utan ytterligare empirisk modell. Årlig nettoförändring är inte identisk med bonitet eller bruttotillväxt. Biomassa följer inte automatiskt genom en konstant omräkningsfaktor för alla åldrar/trädslag.

**Särskilt för 2003:** Detektorn börjar 2003, men ett bestånd som avverkades 2004–2015 kan vara ungt i både 2015 och 2018. Då kan bakåträkning från ett ungt efteravverkningsbestånd inte återge det äldre beståndet före avverkningen utan historiska uppgifter om avverkat virkesförråd, avverkningsår, trädslag och ålder. Redovisa dessa områden separat med låg tillförlitlighet eller uteslut dem ur en huvudserie.

## Nytt rasteriserat avverkningsregister

Skriptet `scripts/build_harvest_timeline_2003_2018.py` tar en **lokalt nedladdad, behörig GeoPackage** från Skogsstyrelsen, kontrollerar dess faktiska CRS, läser `Avvdatum`, klipper polygoner till Luleås geometri och rasteriserar till ett verkligt **EPSG:3006 25m-raster**. Projektets kommungräns i GeoJSON läses explicit som EPSG:4326 och omprojiceras geometriskt till EPSG:3006.

Output `metadata/lulea_harvest_events_2003_2018.tif` består av fyra band:

1. Årlig händelsemask som heltalets bitar: bit 0 = 2003 … bit 15 = 2018. Detta tillåter **flera händelseår i samma cell**, utan att en senare avverkning skriver över en tidigare.
2. Flagga för polygon med saknat giltigt avverkningsdatum.
3. Kommunmask (1 = inom Luleå; 0 = utanför) för att skilja 0 händelser från utanför undersökningsområdet.
4. Antal *unika registrerade avverkningsår* per cell. Flera överlappande polygoner med samma år räknas som ett år; inte som flera volymuttag.

En JSON-rapport redovisar årlig rasteriserad areal, polygonantal, överlappande händelseår, odaterade polygoner och **separata statusmasker för alla bakåtriktningar** från 2015 respektive 2018 till varje målår från 2003. Statusklasserna är:

- Inga **registrerade** händelser eller odaterade polygoner mellan mål- och ankarår – *möjligt modellfall*, inte garanti om ostört bestånd.
- En eller flera **registrerade** händelser mellan mål- och ankarår – *kräver uttags-/föryngringsmodell innan rekonstruktion*.
- Överlapp med **odaterad** polygon – *tidsmässigt osäker; exkludera ur säker huvudrekonstruktion*.

En polygon med `Arendear` men utan `Avvdatum` förblir **odaterad**. En avverkning under ankaråret kan ligga före eller efter underliggande bildinsamling; behandla därför årtalet som ett osäkert tidsfönster vid slutlig rekonstruktion.

### Kommando (verkliga källfiler måste tillhandahållas)

```bash
python scripts/build_harvest_timeline_2003_2018.py \
  --harvest /lokal/sksUtfordAvverk.gpkg \
  --grid /lokal/lulea_25m_epsg3006.tif \
  --boundary docs/data/lulea_boundary.geojson \
  --output metadata/lulea_harvest_events_2003_2018.tif \
  --report metadata/lulea_harvest_events_2003_2018.json
```

GeoPackage-lagret kan anges med `--layer`. GPKG:s koordinatsystem läses och verifieras från filen; inget käll-CRS antas. Referensrastret måste vara **25 m EPSG:3006** och täcka kommunpolygonen. Ingen geopandas används. Råa källfiler, koordinatdata eller biologiskt osäkra korrigeringar publiceras inte automatiskt på GitHub Pages.

### Nästa beslutspunkt

Kör den här rutinen på Skogsstyrelsens **faktiska** avverkningspolygoner. Redovisa tidsmässig täckning 2003–2018, andel celler med störning per bakåträkning och händelser vars datum är osäkert. Därefter verifierar vi trädslag, ålder, volym och bonitet på samma rastergrid och kör en första begränsad volymrekonstruktion på bestånd utan registrerade händelser.

**Inga 2003–2010-värden i projektet har ännu rekonstruerats eller ersatts.** Varken avverkningspolygoner eller 2015/2018-modellerna är tillräckliga ensamma för att bevisa ett historiskt beståndsförråd.
