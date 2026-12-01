# PR #170 – Lokala laserskanningsår i Luleå för Skogsstyrelsens omdrev 1 och 2

**Metodstatus 2026-12-01: sökning mot officiell datumtjänst. Utfallet är inte verifierat förrän verklig Actions-körning är godkänd.**

## Varför skanningsdatum krävs

PR #169:s verkliga Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46650611091 gav **88 942** jämförbara celler med grundyta från både omdrev 1 och 2. Av dessa hade 53 779 positivt värde i båda och 32 249 noll i båda. Medianen av skillnaderna var 0,00 råenheter på samtliga parade celler, respektive **+0,64 råenheter** på delgruppen med positiva värden i båda omdreven.

**Detta är inte uppskattad biologisk tillväxt** – varken råvärdenas fysiska enhet, lokala skanningstidpunkter, metodskillnader eller avverkningar har kvalitetssäkrats för jämförelsen.

## Officiell primärkälla för datum

Skogsstyrelsens offentliga ArcGIS-lager:

https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer/0

Katalogen anger **EPSG:3006** och 2,5 km-celler med datum för Lantmäteriets laserskanning för omdrev 1/2/3. Fältlistan innehåller `Indexruta`, `Datum` (text, högst 10 tecken), `Omdrev`, `Lov_Avlov`, `Skannermodell`, `Block` och centerkommun. Ett geografiskt rutnät kan ha skannats vid flera datum, vilket källan uttryckligen varnar för.

Skogsstyrelsens beskrivning: https://www.skogsstyrelsen.se/skogligagrunddata

## Vad denna PR gör

`scripts/audit_lulea_sks_scan_dates.py`:

1. Läser befintlig lokalt tillgänglig Luleå-arbetsgeometri i **deklarerat EPSG:4326**, transformerar dess koordinater med pyproj till EPSG:3006.
2. Använder **arbetsgeometrins bounding box**, inte den exakta kommunpolygonen, som geografisk sökgräns för officiella 2,5-km-rutor. Rutorna får alltså omfatta platser utanför kommunen. Det markeras tydligt.
3. Frågar ArcGIS REST-källan efter `Omdrev 1` och `Omdrev 2` via uppdelad ID-paginering; kontrollerar att alla efterfrågade poster återkommer.
4. Redovisar per omdrev antal 2,5-km-rutor, årsfördelning av dokumenterade skanningar och antal saknade/ogiltiga datum.
5. Exporterar endast aggregerad QA i JSON, ingen licensbelagd geometri eller raster.

GitHub Actions underkänner realjobbet om en av de två omdrevens metadata saknas eller om inga giltiga skanningsdatum finns. Tjänstfel ska **inte** ge grönt realresultat.

## Nödvändiga begränsningar och fortsättning

- Officiellt `Datum` avser en 2,5-km-ruta, inte nödvändigtvis ett unikt **pixeldatum**. En ruta kan innehålla flera skanningstillfällen, och datumet behöver matchas spatialt mot de valda rastercellerna.
- Resultat baserade på arbetsgeometrins bounding box kan inte betraktas som kommunstatistik och är **inte den exakta datatäckningen för Luleå kommun**.
- Följande steg: mappa rutorna till de **faktiskt parade grundytecellerna** och klassa kalenderintervallet mellan skanningsomdreven. Det kräver en fullständig geometrikoppling, inte bara medelvärde av årsfördelning.
- Grundyte-GeoTIFF-råvärden måste fortfarande verifieras som faktiska `m²/ha` enligt rätt källversion innan numeriska biologiska slutsatser.
- När skanningstider är kopplade per cell behöver även registrerade avverkningar och NMD2018-skogsmasken kopplas till samma celler. Skogsstyrelsens råa differens får inte direkt kallas årsvis tillväxt.
- Ingen historisk biomassa 2003 eller 2010 beräknas eller bekräftas här.
