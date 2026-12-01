# PR #158 – öppna nytt spår för grundyta och ståndortsindex

**Status: källinventering 2026-12-01; ingen rekonstruktion utförd.**

## Varför ny analys?

Realdatakörningen från PR #157 (GitHub Actions 46629272972) gav **184 102** parade skogsceller och **100 % inom den definierade toleransen** (absolut differens högst max(1 rå enhet, 5 % totalvolym)) mellan SLU Skogskarta 2015:s totalvolym och tall+gran+löv. Bara 18 systematiskt valda block användes; detta är en intern konsistenskontroll och **inte** validerad artsammansättning, historisk ålder eller representativt kommunmedel.

PR #156 markerade grundyta som saknad i de undersökta källorna. **Detta ska nyanseras:** Skogsstyrelsens nedladdningssida för skogliga grunddata visar **Grundyta omdrev 1, omdrev 2 och omdrev 3**. Den officiella ImageServer-tjänsten har separata omdrev och tillgängliga rasterfunktioner. För ståndortsindex finns officiella Atom-nedladdningsflöden SIS tall/gran, även om de tidigare prövade SLU-GeoTIFF-adresserna för SIS gav HTTP 404. Åtkomst till en flödespost säger inte att ett specifikt länsraster eller dess metadata lästs.

## Officiella källor

- Skogsstyrelsen, skogliga grunddata: https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogliga-grunddata/
- Nedladdningskatalog (bl.a. grundyta, omdrev 1/2): https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ladda-ner-geodata/
- Public ImageServer: https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer
- SIS gran: https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISGran.xml
- SIS tall: https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISTall.xml
- Officiell teknisk beskrivning: https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf

## Exakt vad koden gör

`scripts/audit_sks_basal_area_and_sis_sources.py` testar med verkliga HTTP-anrop (1) tjänstens metadata (2) aktuella item-ID:n för omdrev 1 och 2 samt (3) SIS tall/gran Atom-flöden och deras publicerade nedladdningslänkar. ID:n får inte hårdkodas, eftersom tjänstens objekt-ID kan ändras. Alla tekniska åtkomstfel och saknade länkar bevaras i JSON-artefakten.

**Detta är inte en rasterläsning** och verifierar inte grundytans bandvärden, GIS CRS, fysisk skala, datum, pixelöverensstämmelse, SI-algoritm eller observationstidpunkt. Därför är indikatorerna `basal_area_units_verified`, `basal_area_source_date_verified` och `sis_physical_units_verified` falska i rapporten.

## Nästa steg efter verifierad källa

1. Identifiera rätt **grunytaband** i ImageServer och relevant skanningsdatum/omdrev 1 och 2 i Luleå; hämta ett avgränsat rasterutdrag och verifiera band, **m²/ha**, NoData och EPSG från innehåll och produktbeskrivning.
2. Hämta ut rätt länsbilaga för SIS tall/gran via XML, kontrollera licens, källdatum, EPSG, enhet, typ av ståndortsindex och NoData.
3. Anslut efter källverifiering grundyta, 2015 trädslagsvolym och höjd/diameter på **samma EPSG:3006 25 m-rutnät**. Vid analys av olika tidssteg krävs daterad laserskanning per cell, inte bara produktnamn.
4. Välj forskningsbaserad tillväxtmodell först när specifika krav på grundyta, ålder, trädslag, SI, gallring och klimat kan fyllas med granskade data. Ingen 2025-ålder bakåtdateras automatiskt.
5. Behåll 2003/2010-celler som ej rekonstruerbara där historisk tillståndsinformation saknas; 2010 års äldre biomassa är aldrig facit.

## Kvalitetsgräns

Om metadata-API:t eller XML-flödet svarar är det **enbart källupptäckt**. Först en separat verklig rasterpilot kan ge datafördelning, tidsjämförelse, osäkerhet och eventuell modellindata. Denna PR publicerar inga nya förråd eller tillväxttal.
