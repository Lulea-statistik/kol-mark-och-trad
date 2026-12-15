# PR #333 – Räkna NFI-provytecentrum i exakt låst 25m-Heureka-kandidatmask

## Beslut och källa efter #332

PR #332 är mergad 2026-12-15 och dess verkliga [resultatfil](data/heureka_nfi_lulea_age_species_basal_332.json) är arkiverad. **241 verkliga temporära NFI-provytor** finns inom den fastställda *arbetsgeometrin* för Luleå (inte juridisk kommungräns). Varje provyta har sin egen referenstid och egen koordinat; 2013–2017 (nära SLU2015) omfattar **101** observationer varav **66** har de samstämmiga fältvariablerna på samma provyta och **51** därtill otoppkodad ålder; 2016–2020 (nära SGD2/2018) omfattar **70/48/39** med motsvarande definitioner. Fönstren delar 2016 och 2017, de är **inte oberoende**.

Syftet här är att fastställa för första gången **hur många av dessa faktiska provytors *publicerade* centrumkoordinater som faller i den verkliga, gamla låsta rastermasken**. Detta är inte i sig validering av SLU:s 2015-/2018-kartor.

## Faktisk CRS-verifiering och geografisk konstruktion

| Underlag | Ursprung | Analys |
|---|---|---|
| SLU NFI tillfälliga provytor | SWEREF99 TM / **EPSG:3006**, enligt de båda koordinatfältens original-ReadMe | Enbart tillfälligt i runner-minne; inga provytepositioner exporteras |
| Luleås arbetsgräns | **EPSG:4326**, fil \`docs/data/lulea_boundary.geojson\` | **Samtliga vertex** transformeras med Shapely och pyproj till EPSG:3006 |
| NMD2018 basskikt | **EPSG:3006/10m** | Kategoriska skogskoder först till 10m 0/1-masker. Full **rastergrid** omsamplas därefter mot faktiska 25m-kartan |
| SLU2015 biomassa, höjd, diameter | **EPSG:3006/12,5m** | Full rastergrid reprojiceras/omsamplas till samma faktiska 25m-grid |
| SGD2/Skogsstyrelsen G, höjd, diameter och SIS | **EPSG:3006/10m** | Full rastergrid mot samma 25m-grid; kontroll mot käll-CRS och NoData |
| SLU2010 modellerad ålder | **EPSG:3021/25m** | **Hela** ursprungliga gridet reprojiceras till EPSG:3006/25m med närmsta granne |
| Verklig avverkning 2003–2018 | Ursprunglig \`Avvdatum\`-tidslinje | Exakt samma rastergrid och låsta maskregler som #327–329 |

Bara när **1 286 044 låsta skogsceller**, exakt **932 539 kandidater** med G, SIS, HGV/DGV och villkorad SGD2-medelhöjd ≥7m samt **927 942** som även klarar 2015-höjden återfås får provyteöverläggningen räknas. Även de **17 20km-blockens** originalkandidatantal måste överensstämma exakt, inklusive två verkliga nollblock.

Det går därmed inte att i smyg omdefiniera en skogscell för att skapa fler provyteträffar.

## Källviktig skillnad: publikt provytecentrum ≠ fältpositionssanningen

SLU:s [officiella informationsblad *NFI data for calibration*](https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf) anger att navigering till provytornas *teoretiska position* utfördes med **handhållen Garmin-GPS fram till och med 2023**. Från 2024 används **Emlid RS3 RTK-GNSS** med angiven noggrannhet **2–5 cm**. Den senare siffran är **inte en verifiering av de tidigare 2015–2018-provytornas positionsnoggrannhet**, och offentlig SWEREF99 TM-kodning intygar inte det faktiska mätfelet för varje äldre provyta.

SLU:s 2023 policy behandlar **permanenta** och **tillfälliga** provytor separat. Uppgiften om koordinater som kan vara störda upp till 800 meter gäller specifikt ett tillgänglighetsalternativ för *permanenta* ytor och ska **inte automatiskt appliceras på de offentliga tillfälliga ytdata**. Källa: [policy för tillgång till Riksskogstaxeringens data](https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/policy_utlamnande_0621_sve.pdf).

### Rumsligt stöd och känslighet

En tillfällig NFI-provyta är en **cirkel med 7m radie** (cirka 154m²), medan en rastercell är en **25m×25m-kvadrat** (625m²). En provyta vars centrum faller på en godkänd rastercell kan till stor del omfatta grannceller och olika skogstyper.

Koden rapporterar därför två **olika** nominella begrepp:

1. **Centrumträff:** Det offentliga provytecentrumet faller i den ursprungliga låsta skogsmasken respektive de **932 539** Heureka-kandidaterna.
2. **Nominellt geometriskt filter:** Samma centrum är minst **7 meter** från *alla fyra* kanter på sin 25m-cell, så att en fullständig 7m-cirkel skulle ligga i cellen **om centrumkoordinaten är riktig och exakt**.

**Det andra kriteriet skyddar inte mot okänd äldre Garmin-GPS-navigeringsnoggrannhet**, rasterregistering eller skillnader i inventeringsdatum. Det finns därför ingen beräknad sannolikhet för positionsfel, inga påhittade GPS-buffertar och ingen påstådd fältmätt cellnoggrannhet.

## Dataskydd och numerisk metod

Den verkliga SLU-arbetsboken analyseras **endast i GitHub Actions-runnerns minne**. Under körningen kan exakt koordinat och \`TractID\`/\`PlotID\` användas till att orientera respektive deduplicera källrader, men inga sådana värden – eller enskilda mätvärden, datum eller prediktioner – skrivs till fil eller logg. Allt rapporteras **på kommunnivå och i breda tidsfönster**, antal färre än **10** undertrycks och inga geovisningar görs av provyternas positioner eller 20km-block.

Följande redovisas per period (2013–2017 och 2016–2020) och måste vara numermässigt slutna mot #332:

- Antal provytor i arbetsområdet och inom faktisk 25m-grid;
- antal provytecentrum i NMD:s strikta skogsmask, i den låsta oförändrade skogskohorten och i exakt **932 539-cells Heureka-kandidatmask**;
- hur många kandidatcentrum som också har **datum, grundytevägd \`StandAge\` vid H≥7m, \`BaPine\`/\`BaSpruce\` osv., \`SISpecies\`, \`SiteIndex\` och medeldiameter på samma provyterad**;
- hur många sådana träffar har *ej toppkodad* ålder;
- hur många nominella kandidatträffar har **hela 7m-cirkeln inom samma 25m-gridcell**;
- hur många centrumträffar har **exakt inventeringsår 2015 respektive 2018** (helt annan, snävare urvalsbas än femårsperioderna).

**För små tal får utfallet bli ”under 10 – ej särredovisat”**, inte en anledning att öka urvalet genom efterhandsjusterade maskregler.

Källa till alla gränser och antal är de redan **låsta, riktiga originalprodukterna**, inte syntetiska eller beräknade exempel. Ett syntetiskt **enhetstest** används enbart för att kontrollera geometriindexeringen.

## Hur resultaten ska tolkas

1. **Geografiskt nominellt överlapp** kan nu beräknas och kvantifieras utan att avslöja enskilda provytor eller ändra den låsta rasterpopulationen.
2. Detta **är inte en validering** av fel mot fältålder, grundytan, trädslag eller årlig tillväxt. Provytedatum behöver inte motsvara datum för SLU2015 eller SGD2:s underliggande observationer, och de äldre koordinaternas sanna mätnoggrannhet är inte verifierad.
3. Om några provytor förekommer i SLU2010/SLU2015-kNN-modellernas **träningsdata**, kan de inte samtidigt användas som oberoende valideringsprov. Om sådan information saknas förblir modellen **icke-oberoende**.
4. Tillfälliga NFI-provyteurvalet är framtaget för validering av fjärranalys, **inte ett designbaserat urval för att skatta Luleås medelålder, biomassasumma eller årlig tillväxt**.
5. Äldre fältålder \`StandAge=101\` betyder **över 100**, och får inte jämföras som exakt 101 år eller användas som Heureka-\`MeanAge\` utan korrigering eller kompletterande fältdata.

## Reproducerbar leverans

- \`scripts/audit_nfi_exact_locked_pixel_overlap_333.py\` – räknar om oförändrade källmasker från originalen, gör hela rastergridets reprojicering och samplar verkliga provytecentrum **endast i minnet**, med totalslutning och småruteskydd.
- \`.github/workflows/audit-nfi-exact-locked-overlap-333.yml\` – hämtar originala myndighets- och SLU-raster och fältarbetsboken samt kräver exakt samma låsta kohort och originaluppdelning i 17 block.
- \`scripts/publish_nfi_exact_locked_overlap_333.sh\` – efter godkänd körning och merge arkiveras enbart liten anonymiserad JSON i \`docs/data/heureka_nfi_exact_locked_pixel_overlap_333.json\`; inga GeoTIFF eller provytepositioner.
- \`docs/data/heureka_nfi_lulea_age_species_basal_332.json\` – från den redan godkända originala SLU-provytetäckningen #332.

**Beslutsgrind:** Antal träffar och fältvariabeltäckning kan nu prövas. **Fysisk Heureka-kalibrering, volymtillväxt och biomassaversion V4 är fortfarande blockerade** tills producenten bekräftar 2015/2018-koordinaternas noggrannhet, att valideringsytorna inte ingått i träningen och att datum-/rumsstödsjämförelsen är metodmässigt tillåten. V2 och V3 är oförändrade.
