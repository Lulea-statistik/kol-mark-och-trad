# Ålder i skogsrekonstruktionen: vad har vi faktiskt för tidsrelevanta data?

**Arbetsstatus 2026-12-01:** Metadatarevision av höjd, diameter och åldersmodeller som separata källor. Ingen beräkning av beståndsålder 2018, 2010 eller 2003 är genomförd här.

## Problemet

- Ålder för stående skog kan **inte härledas unikt** från virkesvolym, medelhöjd eller grundytevägd diameter. Trädslag, bonitet, gallring, föryngring, höjd-/diametervariation och modellskillnader spelar roll.
- De filer som hittats i [SGD2:s katalog för ålder](https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/alder/) är explicit märkta **2025** och kan inte användas som observerad ålder i Luleå 2018 utan oberoende tidsvalidering.
- Ett separat produktpaket [SLU skogsålder 2025](https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/) innehåller `PINE_AGE_2025.tif` och `SPRUCE_AGE_2025.tif`. Det är **en separat produkt**, inte en bekräftad 2018-observation, och ska inte utan vidare blandas med SGD2:s åldersprodukter.
- Den äldre Skogskarta 2010-modellen får inte återinföras som kalibreringsfacit.

## Källor att pröva

| År / produkt | Faktiskt källlager | Rätt användning i detta steg |
|---|---|---|
| 2015, SLU Skogskarta | `HGV_leaf.tif` | Modellerad höjd, **inte ålder** |
| 2015, SLU Skogskarta | `DGV_leaf.tif` | Modellerad diameter, **inte ålder** |
| Omdrev 2, SGD2 | `SGD2_HGV.tif` | Modellerad höjd, källkoppling/datum krävs |
| Omdrev 2, SGD2 | `SGD2_DGV.tif` | Modellerad diameter, källkoppling/datum krävs |
| SGD2 2025 | `SGD2_alder_2025_tall.tif` / `SGD2_alder_2025_gran.tif` | Separata modellerade 2025-värden, får **inte** ställas tillbaka till 2018 med en enkel subtraktion |
| SLU skogsålder 2025 | `PINE_AGE_2025.tif` / `SPRUCE_AGE_2025.tif` | Annan åldersprodukt med egen proveniens, **inte** 2018 |

Filerna inventeras med `scripts/audit_historical_age_covariate_sources.py`, som läser fjärr-GeoTIFFs faktiska metadatarader via byte-range och anger **VERIFIED_GEOMETRY_AND_NODATA** bara om källraster verkligen öppnas och uppfyller kontrollerna. Exakta observationsdatum och fysiska enheter är fortfarande ej slutligt styrkta.

## Verifierat utfall av faktisk rastermetadatakörning

**GitHub Actions #46621718253: 6 av 8 officiella raster har verifierat CRS, cellstorlek, band och NoData.**

- **Verifierade:** 2015 HGV och DGV, SGD2 HGV och DGV samt separat SLU skogsålder 2025 för **tall** och **gran**.
- **Ej GIS-åtkomstverifierade:** SGD2s egna filer med 2025-ålder för tall och gran (HTTP 404 vid fjärr-GIS-öppning). Detta verifierar inte att de saknas i katalogen.
- **Viktig tidsavgränsning:** Den fungerande åldersprodukten är **SLU skogsålder 2025**, inte observerad ålder 2018. Ingen ålder från den produkten har använts för att skapa en historisk skattning.
- Den separata åldersprodukten har egen [produktbeskrivning hos SLU](https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/dokument/). Metod- och årtalskoppling måste läsas och granskas innan modellen används.

Verifieringsrapport: https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46621718253 ; artefakt `real-lulea-age-covariate-source-audit`.

## Vad vi inte får göra

1. **2025 års ålder minus sju år är inte automatiskt ålder 2018.** En avverkning och föryngring under 2018–2025 bryter dessutom en sådan förenklad relation.
2. **Höjd och diameter är inte beståndsålder.** De kan bli förklarande variabler i en separat dokumenterad skoglig modell, men inte användas som direkt omräkningsfaktor.
3. **2010 års äldre biomassa är ingen facitkälla.**
4. **Skillnader mellan 2015 och 2018 behöver inte vara tillväxt**; modellerna har olika källa, upplösning, förvärvsdatum och metoder.

## Nästa faktiska beräkningssteg

Efter att fjärrdataåtkomst och produktdatum verifierats kan vi:
- samordna 2015/2018 **höjd och diameter** med volym och avverkningar på samma EPSG:3006-rutnät, med fullständig rasterreprojicering,
- skilja bestånd utan registrerad avverkning från avverkade bestånd,
- undersöka **inbördes samvariation** och möjliga tillväxtfunktioner, men kräva **externt daterade åldersobservationer/fältdata** för att kalibrera en faktiska åldersmodell,
- tillämpa osäkerhet på 2010/2003 och lämna ej identifierbara bestånd utan påhittad ålder/biomassa.

**Viktigt:** fjärrservern har tidigare gett HTTP 404 vid GIS range-read för ålder och ståndortsindex. Kataloglistning visar en filpost, inte nödvändigtvis att källraster går att läsa via GIS-klienten. Fel dokumenteras utan att påstå att datan saknas.
