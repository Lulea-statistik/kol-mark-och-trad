# PR #230 – HTTP-diagnos för Skogsstyrelsens bildtjänst och källversion

## Verifierat problem från #228–229
Tidigare realdatakörning kontrollerade **23 avverkningspunkter** med entydigt `Avvdatum`: 8 under 2016, 8 under 2017 och 7 under 2018. **Samtliga 23** svar från `ImageServer/identify` slutade i `HTTPError`, alltså **0 verifierade UnixDay-datum**. Den gamla rapporten gav ingen HTTP-statuskod, och orsaken till felen kan inte avgöras ur den.

## Denna PR – oberoende diagnostik
`scripts/audit_imageserver_http_230.py` gör tre tydligt avgränsade kontroller, utan autentiseringsuppgifter och utan registrerade avverkningspunkter:
1. **GET** för metadata från den publicerade `SkogligaGrunddata_3_1/ImageServer`.
2. **GET identify** för Skogsstyrelsens **öppet publicerade exempelpunkt** (521656,6243207 i EPSG:3006) med `mosaicRule where=Omdrev= 2` samt `Urval` med `BandIds=[7,9]`.
3. **POST identify** med exakt samma parametrar.

Detta är en **teknisk testpunkt**, inte en observation i Luleå. Proveniensen är den officiella **tekniska beskrivningen av Skogliga grunddata 3.1 (2026-05-07), exempel 7/8**. Denna beskrivning anger att **band 8 är UnixDay**, band 5 biomassa (ton TS/ha) och att omdrev måste väljas explicit. Det är en produktbeskrivning för **aktuell bildtjänst**, inte ett bevis att dess data är samma som de äldre SLU-raster vi använder i historiska regressionsanalyser.

Rapport: `docs/data/biomass_imageserver_http_230.json` innehåller enbart:
- HTTP-statuskoder och normaliserade utfall för metadata, GET och POST;
- ArcGIS JSON-felkod om den returneras;
- om metadatasvar innehåller bandantal;
- om ett UnixDay-liknande heltal returneras utan att publicera själva värdet eller geografiska koordinater.

Anropens faktiska HTTP-svarstext, okontrollerade felmeddelanden och eventuella URL:er skrivs **inte** till JSON eller konsol. En åtkomstkod 403/404/429/5xx förblir ett åtkomstfel och får inte omtolkas som saknad skog, noll biomassa eller felaktigt geodataår.

## Varför egen workflow?
Den befintliga verkliga 25 m-pixelanalysen tar omfattande tid för NMD2018, avverkningar och många raster. Här behövs endast tre källanrop. En separat GitHub Actions `quick` med syntetisk kontroll av parametrar och `real` med faktiska API-anrop gör felsökningen reproducerbar, snabb och avgränsad. Båda jobben ska vara godkända och JSON-rapporten publicerad på PR-grenen **före merge**.

## Begränsningar och nästa steg
1. Först avgör vi om felkoden tyder på åtkomstproblem, fel tjänst-URL, parameterfel eller blockering. Ett lyckat svar på en offentligt dokumenterad punkt bevisar inte tillgänglighet i Luleå.
2. En positiv UnixDay-kontroll i **Skogsstyrelsens ImageServer 3.1** bevisar ännu inte att dess pixelversion överensstämmer med **SLU:s äldre `SGD2_BIO.tif`**. Det äldre biomassa-GeoTIFF-rastret är en separat enbandsprodukt; själva medföljande data från originalet har ingen i detta projekt verifierad tidsbandkoppling. Den åtskilda källversionen måste utredas mot dataägarens metadata eller med dokumenterad versionslikhet.
3. Inga avverkningsplatser dateras i #230, och ingen fysisk restbiomassa, avverkad mängd eller årlig biomassa 2003–2018 beräknas.

**Beslutsregel:** #230 kan ge grön programvarukontroll trots att tjänsten returnerar HTTP-fel, eftersom målet är att *identifiera och redovisa* fel. En lyckad API-förfrågan kräver explicit `VALUE_RETURNED`, och en publicerbar fysisk restbiomassafaktor kräver därutöver verifierad källversion, korrekt händelseordning och oberoende fältvalidering.
