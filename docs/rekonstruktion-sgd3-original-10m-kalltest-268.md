# #268 – Kontrollera original-Norrbottensfilens SGD3-pixlar där arkivutklippet saknar biomassa

## Verifierade resultat från #267
På hela EPSG:3006/25m-urvalet med **1 425 058** strikt NMD2018-klassade skogsceller finns **916 358 giltiga SGD3-värden** och **508 700 NoData**. Samtliga **508 700** är **inom det arkiverade SGD3-utklippets rasterrektangel**, inte utanför. Av de 141 590 skogscellerna >25km från havet har alla NoData. NoData på 25m-rastret är inte biomassa noll och inte ännu bevisad brist på originalkällan.

Arkiverat SGD3-utklipp har native **EPSG:3006 10m**, bounds **[790850,7236890,878800,7369800]**, originalkällans NoData **-1**, arkivfilens NoData **-9999**, och bekräftat härledd från original ZIP `sks_Biomassa_omdrev3_25.zip`. Före detta test har ingen 10m-pixel i original-Norrbottensfilen jämförts direkt med arkivutklippet.

## Praktiskt test #268
Ny `scripts/audit_original_sgd3_10m_norrbotten_268.py`:

1. Återskapar **exakt samma fullständiga urval av NMD2018-skogsceller i EPSG:3006/25m** med native 10m-klassning och verklig 25m-gridomprojektion; kontrollerar att både hela urvalets antal 1 425 058 och giltiga SGD3-antalet 916 358 matchar publicerade #265/#266.
2. Märker varje 25m-skogscell efter geografisk **20km öst-/nord-block**, kustzon enligt samma approximativa GSHHG 100m EDT, och om arkivfilen har giltigt **25m-area-averaged** SGD3 eller inte.
3. Väljer ett reproducerbart lägsta-hash-stickprov **en 25m-cellpunkt per observerad kombination av block × kustzon × SGD3-status**. Urvalet väljs före kontroll av original-Norrbottensfilens punktvärden och byter inte ut punkter efter utfall.
4. Öppnar **direkt officiell Norrbotten TIFF inne i ZIP** via GDAL VSI `/vsizip//vsicurl/https://geodpags.skogsstyrelsen.se/geodataport/data/sks_Biomassa_omdrev3_25.zip/sks_Biomassa_omdrev3_25.tif`; verifierar source CRS **EPSG:3006**, native **10m**, original NoData och metadata.
5. För varje stickprovspunkt slås samma **10m-pixel** i original TIFF och arkiverad kommun-TIFF upp med rasterindex och råa värden. Resultaten klassas som lika giltiga, båda NoData, original giltig/arkiv NoData, eller avvikande. Original giltig men arkiv NoData är *kandidat för polygonmask/klippfel*, inte automatiskt bevis för fel. Original- och arkivgiltiga värden som inte överensstämmer däremot stoppar analysen.
6. Resultaten `docs/data/biomass_sgd3_original_native_sample_268.json` publiceras först av verklig grön Action; resultatfilen redovisar punkternas EPSG:3006-koordinater, 20km-block, kustklass, råa original-/arkivvärden och vilket scenario som observerats.

### Stoppregler
- Urvalet är **ett stratifierat stickprov**, inte en genomgång av alla Norrbotten-originalpixlar. Det kan inte avgöra orsaken till samtliga **508 700** 25m-luckor statistiskt.
- En **giltig 25m-area-average** kan ha **NoData i den enskilda 10m-källpixeln** vid mittpunkten: båda måtten redovisas separat. Ingen felaktig direkt likställning av deras NoData.
- Om original och arkiv har NoData i de undersökta inlandspunkterna talar det för ursprunglig källbrist *just där*, men inte bevis för att hela inlandet saknas.
- Om original har giltiga värden men arkivutklippet har NoData inom samma 10m-pixel måste arkiveringsmask/utklippslogik kontrolleras; ingen interpolation/fyllning görs.
- Om original TIFF via offentlig ZIP inte kan öppnas får arbetsflödet fallera; inga värden ersätts med gamla SGD2 eller påstådda 2025-observationer.
- Faktiska pixelinskanningsdatum är inte verifierade av detta test. Fysisk biomassaversion v2 är fortfarande inte godkänd.

### Beroenden
PR #267 har mergats in i sin stack med PR #266 som bas, men **#266 behöver mergas till main** innan hela stacken kan betraktas som förenad med main. #268 skapas ovanpå #267-grenen och ska inte mergas som en fristående PR till main utan att först verifiera basgren och real Actions-körning.
