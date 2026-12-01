# Norrbottens ståndortsindex: identifiera riktiga ZIP-filer utan att anta giltiga rasterdata

**2026-12-01 – nästa steg efter PR #158.**

## Faktiskt resultat från PR #158

Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46631442067 lyckades, men sammanfattningsloggen visar:
- ImageServer: `ACCESS_OR_METADATA_FAILURE`
- Omdrev 1 och 2 ID-frågor: `ACCESS_OR_METADATA_FAILURE`
- SIS Gran och Tall: `ATOM_REACHABLE_LINKS_UNVALIDATED`.

Detta verifierar **inte** grundyta eller ståndortsindex som användbar historisk rasterindata.

## Exakta källfiler för Norrbotten

Skogsstyrelsens officiella Atom-visare redovisar:
- `sks_SISTall25.zip` – ståndortsindex tall, Norrbottens län
- `sks_SISGran25.zip` – ståndortsindex gran, Norrbottens län

Katalogen uppger rasterdata i **EPSG:3006**, men en katalogetikett räcker inte för att fastställa rasterfilens CRS, pixelstorlek, NoData, enhet eller observationstidpunkt.

- https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=SISTall.xml
- https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=SISGran.xml

## Vad PR #159 kontrollerar

Skriptet `scripts/audit_norrbotten_sis_download_links.py` läser de två verkliga Atom-flödena, identifierar exakt en ZIP-länk per trädslag med rätt länsnummer 25, och prövar HTTP HEAD mot respektive URL (utan att hämta hela ZIP-arkiven).

Utfall delas i **åtkomlig fil-URL**, **HEAD misslyckades** och **länk saknas eller är tvetydig**. HEAD-fel kan bero på serverbegränsning och är inte bevis att filen inte finns. Endast aggregerad QA och offentliga käll-URL:er sparas.

## Licens och distributionsvillkor

Atom-visarna anger villkor om registrering och överenskommelse kopplat till vidareförmedling och kommersiell användning. Kontrollera de faktiskt tillämpliga villkoren innan rasterinnehåll laddas ned, publiceras eller omfördelas. Den här PR:n läser bara öppna metadata och provar HEAD: inga GIS-raster eller licensbelagda ZIP-innehåll lagras eller publiceras.

## Vad nästa PR måste visa

1. Läs och verifiera fysiska rasterheaders (EPSG, pixelstorlek, NoData, skala, värdeenheter) **efter** godkända åtkomst- och användningsvillkor.
2. Skilj modellens SIS-värde från faktiskt observerad tillväxt och verifiera att produktens årsangivelse (2025) kan användas som proxy för äldre skogsmark.
3. Utför maskning i rasterkällans CRS och full reprojicering till det gemensamma EPSG:3006-gridet före samanalys. Vid webbvisning i EPSG:3857 krävs full rasterreprojicering.
4. Fortsätt grundytespåret separat med fungerande karttjänst eller länsvisa nedladdningslänkar och dokumenterade skanningstidpunkter.
5. Ingen historisk 2003/2010-biomassa eller -volym beräknas förrän vetenskaplig modell och obligatoriska indata passerat kvalitetsgranskningen.
