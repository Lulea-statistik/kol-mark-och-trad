# #280 – Kvantifiera tidsbrott mellan historiska SLU-volymprodukter på exakt samma skogsceller

## Verifierade resultat från mergad #279
Analysen baseras på **1 286 044 låsta skogsceller** i Luleå, utan registrerad avverkning 2003–2018, med giltiga originala biomassankare SLU2015/SGD2. Av dessa har **1 161 208** samma celler modellerat `TOTALVOL` för **2000, 2005 och 2010**. Originala raster är **EPSG:3021/25m** och har helt omprojicerats till verkligt **EPSG:3006/25m-grid**. Skogsmasken är däremot från **NMD2018**; den visar inte säkert skogstäcke 2000.

På exakt samma tredubbelt giltiga celler:

| Volymprodukt | Summa råa produktvärden |
|---|---:|
| 2000 | 131 584 701,44 |
| 2005 | 129 532 267,07 |
| 2010 | 165 500 995,54 |

Källproduktens råsummor ändras **−1,56 %** 2000–2005 och **+27,77 %** 2005–2010. Samtidigt rapporterade #272 att de separata modellerade åldersprodukterna visade kraftiga inkonsekvenser mellan årgångarna. Det är en stark varningssignal för att härleda verklig beståndsutveckling genom enkel subtraktion mellan historiska SLU-produkter. En annan förklaring kan vara verklig avverkning/störning som inte fångats av registren; produkternas modellmetoder kan också skilja sig.

## Ny verklig kontroll i #280
`scripts/audit_historical_volume_block_break_280.py` beräknar från **de verifierade ursprungliga summeringarna per block från #279**, inte från konstruerade syntetiska volymdata:

1. Samma-cell-förändring i de **17 geografiska 20km-blocken**, uppdelat på 2000–2005, 2005–2010, 2000–2010.
2. Förändringsprocent och om det senare intervallet har större procentuell ökning än det tidigare på samma block. Inga årgångar tillåts byta cellpopulation mellan jämförelserna.
3. Robusthetsandel med minst **1 000 giltiga celler per block**; mindre block kvarstår redovisade men utesluts från geografiskt representativ robusthetsandel.
4. Totalsummor för stora block, samt särskild känslighetskontroll där **det största geografiska blocket** utesluts helt. Då ser vi om kommunmönstret främst drivs av en enda trakt.
5. Exakt numerisk avstämning av antal och volymsummor mot verkliga #279-uppgifter och arkiverade rasterkällors fullt omprojicerade grid.

Årskvoterna får även visas som **matematiskt årstaktade råproduktskvoter** (femte roten), med explicit varning att det **inte** är uppmätt skogstillväxt. Det finns ingen ny biologisk koefficient i #280.

## Beslut och stoppregel
Om brytet 2005–2010 är geografiskt utbrett får det inte döljas med ett enkelt kommunmedel eller förklaras som bonitet. Nästa vetenskapliga steg måste kontrollera **metod- och produktproveniens, historisk avverknings- och marktäckeshistorik och oberoende historiskt inventeringsunderlag** innan en konvertering till biomassa/kolförråd för 2000 genomförs.

Filen `docs/data/biomass_historic_volume_block_break_280.json` publiceras efter grön Action. Ingen ton TS-skattning, fysisk biomassamodell v2 eller observerad tillväxt skapas. Inga 2025-källor används och **2000–2002 års avverkningshistoria** är fortfarande inte verifierad.
