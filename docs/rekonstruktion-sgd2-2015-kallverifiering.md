# Verifiering av skogliga tillvaxtindata for rekonstruktion 2010 och 2003

**Status 2026-12-01:** Inventering av officiella rasterfiler och automatiserad granskning av fjarrmetadata. Denna fas innehaller **ingen** ny biomassa- eller volymrekonstruktion och anvander **aldrig** 2010 ars aldre biomassa som facit.

## Kallinventering med observerad arkivstruktur

De offentliga filkatalogerna innehaller (enskilda filers headers verifieras i GitHub Actions och fel visas explicit):

| Kalla | Exakt arkivfil | Vad den kan bidra med | Begransning |
|---|---|---|---|
| SLU Skogskarta 2015 | `VolTot_leaf.tif` | Modellerad totalvolym for 2015 | Kontroll av faktiskt inventeringsdatum, enheter och modellsemantik behovs |
| SLU Skogskarta 2015 | `TallVol_leaf.tif` | Modellerad tallvolym for 2015 | Inte direkt jamforbar med SGD2 totalvolym utan produktkontroll |
| SLU Skogskarta 2015 | `GranVol_leaf.tif` | Modellerad granvolym for 2015 | Som ovan |
| SLU Skogskarta 2015 | `LovVol_leaf.tif` | Modellerad lovvolym for 2015 | Lovbestandets artsammansattning ar inte identifierad i denna uppdelning |
| SLU / Skogliga grunddata omdrev 2 | `SGD2_VOL.tif` | Modellerad totalvolym fran andra laserskanningsomdrevet | **Inte** tall/gran/lov separat; raster-/skanningsdatum maste verifieras for samma pixlar |
| Skogliga grunddata alder 2025 | `SGD2_alder_2025_tall.tif` | Alder for tall enligt produkt **2025** | **Far inte anvandas som observerad alder 2018** |
| Skogliga grunddata alder 2025 | `SGD2_alder_2025_gran.tif` | Alder for gran enligt produkt **2025** | Samma tidsproblem |
| Skogliga grunddata standortsindex | `SGD2_SIS_tall.tif` | Talls standortsindex | Inte en direkt observerad arlig tillvaxt eller bonitet; alder/produktgeneration obekraftad |
| Skogliga grunddata standortsindex | `SGD2_SIS_gran.tif` | Grans standortsindex | Samma metodbegransning |

**Primara filkataloger:**
- 2015: https://gis.slu.se/data/slu_forest_map/2015/data/
- SGD2 huvudfiler: https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/
- Alder **2025**: https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/alder/
- SIS: https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/sis/
- Skogsstyrelsens aktuella produktbeskrivningar: https://www.skogsstyrelsen.se/laddanergeodata

## Faktiskt utfall fran kallkontroll, GitHub Actions #46620835974

**Metadatafragan lyckades for 5 av 9 kallfiler:** `VolTot_leaf.tif`, `TallVol_leaf.tif`, `GranVol_leaf.tif`, `LovVol_leaf.tif` (alla 12,5 m), samt `SGD2_VOL.tif` (10 m). Dessa fem har tillganglig metadata for CRS, rasterupplosning, band och NoData. Detta verifierar **inte** fysiska enheter eller produktens observationsdatum.

**Fyra kallor gav HTTP 404 vid GDAL-rasteroppning:** `SGD2_alder_2025_tall.tif`, `SGD2_alder_2025_gran.tif`, `SGD2_SIS_tall.tif` och `SGD2_SIS_gran.tif`. Filnamnen ar fortfarande listade i SLU:s katalog, men filernas **direkta HTTP-range-atskomst och faktiska rastermetadata har inte verifierats**. Detta betyder inte att filerna har forsvunnit eller saknar relevans. Vi ska inte anta deras faktiska upplosning, pixelenheter eller tidsbas innan byte-atkomst fungerar.

Kallkontroll: https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46620835974
Artifakt: `real-sgd2-and-2015-growth-input-source-audit`.

## Viktiga metodskillnader

- **SGD2 VOL** beskriver i arkivet total volym. Det finns ingen direkt omdrev-2-skattning uppdelad pa tall och gran i den identifierade filuppsattningen. 2015 ars tall/gran/lov kan anvandas som provisorisk tradslagsinformation, men att arter/andelar ar stabila 2003-2018 maste provas och avverkningar hanteras.
- **Alder 2025** ar inte samtidiga data med lasermodellen for Lulea 2018. Att exempelvis mekaniskt dra av sju ar utan oberoende metodverifiering kan skapa betydande fel, sarskilt vid avverkning och bestandsetablering. Denna inventering blockerar sadant bruk.
- **Stamdortsindex (SIS)** ar ett matt pa platsens skogliga produktionsformaga for referenstradslag. Det ar inte ett direkt matt pa realiserad arlig biomassa- eller virkesvolymtillvaxt och ska inte subtraheras fran ett volymraster som om det vore en observerad arstillvaxt.
- **Produktgranser:** Skogskarta 2015 bygger pa en annan modellgeneration an Skogliga grunddata omdrev 2. Den faktiska bildtidpunkten ar inte alltid identisk med modellens namn-ar.
- Skogsstyrelsens tekniska beskrivning av bildtjansten uppger att volym ar band 1 (m3sk/ha) och biomassa ar band 5 (ton TS/ha) i **ImageServer-tjansten**. Enhet och eventuell skalning i de **separata SLU-hostade GeoTIFF-filerna** kontrolleras anda separat; inte ett automatiskt antagande.
- NMD2018-skogsmasken (PR #151) avgransar omkring 2018 skog respektive temporart ej skog; det ar inte direkt historisk marktyp 2010 eller 2003.

## Vad datorgranskningen faktiskt gor

`scripts/audit_sgd2_2015_growth_inputs.py` oppnar de **exakta officiella URL:erna** via GDAL:s HTTP range-read `/vsicurl/` och kontrollerar CRS, rasterupplosning, antal band, NoData, skala, offset och bandbeskrivningar. Det laddar **inte** ned hela filer pa flera gigabyte och det producerar **inte** kolförrad eller andra ekologiska totalskattningar.

Misslyckad HTTP-atskomst eller ovantade kallspecifika metadata redovisas per lager i resultatfilen. Endast lyckade metadatafragor far status `VERIFIED_GEOMETRY_AND_NODATA`. Enhets-/tidssakring ar separat fraga och markeras fortfarande ej verifierad.

## Forst efter godkant kallschema kan vi rekonstruera

1. Kontrollera 2015 tall/gran/lov/total mot samma 25m EPSG:3006-grid och dokumentera vilken information som kan antas om arter och andelar.
2. Verifiera volymens fysiska enhet och samma modell-/datatidpunkt for SGD2 2018 i Lulea.
3. Identifiera en **tidsrelevant** alderskalla och validera eventuell 2025→2018-bakatjustering mot oberoende observationer; anvand annars inte det lagret for historisk alder.
4. Rakna tillvaxt med en etablerad aldersberoende skoglig volymmodell for varje aktuellt bestand, med art/site-index och explicit avverkningshistorik.
5. Presentera 2010/2003 med osakerhetsklasser och externa kontroller; aldrig modellval baserat pa att resultaten liknar det aldre biomassarastret 2010.
