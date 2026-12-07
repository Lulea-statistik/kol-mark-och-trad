# PR #231 – Original-SGD2: källfiler, datumsamband och restbiomassa

## Utgångsläge
GitHub PR #230 fastställde **HTTP 401** för Skogsstyrelsens aktuella ImageServer v3.1 vid både metadata-GET, identify-GET och identify-POST. Tjänsten kan därför inte användas för att datera historiska biomassaraster i vår nuvarande miljö. De 23 avverkningspunkterna i #228 gav **0 UnixDay-svar**, och ingen restbiomassa har verifierats.

## Ny oberoende granskning av originalkällor
PR #231 läser i stället **verkliga GeoTIFF-rasterhuvuden** från de specifika, äldre SLU-källorna:
- `https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_BIO.tif`
- `https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_VOL.tif`
- `https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_HGV.tif`

För varje original registreras faktisk käll-CRS, upplösning, antal band, NoData, bandbeskrivningar, skalning och TIFF-taggar. Avbrott på distanskällan klassas som **åtkomst-/metadatafel** och innebär inte att underliggande data saknas. Läsningen sker med GDAL-/vsicurl/ och endast de nödvändiga HTTP-range-requesterna, inte nedladdning av hela fler-GB-raster. Alla raster granskas för **EPSG:3006 och 10 m** innan jämförbarhet diskuteras.

Oberoende av originalhuvudena läses tidigare hämtade **officiella 2,5 km-skanningsposter** från Skogsstyrelsens vektortjänst, sparade i `docs/data/sgd2_lulea_scan_years.json`. Källfilen innehåller **540 poster i omdrev 2**, med **2018 som skanningsår** för samtliga; datumfält, omdrev och EPSG:4326 för den tidigare geografiska avgränsningen kontrolleras. Avverkningsanalysen #198 är geografiskt utförd på **EPSG:3006/25 m**, med en separat tidsspärr för osäkra händelser.

## Avgörande metodskillnad
Det är **inte ett verifierat samband** att de officiella 2,5 km-skanningspolygonernas datum är exakt samma inputdata som den enskilda SLU-biomassapixeln `SGD2_BIO.tif`. Vi har inte etablerat en pixelvis datalänk från rasterproduktens käll- eller mosaik-ID till vektorposternas `Indexruta` eller `Las_Namn`. En original-TIFF med endast ett biomassaband kan inte magiskt ge ett UnixDay-värde genom att läsa "band 8"; detta band hör till en separat Skogsstyrelsen-produkt.

Om originalheadern avslöjar bandbeskrivningar eller TIFF-taggar om tid behöver dessa **identifieras och verifieras med dataägaren**. Enligt projektets källkontroll är originalens fysikaliska biomassadefinition och jämförbarhet fortfarande ofullständigt verifierade.

### Rapport och vad som krävs för ett restbiomassamedelvärde
`docs/data/biomass_original_sgd2_lineage_231.json` ska tydligt innehålla:
1. Faktiska headerdata för respektive SLU-raster, eller teknisk felkategori om källåtkomst saknas.
2. Avstämda antal av officiella skanningsposter och år för omdrev 2.
3. **Förbud** mot att därifrån automatiskt tilldela varje SLU-biomassapixel ett observationstillfälle eller medelvärde av biomassa *efter* avverkning.
4. Nästa källbehov: producentens källkoppling mellan rasterversion och laserskanning, samt oberoende validering av biomassa efter avverkning.

Gammalt modellproduktresultat #227 kan fortsatt beskrivas som **biomassatäthet på platsen för en registrerad avverkning**, inte som säker fysisk restbiomassa. Följande begränsningar består: röjning kontra slutavverkning, kvarstående träd kontra kvarlämnat avverkningsmaterial, avverkningsdag kontra observationens datum, eventuell omräkning till torrsubstans och antalet *oberoende avverkningsbestånd*.

## Kvalitetskontroll
En ny separat GitHub Actions-workflow ska ge godkänt `quick` och `real`. Ingen automatiskt antagen årskoppling till "2018", ingen geodatakonstruktion från transformerade bounding boxes och ingen ny fysisk biomassarekonstruktion 2003–2018 introduceras.

**Om #231 inte kan verifiera pixelvis proveniens ska svaret uttryckligen vara "ej verifierat".** Det mest produktiva nästa steget är då ett tydligt avgränsat källunderlagsärende till SLU/Skogsstyrelsen snarare än en godtycklig restbiomassafaktor.
