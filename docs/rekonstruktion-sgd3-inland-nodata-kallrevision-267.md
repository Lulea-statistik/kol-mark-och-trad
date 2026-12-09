# #267 – Varför saknas SGD3 i Luleås inland? Klipputbredning, NoData och källverifiering

## Faktiskt beslutsunderlag efter grön #266
Verklig #266-körning gav följande på exakt **1 425 058** strikt NMD2018-klassade skogsceller, EPSG:3006/25m:

| Havsavstånd | Strikt NMD-skog (celler) | Giltig SGD3-produkt | Andel |
| --- | ---: | ---: | ---: |
| 0–1km | 298 205 | 262 489 | 88,0 % |
| 1–3km | 199 929 | 185 927 | 93,0 % |
| 3–10km | 403 508 | 324 345 | 80,4 % |
| 10–25km | 381 826 | 143 597 | 37,6 % |
| >=25km | **141 590** | **0** | **0,0 %** |

Sammanlagt saknar **508 700** NMD-skogsceller ett giltigt SGD3-värde (1 425 058−916 358). Alla inre >=25km-celler ligger norr om nord–syd-delningen vid EPSG:3006 northing 7 300 000m. Inte heller SLU2015 täcker hela denna skog (19 490 giltiga celler där), medan SGD2 2018 har 141 590 giltiga.

**Vi kan inte tolka dessa produktluckor som låg eller ingen biomassa.** Inte heller kan vi tillskriva nord–syd-skillnaden biologisk tillväxt utan att klargöra täckningen.

## Vad vi har verifierat om 2025-källan
Originalkoden `scripts/archive_sgd3_norrbotten_biomass_242.py` hämtar en unik officiell Atom-länk till **Skogsstyrelsens omdrev-3 Norrbotten-ZIP**, förväntat `sks_Biomassa_omdrev3_25.zip`. Därifrån arkiveras ett separat `lulea_biomass_sgd3_omdrev3_source_crs_clip.tif` i GitHub Release `biomass-sgd3-omdrev3-lulea-v1`. Arkivscriptet:
- Öppnar en ursprunglig **EPSG:3006/10m**-GeoTIFF ur ZIP.
- Klipper till projektets befintliga Luleå-arbetsgräns `docs/data/lulea_boundary.geojson` efter faktisk geometrisk transformation **EPSG:4326 till EPSG:3006**.
- Skapar ett native-grid-baserat kommunutklipp, **sätter utanför polygonen till NoData och standardiserar arkivets nodata till −9999**. Källans ursprungliga nodata kan därför skilja sig från det nya rasterarkivets.
- Publicerar sidofil med käll-URL, originalrastermedlem, käll-CRS, native-upplösning, giltiga celler, utklippsdimensioner, källnodatavärde och original-/utklippsproveniens.
- Redovisar uttryckligen att årtal för **faktisk pixelinsamling inte är verifierat**. `omdrev 3 (2025–)` innebär inte att varje biomassavärde uppmättes under kalenderåret 2025.

## Ny verklig analys i #267
`scripts/audit_sgd3_inland_clip_nodata_267.py` läser **samma originalrasterutklipp med Release-sidofil** som #266, kontrollerar skala, native EPSG:3006, upplösning, dimensionsmatchning och officiell originalkälleproveniens.

På samma **fullständiga 25m EPSG:3006-arbetsgrid**, med samma NMD2018-skogsmask (native 10m klassning före korrekt gridomprojektion), skiljs nu på:

1. **Utanför SGD3-utklippets native rasterrektangel** – där saknas data i vår *arkiverade fil*, oavsett vad den officiella ursprungliga Norrbottensfilen eventuellt innehåller.
2. **Inom rektangeln, med giltigt SGD3-värde**.
3. **Inom rektangeln, med NoData efter arkivering** – dessa luckor kan bero på faktiska original-Norrbotten-pixlars NoData, det tillämpade kommunpolygonklippet eller detaljer vid rastercellgränser. Enbart klippets NoData kan **inte** avgöra vilken av dessa orsaker som gäller.

För att isolera källproblem redovisas också vilka luckor som sammanfaller med giltiga SLU2015- och SGD2-värden. Alla kategorier bryts ned på de fem ungefärliga kustavståndszonerna, nord/syd och exakta 20km-block. Räkning och giltigmask måste **sluta exakt** mot #265 och publicerad #266: 1 425 058 NMD-skogsceller, 916 358 giltiga SGD3, 1 298 054 giltiga SLU2015 och 1 425 058 SGD2.

` .github/workflows/pilot-same-cell-species-biomass-189.yml` kör ett syntetiskt skiljetest samt verklig analys efter att PR265 och PR266-data redan skapats, och publicerar `docs/data/biomass_sgd3_clip_nodata_inland_267.json` som GitHub Action-artifact och PR-commit.

## Vetenskapliga stoppregler och nästa beslut
**#267 testar den arkiverade kommunfilen, inte original-Norrbottensfilen pixel för pixel.** Slutlig orsak till en lucka **innanför utklippsrektangeln** måste verifieras direkt på officiell käll-TIFF med exakt samma koordinater, ursprungligt nodata och originalgrid. Om alla inlandsluckor ligger *utanför* utklippsrektangeln behöver den officiella länsfilen kontrolleras för bredare täckning innan något nytt klipp tas fram. GSHHG-avståndsklassningen är från #265:s preliminära 100m-EDT, inte ny exakt geometrisk kustdistans.

Ingen fyllning, extrapolering, nollning av NoData, skattning av biologisk tillväxt eller fysisk v2 görs. Vid avsaknad av giltig officiell SGD3 utanför kusten ska **nordlig inlandsbiomassa 2025 redovisas som saknad**, inte konstgjort rekonstrueras. Nästa etapp är en **begränsad rådatakontroll av den officiella TIFF:en där #267 visar intern NoData**, eller breddad källhämtning om luckan ligger utanför arkivklippet.

**Beroende:** #267 bygger på den grönkörda PR #266. Mergning av #266 till main är ett första villkor innan #267 mergas till main.
