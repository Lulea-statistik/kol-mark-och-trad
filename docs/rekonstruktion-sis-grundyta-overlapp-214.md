# PR #214 – Exakt samma-cellsöverlapp för SIS, grundyta och diameter

## Bekräftat efter mergad PR #213

SLU:s **verkliga** Riksskogstaxeringsprovytor visar att total grundyta, givet volym, medelhöjd och total DGV, är en stark prediktor för **Marklund-beräknad** biomassa över tre separata traktbaserade train/test-delningar och ett separat 2018-test:

| Test | Basmodell MAE | + total grundyta MAE | + trädslagsvis grundyta MAE | + båda MAE |
|---|---:|---:|---:|---:|
| Traktfrö 210 | 7,5604 | **3,5718** | 6,2228 | 3,5343 |
| Traktfrö 211 | 7,4432 | **3,3669** | 5,9559 | 3,3718 |
| Traktfrö 212 | 7,3280 | **3,3110** | 5,9126 | 3,3244 |
| 2018 utan tidigare delade trakter | 8,1481 | **3,7150** | 6,8418 | 3,7472 |

**MAE i ton TS/ha.** Målvariabeln kommer från Marklunds biomassafunktioner, inte oberoende uppvägd biomassa eller verifierad tillväxt. Total grundyta är i den öppna provytefilen summan av fem artgrundytor och innehåller ingen ny råinformation; summan kan vara bättre lämpad som sammansatt regressionsfeature i trädbaserade modeller.

## Vad vi fortfarande inte vet om GIS-populationen

I biomassapiloten över Luleå finns **183 407 verkliga skogsceller** i 25m EPSG:3006 där 2015 års trädslag/biomassa och 2018 års biomassa matchar. I separata verkliga källkontroller har vi fått:

- SIS tall **132 527**, SIS gran **132 777**, **båda samtidigt 132 527** celler.
- Total grundyta omdrev 2 **173 902** celler, båda DGV-raster kompletta; **samtliga tre strukturvariabler 173 902** celler.

**Dessa två delmängder kan inte förenas genom att bara jämföra totalsiffror eller multiplicera procenttal!** De kan ha helt olika geografisk NoData-struktur och skogsstatus, även om de är beräknade på samma huvudpopulation. Vilken **gemensam exakt fem-produktmask** som återstår är ännu inte mätt.

## Den nya oberoende cellvisa kontrollen

Vi utökar `scripts/pilot_same_cells_2015_species_biomass_189.py` med `--sis-basal-dgv-joint`. Den **samma** realdatakörningen använder redan källa:

- 25m analys-CRS **EPSG:3006**, kontrollerade originalraster-CRS och full `WarpedVRT`-omsampling/reprojicering till det gemensamma gridet.
- NMD2018 skogklassificering på originalupplösning före kartning till 25m.
- 183 407 ursprungliga källceller efter skog-, biomassa-, trädslags-, NoData- och avverkningsmask.
- **Samma pixel och samma blockfönster** för giltig SIS tall **och** SIS gran, total grundyta omdrev 2, DGV 2015 och SGD2-DGV.

Vi räknar faktisk boolesk union/intersektion på cellnivå utan att anta oberoende täckning. Redovisningen delas efter fyra redan etablerade avverkningsklasser och kontrolleras mot de **verkliga** delaggregaten från #201 och #203 och den ursprungliga populationens 183 407 celler. Resultat sparas bara aggregerat som `docs/data/biomass_sis_basal_dgv_joint_214.json` och checkas in i PR-grenen **före merge**. Inga rasterpixlar, koordinater, trädrader eller historiska ton TS skapas.

## Vetenskapliga spärrar

- Denna population är ett **icke-representativt systematiskt urval** för Luleå, inte alla kommunens skogsceller.
- Grunden är **modellerade** rasterprodukter med nominellt olika år, inte uppmätt beståndstillväxt.
- Den officiella tjänstens m²/ha innebär **inte** att sifferekvivalensen med nedladdat äldre grundyte-ZIP har verifierats. Det är fortfarande en tydlig separat kontroll.
- SIS-filernas produktversion, tidsanknytning och fysiska skalning är ännu inte oberoende fastställda i samma rasterkedja.
- DGV är **grundytevägd medeldiameter**, inte Dq, och används inte här för att härleda stamantal.
- Provytestmodellens indata och GIS-rastrets trädslagsvolym/enheter/semantik och tidsankare är **inte likställda** genom att uppgifterna finns geografiskt på samma celler.
- Ingen träning eller beräkning av nya rasterbaserade biomassamodellvikter sker i PR #214, och ingen v2 eller 2003–2018-bakåträkning.

**Nästa prioritet:** Om gemensam datatäckning är acceptabel, granska provyte- kontra rastervariablernas skala och definition, särskilt total grundyta, trädslagsvolymer, höjd och DGV. En framtida prediktionsmodell måste testas med oberoende provytor med datum- och geografisk matchning; vi kan inte ensamma bedöma sanningshalt från Marklund-mot-Marklund-modelltest.
