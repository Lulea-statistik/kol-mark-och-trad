# PR #327 – Trädslags- och åldersosäkerhet på 932 539 potentiella Heureka-kandidatceller

## Beslutsstyrt utgångsläge

PR #326 har mergats och den **verkliga** ursprungliga [GitHub Actions #49307979898](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49307979898) är godkänd. Den låsta skogspopulationen är 1 286 044 celler (80 377,75 ha) i **EPSG:3006/25 m**. Alla celler ligger inom entydigt daterade omdrev2-indexpolygoner för **2018**, men det bevisar inte gemensam observationstid för modellernas G, HGV eller DGV.

PR #326 gav följande faktiska cellvisa urval:

| Ursprunglig kontroll | Celler |
|---|---:|
| Låsta skogsceller 2015 + SGD2 utan registrerade 2003–2018-avverkningar | 1 286 044 |
| Positiv originalgrundyta G | 1 259 534 |
| G-positiv + samtidigt giltig modellerad ålder 2010, SIS-tall, SIS-gran och HGV/DGV2015 och SGD2 | 934 864 |
| **Därutöver SGD2 HGV ≥70 rå-enheter** (villkorat ≥7m) | **932 539** |
| Dessutom HGV2015 ≥70 rå-enheter | 927 942 |

Urvalen är **samma-cells-maskar** från originalraster. Höjdens decimeterskala är dokumenterad i originalproduktbeskrivningen men ännu inte oberoende pixelcertifierad i varje nedladdat historiskt klipp. Det är därför en **villkorad höjdtröskel**.

De 932 539 cellerna är inte 932 539 fullständiga, fältmätta bestånd eller importklara Heureka-rader. PR #327 prövar **två särskilt osäkra variabler** innan vi går vidare mot modellering: trädslagsfördelning och beståndsålder.

## Verkliga nationella källor och viktiga skillnader

**Naturvårdsverket [NMD2018 basskikt, produktbeskrivning version 2.3](https://geodata.naturvardsverket.se/nedladdning/marktacke/NMD2018/NMD_Produktbeskrivning_NMD2018Basskikt.pdf)**, s. 7 och bilaga 5, har 10m-klasser för bland annat:

| NMD2018-klasser, ursprunglig 10m-version v1.1 | Koder |
|---|---|
| Tallskog, på/utanför våtmark | 111, 121 |
| Granskog, på/utanför våtmark | 112, 122 |
| Barrblandskog | 113, 123 |
| Lövblandad barrskog | 114, 124 |
| Lövskog (trivial- och ädellöv samt blandningar) | 115–117, 125–127 |

Dessa anger **marktäckeklass utifrån trädens krontäckning**, inte artens procentandel av *grundyta* G eller beståndets individuella trädlista. NMD2018 definierar alltså inte Heurekas artvisa grundyteandelar. Det officiella [jämförelseunderlaget för NMD2018 och fältdata i norra Norrland](https://geodata.naturvardsverket.se/nedladdning/marktacke/NMD2018/Jamforelse_NMD_RT_20200908.pdf) visar dessutom att träslagsklassernas träffsäkerhet varierar; en NMD-granklass är inte automatiskt observerad granandel i ett lokalt bestånd.

**SLU [Skogskarta – officiell information](https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/)** anger att **2010 års** skogskarta har separat modellskattad trädslagsvolym och ålder på raster med 25m. Originalen har **EPSG:3021/25 m** och måste genomgå *full rasterreprojicering* till den faktiska analysgriden i EPSG:3006/25m. 2010 års trädsammansättning är **inte ett fältobserverat 2018 års bestånd**, och modellerad volymandel är inte samma sak som 2018 års krontäckning.

Som exakt källa till 2010-klasserna används också den **verkliga originalartefakten från PR #317, Actions #49233725641**: samma låsta 1 286 044 celler, modellerad 2010-ålder och 2010-volymproxy (tall/gran dominant om respektive volym ≥60 % av modellerad totalvolym, med originalets kvalitetsvillkor). Den verifierade marginalfördelningen arkiveras som:

    docs/data/heureka_source_2010_species_age_reference_327.json

Det är ett **litet originalkällhärlett referensregister**, inte syntetiska åldrar eller trädslag. Ny verklig samma-cell-beräkning **måste** återge hela 2010-ålders- och trädslagsfördelningen från #317 innan #327 får passera.

## Analysmetod: korrekt hantering av rasterkategorier

**Ingen kategorisk klasskod medelvärdesbildas.** NMD original 10m-värden görs om till fem separata **0/1-masker i källans EPSG:3006**, direkt på den native NMD-grid som redan används i #275. Varje **helt rastergrid** överförs sedan till den verifierade målgriden EPSG:3006/25m via area-average. De fem kontinuerliga fraktionerna ska tillsammans, pixel för pixel, återge den ursprungliga NMD-skogsmasken (med strikt tolerans).

För en 25m-cell tilldelas NMD-klass **endast om en artkategori täcker strikt mer än 50 % av hela cellens yta**. En cell med 50/50-fördelning eller en skogsmosaik utan dominerande kategori blir **ingen enkel majoritet**. Under **99 % känd yttäckning** blir NMD-klass **otillräcklig datatäckning**. Klasserna är uttömmande och ömsesidigt uteslutande.

Därefter läser PR #327 om de faktiska originalrastren: 2015-/SGD2-biomassa, HGV och DGV, 2010-ålder, 2010-PINEVOL, 2010-SPRUCEVOL, 2010-totalvolym, officiell grundyta omdrev2, SIS-tall och SIS-gran samt avverkningar och NMD2018. Alla grider reprojiceras eller omsamplas **innan** originalcellernas boolean-maskar byggs. Endast maskarna med samma verkliga koordinatsystem får korsas.

En skogscell klassas på tre **oberoende dimensioner**, aldrig via produkten av marginalsummor:

1. **NMD2018-skogstyp**: tall, gran, barrbland, lövblandad barr, löv, mosaik, otillräcklig datatäckning.
2. **SLU2010-modellerad åldersklass**: okänd, 0–39, 40–79, 80–119 eller 120 år och äldre. Kandidatmasken kräver redan giltig ålder, men samma källa jämförs ändå mot hela låsta originalpopulationen.
3. **SLU2010-modellerad trädslagsvolymproxy**: tall-dominant, gran-dominant, övrig/otydlig dominans, oklassificerbar.

Dessa strata summeras på **de verkliga 932 539 kandidatcellerna** och per de samma **17 geografiska 20km-blocken**. Tvetydiga kategorier räknas **aldrig** som observerad tall eller gran. Eventuell överensstämmelse mellan två tall-/granklasser är endast **överensstämmelse mellan olika modeller och mått**. Avvikelse är inte en uppmätt förändring från 2010 till 2018.

## Kvalitetsspärrar och vad som måste utvärderas efter verklig körning

- **Exakt 1 286 044** identiska låsta källceller, med ursprungliga G- och M3-marginaler; **exakt 932 539** kandidatceller enligt PR #326 och **927 942** i 2015-höjdens ≥7m-känslighet.
- 2010 års ålder och trädslagsgrupper på **hela originalpopulationen** måste återge PR #317:s verkliga källartefakt: de grupperade totalerna stänger till 1 286 044 vardera. Ingen ny 2018-åldersskattning härleds ur gamla värden.
- NMD-2018, modellerad SLU2010-ålder och volymproxy har tre separata partitioner som var och en ska summera exakt till **932 539**. Även det faktiska korsmatrisresultatet och blockresultaten måste sluta numeriskt.
- Ingen **Heureka-v4**, ingen fysisk m³sk/ha-års-tillväxt, ingen omräkning till ton TS, ingen extrapolerad stamantalssiffra N. G + DGV är en tillåten strukturell registerkombination, men det gör inte aktuella 25m-pixlar till kompletta bestånd.
- En **faktisk reproducerbar realdatakörning i Actions** måste lyckas. NMD2018 och Skogskarta2010 får inte ersättas med påhittade rasterceller om offentlig källserver är otillgänglig.
- Endast små aggregerade JSON-resultat exporteras som Actions-artefakt och publiceras permanent på main **efter merge**, med säker retry mot samtidiga GitHub-pushar. Inga stora GIS-filer dupliceras.

### Beslutsgrind efter PR #327

Rapportera hur stora de *verkliga* NMD2018-tall-, gran-, bland- och lövgrupperna är på de 932 539 skogscellerna, samt hur stor del av dessa som har en **tydlig 2010-trädslagsvolymproxy**. Pröva om en snävare stabil tall-/grangrupp kan användas som kontroll i en **eventuell senare Heureka-prototyp**, men låt osäkerhet i 2010-modeller, NMD-klasser, ståndortsvisande art och full produktversion följa med.

**Stoppregel:** För att skatta fysisk skogstillväxt återstår **tidsrelevant ålder**, **artvisa grundyteandelar och markfaktorer**, skötsel-/gallringshistorik samt oberoende validering mot fältdata. V2 och V3 ändras inte; ingen V4 görs i PR #327.
