# PR #241 – Omdrev 3 (2025–) som möjligt tredje biomassankare i Luleå

**Korrigering av tidigare metodpåstående, 7 december 2026:** Det **finns** en officiellt publicerad produkt **Skogliga grunddata – Biomassa (omdrev 3, 2025–)**. Tidigare arbete i projektet har huvudsakligen använt SLU Skogskarta 2015 och **Skogliga grunddata omdrev 2** som två separata biomassankare. Frånvaron av en dokumenterad SGD3-rasteranalys i projektet betyder **inte** att tredje generationens biomassa saknas i den officiella datakatalogen.

## Primärkällor
1. [Skogsstyrelsen – Ladda ner geodata](https://www.skogsstyrelsen.se/laddanergeodata): listar separat **Skogliga grunddata – Biomassa (omdrev3, 2025-)**, **omdrev 2 (2018–2025)** och **omdrev 1 (2008–2016)**, samt volym, grundyta, diameter och höjd för samma generationer.
2. [Skogsstyrelsen – Teknisk beskrivning Skogliga grunddata 3.1, 2026-05-07](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf): den officiella 10-bands-ImageServer-tjänsten omfattar generation 1, 2 och 3. **Band 5** är biomassa enligt tjänstens tabell i **ton TS/ha**; **band 8** är **UnixDay** (dagar från 1970-01-01) för skanningsdatum. Detta beskriver den **kombinerade bildtjänstens band**, inte per automatik det historiska **separata enbandsraster** `SGD2_BIO.tif` i projektet.
3. [Skogsstyrelsen – Skogliga grunddata](https://skogstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogliga-grunddata/): modelldata, kombinerar laserskanning och riksskogstaxeringens provytor. Generationsskiften och skanningsår kan variera per plats; produkten är inte fältuppmätt biomassa per pixel.
4. [Officiell ArcGIS ImageServer](https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer).

## Särskilt viktigt: mosaikens standardvy är INTE omdrev 3

Skogsstyrelsen anger uttryckligen att senaste tillgängliga generation visas överst, och att bildtjänsten kan falla tillbaka på äldre omdrev där omdrev 3 saknas. Därför kan det finnas ett giltigt biomassavärde i den **standardvisade** kartan även om cellen saknar omdrev 3. För att kontrollera en **verklig SGD3-produkt** skall varje fråga välja bildkatalogens källa genom ett **explicit mosaikfilter** motsvarande `{"where":"Omdrev=3"}` (kontrollera faktiskt fältnamn i den levande tjänstens metadata). Avsaknad av träff får **aldrig** ersättas med omdrev 2 och få etiketten 2025.

## Avgränsning i #241

Projektet har redan:
- en matchad 2015-/SGD2- och SIS/strukturkorsning från [#237](data/biomass_fixed_joint_growth_sources_237.json): **130 623** celler i **EPSG:3006, 25 m**;
- exakt **109 651** celler med giltiga modellerade **SLU-skogsålder 2025** för båda trädslag och ingen registrerad avverkning 2003–2025 enligt [#239](data/biomass_post2018_harvest_age_239.json);
- en särskild spärr från [#240](rekonstruktion-alderprodukt-metod-240.md) mot att behandla SLU:s beta-skogsålder 2025 som oberoende mätt eller verifierad beståndsålder 2015/2018.

Det **saknas fortfarande** en genomförd, källverifierad **SGD3-band-5-biomassapixel** tillsammans med dess **band-8-datum** på någon av dessa två populationsmasker. Vilken andel av Luleå som faktiskt täcks av omdrev 3 har **inte** visats.

## Felsökning av GitHub Actions HTTP 401 – 2026-12-07

**Faktiskt resultat från första körningen #47840578825:** `scripts/audit_sgd3_2025_catalog_241.py` klarade det syntetiska mosaiktestet men fick `urllib.error.HTTPError: HTTP Error 401` när den första REST-adressen skulle lämna bildtjänstens metadata. **Detta är ett åtkomstfel, INTE ett bevis för att SGD3 inte finns i Luleå.** Ingen giltig katalogsökning eller band-5/band-8-pixelanalys har då genomförts.

Skogsstyrelsens [officiella tekniska beskrivning](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf) dokumenterar både `/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer` och ett exempel för `/arcgis/rest/services/SkogligaGrunddata_3_1/ImageServer/query` utan `Publikt`. Därför testar felsökningskoden **båda just dessa dokumenterade REST-sökvägar**, utan att pröva påhittade tredjepartskällor eller sända lösenord.

Om anropen fortsatt ger 401/403 publicerar QA-körningen en explicit **`OFFICIAL_SKS_SGD3_CATALOG_SOURCE_ACCESS_BLOCKED_NOT_VERIFIED`** med adresser, feltyper och `null` för antal inventerade SGD3-objekt. Denna rapport är en **verifierad felstatus**, inte en verifiering av att det finns eller saknas 2025-biomassapixlar. GitHub Actions kan då lyckas med **diagnostiken**, men resultatet är **inte** ett godkänt tredje biomassaankare eller en godkänd rumslig källverifiering. Rapporten ger inte `0` när sanningen är okänd.

Om även dessa dokumenterade REST-sökvägar förblir blockerade bör nästa datainsamlingsväg vara **Skogsstyrelsens officiella nedladdningsprodukter eller bekräftelse från deras geodatastöd** om begränsningar för automatiska klienter, inte antagandet att mosaiken visar en verklig SGD3-produkt. GitHub Actions behöver inte och bör inte samla in personliga inloggningsuppgifter i detta steg.

## Ny operation – separat official-katalogpreflight

`scripts/audit_sgd3_2025_catalog_241.py`:

1. Läser befintlig projektarbetsgräns `docs/data/lulea_boundary.geojson`, vars käll-CRS är **EPSG:4326**; kontrollerar gränsgeometrins giltighet och transformerar **hela geometrin** till **EPSG:3006** med pyproj och Shapely (inte GeoPandas).
2. Hämtar **live originalmetadata** från Skogsstyrelsens 10-bands-ImageServer; verifierar mosaikens verkliga omdrevsfält och sätter filtret **`Omdrev=3`** (eller exakt motsvarande fältnamn från tjänsten).
3. Frågar efter officiella bildkatalogs-ID som skär arbetsgeografins **bounding box**, och verifierar att antalet överensstämmer med en separat count-fråga. **Detta är enbart en första indikation på möjliga SGD3-raster inom arbetsområdet.** En bildkatalogspost som skär bounding box är inte bevis för en giltig biomassapixel innanför kommunen eller på det förra urvalet.
4. Stoppar vid tekniskt misslyckad källförfrågan, oidentifierat mosaikfält eller inkonsekventa svar. Inga syntetiska/antagna kommunala SGD3-arealer publiceras.
5. Publicerar endast en aggregerad och källverifierad `data/biomass_sgd3_2025_catalog_241.json` efter godkänt GitHub Actions-originalkälljobb.

**#241 tillför inte en tredje biomassakurva eller fysisk validering.** Först måste faktisk SGD3-täckning mätas på den exakta befintliga 25m-griden och skanningstidspunkt kontrolleras per rastervärde.

## Nästa steg: framåt- och bakåttestet användaren efterfrågade

Om källkontrollen identifierar omdrev 3-objekt som täcker relevanta delar av studiegeografin:

1. **Exakt rasterpixeltest:** läs rasterbiomassa från **band 5** och **skanningstidsvärde från band 8** med explicit omdrev 3-filter, kontrollera riktig käll-CRS, geometri och saknade värden. Gör full reprojicering till samma faktiska **EPSG:3006/25m**-grid som #237/#239. Läs inte bara transformerade hörn/bounds; använd riktig rasterresampling och separat NoData-mask.
2. **Tidsfilter:** acceptans av ett 2025-ankare skall kräva att källpixeln verkligen har källdatum nära 2025, inte en standardmosaik från 2018 eller äldre; årtalet 2025 i produktnamnet är inte i sig pixelvis observationsdatum.
3. **Biomassakomponenter:** jämför metadata om ton TS/ha, biomassa ovan stubbskär, eventuella blad/barr och skala för **SLU2015**, **SGD2_BIO** och **SGD3 band5**. Tre olika modellprodukter är **inte tre oberoende fältmätningar**.
4. **Gemensam jämförelsepopulation:** använd en identisk käll- och datumgiltig population där 2015/SGD2/SGD3 täcker samma celler. Dela dessutom upp celler med/utan registrerade händelser efter respektive observationsdatum. Om sådana celler är för få, redovisa det uttryckligen i stället för att aggregera olika geografi.
5. **Bidirektionell prövning:** förutsäg 2018 från 2015 och 2025 från 2015/2018, utan att senare biomassa används för att justera modellparametrarna. Kör motsvarande bakåtkurvor och kontrollera konvergens inom felfält. En modell som är exakt inverterbar och återvänder till sitt egenankare är **inte** i sig externt validerad.
6. **Källgenerationsskillnader:** jämför förutsägelsefelet mellan modellankare mot modellernas dokumenterade fel och ändrade källgeneration. Om tillgängliga produkter inte är tillräckligt jämförbara redovisas 2025 endast som **modellbaserad korsproduktjämförelse**, inte faktisk biologisk tillväxt.

## Exakt vad vi vet och inte vet

**Vet:** officiell produkt **SGD3 Biomassa 2025–** finns, kombinerad geodatatjänst har band 5 biomassa och band 8 UnixDay, standardvisning kan vara blandade omdrev, äldre urval och ålders-/avverkningsmasker är redan verifierade.

**Inte ännu verifierat:** omdrev 3-täckning i Luleå, vilka exakta celler som har 2025-biomassa, band-5-enhet och komponentlikvärdighet i jämförelse med befintliga separata raster, faktiska skanningsår på dessa celler, oberoende fältmätningsfel samt biologiskt kalibrerad modell 2003–2025.
