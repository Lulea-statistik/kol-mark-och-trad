# #286 – Stoppregel och numerisk datatäckning inför M3

## Utgångspunkt
Efter grön #285 behålls biomassankare SLU2015 och SGD2 (produktetikett
2018). M1 höjd används för 2015 och M2 höjd+diameter för SGD2
som **intern prediktion av biomassakartans egna värden**, inte som
verifierad tillväxtmodell.

## Redan befintliga källunderlag
- #272 innehåller åldersprodukter 2000, 2005 och 2010 på ett
  harmoniserat EPSG:3006/25m-rutnät. Ursprungligt åldersgrid är
  EPSG:3021/25m, reprojicerat som hela gridet. Åldrarna är
  modellprodukter och inte oberoende fältmätningar.
- #201 innehåller faktiskt SIS-pilotunderlag för **183 407 celler**,
  varav **132 527 gemensamt giltiga** för SIS. Detta urval är
  **inte** automatiskt samma som #275:s 1 286 044 låsta skogsceller.
- #223 visar att historiska tidsrelevanta predictor-uppsättningar
  och oberoende biomassavalidering ännu är otillräckliga.

## Vad PR #286 levererar
En källbaserad, maskinläsbar numerisk rapport om ålderstäckning
för sex ursprungliga ankare/avverkningsgrupper, SIS-pilotens täckning
och vilka kvalitetskrav som ännu inte är uppfyllda.
Kontrollen hindrar att separata gruppsummor används för att fabricera
antal gemensamma celler för M3.

## Beslut och nästa steg
**M3 får inte godkännas av dessa sammanställningar.**
För att testa M3 på riktigt behövs de **faktiska rastervärdena på exakt
samma 1 286 044 låsta celler**, med kontrollerade observationstider
och enheter, och en rumslig 20 km-blockvalidering för M1/M2/M3 på
samma giltiga rader. Ingen historisk virkesvolym från 2000/2005
ska bli biomassaankare. Biologisk tillväxt kräver separat oberoende
validering även efter ett förbättrat M3-RMSE.
