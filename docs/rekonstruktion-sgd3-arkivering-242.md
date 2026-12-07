# #242 – Hämta Skogsstyrelsens biomassa omdrev 3 och arkivera ett Luleå-utklipp i GitHub Releases

## Syfte
Användaren efterfrågade att återanvända **GitHub Releases** (som redan innehåller kommunutklipp för SLU Skogskarta 2010/2015 och SGD2 2018) för nytt officiellt **Skogliga grunddata Biomassa, omdrev 3 (2025–)**. Tidigare #241 konstaterade att de två dokumenterade REST-ImageServer-adresserna ger **HTTP 401** i Actions; det säger inget om huruvida data finns inom Luleå.

För att undvika REST-åtkomsten använder #242 Skogsstyrelsens **separata officiella Atom-nedladdningstjänst**:

- https://www.skogsstyrelsen.se/laddanergeodata
- Direkt Atom-flöde: https://geodpags.skogsstyrelsen.se/geodataport/feeds/SGDBiomassa_omdrev3.xml
- Förväntad länsfil: `sks_Biomassa_omdrev3_25.zip`, med **Norrbottens länskod 25**.
- Skogsstyrelsens villkor: https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/villkor/ – öppna geodata normalt CC0, ange gärna källa.

## Befintlig lagringsmodell
[GitHub Releases: biomass-source-clips-lulea-v1](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/biomass-source-clips-lulea-v1) innehåller klippta GeoTIFF för 2010, 2015 och 2018. Alla är **bearbetade kommunutklipp, inte original-Sverigefiler**.

Den nya omdrev 3-filen får en **egen release** för att inte blanda original- och metodgenerationer:

`https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/biomass-sgd3-omdrev3-lulea-v1`

Det är bara en **avsedd adress** tills workflow har publicerat en riktig fil.

## Implementerad källa och spärrar
- `scripts/archive_sgd3_norrbotten_biomass_242.py` läser Atom XML och kräver en **unik officiell ZIP-länk** för exakt `sks_Biomassa_omdrev3_25.zip`, inte omdrev 1 eller 2. Den återanvänder tidigare projektkod `HTTPRangeFile` för centralarkivet och GDAL VSI för källraster.
- TIFF måste kunna öppnas med ursprunglig **EPSG:3006**, förväntad 10m-grid, ett band, uttrycklig NoData samt verifierad skala och offset. Avvikelse är stopp, inte tyst bearbetning.
- Den sedan länge befintliga arbetsgränsen `docs/data/lulea_boundary.geojson` är **EPSG:4326**. Gränsgeometrin transformeras till TIFF-källans faktiska CRS. Utklippet maskas på **native rastercellgrid**. Det är inte en bounds-only rasterrepräsentation.
- Utdata: `lulea_biomass_sgd3_omdrev3_source_crs_clip.tif`, `..._provenance.json` och `..._SHA256SUMS.txt`. Råa originalvärden behålls utanför NoData samt konvertering till float32. Kontroll av giltiga celler, tom raster, maxstorlek, bytes, SHA256 och polygon-hash.
- **Ingen** fall-back till ImageServer eller äldre omdrev.
- **Ingen** 2025-observationsdag antas bara för att produkten heter `omdrev 3 (2025–)`; länsproduktens aktuella datatäckning och omdrev-3:s verkliga skanningsdatum är separata evidensfrågor.
- Materialet är **modellerad skoglig biomassa**, inte oberoende fältmätning. Produkten är inte automatiskt ekvivalent med `Biomass_leaf.tif` 2015 eller `SGD2_BIO.tif` 2018.

## Arbetsflöde och vad användaren behöver göra
`.github/workflows/archive-official-sgd3-biomass-242.yml`:
1. **Vid PR:** öppna officiell Atom/Norrbotten-ZIP, kontrollera TIFF-headers och faktiskt **försöka bygga ett genuint Luleå-utklipp**. Om Atom-/ZIP-servern svarar 401/403 eller saknar giltiga kommunpixlar misslyckas kontrollen, med särskild felrapport. **Ingen release laddas upp från PR-kod.**
2. **Efter merge till main** eller manuell workflow_dispatch: verifiera originalkällan igen, kontrollera om målreleasen redan har rasterfilen; om inte: klipp och publicera med `gh release create/upload`. **Inga filer skrivs över**.
3. I bägge lägen lagras ett redovisande QA-underlag i Actions-artefakten. Om offentliga filhämtningen också blockeras kan användaren behöva **be Skogsstyrelsen om tillgång till nedladdningsfilen** eller själv tillhandahålla en korrekt nedladdad rasterfil via överenskommet sätt. **Ge inte eller efterfråga personliga lösenord i chatten.**

## Nästa vetenskapliga steg, inte del av denna arkivering
- Kontrollera **omdrev 3-observationstid per faktiskt datavärde** och utbredningen på exakt den tidigare **EPSG:3006/25m**-griden.
- Mäta tre biomassaankare i exakt samma celler med samma biomassakomponent/skalning och tidsrelevans. Att de ligger nära varandra är en **modellproduktjämförelse**, inte i sig validering av biologisk tillväxt.
- Testa framåt 2015→SGD2, 2015/SGD2→SGD3 och bakåt mot 2003 med åtskild parameterkalibrering och oberoende verifiering.
- Håll äldre SLU2010 utanför rekonstruktionskalibreringen och behåll tidigare v1 och #235 som explicit illustrativa scenarier.
