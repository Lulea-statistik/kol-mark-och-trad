# Verkliga skanningsdatum i Luleå: SGD omdrev 2, REST-pilot

**Status 2026-12-01:** Implementerat arbetsflöde för att anropa Skogsstyrelsens riktiga datumtjänst. **Uppmätta datum för Luleå anges inte förrän GitHub-körningen lyckats.** En punktpilot kan inte ersätta ett heltäckande dateraster.

## Verifierad publik tjänst och rätt omdrev

Skogsstyrelsens tekniska dokumentation, version 2026-05-07, anger följande API:

- `https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer/identify`
- `mosaicRule={"where":"Omdrev=2"}`
- `renderingRule={"rasterFunction":"Urval","rasterFunctionArguments":{"BandIds":[7,9],"IncludedRanges":[0,65535,0,2]}}`
- Inkommande koordinater: **EPSG:3006**. Band 8 är `UnixDay` och har index 7 när `Urval` använder nollbaserade bandindex.
- Den aktuella tjänsten innehåller även **omdrev 3 (2025–)** och väljer senaste omdrev som standard. Explicit `Omdrev=2` är nödvändigt.

**Källa:** https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf, särskilt sidorna 2–3 och 17.

## Vad piloten gör

`scripts/pilot_real_sgd2_scan_dates.py` väljer ett regelbundet, geografiskt spritt prov över kommunens verifierade gräns. De valda punkternas EPSG:3006-koordinater används vid en `identify`-fråga mot **SGD omdrev 2**. Svarets numeriska datum läses som dagar efter 1970-01-01. Saknade punkter och API-fel redovisas separat. Källsammanfattningen sparas som GitHub Actions-artefakt, aldrig som fabricerad data.

**Begränsning:** Ett sådant prov anger möjliga skanningsår i Luleå. Det uppskattar inte kommunens andel skannad skogsmark, representerar inte samma produkt som SLU Skogskarta 2015 eller 2018 och kan inte användas som generella observationstidpunkter i en biomassarekonstruktion.

## Nästa faktiska databehov

1. Hämta hela **SGD2 omdrev 2:s** datumraster, eller geografiskt sammanhängande daterade metadata som faktiskt täcker Luleå, och verifiera omdrev per cell.
2. Hämta **SLU Skogskarta 2015:s** egna 2,5 km metadataindex med `Datum_fran` och koppla till just den SLU-produkt som används.
3. Validera produktidentitet mot `scripts/verify_observation_anchor_provenance.py`, följt av före/efter-klassning av `Avvdatum` från de verkliga SKS-avverkningarna.
4. Redovisa saknade datum och flerfaldiga insamlingsdatum som okända. Räkna inte virkesvolym bakåt innan faktiskt källunderlag och tillväxtmodell är verifierade.
