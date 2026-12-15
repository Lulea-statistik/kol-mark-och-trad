# PR #334 – Oberoende fältvalidering: källberoende, positionsnoggrannhet och minsta faktiska underlag

## Samlad verifiering efter PR #333

PR #333 är mergad 2026-12-15. Den fullständiga, **verkliga** ursprungliga raster- och NFI-körningen är [godkänd, Actions #49537275003](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49537275003). Utan att publicera provytekoordinater återskapade den **1 286 044 låsta skogsceller** och **932 539 Heureka-kandidatceller** på faktisk **EPSG:3006/25m-grid**. Den underliggande NMD2018-klassningen hämtades ur original **EPSG:3006/10m**, SLU2015 biomassa/struktur **EPSG:3006/12,5m**, SLU2010 ålder **EPSG:3021/25m** och Skogsstyrelsens mark- och ståndortsraster **EPSG:3006/10m**. Kategorier blev 10m-indikatorer innan fullständig rasteromsampling.

**PR #334 tillför INGA nya fältprovytor eller kartvärden.** Den läser den riktiga PR333-rapporten och prövar om observationerna är tillräckligt oberoende och tids-/rumsmässigt jämförbara för slutsatser om fel eller fysisk tillväxt.

### Verklig provytebortfallsanalys

| Källmått | 2013–2017 (nära 2015) | 2016–2020 (nära 2018) |
|---|---:|---:|
| NFI-provytor i Luleås arbetsgräns | 101 | 70 |
| Nominellt centrum i NMD2018:s skogsmask | 58 | 39 |
| Nominellt centrum i **låst** skog | 47 | 34 |
| Centrum i exakt **932 539-cellskandidatmask** | **31** | **18** |
| Samma centrum med alla centrala fältuppgifter | **29** | **15** |
| Därav ej toppkodad fältålder | **21** | **11** |
| Täckning av alla provytor med ej toppkodad ålder och kandidatträff | **20,8 %** | **15,7 %** |
| Samma centrums 7m-cirkel inom en 25m-cell **och** fullständig, ej toppkodad fältålder | **<10; ej särredovisat** | **<10; ej särredovisat** |
| Kandidatcell + *exakt* fältinventeringsår 2015 resp. 2018 | **<10; ej särredovisat** | **<10; ej särredovisat** |

Resultaten gäller **nominellt överlapp** och ett **selektivt fjärranalysreferensurval**. Perioderna delar **2016 och 2017**, så talen är inte oberoende och får inte adderas. På grund av offentligaggregeringsregeln framgår inte exakt hur många som ligger bakom varje **<10**; det går inte att återvinna detaljer genom att kombinera utfallen. **StandAge=101 betyder över 100 år** och är inte exakt ålder.

Den enda mer generella cirkel-fit-siffran är **42 av 241 provytor för alla år 2007–2025**, och avser endast geometri mot 25m-pixel, **inte** säker sann 7m-position. Den får inte förväxlas med historiskt masköverlapp nära 2015/2018.

## Källberoende är en faktisk risk, inte ett bevisat läckage

SLU:s [Skogskarta](https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/) anger att produktserierna **2000–2015** produceras genom kombination av **Riksskogstaxeringens fältdata**, flygbilder och satellitbilder. Det innebär att fältkälla och modell **inte är uppenbart oberoende**. Men denna information visar **inte** att **just de 21 respektive 11 nominella matchade provytorna** använts som modellträning; det kräver verifiering av ursprungliga training-/holdout-markeringar eller ett källsäkrat svar från producenten.

SLU:s [Riksskogstaxeringens ytdata](https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/riksskogstaxeringens-ytdata/) anger att de **tillfälliga** provytorna är framtagna för fjärranalysvalidering och att ytor på gränser mellan bestånd/ägoslag har uteslutits. Därför är provytematerialet **inte ett designrepresentativt kommunurval**. Använd inte antalen för Luleås medelålder, medelgrundyta, total biomassa eller tillväxt.

### Historisk geolokalisering: centimeterprecision gäller inte 2015/2018

[SLU:s originalbeskrivning *NFI data for calibration*](https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf) anger explicit **SWEREF99 TM (EPSG:3006)** samt att navigationen till **teoretiska positioner** gjordes med **handhållen Garmin-GPS till och med 2023**. Från 2024 används RTK-GNSS med angiven noggrannhet **2–5 cm**. Den senare siffran **får inte appliceras på provytor från 2013–2020**.

Faktisk historisk GNSS-positioneringsosäkerhet (exempelvis fördelning av felavstånd i meter), mätning av faktisk centrumposition kontra teori, källregistrering och eventuella äldre SLU-kartor använder olika definitioner. PR #333:s nominella pixelträff mäter **inte** sannolikheten för att en provyta ligger rätt i en 25m-cell.

NFI-provyta: cirkel med **7m radie** (cirka 154m²); rastercell: **25×25m** (625m²). En nominell punktträff innebär alltså inte jämförbart skogligt ytmått. Även om en 7m-cirkel *geometriskt* ryms i cellen bevisar det inte att äldre GPS-position eller 2015/2018-bilddatum motsvarar detta område.

**Extra tidsproblem:** det låsta avverkningsunderlaget exkluderar registrerad avverkning **2003–2018**, inte nödvändigtvis 2019–2020. Två av referensårsfönstrets år infaller efter referensskanningen. Detta förhindrar att ett generellt femårsfönster automatiskt kallas samtidigt med 2018 års produkt.

## Fem verifieringsfrågor till SLU – måste besvaras innan fältbaserad modellkalibrering

Frågorna återges även maskinläsbart i aggregerade beslutet från PR #334; status är **NOT_VERIFIED**, inte något som kan räknas fram från ett raster:

1. **Träningsöverlapp – SLU Skogskarta 2010/2015:** Ingick någon av de offentliga tillfälliga Riksskogstaxeringsprovytorna 2007–2025, eller deras trakter/provyterader, som tränings-/inställningsobservation i motsvarande kartprodukt? Kan en **integritetsskyddad flagga train/test/holdout per provyta×inventeringsår** tillhandahållas, utan att publicera koordinater?
2. **GPS-noggrannhet 2013–2020:** Avser offentliga EPSG:3006-koordinater teoretiska eller faktiskt inmätta centrum? Vilken dokumenterad **positionsfelstatistik** gäller de tillfälliga provytornas äldre Garmin-navigering? Kan den levereras aggregerat och eventuellt per fältperiod utan röjanderisk?
3. **Källdatering:** Vilka **faktiska fält-, flygbilds-, satellit- och laserskanningsår** ligger bakom SLU2010, SLU2015 och SGD2/omdrev2 i Luleå? Hur ska provytor 2019–2020 med möjliga avverkningar efter 2018 hanteras?
4. **Rumsligt stöd:** Bör fjärranalysprodukten sammanvägas över hela den verkliga **7m-provytan** i originalgridet i stället för att läsa en enda **25m-cell**? Vilka positions-/registeringskänsligheter rekommenderas vid äldre Garmin-data, och finns en skyddad central samkörning hos SLU?
5. **Större oberoende fältunderlag:** Kan SLU tillhandahålla en daterad, producentbekräftat **oberoende** provytegrupp eller skogsbruksplaner med grundytevägd \`MeanAge\`, artvis \`G\`, SIS och produktiv beståndsarea för perioden runt 2015–2018 inom Luleå/Norrbotten? Kan ett säkert aggregerat utvärderingsuttag tas fram?

Produktansvarig för **SLU Skogskarta** anges i SLU:s metadata som **Mats Nilsson**. Metadata för **Riksskogstaxeringens ytdata** anger **Jonas Fridman**. Denna PR skapar en **färdig informationsförfrågan i projektets dokumentation**, men skickar ingen e-post och påstår inte att svar inkommit.

## Reproducerbar källkontroll och beslut

- \`scripts/audit_nfi_independent_validation_gate_334.py\` verifierar exakt status, koordinatsystem, provyteantal och vetenskapliga stoppflaggor från de redan verkliga, godkända #331/#332/#333-rapporterna. Här skapas **inga syntetiska skogsceller eller nya biasskattningar**.
- \`.github/workflows/audit-nfi-independent-validation-gate-334.yml\` måste före kontrollen hitta #333:s **godkända ursprungliga rasterresultat** (publicerad JSON eller original [Actions #49537275003](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49537275003)), och kontrollera att de särskilda **<10**-grupperna fortfarande är undertryckta.
- \`scripts/publish_nfi_independent_validation_gate_334.sh\` publicerar endast liten verifierad JSON \`docs/data/heureka_nfi_independent_validation_gate_334.json\` efter godkänd körning och merge, utan stora raster eller provytepositioner, med robust non-fast-forward-retry.

## Fysiskt modellbeslut

**STOPP FÖR KALIBRERING.** En eller flera till synes exakta jämförelser mellan NFI och SLU2015/SGD2 skulle riskera träningsläckage, osäkra pixelpositioner, femårigt tidsstöd och svagt urval. Källornas data kan användas för **beskrivande geografisk täckning och förberedd referensprovning**, men **inte** för att bedöma fältfel i \`MeanAge\`, artvis grundyta eller fysisk årlig tillväxt i Luleås låsta skogspopulation.

**Först när SLU:s producentbekräftelse eller ett faktiskt oberoende provytematerial finns bör vi öppna en ny, liten Heureka-känslighetspilot.** Ingen V4, oförändrade V2/V3, ingen fysisk årstillväxt här.
