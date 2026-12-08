# #257 – Isolera 2005 års åldersprodukt på exakt samma skogsceller 2000–2005–2010

## Varför den här grinden behövs
PR #256 visar på verkligt parvisa produktavvikelser från en aritmetisk åldersökning:
- 2000–2005: **−14,91 år** i medelavvikelse; 59 302 parade giltiga celler.
- 2005–2010: **+11,28 år**; 61 721 parade giltiga celler.
- 2000–2010: **−3,70 år**; 59 224 parade giltiga celler.

**Dessa tre siffror kan inte direkt kombineras** eftersom de jämför olika cellurval. Det går därför inte att påstå att 2005 är orsaken utan en gemensam trevägskorsning.

## Faktiskt test på gemensamma celler
Använd exakt **59 224 trevägs-giltiga celler** från #256 och samma åldersraster i `scripts/pilot_same_cells_2015_species_biomass_189.py`. Ålder 2000/2005/2010 kommer från projektets verifierade originalklipp i EPSG:3021/25 m, omprojicerade som **hela rastergrid** till EPSG:3006/25 m.

Definiera en transparent aritmetisk mitttidpunkt:

`R_2005 = A_2005 - (A_2000 + A_2010) / 2`

Det är **inte** en faktisk förväntad biologisk ålder i varje cell, eftersom ingen av produkterna är fältobservationer och störningar kan ha inträffat. Det är ett produktkonsistenstest.

På exakt samma celler ska följande redovisas:
- Tre differenser `A2005−A2000−5`, `A2010−A2005−5` och `A2010−A2000−10`, alla på samma 59 224 celler.
- Mitttidsresidualens medelvärde, medelabsoluta avvikelse och RMSE samt hur många celler som får negativt residualvärde.
- Motsvarande åldersgrupper efter modellerad 2010-ålder och geografiska 20 km-block.
- Identitetskontroll: `R_2005 = ((A2005−A2000−5) − (A2010−A2005−5))/2`.
- Exakt mask- och blocksummering, originalfilernas käll-CRS och SHA256-kontroll i den befintliga GitHub Action-kedjan.

## Avgörande metodbegränsningar
- Ingen registrerad avverkning 2003–2025 **utesluter inte avverkningar 2000–2002**, gallring, föryngring eller andra beståndsförändringar.
- Piloturvalet från #248 är retrospektivt betingat av 2025 års åldersprodukter och SGD3.
- En låg eller hög 2005-mittpunktsresidual avgör **inte automatiskt vilken produkt som är fel**.
- Skilda åldersdefinitioner och modellgenerationer är fortsatt olösta; ingen korrigeringsfaktor fastställs.

## Leverans och modellbeslut
`scripts/audit_age2005_midpoint_257.py` integreras i den befintliga realkörningen #189 och kontrolleras med ett isolerat syntetiskt kodtest. Verkliga data publiceras efter grön Actions-körning i `docs/data/biomass_age2005_midpoint_diagnostic_257.json`, som också laddas upp som artifact.

**Beslut:** STOP för att använda 2005 eller 2010 års ålder som fältvaliderad, framräknad biologisk ålder. Nästa substantiella modellsteg kräver klarlagd åldersproduktsemantik, producentunderlag och en oberoende biologisk referens. Inga M4/M5 eller fysisk v2 godkänns i denna etapp.
