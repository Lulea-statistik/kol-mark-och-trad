# Samma 25 m-celler: strukturjamforelse SLU Skogskarta 2015 och SGD2 omdrev 2

**Metodstatus 2026-12-01:** Verklig kallspecifik pilot implementerad; endast GitHub Actions godkanda analyser med resultaten fran det faktiska rasterunderlaget far publiceras som empiriska fynd. Ingen rekonstruerad alder, biomassa eller volym 2010/2003 har tagits fram.

## Fragestallning

Vilka skillnader i de **modellerade** variablerna medelhojd, medeldiameter och totalvolym syns i samma geografiska 25-metersceller mellan SLU Skogskarta 2015 och SGD2-rastren? Ar skillnadsmönstren annorlunda i klasser med registrerade avverkningar och i NMD2018:s tradbarande skog respektive temporart ej skog?

**Detta ar inte en studie av uppmatt biologisk tillvaxt**, eftersom produkterna bygger pa skilda skogliga modeller, dokumentation, bildtidpunkter och eventuellt olika variabeldefinitioner.

## Kontrollera kallsystemen forst

- Kallor 2015: `HGV_leaf.tif`, `DGV_leaf.tif`, `VolTot_leaf.tif` (12,5 m, EPSG:3006). Dessa headers verifierades i PR #152-153.
- SGD2: `SGD2_HGV.tif`, `SGD2_DGV.tif`, `SGD2_VOL.tif` (10 m, EPSG:3006). Kallheaders verifierades i PR #152-153.
- NMD2018 BD, ogeneraliserat basskikt v1.1: original 10 m EPSG:3006. **Klassificera koden pa originalrutnatet fore** area-average av indikatorer till faktiska 25 m EPSG:3006, enligt PR #151.
- Registrerade SKS avverkningar 2003–2018: verifierad `Avvdatum` med bitmask for ar, inklusive polygoner med okant datum. Ingen avverkning antas vara lika med noll biomassa.
- **Ingen** aldre biomassamodell fran 2010 lases.
- Aven verifikation av WKT1-med EPSG:3006 anvander befintlig granskad `matches_expected_crs`-funktion.

## Testdesign

En reproducerbar, systematisk geografisk provyta avgransas genom att ta var tredje 256-pixelblock i bade nord-sydlig och ost-vastlig riktning ur det gemensamma 25-metersrutnatet. **Detta ar ett diagnostiskt stickprov, inte en oviktad skattning av kommunens areal eller genomsnitt.**

Inom varje valt block raknas:

1. Skog 2018, temporart ej skog 2018, annan mark 2018, blandklass och NMD-delvis/okand.
2. Ingen registrerad avverkning 2011–2018, enbart 2011–2015, enbart 2016–2018, eller bada perioderna. Okant avverkningsdatum ar separat exklusion.
3. Medel, median, 10:e och 90:e percentil for **rattvisevis jamford modellskillnad pa identiska celler** 2015 mot SGD2 for HGV/DGV/VOL. Nodatas ska aldrig tolkas som noll.
4. Redovisning i kallspecifika **raa rasterenheter**; vi maste verifiera motsvarande fysiska skalning/definition innan man kan kalla skillnaden meter, centimeter eller m³sk/ha.
5. Ingen korrelation med 2025 ars alder och ingen bakatrakning till 2010/2003 i denna etapp.

### Restriktioner for tolkningen

- Modellerad strukturforandring 2015→SGD2 kan spegla andra laserskanningsdatum eller olika modellgenerationer. **Tolka inte signed difference som tillvaxt.**
- Att en cell saknar registrerad avverkning ar inte bevis for obruten skogsgeneration.
- NMD2018:s markklass ar inte automatisk markklass 2003 eller 2010.
- Stickprovet ar spatialt systematiskt, inte ett representativt riktningsoberoende sannolikhetsurval. Rapporterade rantal far inte direkt multipliceras till kommunens totalskattning.
- 2025 ars alder har **inte** anvants och alder kan inte direkt avlasas ur modellvariablerna HGV/DGV.
- Volym, biomassa, tall-/granfordelning och observationstidpunkter kan ha produktspecifika definitioner.

## Vad kommer darmed efter piloten?

Granska stickprovet, identifiera om strukturella modelldifferenser ar stabila inom skogsmark utan registrerad avverkning och verifiera om oberoende daterad bestandsalder finns. Om de inte ar stabila far vi inte kalibrera en bakatrakning ur dessa differenser. For registrerad avverkning efter 2010 behovs separat alder/volym fore avverkningshandelsen; annars ar den historiska volymen ej identifierbar.
