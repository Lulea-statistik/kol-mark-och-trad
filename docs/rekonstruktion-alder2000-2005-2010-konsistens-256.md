# #256 – Konsistens mellan SLU:s modellerade åldrar 2000, 2005 och 2010 på samma skogsceller

## Motiv: verklig varningssignal från #255
På de **61 721 celler** där ålder från 2010 är giltig visar jämförelsen med SLU-betaålder 2025 stora avvikelser från en aritmetisk +15-årsförskjutning:
- Tall: medelavvikelse −10,73 år, RMSE 42,11 år.
- Gran: medelavvikelse −11,05 år, RMSE 36,82 år.
- Åldersklass 140–199 år i 2010-produkten: genomsnittlig avvikelse −63,69 år (tall), −67,05 år (gran).
- Skillnaden kan bero på produktgeneration, uppmätt egenskap, avverkning och naturliga förändringar. **Ingen av modellerna är fältfacit.**

Detta motiverar en ny kontroll **inom den historiska produktfamiljen**, innan ålder används i en tillväxtmodell.

## Verklig analys och produkter
Åldersraster för år **2000**, **2005** och **2010** finns redan arkiverade i projektets GitHub Releases (se `forest-age-lulea-2000-2005-v1` och `forest-age-lulea-2010-v1`). Workflowen hämtar originalklippen med källproveniens och SHA256, kräver **EPSG:3021/25 m**, enbandsraster och giltig NoData och omprojicerar **hela faktiska rastergridet** till **EPSG:3006/25 m** med nearest neighbour.

`scripts/audit_age2000_2005_2010_consistency_256.py` tar samma fönster och exakta 75 423 celler som #248/#254/#255 och jämför, på enbart **verkligt överlappande giltiga ålderspixlar**:
- Antal giltiga åldrar 2000/2005/2010, parvis och alla tre.
- Produktdifferens 2005−2000−5 år, 2010−2005−5 år och 2010−2000−10 år.
- Avvikelsemedel, absolut avvikelse, RMSE, antal inom ±10 år, minskad ålder och geografiska 20 km-block.
- Åldersstratifiering efter den faktiskt giltiga 2010-modellens ålder. Varje diagram-/tabellgrupp behåller sitt **verkliga antal jämförbara celler**, inte påtvingade identiska urval över alla par.

Detta är produktkonsistens, inte beståndsvis uppmätt tillväxt. Det finns inga numeriska 2000/2005-resultat innan GitHub Actions gjort den verkliga analysen.

## Tydlig urvalsbegränsning
#248:s pilotmask inkluderar krav på 2025 års åldersprodukter och SGD3. Den är endast en **retrospektiv jämförelsepopulation**. Den styrande avverkningsmasken börjar **2003**: eventuella avverkningar/föryngringar **2000–2002 är inte uteslutna** och kan påverka skillnaderna. Därför är inte en inkonsistent åldersserie automatiskt ett modellfel.

## Stopp-/startbeslut
- Om även 2000–2005–2010 har stora, systematiska diskontinuiteter: stoppa enkel +t-framskrivning av ålder, utred semantik, skogshändelser, kNN-generationer och geografiska effekter.
- Om den äldre serien är förhållandevis konsistent men 2010–2025 avviker: prioritera **produkt- och metodbrottet**, ålderns definition och eventuell skannings-/källbias. Använd inte ett antaget numeriskt korrigeringspåslag.
- Oavsett utfall: ingen fysisk v2, M4 eller M5 får godkännas utan oberoende ålders-/tillväxtvalidering och biomassakomponentjämförbarhet.

**Implementering:** Originalmasken läses av `scripts/pilot_same_cells_2015_species_biomass_189.py`, den nya ackumulatorn testar 3 åldersraster och GitHub Actions ska publicera `docs/data/biomass_age2000_2005_2010_consistency_256.json` efter faktisk realkörning. Detta kan granskas i PR före merge.
