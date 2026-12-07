# Projektöversikt och kunskapsläge – kolförråd, skogsbiomassa och historisk rekonstruktion i Luleå

**Senast granskad: 2026-12-07.** Denna fil är den samlande ingången för projektets verifierade resultat, metoder, datakällor, öppna frågor och fortsatta arbete. **Läs denna innan en ny analys eller PR skapas**, och uppdatera den vid större metodändringar. Exakta numeriska resultat finns i de länkade maskinläsbara rapporterna; denna text är en vägvisare, inte en alternativ databas.

## 1. Projektets syfte och vad som faktiskt finns

Syftet är att sammanställa och analysera kol i mark och trädbiomassa för Luleå kommun och på sikt kunna pröva en historiskt rimlig utveckling av skoglig biomassa **2003–2018** med hänsyn till virkesvolym, trädslag, ålder, ståndort, skogsbruksåtgärder och källornas metodförändringar.

Projektets webbsidor finns under [GitHub Pages](https://lulea-statistik.github.io/kol-mark-och-trad/docs/index.html). För biomassajämförelser, rekonstruktion och numerisk versionshistorik, se särskilt [biomassasidan](biomass-trend.html) och [skog-rekonstruktionssidan](skog-rekonstruktion.html).

**Viktig statusdistinktion:**
- **Verifierade indata/metadata:** originalrasterhuvuden, giltighetsmasker, officiella skanningsdatum i avgränsade metadataindex, registrerade avverkningspolygoner, gemensamma analysceller, vissa modellproduktjämförelser.
- **Modellerade rastervärden:** SLU Skogskarta och SGD2 representerar modellerade skogliga egenskaper. Ett rasters värde är **inte en fältuppmätt biomassa**.
- **Illustrativa bakåträkningar:** sidan för åren 2003–2018 visar versionshanterade *scenarier* med antagna nettoförändringar. De är **inte** en fältkalibrerad och oberoende validerad tidsserie över faktisk biomassa.
- **Ej verifierat:** exakt tidpunkt för varje äldre SLU-SGD2-biomassapixels källobservation, jämförbarhet mellan alla historiska biomassadefinitioner och en fysisk restbiomassafaktor per hektar efter avverkning.

Detta är inte samma sak som att projektet saknar data. Tvärtom finns omfattande genomförda analyser som ska återanvändas.

## 2. Geografiska och statistiska regler

- **Originalkällornas CRS måste alltid läsas och verifieras.** Äldre SLU Skogskarta 2010 använder i detta projekt **EPSG:3021, 25 m**. SLU Skogskarta 2015 använder **EPSG:3006, 12,5 m** och ursprungliga SGD2 **EPSG:3006, 10 m**. NMD2018:s originaldata för Norrbotten är **EPSG:3006, 10 m**.
- Gemensamma skogliga raster-/avverkningsanalyser sker på en faktiskt konstruerad **EPSG:3006, 25 m**-grid. Resampla/reprojicera rastergridet korrekt, inte bara dess bounds eller hörn. Binarisera skogliga NMD-klasser före areal-/andelsomsampling. Maskera NoData separat från verkliga nollvärden.
- Kommunpolygonen måste identifieras med rätt källa och CRS. **Arbetsgränsen är inte automatiskt identisk med en officiell juridisk kommungräns**. Systematiska geografiska piloturval och kommunens totala skogsareal är olika storheter.
- En **25 m × 25 m-cell** är **0,0625 ha**. Arealvägda medelvärden på identiska fulla celler är aritmetiska cellmedelvärden, men **många närliggande celler är inte lika många oberoende bestånd**.
- Ett geografiskt matchat pixelvärde är inte därmed **tidsmässigt eller modellmässigt jämförbart**. Observationstid, källgeneration, modellfamilj och biomassakomponenter ska hållas isär.
- Registrerad avverkning betyder att en händelse har identifierats/registrerats. **Ingen registrering betyder inte att avverkning säkert saknats.**
- Biomassa över stubbskär, rötter, död ved, kvarliggande avverkningsrester, markkol och totalt ekosystemkol är **olika pooler**. Ton torrsubstans är inte utan vidare ton kol.

### Komplettering #241: Omdrev 3-biomassa (2025–) finns officiellt

**Väsentlig korrigering:** [Skogsstyrelsens aktuella datakatalog](https://www.skogsstyrelsen.se/laddanergeodata) innehåller **Skogliga grunddata Biomassa (omdrev 3, 2025–)**. Källan är inte ännu verifierad **på Luleås verkliga analysceller** och får inte blandas samman med våra äldre `SGD2_BIO.tif`-värden. Den offentliga ArcGIS-tjänsten `SkogligaGrunddata_3_1/ImageServer` har dokumenterat **band 5 biomassa (ton TS/ha)** och **band 8 UnixDay** för laserdata. Tjänstens standardmosaik kan blanda omdrev 1–3, så vi måste **aktivt filtrera mosaikkatalogen till `Omdrev=3`** för att undvika felaktigt '2025'-ankare.

Se [separat officiell källkontroll #241](rekonstruktion-sgd3-biomassa-2025-241.md). Efter giltig utbredning i Luleå krävs samma EPSG:3006/25m-rutnät, verkliga SGD3-band5/band8-värden på #237/#239-cellerna, produkt- och tidskontroll samt först därefter blind framåt-/bakåtjämförelse. Ingen modell v2 eller 2010-referens har införts.

## 3. Datakällor och verifieringsstatus

| Källa / begrepp | Underlag | Verifierat | Avgörande reservation |
|---|---|---|---|
| SLU Skogskarta 2010 | `BIOMASS_XX_P_10.tif` | Äldre biomassaraster; EPSG:3021, 25 m; giltighetsmask analyserad | Inte facit eller fältkalibrerat träningsmål; enhet/komponenter och överensstämmelse över tid kräver separat bevis |
| SLU Skogskarta 2015 | `Biomass_leaf.tif`, 2015 års volym-, gran-, tall-, löv-, höjd- och DGV-raster | EPSG:3006, 12,5 m; cellvis analyserat | `leaf` i namnet betyder **inte** att allt innehåll endast är lövbiomassa; årsetiketten är inte exakt fotograferingsdatum |
| Skogliga grunddata omdrev 2 | `SGD2_BIO.tif`, `SGD2_VOL.tif`, `SGD2_HGV.tif`, `SGD2_DGV.tif` | EPSG:3006, 10 m; faktiska originalhuvuden verifierade för BIO/VOL/HGV i #231 | Egna **enbandsraster**, inget verifierat UnixDay-band; rasterproduktens pixelvisa observationsdatum är inte fastställt |
| NMD2018 | Norrbottens ursprungliga marktäckeraster | Verifierade klasser, 10 m EPSG:3006; fast skogsmask i piloter | NMD2018-klassificering gäller inte automatiskt 2003/2010 |
| Skogsstyrelsen Utförd avverkning | Geopackage/polygoner med `Avvdatum`, 2003–2018 | Registrerade händelser och rasteriserad tidslinje på 25 m | `Avvdatum` är källa för händelsetid, **inte** `Arendear`; fysiskt avverkningstillfälle/typ/volym kan ha osäkerhet |
| Skogsstyrelsens laserskanningsmetadata | 2,5 km indexpolygoner, fält `Datum` och `Omdrev` | År och dagar för omdrev 2 samt geografisk indexutbredning | Vektormetadatats skanningsdag är **inte** oberoende verifierad som datum för varje `SGD2_BIO`-pixel |
| SIS tall/gran, grundyta | Skogsstyrelsens original-/läns-ZIP:er och analyser från #158–181, #200–220 | Källfiler, pixeldata, råvärden och spatiala tester | Enhet, ankartid, biologisk överförbarhet och beroende mellan modellprodukter måste hanteras |
| Riksskogstaxeringen/Marklund | Öppna provytevariabler och härledda `DwStem`, `DwBranch` | Modellerings-/gruppvalideringsstudier #206–213 | Målvariabeln är **Marklund-beräknad**, inte oberoende invägd biomassa; urvalet inte representativt för Luleå |

Detaljer: [källinventering](rekonstruktion-kallinventering-2015-2018.md), [källraster #224](rekonstruktion-kallraster-224.md), [original-SGD2 #231](rekonstruktion-original-sgd2-metadata-231.md), [riksskogstaxering #210](rekonstruktion-gruppvaliderad-marklund-modell-210.md).

### Viktig primärkälla till metoddiskontinuitet – SLU-svar den 7 december 2026

Mats Nilsson vid SLU uppgav i ett direkt svar till projektets användare att **SLU Skogskarta-versionerna använder k Nearest Neighbours (kNN)**, men att **versionerna fram till och med 2010** bygger på **Landsat/SPOT** medan **2015** använder **Sentinel-2 och Lantmäteriets 3D-ytmodeller**. Samtidigt ändrades originalcellstorleken från **25 m till 12,5 m**. Enligt svaret innehåller **SLU Skogskarta 2018 enbart trädslagsandelar**, framtagna från samma indata som 2015.

**Produktskillnad som måste bevaras:** Den nämnda *SLU Skogskarta 2018-trädslagsprodukten* är **inte samma produkt** som projektets **`SGD2_BIO.tif` (Skogliga grunddata omdrev 2)**. Mats svar bekräftar varken kNN-metoden eller ursprungligt skanningsdatum för SGD2_BIO. Att en gemensam metodfamilj anges för SLU Skogskarta betyder heller inte att 2010 och 2015 har statistiskt utbytbara biomassaskattningar. Den stora skillnaden i indata kan skapa generationsspecifik bias; **riktning och storlek för äldre granskog är ännu inte verifierad**.

Läs [källpromemorian med produktmatris, exakt vad Mats svar stödjer och förslag till separat känslighetsanalys #233](rekonstruktion-slu-metodskillnader-2010-2015-2018-233.md) **innan** fler tidsjämförelser eller modellerade avverkningseffekter tolkas.

## 4. Ja – skanningsdatum finns redan hämtade och analyserade

**Detta avsnitt ska läsas före varje ny skanningsdatumsanalys.** Flera olika datamängder har olika urvalsdefinitioner. Följande två resultat är båda korrekta enligt *sina egna redovisade filter*, men de får inte summeras eller bytas mot varandra.

### 4.1 Geografisk rasterisering av originalmetadata – 614 rutor

Rapport: [`data/sgd2_omdrev2_skanningsdatum_2018_qa.json`](data/sgd2_omdrev2_skanningsdatum_2018_qa.json), genomförd i `scripts/build_real_sgd2_scan_date_coverage.py` (verifierad körning #46597401600).

- **614 daterade indexrutor** från omdrev 2 som skär projektets arbetsgeografi.
- **13 distinkta skanningsdatum**, från **2018-07-12 till 2018-09-01**.
- **5 391 169 daterade 25-metersceller** innanför den arbetsavgränsning som användes; **2 535 211** odaterade/otäckta; sammanlagt **7 926 380** celler inom arbetsmasken.
- 0 överlappande tvetydiga 25-metersceller enligt just denna rasteriseringskörnings kontroll.
- Alla daterade rutor/celler i detta **metadataindex** har skanningsår 2018.
- Rasteriseringen är gjord på riktigt i EPSG:3006 med **polygonernas geometri**, inte bara deras bounding box.

**Mycket viktigt:** Daterade 25-metersceller i denna rapport är **rasteriserade skanningsindexceller**. De betyder inte att `SGD2_BIO.tif` innehåller en verifierad biomassaobservation daterad just då eller ens ett giltigt biomassavärde i alla dessa celler.

### 4.2 En annan metadataextraktion – 540 poster

Rapport: [`data/sgd2_lulea_scan_years.json`](data/sgd2_lulea_scan_years.json), ursprungligen hämtad i `scripts/audit_sgd2_scan_dates.py`; korskontrollerad mot originalraster i [#231](data/biomass_original_sgd2_lineage_231.json).

- **540** poster som i denna extraktion matchar de specificerade källfälten och den använda geografiska avgränsningen.
- Alla har år **2018** och registrerat datum; 0 poster utan datum.
- Denna extraktion använder filtrering på bland annat `CenterKommunNamn` och geometri mot arbetsgränsen. Den geografiska rasteriseringskörningen ovan utgår från en annan selektions- och klippningsmetod.

**540 och 614 är alltså olika populationer.** Att de skiljer sig är inte i sig ett datakvalitetsfel. För en fullständigt formell avstämning skulle vi behöva jämföra exakt samma `ObjectId`/`Indexruta`, urvalsfilter och geometrier i de två källextraktionerna. Det är **inte genomfört** och ska inte antas.

### 4.3 Datum har också jämförts med verkliga avverkningar

Rapport: [`data/biomass_harvest_scan_timing_198.json`](data/biomass_harvest_scan_timing_198.json); metod: [#198](rekonstruktion-skanningsdatum-avverkning-198.md).

På samma analyserade biomassa-/skogsceller och med **registrerat `Avvdatum`**:

| Registrerat avverkningsår | Celler | Nominellt skannade efter händelse | Inom ±30 dagar/blandade uppgifter |
|---|---:|---:|---:|
| 2016 | 17 | 17 | 0 |
| 2017 | 193 | 193 | 0 |
| 2018 | 1 002 | 22 | 980 |
| **Summa** | **1 212** | **232** | **980** |

Denna klassning använder **Skogsstyrelsens 2,5 km-skanningsmetadata**, med ett ±30-dagars osäkerhetsfönster, inte exakt UnixDay knutet till äldre SLU:s biomassapixel. Det görs **inte** någon ny avverknings-/biomassakalibrering av denna klassning.

### 4.4 Varför fortsätter vi tala om okänt pixelvis datum?

[#231](data/biomass_original_sgd2_lineage_231.json) verifierade att originalfilerna `SGD2_BIO.tif`, `SGD2_VOL.tif` och `SGD2_HGV.tif` är **enbands-GeoTIFF** i EPSG:3006 med **10 m** upplösning, NoData definierat och **ingen UnixDay-datering i ett eget band**.

De skanningsdatum som finns hör till ett **separat metadataindex**. För att kalla en viss modellberäknad biomassapixel "observerad efter avverkningen" behöver vi fortfarande:
1. koppla den **exakta rasterproduktversionen** till de skanningar/metadataindexrutor som faktiskt användes;
2. knyta rätt skanningsområde och datum till respektive giltig rastercell, med hantering av gräns-/mosaikfall;
3. kontrollera datumets relation till den aktuella avverkningen (inklusive registrerings- och tidsosäkerhet), samt modellens biomassadefinition.

Detta är en **källproveniensfråga**, inte ett behov att hämta om redan tillgängliga skanningspolygoner.

### 4.5 Den separata ImageServer-vägen är blockerad

[#228](data/biomass_harvest_imagedate_228.json): **23** testade registrerade avverkningspunkter, **0** användbara UnixDay-svar. [#230](data/biomass_imageserver_http_230.json) visade **HTTP 401** för metadata-GET, identify-GET och identify-POST mot Skogsstyrelsens nyare **ImageServer 3.1**.

**Beslut:** Gör inte fler identiska automatiska datumförsök mot den åtkomstblockerade tjänsten som om den vore en ny datakälla. Även ett lyckat anrop mot 3.1 vore inte i sig bevis att tjänstens produktversion överensstämmer med SLU-originalet `SGD2_BIO.tif`.

Metodlänkar: [#228](rekonstruktion-biomassa-faktiska-skanningsdagar-228.md), [#230](rekonstruktion-imageserver-diagnos-230.md), [#231](rekonstruktion-original-sgd2-metadata-231.md), [källspärr för observationstid](rekonstruktion-kallspaarning-observationsdatum.md).

## 5. Resultat av de gemensamma skogspixlarna och 2010-bortfallet

Analysens fasta **systematiska piloturval** (inte hela kommunen):

| Population / fråga | Verifierat resultat | Rapport |
|---|---:|---|
| Gemensamma 25 m-skogsceller i full struktur-/regressionskohort | **132 527 celler** = **8 282,9375 ha** | [#221](data/biomass_balanced_blocks_221.json) |
| Samma kohort, 2010-raster med giltigt biomassavärde | **116 935 celler** (88,2 %) | [#225](data/biomass_historical_common_pixels_225.json) |
| Samma kohort, 2010-raster utan giltigt värde | **15 592 celler** (11,8 %) | [#226](data/biomass2010_missingness_226.json) |

**NMD2018-skogmasken är senare än 2010.** Att ett 2010-värde saknas säger inte att skogen saknade biomassa då; att ett 2010-värde finns betyder inte att det är ett oberoende biologiskt facit. Urvalets andelar är **inte** automatiskt kommunandelar.

## 6. Avverkning och möjlig restbiomassa: vad har vi faktiskt beräknat?

Rapport: [`data/biomass_postharvest_model_products_227.json`](data/biomass_postharvest_model_products_227.json); metod: [#227](rekonstruktion-kvarvarande-biomassa-efter-avverkning-227.md).

| Registrerad avverkning | Antal celler | Modellerad täthet SLU2015 | Modellerad täthet SGD2 |
|---|---:|---:|---:|
| 2016 | 17 | 88,9 | 49,4 |
| 2017 | 193 | 85,4 | 76,7 |
| 2018 | 1 002 | 120,0 | 14,1 |

Produkternas rapporterade värden har i tidigare analyser redovisats som **ton TS/ha**; källornas exakta komponentdefinition och **fysiska jämförbarhet är inte oberoende styrkta**. Siffrorna är **modellvärden på registrerat avverkade platser**, inte verifierad fysisk biomassa som lämnats kvar efter en åtgärd.

För 2018 års 22 celler med *nominellt* senare skanning enligt metadata var SGD2-medelvärdet **33,5** (modellproduktens angivna täthetsmått) medan de 980 cellerna i osäker datumklass hade **13,7**. Sammanblanda inte datumklasserna.

Bland de 980 tidsmässigt osäkra 2018-cellerna ökade SGD2-modellproduktens medeltäthet med granandel: ungefär **8,8** vid 0–20 % gran, **12,7** vid 20–40 %, **13,9** vid 40–60 % och **17,3** vid 60–80 %. Detta är **deskriptivt samband**, inte säker biologisk restfraktion eller oberoende effekt av gran.

En framtida restbiomassafaktor måste definiera om den avser **stående levande trädbiomassa** efter avverkning eller även kvarliggande biomassa, och måste särskilja gallring/slutavverkning, faktisk skannings-/avverkningstid, area och antal oberoende bestånd. **Använd inte 14,1 som schablon utan nya bevis.**

## 7. Modeller, variabler, regressionsprövningar och validering

- **Trädslag, volym, höjd och diameter:** både 2015- och SGD2-produkter på verkliga samlokaliserade rasterceller; särskild jämförelse av trädslagsandelar och övergångar i tidigare analyser. [#188](rekonstruktion-tradslag-2015-oberoende-188.md), [#189](rekonstruktion-samma-celler-2015-tradslag-189.md).
- **SIS och grundyta:** käll-/läns-ZIP-verifiering, värden på samma skogsceller, noll/positiv-kontroller, skanningsmetadata och 25–50 m-känslighet. [#172](rekonstruktion-grundyta-datum-parning-172.md), [#177](rekonstruktion-grundyta-enhet-177.md), [#181](rekonstruktion-grundyta-direkt-original-50m-181.md), [#214](rekonstruktion-sis-grundyta-overlapp-214.md).
- **Riksskogstaxeringen/Marklund:** provytetester med trädslagsvisa grundytor, stamantal, diameter, ålder och SI. Målvariablerna omfattar *Marklund-beräknade* komponenter; detta är en oberoende **datakälla** från GIS-rastret, men inte oberoende uppvägd fysisk biomassa. [#210](rekonstruktion-gruppvaliderad-marklund-modell-210.md), [#211](rekonstruktion-marklund-ablationsanalys-211.md).
- **Rumslig modellprövning:** tidigare prövningar av grundyta och andra variabler, rumsliga 20 km-block, nio block på 132 527 gemensamma celler. **Hög förklaringsgrad mot SGD2-modellerad biomassa är inte bevis på verklig tillväxt eller självständig fältvalidering.** [#219](rekonstruktion-variabelprövning-219.md), [#221](rekonstruktion-balanserade-block-221.md), [#223](rekonstruktion-regression-historisk-223.md).
- **Historiska scenarier och versionshistorik:** numeriska versioner 2003–2018 som bygger på *antagna* tillväxt-/nettobananor och referensankare 2015/2018, inte en utvärderad fältbaserad historisk serie. [#185](rekonstruktion-biomassa-versioner-185.md), [#194](rekonstruktion-faktorstatus-194.md), [#182](rekonstruktion-referens2010-inte-facit-182.md).
- **Åldersunderlag:** saknar en verifierad samdaterad, heltäckande historisk variabel i aktuell gemensam modellkohort; ett ålderslager märkt 2025 kan inte direkt användas som ålder 2018. [källinventering](rekonstruktion-kallinventering-2015-2018.md).

## 8. Ett tydligt beslutsunderlag – fakta, antaganden och vad som återstår

| Beslutspunkt | Verifierat nu | Inte styrkt | Nästa praktiska steg |
|---|---|---|---|
| Finns datum för laserskanning omdrev 2? | **Ja**, officiella dagliga indexmetadata finns; 2018 i dessa Luleåurval | Inte automatiskt pixelvis ursprungsdatum för SLU:s biomassa | Återanvänd #171/#198 och dokumentera exakt index-koppling |
| Har 2015/2018-raster giltiga värden på samma celler? | **Ja**, delar av systematiskt skogsurval kartlagda | Inte identiska observationsmetoder eller tidsankare | Käll-/modellharmonisering för jämförelsen |
| Är biomassa efter avverkning mätt? | **Nej**; vi har modellerade värden på avverkningsplatser | Eftertidpunkt, komponenter, oberoende biomassakontroll | Producentdokumentation + provyte-/beståndsbaserat test |
| Är 2010 ett facit? | **Nej**, känt äldre modellerat raster | Historisk jämförbarhet och giltigt fullständigt ursprung | Fortsatt referens-/känslighetsanalys utan kalibrering mot facit |
| Kan 2003–2018 beskrivas med observerad årlig biomassa? | **Nej**, endast scenarier och enskilda modellprodukter | Kalibrerad tillväxt, tid, avverkad mängd, restbiomassa, ålder | Klart definierad modellversion efter oberoende kvalitetskontroll |
| Ska samma datakontroller köras igen? | **Inte utan särskilt motiv** | Om metadatauppdateringar eller olika filter visar verklig avvikelse | Börja med detta dokument, befintlig JSON och relevant Actions-historik |

### Rekommenderad arbetsordning

1. **Frys och återanvänd befintligt datumunderlag.** Undvik nya separata script som hämtar samma omdrev 2-datum utan att kunna beskriva mervärdet gentemot #171 och #198.
2. **Verifiera produktlinjen med dataägaren**: användes exakt de tidsstämplade omdrev 2-laserskanningarna i det SLU-genererade `SGD2_BIO.tif` som vi analyserar? Finns underlags-ID, bearbetningsdatum, mosaik-/produktversion och regler för efterföljande avverkningar?
3. **Pröva verklig kvarvarande stående biomassa på avverkade bestånd**, först för verifierade efteravverkningsdata. Redovisa beståndsviktade medelvärden/konfidensintervall, strata för trädslag och struktur och skillnad på avverkningsåtgärder, inte enbart pixelantal.
4. **Först därefter** analysera om en restbiomassaparameter kan tillföras en biologiskt och statistiskt kontrollerad bakåträkningsmodell 2003–2018. Redovisa då vilken tidsserie som fortfarande är ett scenario och vad som faktiskt har validerats.

### Återupptagen cellvis rekonstruktion från 2015 och SGD2 – #235 (pågående prövning)

Den äldre **2010-analysen pausas**. [#235](rekonstruktion-cellvis-bakatrakning-235.md) ansluter en separat **cellvis känslighetsmodell** direkt till de verkliga ursprungliga 2015- och SGD2-rastren och den verifierade avverkningsmasken. En **fast gemensam 25m EPSG:3006-population utan registrerad avverkning 2003–2018** används för scenarier från respektive ankare tillbaka till **2003**. Tillväxttakterna är **uttryckligen antagna och inte biologiskt kalibrerade**; resultaten anges som **ankarnormaliserat index**, inte ton TS/ha. Modellen får inte registreras som fysikaliskt godkänd v2 eller tolkas som fältuppmätt tillväxt. Kontrollera den verkliga CI-rapporten innan någon numerisk slutsats dras.

### Arbetsregister för 2015/SGD2-rekonstruktionen – #236

**Läs [rekonstruktionens arbetsregister med tidigare färdigt arbete, kvarstående kunskapsluckor och tydliga stoppvillkor](rekonstruktion-arbetsregister-236.md) före en ny modell- eller rasteranalys.** Det redovisar vilka avverknings-, SIS-, grundyte-, diameter-, Riksskogstaxerings-, käll- och regressionskontroller som redan genomförts och hindrar att samma data hämtas/analyseras om.

**Aktuell skillnad mellan populationer:** #235 har **180 126** fasta celler utan registrerad avverkning **2003–2018**; #214 har **132 527** SIS-/strukturkompletta celler varav **131 723** utan registrerad avverkning **2011–2018**. Dessa perioder och populationer är olika. Aggregaten ensamma tillåter en **matematisk möjlig överlappning på 128 442–131 723 celler**, inte ett uppmätt exakt antal. Se kontrollkod `scripts/reconcile_existing_backcast_evidence_236.py` och dess resultatrapport när real-JSON-kontrollen är godkänd. Den **enda** nödvändiga nya rasteroperationen på detta spår är en explicit gemensam 25m-cellmask för #235 och #214; därefter återstår källverifierad ålder och biologisk tillväxtfunktion. **2010-spåret förblir pausat.**

## 9. Spårbarhet, publicering och framtida ändringar

- **Källor först:** hänvisa till namngiven faktisk JSON, kodfil, CRS, urval, datum och PR/Actions-körning i varje ny slutsats. Markera syntetiska kodtester som syntetiska.
- **Inga oförtjänta slutsatser av grönt CI:** godkänt kodjobb betyder att kontrollerna körts, inte att den vetenskapliga källkopplingen eller modellen är validerad. Kontrollera att *båda* relevanta jobben är gröna och att förväntad resultatfil verkligen är incheckad på rätt gren.
- **Separata steg:** datakällans tillgänglighet, rasterreprojicering, giltighet, skanningsdatum, modellproduktjämförelse, fysisk biomassa och historisk tillväxt har olika beviskrav.
- **Långsiktigt dokumentationsansvar:** uppdatera denna fil vid nya verifierade analysresultat eller ändrad slutsats; lägg då till länkar till nya rapporter och notera vilken tidigare osäkerhet som lösts. Uppdatera eller flagga äldre dokument som har formuleringar av typen ”inga datum hämtade” när de avser en gammal projektstatus.
- **Ingen implicit validering:** ändra inte flaggor för `true_pixel_acquisition_time_verified`, källversionslikhet eller fysiskt validerad restbiomassa utan oberoende bevis.

### Direktlänkar till centrala maskinläsbara kontroller

- [Omdrev 2: 614 rasteriserade skanningsrutor, datum](data/sgd2_omdrev2_skanningsdatum_2018_qa.json)
- [Separat metadataextraktion: 540 indexposter](data/sgd2_lulea_scan_years.json)
- [Avverkningsdatum kontra skanningsmetadata, 1 212 celler](data/biomass_harvest_scan_timing_198.json)
- [Modellerad biomassa efter registrerade avverkningar, per granandel m.m.](data/biomass_postharvest_model_products_227.json)
- [Originalfilerna SGD2_BIO/SGD2_VOL/SGD2_HGV, verifierade headers](data/biomass_original_sgd2_lineage_231.json)
- [ImageServer: HTTP 401-diagnos](data/biomass_imageserver_http_230.json)
- [Historisk gemensam pixeltäckning 2010–2015–SGD2](data/biomass_historical_common_pixels_225.json)
- [Bortfall av 2010-biomassavärden](data/biomass2010_missingness_226.json)
- [Historisk modellvariabeldiagnostik](rekonstruktion-regression-historisk-223.md)
