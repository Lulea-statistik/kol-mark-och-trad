# #315 – NFI-provytornas käll-CRS, inventeringsdatum och överlapp

## Utgångspunkt
Mergad PR #314 och godkänd Actions-körning **48797843522** identifierade **241** preliminära provyterader inom Luleås arbetsgeometri under 2007–2025. I 2013–2017 års nominella 2015-fönster fanns 101 provytor med giltig `DwStem` + `DwBranch`, varav 100 positiva. För 2016–2020 kring SGD2/2018 fanns 70, varav 67 positiva. Perioderna överlappar 2016–2017 och ger inte oberoende observationer. Den källbaserade biomassan är **Marklundmodellerade** komponenter, inte uppvägd biomassa.

## Ny verklig prövning
`scripts/audit_nfi_crs_dates_identity_overlap_315.py` läser **den exakta originalarbetsboken** `swe_nfi_plotdata2.xlsx` från SLU. Första frågan är om ReadMe för `Easting` och `Northing` explicit säger `SWEREF99 TM`; först om **båda** koordinatfälten styrks benämns arbetsbokens käll-CRS verifierat EPSG:3006 (SWEREF99 TM). Tidigare #208 ReadMe-granskning visade att `Northing` beskriver meter/SWEREF99TM, vilket är en faktisk dokumentationsuppgift men inte automatiskt styrker båda koordinatfälten.

Därefter räknas för Luleås arbetsgeometri, vars käll-CRS är **EPSG:4326** och vars hela polygon omprojiceras till **EPSG:3006**, endast aggregerat:
- antal `Inventory_Date` som tidsmässigt stämmer respektive inte stämmer med `Year`;
- antal rader och giltiga respektive positiva `DwStem + DwBranch` i fönstren 2013–2017 och 2016–2020;
- antal **unika `TractID` + `PlotID`** i vardera fönstret och hur många identiteter som återkommer mellan fönstren;
- årsfönstrens överlapp 2016–2017 är explicit. En provyta observerad ett av dessa år ingår i båda urvalen oavsett om den aldrig återbesökts.

Alla antal under 10 undertrycks. **Inga koordinater, provyte-ID:n, enskilda mätvärden eller inventeringsdatum publiceras.** Detta är inte ett rasterprovyteexperiment och kan inte användas till att beräkna årsvis tillväxt eller en designbaserad kommunbiomassa.

## Metodgrind
Även om SWEREF99 TM dokumenteras för fälten garanterar det **inte** att punktkoordinater är exakta fältpositioner: SLU kan ha generaliserat eller förskjutit dem. Positionsnoggrannhet, träningsprovyteöverlapp med SLU2015 och SGD2, per-pixel-observationstid och eventuell metod för jämförelse mellan en 7m-provytcirkel och 25m-rasterpixel måste klarläggas innan oberoende validering. Ingen V4 eller korrigering av V2/V3 godkänns.

## Följande producentfrågor återstår
1. Avser publicerade `Easting`/`Northing` faktiska positionsnoggranna provytor eller anonymiserade och förskjutna lägen? Vilken tolerans bör användas vid rasterjämförelse?
2. Ingår arbetsbokens tillfälliga Riksskogstaxeringsprovytor i träningen för exakt `Biomass_leaf.tif` (2015) respektive `SGD2_BIO.tif` (omdrev 2)? Finns säker identifierare som möjliggör holdout utan röjanderisk?
3. Är `DwStem + DwBranch` samma allometriska referensdefinition som båda GIS-biomassaprodukterna, och hur ska provytans inventeringsdatum matchas mot satellit-/laserskanningsår?

**Beslutsstatus:** Källmetadata och datatäckning kontrolleras; fysisk eller oberoende biomassavalidering görs inte här.
