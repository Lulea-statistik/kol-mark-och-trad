# PR #324 – Grundyta från Skogsstyrelsens omdrev 2 på exakt 1 286 044 låsta skogsceller

> **Verifierat utfall och metodrättelse från PR #325 (2026-12-14):** Efter merge godkändes [Actions #49290651920](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49290651920): **1 259 873** G-giltiga celler, **1 259 534** G-positiva och **934 864** verkliga G-positiva celler med båda strukturankarnas M3-masker, från exakt 1 286 044 låsta skogsceller. Heureka-beståndsregister för etablerade bestånd kan använda två av DGV/DG/N/G; alltså kan **G + DGV** räcka för strukturkombinationen utan observerat N, men inte för att bevisa fysisk tillväxt. Kontroll av HGV ≥7 m, verkligt samtidig observationstid och fullständig källskala återstår. Se [PR #325](heureka-g-datum-och-register-325.md).


## Syfte och beslutsläge

PR #319 och PR #323 är mergade. Den låsta skogspopulationen i PR #275/#287 omfattar **1 286 044 celler**, **80 377,75 hektar**, på **EPSG:3006/25 m**. PR #323 visade att verklig sammask mellan modellerad ålder 2010, båda SIS, höjd och diameter finns på 934 876 celler (2015-struktur) respektive 935 200 celler (SGD2-struktur), men inte att den officiella **grundytan G** är tillgänglig på exakt denna population.

PR #324 inventerar detta med en **verklig ny rasteranalys** av Skogsstyrelsens omdrev 2. Den är varken ett nytt tillväxtsamband eller en ny biomassa-V4.

## Riktiga underlag, konsekvent mask och koordinatsystem

- Originala officiella [Skogsstyrelsens Atom Grundyta omdrev2](https://geodpags.skogsstyrelsen.se/geodataport/feeds/SGDGrundyta_omdrev2.xml), ZIP-arkiv `sks_Grundyta_omdrev2_25.zip`. ZIP-katalog, enstaka TIFF, CRS, originalupplösning, NoData, dtype, scale/offset och enhetstagg kontrolleras; varje verklig rasterpixel läses.
- Omdrev 2 är inte lika med exakt inventeringsåret 2018. Skanning och modellering har lokalt varierande tidpunkter. Fullständig fysisk enhets- och produktversionscertifiering måste ske separat, även om källan benämns grundyta. Råvärden behåller därför uttryckliga `_raw`-fält.
- 2015/SGD2-biomassaklipp läses från verifierad GitHub Release och strukturraster från versionskontrollerad Release #282. Historisk modellerad ålder 2010 kommer från verifierad original-release med SHA256. Officiell NMD2018 (10 m EPSG:3006) och daterad verklig avverkningstidslinje (EPSG:3006/25 m) återskapar exakt den låsta populationen i #275/#287.
- Åldersrastret har ursprungligt **EPSG:3021/25 m**. SIS och grundyta har ursprungligt **EPSG:3006/10 m**. Originalen kontrolleras, och hela rastergridet transformeras/omsamplas via `WarpedVRT` till **faktisk EPSG:3006/25 m målgrid** innan minsta celljoin. Rastergeometrin ersätts aldrig av enbart transformerad bounding box.
- Kartans #321 20 km-block är vektorbaserade EPSG:4326-visningsgeometrier, inte rastermasker. Analysblocken skapas från originalcellernas **EPSG:3006**-koordinater; alla 17 block måste matcha original #287 pixel för pixel i totalantal och M3-urval.

## Verifiering före slutsatser

Skript: `scripts/audit_locked_basal_omdrev2_324.py`. Workflow: `.github/workflows/audit-locked-basal-omdrev2-324.yml`.

Workflowen hämtar original-G direkt från myndighetens Atom-länk och verifierar:
1. Att det finns **1 286 044** identiska låsta celler, 1 144 460 med modellerad ålder 2010, 1 060 581 med båda SIS, samt exakt **934 876** respektive **935 200** celler för de två ålders-/SIS-/höjd-/diametersammaskerna.
2. För G: giltigt värde separat från NoData, nollvärden separat från negativa och positiva värden. `G_valid = G_zero + G_negative + G_positive`; hela låsta kohorten är alltid nämnare. Positiv G betyder positivt **modellrasterråvärde**, inte fältobserverad grundyta, ingen garanti om exakt skogstillstånd och inte en ny arealmask.
3. **Verkligt cellvis överlapp** G-positiv + 2015-M3, G-positiv + SGD2-M3 och G-positiv + **båda** dessa maskuppsättningar. Den tidigare intervalluppgiften för #323:s båda ankare ersätts här av faktisk gemensam maskkontroll, inte en produktsumma eller antagande om oberoende.
4. Alla 17 ursprungliga 20 km-block ska sluta till samma totala celltal för varje mask och redovisa täckning. Enhetslösa råvärdesfördelningar (p10, p25, median, p75, p90, min, max, medel) rapporteras endast för observerade giltiga rastervärden och separat för positiva råvärden.
5. Ingen ändring av V2/V3, ingen fysisk tillväxtmodell, inget okänt årligt tillväxttal, ingen påhittad skanningsdag, ingen ton TS/m³sk-faktor och **ingen ny V4**.

### Tidigare data som INTE ersätter denna kontroll

- PR #168 använde sex geografiska provfönster, **88 942** parade råpixelvärden enligt rapport #169. Detta är inte en full eller representativ inventering av #275:s låsta celler.
- PR #203 hade **173 902** grundyta-/Dgv-giltiga celler i ett särskilt urval om 183 407 celler. PR #214 hade **132 527** celler med flera pilotvariabler; dessa urval är inte likvärdiga med de 1 286 044 låsta cellerna och kan inte användas som kommunala tillväxttal.
- PR #323 och #287 redovisade båda strukturankarnas M3 som två **separata** maskar. Deras gemensamma skärning var då endast begränsad till **584 032–934 876**, inte observerad.

## Vad PR #324 kan och inte kan avsluta

**Om realjobbet passerar** har vi en reproducerbar, numerisk täckningsinventering av officiell grundyta på rätt kohort och en exakt cellvis sammask för bägge strukturankarna. GitHub Actions-artefakten innehåller små aggregerade JSON-tal, **inte råa GeoTIFF**. Den måste läsas innan några G-procenttal eller råvärden uttalas som verifierade.

**Även efter godkänd G-täckning saknas** verifierat stamantal N/ha, fältmätt tidsrelevant ålder, känd ståndortsvisande art, säker gallringshistorik, full produktkomponentharmonisering och oberoende validering. **Dgv är grundytevägd medeldiameter och inte Dq; stamantal får inte härledas ur G och Dgv.**

### Nästa beslutsgrind

Om G-maskar och källmetadata stänger bör PR #325 granska (a) originaldokumenterad enhets-/skalfaktor och geografisk skanningsperiod för Skogsstyrelsens omdrev2-G, samt (b) var äkta N/ha eller Dq finns tillgänglig. Om dessa källor inte finns behövs en begränsad och öppet antagandestyrd förenklad modell, **inte** en full Heureka-modell maskerad som empirisk tillväxt.

**Vetenskaplig stoppregel:** G och H100 är tillstånds-/ståndortsvariabler. Förändring mellan modellprodukter är inte uppmätt faktisk fysisk kol- eller biomassaförändring.
