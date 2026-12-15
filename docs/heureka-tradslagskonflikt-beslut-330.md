# PR #330 – Beslutsgrind: olika trädslagsmått ger olika granbild

## 1. Verifierat ingångsläge efter PR #329

PR #329 är mergad 2026-12-15. Den verkliga [GitHub Actions-körningen #49511505489](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49511505489) har godkänts. Jag har granskat dess **verkliga JSON-artefakt från originalrastren**, inte extrapolerat gamla provurval.

**Exakt population:** 932 539 kandidatceller à 625 m² (= 58 283,6875 ha), av den låsta ursprungspopulationen 1 286 044 skogsceller i **EPSG:3006/25m**. Originalen: SLU2010-modellerad ålder och artvolym från **EPSG:3021/25m**, SLU2015 art-/totalvolym från **EPSG:3006/12,5m**, NMD2018 från **EPSG:3006/10m** och Skogsstyrelsens omdrev2-G från **EPSG:3006/10m**. Alla analyser använder fullständig rasterreprojicering/omsampling till exakt samma EPSG:3006/25m-grid före pixeljoin. NMD-koder förvandlas till native 10m artmasker innan arealfördelning till 25m.

**Kontroll av SLU2015:** TallVol+GranVol+LovVol stämmer med VolTot inom den fördefinierade kontrolltoleransen max(1 råenhet, 5% av total) på **samtliga 932 539 celler**. Detta verifierar **intern produktkonsistens**, inte att den modellerade volymen är lika med fältmätt virkesvolym. Den villkorade HGV-gränsen ≥70 råenheter i SGD2 motsvarar ≥7m enligt myndighetens produktdefinition; källklippens fysiska skalning är inte självständigt pixelcertifierad.

## 2. Trädslagsdominans – olika definitionsmått

| Utfall på exakt 932 539 celler | Antal celler | Andel |
|---|---:|---:|
| SLU2015 talldominans, **minst 60% av modellerad totalvolym** | 366 069 | 39,3% |
| SLU2015 grandominans, samma gräns | 16 727 | 1,8% |
| SLU2015 lövdominans, samma gräns | 89 548 | 9,6% |
| SLU2015 blandad/ingen art når 60% | 460 195 | 49,3% |
| **NMD2018 granskog**, geografiskt klassad efter **krontäckning** | **169 918** | **18,2%** |

**Viktigt:** NMD2018:s artmässiga marktäckesklass kräver en annan definition (störst krontäckande klass), med här tillämpad **>50% av en 25m-cells yta**. SLU2015 kräver i stället **≥60% av modellerad volym**. De två nämnarna och trösklarna är inte likvärdiga, och resultaten får varken benämnas fältmätningsnoggrannhet eller faktisk granminskning.

### 2.1 Exakt sammask på de 169 918 NMD-grancellerna

| SLU2015 klass på samma celler | Antal | Andel av NMD-grancellerna |
|---|---:|---:|
| Gran ≥60% volym | 15 070 | 8,9% |
| Tall ≥60% volym | 37 672 | 22,2% |
| Löv ≥60% volym | 89 | 0,1% |
| Ingen art ≥60% | 117 087 | 68,9% |
| **Summa** | **169 918** | **100%** |

Motsvarande för NMD2018 tallklass: **248 715 av 366 196 celler (67,9%)** har SLU2015-volymklass tall ≥60%.

Även där NMD2018 och SLU2015 båda klassar en cell som tall/gran är **263 785 av 301 949 = 87,4%** överens om vilken art. Detta är en **selektiv nämnare**; 630 590 övriga celler ingår inte i just den samstämmighetsandelen. Överensstämmelse betyder inte fältvaliderad träffsäkerhet. När SLU2010 också krävs blir den eniga gruppen **168 029 av 183 676** trädsortsspecifikt tydligt klassade celler, huvudsakligen tall (**166 886 tall**, **1 143 gran**). Det är ingen grund för att behandla resterande skog som talldominerad.

### 2.2 Pröva om skillnader koncentreras i vissa åldrar eller geografier

Skriptet \`scripts/audit_heureka_species_conflict_decision_330.py\` gör en **riktig korsprövning av redan godkända exakta cellkombinationer**, inte nya GIS-klipp eller multiplikation av marginalsummor. Rapporten innehåller:

- NMD-granskog × SLU2015 gran/tall/blandad/löv **för varje SLU2010-modellerad åldersklass** 0–39, 40–79, 80–119 och 120+ (2010 års modellålder är **inte** fältålder 2018).
- Samma typer av cellantal **per var och en av de 17 ursprungliga 20 km-blocken** (inklusive de **två** block som har noll kandidater).
- Samstämmighet när båda eller alla tre modellerna tydligt klassar tall/gran; redovisar alltid den gemensamma nämnaren, inte bara procent.
- Vetenskapliga kvalitetsgrindar: alla originalmarginaler, korsmatriser, åldrar och 20km-uppdelningar måste numeriskt sluta till samma 932 539 celler.

**Detta mäter beskrivande källskillnader.** Den kan inte isolera om avvikelsen orsakas av olika tidsstöd, modellfel, skogsskötsel, röjning, gallring, NMD:s klassmetod eller en 60%-gräns. En annan modelltröskel får inte jämföras numeriskt utan att faktiskt läsa om SLU:s källraster.

## 3. Beslut om modellutveckling

**Stöd:**
- SLU2015:s kontinuerliga modellvolymer för tall, gran och löv är internt kompletta på kandidatcellerna. De är därför lämpliga att **undersöka som volymandelar i ett öppet märkt scenariourval**, inte som artvisa fältgrundytor.
- NMD2018 och SLU2015 skiljer sig särskilt i granskogsklasser, och strikt treproduktssamstämmighet lämnar för få tydligt granklassade celler (**1 143**) för att ensam representera Luleås granskog.
- Enbart majoritetsklass från NMD2018 eller en artificiellt hård 60%-klassning bör **inte** automatiskt avgöra ståndortsvisande art, skötselregim eller Heureka-artsammansättning.

**Kvarstår innan fysisk tillväxtmodell:**
- Artvis **grundyteandel** i rätt tidsperiod eller validerad metod för dess skattning från volym/diameter;
- tidsrelevant, stand-relevant **medelålder** med hantering av avverkning och gallring;
- ståndortsvisande art samt tillgängliga markfukt-, vegetation- och övriga platsfaktorer;
- oberoende fält- eller inventeringsdata för tillväxtvaliditet.

**Inget V4, ingen fysisk årstillväxt, ingen omräkning till ton TS. V2 och V3 är oförändrade.**

## 4. Reproducerbar publicering – utan extra stora GIS-filer

- \`scripts/audit_heureka_species_conflict_decision_330.py\`: rent deterministisk jämförelse av **faktiskt verifierade** små JSON från PR #327 och PR #329. Kräver originalåtgärdernas källstatus och korrekt CRS.
- \`.github/workflows/audit-heureka-species-conflict-decision-330.yml\`: hämtar på \`main\` tidigare permanent publicerad PR329-JSON, alternativt **den godkända** originalartefakten från [Actions #49511505489](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49511505489) om publiceringen ännu pågår. Testar både mask, ålder, tall/gran-sammask och **alla 17 geografiska block**; inga NMD/SLU-originalraster behöver laddas ner.
- \`scripts/publish_heureka_species_conflict_330.sh\`: publicerar enbart \`docs/data/heureka_species_conflict_decision_330.json\` efter godkänd körning och merge, utan stora raster, med säker non-fast-forward retry.

**Nästa beslutsgrind:** Baserat på resultaten och datatillgången avgör vi om en senare, separat etapp bör verifiera *tidsrelevant ålder och artvisa grundyteandelar* från verkliga register/skogsdata. Om detta inte går bör Heureka-arbetet stanna vid tydligt osäkerhetssatta scenarier, inte påstådd observerad fysisk biomassarekonstruktion.
