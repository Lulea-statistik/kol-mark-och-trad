# PR #325 – Grundytans dokumenterade enhet, laserskanning och korrekt Heureka-krav

## Utgångsläge och verkliga resultat från PR #324

PR #324 är mergad 2026-12-14. [GitHub Actions #49290651920](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49290651920) gick igenom med originalraster. Den fullständiga artefakten `basal_locked_full_source_324.json` innehåller **1 286 044 skogsceller** och **17 numeriskt slutna geografiska 20km-block**, på **EPSG:3006/25m**.

| Verklig mask, exakt samma ursprungliga skogsceller | Antal celler | Andel av 1 286 044 |
|---|---:|---:|
| Giltig grundyta omdrev 2 | 1 259 873 | 97,9650 % |
| Positiv grundyta | 1 259 534 | 97,9386 % |
| NoData/saknad grundyta | 26 171 | 2,0350 % |
| Giltig men exakt noll | 339 | 0,0264 % |
| Negativ grundyta (giltig, utanför NoData) | 0 | 0 % |
| Positiv grundyta + 2015: ålder/SIS/HGV/DGV | 934 864 | 72,69 % |
| Positiv grundyta + SGD2: ålder/SIS/HGV/DGV | 935 188 | 72,72 % |
| **Positiv G + båda strukturankarnas samtliga M3-masker** | **934 864** | **72,69 %** |

Grundyterastrets råvärden på giltiga celler: medelvärde 22,9850, median 22,68, 10:e percentil cirka 14,04 och 90:e percentil 32,56. Ursprungligt TIFF har **EPSG:3006, 10 m, int16, NoData = -1, scale=1, offset=0 och saknar inbyggd band-enhetstagg**. Värdena är dokumenterade *råkällevärden*, inte självständigt fältmätta beståndsvärden.

All faktisk rasterjoin, inklusive ålder från ursprungligt EPSG:3021, görs på fullständigt omgridnade **EPSG:3006/25m** källraster före någon cellklassificering. Webbens vektor-20km-polygoner i EPSG:4326 används aldrig som rastermask.

## Officiell primärdokumentation: produkten definierar faktiskt G i m²/ha

1. **Skogsstyrelsen, [Skogliga grunddata – produktbeskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/skogliga-grunddata/raster-skogliga-grunddata---produktbeskrivning.pdf)**, reviderad **2025-12-09**, s. 3: grundyta uttrycks i **m²/ha**, grundytevägd medeldiameter i **cm** och höjd i **dm**. Rasterceller 10×10m är skattade med laserdata och referensprovytor. 0 kan ha metodologisk betydelse, bland annat för låg skogshöjd.
2. **Skogsstyrelsen, [teknisk beskrivning Skogliga grunddata 3.1](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf)**, **2026-05-07**, s. 2–3: ImageServer **band 3 = Grundyta, m²/ha**, band 4 = grundytevägd medeldiameter i cm, band 8 = **UnixDay** (dagar sedan 1970-01-01). Omdrev 1, 2 och 3 samexisterar; utan explicita urval hämtar tjänsten det senaste omdrevet.
3. **Vår PR #177/#178:** ZIP-rastrets eget band-enhetstagg saknas; den dokumenterade enheten hos aktuell onlinetjänst är **inte byte-för-byte-bevis** för den ursprungliga nedladdade ZIP-arkivversionen. #178 visar dessutom att raster-ImageServer kan kräva separat autentisering. Vi får inte likställa dem numeriskt utan byteversion, pixeljämförelse eller skriftlig källbekräftelse.

**Beslutsnyans:** Det är vetenskapligt väl underbyggt att produkten *avser* grundyta i **m²/ha**. Däremot är **källspecifik numerisk likvärdighet mellan just vår ZIP och den dokumenterade ImageServer-tjänsten ännu inte oberoende kontrollerad**. Om en sådan jämförelse inte går att genomföra, dokumentera den kvarstående osäkerheten uttryckligen.

## Lokala skanningar: 2018-indikation, men inte datum för varje låst skogscell

Vi har redan ett verifierat separat originalvektorunderlag i `docs/data/sgd2_omdrev2_skanningsdatum_2018_qa.json`:

- **614** daterade omdrev2-rutor som berör Luleås arbetsgeometri.
- **13** distinkta skanningsdatum; samtliga **614** rapporteras under **2018**.
- **5 391 169** av **7 926 380** 25m-celler inom den bredare arbetsgeometrin får datum från den vektorbaserade indexkontrollen, utan dubbeltydigt överlapp.

Detta är god evidens för *omdrev 2:s lokala skanningsperiod* i Luleå, men urvalet är **inte samma låsta 1 286 044-cells population** som PR #324. Vi får inte hävda att alla 934 864 sammaskade celler har verifierat 2018-datum före en ny exakt cellvis korskörning mellan skanningspolygoner, G-raster och låst mask.

Tidsrelevansen gäller dessutom laserskanning, inte automatiskt produktens publicering, beståndsålderskartans modellår eller föregående gallring. Det går inte att härleda årstillväxt ur skillnader mellan inkompatibla biomassa-/G-produkter.

## Metodrättelse: Heureka kräver inte alltid observerat N

**[Heureka – officiell StandRegisterFileSpecification](https://www.heurekaslu.se/wiki/StandRegisterFileSpecification)**, raderna för `DGV`, `DG`, `N` och `G` anger för etablerade bestånd med medelhöjd minst 7 m **minst två av dessa fyra variabler**. Det betyder att **G + DGV är en tillåten strukturell parameterkombination för beståndsregisterimport**, även utan direkt observerat N. Det korrigerar tidigare formuleringar om att stamantal ensamt är ett absolut importhinder.

Men detta innebär **inte** att:

- DGV är samma sak som `DG` (Dq, kvadratisk medeldiameter), eller att stamantal får beräknas som om de vore samma mått.
- Vi nu vet hur många 25m-celler som uppfyller *medelhöjd ≥7m*; #324 kontrollerade endast **HGV > 0**. De **934 864 cellerna är därför en övre gräns för den redan studerade råvariabelskärningen**, inte ett uppmätt antal kompletta, importbara Heureka-bestånd.
- 25m-celler automatiskt motsvarar homogena, ekonomiskt skötta bestånd eller att trädlistor syntetiserade från registersammanfattningar blir fältobservationer.
- Heureka-modellens övriga nödvändiga indata är färdiga: faktisk inventeringstid, medelålder för relevant tidpunkt, ståndortsvisande art, *grundyteandelar* för trädslag, markfuktighet och vegetation samt osäker skötselhistorik behöver hanteras.

Heurekas ålder/vegetation/jordfukt och artspecifika SIS har effekter på tillväxtberäkningen. Regional bonitet, SLU:s nioårsmedeltillväxt och modellerade rasterproduktskillnader ersätter inte dessa indata.

## PR #325:s reproducerbara kontroller och permanenta arkivering

`scripts/audit_heureka_g_unit_date_readiness_325.py`:

1. Läser **verklig originalartefakt från godkänd PR #324**, Actions **49290651920**. Kontrollerar fullständig cell-, G- och 17-block-slutning, samt ursprungliga rastermetadata. Inga syntetiska GIS-celler skapas.
2. Läser det **redan verifierade**, men separat daterade vektorindexet för Luleås skanningsdatum. Sammanblandar **inte** dess bredare Luleåarbetsgeometri med den låsta skogskohorten.
3. Dokumenterar med primärkällor enhet och definition för G, DGV, höjd och laserskanningsdag, men bevarar status **inte direkt ZIP↔ImageServer-ekvivalensbevisad**.
4. Tillämpar Heureka-regeln **två av DGV/DG/N/G** och korrekt varning om ≥7 m. N förblir `null` där det inte finns mätning, och ett oobserverat heltäckande Heureka-beståndsregister skapas inte.
5. Ingen V4, ingen fysisk tillväxtregression, ingen omräkning till ton TS, och inga ändringar i V2/V3.

Efter merge ska den robusta publiceringsrutinen arkivera två **små ursprungliga och verifierade JSON-filer** på `main`:
`docs/data/basal_locked_full_source_324.json` och `docs/data/heureka_g_unit_scan_readiness_325.json`. Båda bevaras även som Actions-artefakt; **inga GeoTIFF** dupliceras.

### Nästa beslutsgrind

1. **Exakt datumjoin (#326):** återanvänd skanningspolygonernas riktiga EPSG:3006-geometri på exakt samma låsta 25m-mask och redovisa täckning per skanningsdatum/år och 20km-block, utan antaganden om full täckning.
2. **Råenhet (#326 eller källförfrågan):** jämför utvalda nativa 10m-pixlar från ZIP med Skogsstyrelsens **uttryckligen omdrev 2-filtrerade ImageServer band 3**, när tjänsten är behörig. Om tillgång nekas: markera `not verified`, inte godkänt.
3. **Endast efter dessa kontroller:** kvantifiera verkligt `HGV >= 7m` på samma celler och identifiera aktuella trädslagsgrundyteandelar, ålder, markfukt och vegetation för en begränsad Heureka-registerpilot. Inga påhittade N/DG eller individuella träd.

**Slutbeslut PR325: Tillgänglig G + DGV minskar ett potentiellt indatahinder men ger inte i sig fysisk eller statistiskt validerad årlig biomassatillväxt.**
