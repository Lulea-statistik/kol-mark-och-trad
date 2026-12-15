# PR #328 – SLU2015 trädslagsvolym på exakt samma skogsceller

## Status och underlag

PR #327 är mergad men dess verkliga GIS-jobb misslyckades på ett programmeringsfel i en geografisk heltalsräknare: `block_profile=defaultdict(Counter)` användes som om det vore en `Counter`. PR #328 innehåller nu **rättningen även i #327-koden** och räknar om **#327 från de faktiska originalrastren i samma GitHub Actions-jobb**. Innan stora GIS-filer hämtas verifieras #326:s låsta cellmask och #317:s verkliga källreferens. Först när den omräknade #327-rapporten är **numeriskt godkänd** får #328-analyserna starta. Den gamla misslyckade Actions-körningen används inte som resultatkälla.

Den låsta skogskohorten från #275/#287 omfattar **1 286 044 25-metersceller (80 377,75 ha)** i **EPSG:3006**. Originalet #326 verifierade **932 539** kandidatceller med positiv grundyta, både ankarnas HGV/DGV samt SIS och ålder och villkorad SGD2-medelhöjd minst 7 meter; **927 942** klarade även 2015 års höjdkrav. Dessa är **modellceller**, inte 932 539 fältinventerade bestånd.

## Originala SLU2015-volymraster

[SLU Skogskarta 2015, originala raster](https://gis.slu.se/data/slu_forest_map/2015/data/) innehåller fyra här relevanta filer:

| Originalfil | Innehåll |
|---|---|
| VolTot_leaf.tif | Modellerad totalvolym |
| TallVol_leaf.tif | Modellerad volym tall |
| GranVol_leaf.tif | Modellerad volym gran |
| LovVol_leaf.tif | Modellerad volym löv |

De läses från sin ursprungliga källa, verifieras som **EPSG:3006/12,5 m** och reprojiceras/omsamplas **som fullständiga grider** till samma faktiska analysgrid EPSG:3006/25 m. Ursprungligt NoData samt scale/offset kontrolleras. Råvolymernas exakta historiska fysiska enhet är inte oberoende pixelcertifierad i denna uppgift. De blir inte automatiskt artvis grundyta G.

Jämförelsen använder separat original-NMD2018 **EPSG:3006/10m** (tall, gran, barrbland, lövblandad barr, löv samt tvetydiga klasser) och **SLU2010** modellerad ålder, totalvolym och tall-/granvolymer från ursprungligt **EPSG:3021/25m**. Kategoriska NMD-koder konverteras till fem 0/1-masker **i ursprungs-CRS** innan hela dessa maskgrider reprojiceras/omsamplas till den faktiska 25m-griden. Klasser får aldrig medelvärdesbildas direkt.

## Giltighetskontroll före trädslagsklassning

För varje kandidatcell:

1. Samtliga tre delvolymer plus total ska vara ändliga och icke-negativa; totalvolym och delsumma ska vara positiva.
2. Summan **tall + gran + löv** ska stämma med modellens **totalvolym inom max(1 råenhet, 5 % av totalvolymen)**. Detta är en konservativ produktkonsistensregel, inte en statistisk felmarginal.
3. En art får etiketten dominerande endast om dess **andel av modellerad totalvolym är minst 60 %**. Andra cellsituationer får egna klasser: blandning, käll-NaN/negativt, nollvärden, eller ej slutna delvolymer.

Samtliga **932 539** celler måste tillhöra exakt en av de sju klasserna, även om källan har bristande delvolymstängning. Artfraktioner visas endast på kvalitetssäkrade modellceller och betecknas alltid **volymandel**, inte grundyteandel.

## Samma-cellsfördelningar och stoppkontroller

Analysen korsar på **exakt samma celler**:

- NMD2018 skogstyp utifrån krontäckning;
- SLU2015 modellerad volymdominans tall/gran/löv;
- SLU2010 modellerad volymdominans tall/gran/otydligt;
- SLU2010 modellerad åldersgrupp.

Kontrollera att originalmarginalerna för ålder och trädslag över hela **1 286 044-cells populationen** överensstämmer med den faktiska PR #317-artefakten. Kontrollera därefter att alla kandidatfördelningar matchar **PR #327:s faktiskt godkända NMD-, ålders- och 2010-volymfördelningar**, även **inom var och en av de 17 ursprungliga 20km-blocken**. Beräkna fyrvägsfördelningar och blockvisa korsmatriser cell för cell; inga marginalsummor multipliceras.

Redovisa samstämmighet för tydligt klassad tall/gran för varje jämförelsepar samt när **alla tre produkter** har tydliga klassningar. Dessa är modellöverensstämmelser med olika tidsstöd och mätbegrepp, **inte mätning av faktisk klassificeringsnoggrannhet eller förändring av trädslag över tid**. Jämförelseandelarna har olika nämnare om klassificerbar täckning skiljer sig. Därför behövs både cellantal och delmängdernas storlek för att tolka resultatet.

## Reproducerbar publicering

Analyskod: **scripts/audit_slu2015_species_heu_cohort_328.py**.

GitHub Actions: **.github/workflows/audit-heureka-slu2015-species-328.yml**. Tidig preflight kontrollerar #326 och #317. Originalraster hämtas sedan en gång; den rättade **#327-analysen körs först och kontrolleras för alla 17 block**, varefter #328 får använda exakt samma insamlade källor och räknar SLU2015:s artvolymer. Separata regressionskontroller stoppar ett nytt `Counter`/heltalsfel. Båda realdatabaserade aggregerade JSON-rapporterna ingår i Actions-artefakten. Ingen gammal misslyckad #327-fil kan passera.

Efter godkänd körning och merge publiceras **både** `docs/data/heureka_species_age_candidates_327.json` och `docs/data/heureka_slu2015_species_volume_candidates_328.json` på main med säker publicering mot samtidiga pushar. Stora GeoTIFF och avverkningspolygoner publiceras inte. Inga syntetiska skogsceller får ersätta saknade myndighetskällor.

## Fysiska begränsningar och nästa beslut

En 2015-modellerad *virkesvolymandel* är **inte ett bestånds artvisa grundyteandel** och bevisar inte ståndortsvisande art. Modellerad ålder 2010 är inte fältmätt 2015 års medelålder; en enkel plus-fem-framräkning är inte verifierad beståndsutveckling. Geografisk tidsstämpel från 2018 års 2,5km-index är inte heller direkt gemensam observationstid för de tre produkterna.

**Ingen fysisk tillväxt i m³sk/ha/år eller ton TS/ha/år skattas. Ingen V4 skapas. V2 och V3 är oförändrade.**

När PR #327 och #328:s verkliga resultat är godkända avgör vi om kvalitetskontrollerad artvolym från 2015 ger rimlig information för *scenarier*. För att ta steget till en faktisk Heureka-baserad tillväxtmodell krävs fortfarande källsäkra **artvisa grundyteandelar**, **tidsrelevant medelålder**, platsfaktorer, skötsel-/gallringshistorik och oberoende validering. Om dessa inte går att hitta ska vi stoppa utvecklingen av en fysisk V4.
