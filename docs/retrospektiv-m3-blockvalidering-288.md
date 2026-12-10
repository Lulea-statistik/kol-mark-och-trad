# #288 – Retrospektiv M3-känslighet på exakt samma skogsceller

## Syfte
Beräkna **faktiska** utelämnade 20 km-blockfel för tre alternativa
prediktormodeller, separat för biomassankare SLU2015 och SGD2.
Det är intern prediktion av respektive biomassaprodukts modellvärden,
inte en uppskattning av biologisk tillväxt.

## Exakt målpopulation och raster
Bygger på samma verkliga låsta 1 286 044 skogsceller som #275/#287.
Alla raster, även originalålder 2010 (EPSG:3021), läses genom fullständig
WarpedVRT-reprojicering på EPSG:3006/25m. SIS tall/gran och strukturraster
kontrolleras med käll-CRS och NoData. Inga omräknade bounds används som
ersättning för rasterreprojicering. För varje ankare definieras en enda
komplett M3-cellpopulation; **M1, M2 och M3 passas och testas bara på
dessa exakt samma observationer** och geografiska block.

## Jämförda modeller
- M1: intercept + höjd
- M2: intercept + höjd + diameter
- M3: intercept + höjd + diameter + SLU ålder **2010** + rå-SIS tall och gran

Modellerna är vanliga linjära prediktionsdiagnoser av källproduktvärden.
Ålder 2010 är uttryckligen en *retrospektiv kontrollvariabel*, inte
verifierad ålder vid SLU2015 eller SGD2:s individuella skanningsdatum.
SIS-uppgifternas källår och fysiska enhet är inte oberoende verifierade.
Ingen 2025-ålder används. Inga historiska virkesvolymer används som
biomassaankare.

## Geografisk validering
Skriptet ackumulerar tillräcklig statistik per 20 km-block för identiska
celler och använder enbart övriga block för varje regression.
Det redovisar globalt block-holdout-RMSE, geografiska blockfel och
andelen större block där en mer komplex modell ger lägre RMSE.
För prediktionsscreening krävs >=2 % relativ RMSE-förbättring, minst
fem block med >=1 000 celler och förbättring i majoriteten av dessa.
Stoppregeln har ingen makt att godkänna fysisk tillväxt.

## Beslut
Även om M3 förbättrar modellprodukternas prediktion kan förbättringen
orsakas av källprodukternas metodberoende, 2010-årgångens tidsavstånd
eller dataläckage. Resultatet visar enbart om ytterligare källundersökning
är motiverad. En historisk tillväxtmodell kräver tidsmässigt
sammanpassade prediktorer, enhetsharmonisering och separat oberoende
fältbaserad validering innan årliga biomassavärden eller ton TS/ha
publiceras.
