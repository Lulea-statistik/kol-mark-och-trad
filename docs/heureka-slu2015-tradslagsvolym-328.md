# PR #328 – SLU2015 trädslagsvolym på exakt samma skogsceller

## Status och underlag

**Uppdatering i PR #329, 15 december 2026:** Den separata verkliga GIS-körningen av **PR #327 är nu godkänd**, [Actions #49491088675](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49491088675), och har permanent publicerat `docs/data/heureka_species_age_candidates_327.json`. PR #328:s fullständiga efter-merge-körning [#49491088697](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49491088697) misslyckades senare vid **redovisning av 20km-block**, inte vid de låsta cellantalssummorna. Koden hade endast skapat **15 20km-block** med kandidater trots att det ursprungliga geografiska källurvalet innehåller **17 block**, varav två verkligen har **noll** kandidatceller: (42,363) och (43,364) i `floor(EPSG:3006_east/20000)` respektive `floor(EPSG:3006_north/20000)`. PR #329 rättar detta med explicita nollposter, men kontrollerar att inga observerade positiva kandidater tappas bort eller saknar geografiskt block.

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

GitHub Actions: **.github/workflows/audit-heureka-slu2015-species-328.yml**. Tidig preflight verifierar #326, #317 och **PR #327:s faktiskt godkända originalraster-JSON** innan dyra GIS-hämtningar. Källdatan från #327 jämförs med 932 539 kandidater och **17 verkliga block**, varav två med exakt noll. Ett särskilt regressionstest rekonstruerar först de **15 positiva** originalblocken från PR #327 och prövar att funktionen uttryckligen återskapar de två tillåtna nollblocken; den måste samtidigt avvisa borttappade positiva block och främmande blocknycklar. Den fullständiga #328-analysen läser sedan källrastren på nytt och verifierar artvolymerna på samma celler. **Onödig andra körning av hela PR #327 har tagits bort** för att spara källservertrafik och körtid. Endast #328:s nya numeriska resultat arkiveras som Actions-artefakt.

Efter godkänd körning och merge publiceras **endast den nya** `docs/data/heureka_slu2015_species_volume_candidates_328.json` på main med säker publicering mot samtidiga pushar. Den separata, redan godkända `docs/data/heureka_species_age_candidates_327.json` lämnas oförändrad. Stora GeoTIFF och avverkningspolygoner publiceras inte. Inga syntetiska skogsceller får ersätta saknade myndighetskällor.

## Fysiska begränsningar och nästa beslut

En 2015-modellerad *virkesvolymandel* är **inte ett bestånds artvisa grundyteandel** och bevisar inte ståndortsvisande art. Modellerad ålder 2010 är inte fältmätt 2015 års medelålder; en enkel plus-fem-framräkning är inte verifierad beståndsutveckling. Geografisk tidsstämpel från 2018 års 2,5km-index är inte heller direkt gemensam observationstid för de tre produkterna.

**Ingen fysisk tillväxt i m³sk/ha/år eller ton TS/ha/år skattas. Ingen V4 skapas. V2 och V3 är oförändrade.**

När PR #327 och #328:s verkliga resultat är godkända avgör vi om kvalitetskontrollerad artvolym från 2015 ger rimlig information för *scenarier*. För att ta steget till en faktisk Heureka-baserad tillväxtmodell krävs fortfarande källsäkra **artvisa grundyteandelar**, **tidsrelevant medelålder**, platsfaktorer, skötsel-/gallringshistorik och oberoende validering. Om dessa inte går att hitta ska vi stoppa utvecklingen av en fysisk V4.


## Numerisk reviderbarhet – rättning #329

| Kontroll från publicerad #327 | Verkligt antal |
|---|---:|
| Ursprungliga 20 km-block inklusive nollkandidater | 17 |
| 20 km-block med minst en kandidatcell | 15 |
| 20 km-block utan kandidatceller | 2 |
| Låst skogspopulation | 1 286 044 |
| Kvalificerade kandidatceller | 932 539 |
| Kandidatceller där båda höjdankarna är minst 7m, villkorad skala | 927 942 |

**Stoppvillkor:** Det reella 2015-originalrastertestet måste ge exakt samma kandidatcellantal på hela populationen, de 15 icke-tomma blocken och de två nollblocken som 327:s publicerade källresultat. Vart och ett av de 17 blockens NMD2018-, SLU2010- och åldersgrupper måste sluta numeriskt. Testet får inte godkännas enbart för att summan över hela kommunen stämmer.

En 20km-ruta utan kandidater betyder inte att den saknar skog. Den betyder att **ingen cell i just det låsta och restriktivt filtrerade Heureka-kandidaturvalet** ligger där.

Resultatfilen för #328 rapporteras fortfarande **inte som verifierad** förrän den fullständiga faktiska originalrasterkörningen efter denna rättning är godkänd. Ingen ny V4 eller fysisk årlig tillväxt ingår.
