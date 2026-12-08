# #255 – Verklig jämförelse av modellerad beståndsålder 2010 och 2025 på exakt samma skogsceller

## Syfte
#254 gav verklig 2010-ålder på **61 721 av 75 423 celler** (81,83 %); övriga utgjorde 13 609 NoData och 93 nollor. Därmed är den **första prioriteten att undersöka konsistens och osäkerhet innan åldern används för biomassatillväxt**.

## Utförd analys genom den existerande realdata-workflowen
`scripts/audit_paired_age2010_2025_255.py` tar **samma fönster, rastergrid och exakt mask** som #248 och #254 från `scripts/pilot_same_cells_2015_species_biomass_189.py`. Ingående åldrar:
- SLU Skogskarta 2010 `AGE_XX_P_10.tif` – ursprunglig **EPSG:3021/25 m**, reprojecterad på riktigt till arbetsgrid **EPSG:3006/25 m** med nearest neighbour.
- SLU Skogsdatalabbets separata **2025-betaåldrar** tall och gran, från #238/#248. De är inte observationer 2015 eller 2018 och kan endast användas för en *retrospektiv diagnos*.

För varje cell med giltig 2010-ålder och båda 2025-åldrarna redovisas separat för tall/gran:
- Differensen **modellerad ålder 2025 − modellerad ålder 2010 − 15**, där +15 är ett **aritmetiskt jämförelsevärde**, inte en skattad eller verifierad biologisk beståndsbana.
- Genomsnittlig avvikelse, medelabsolut avvikelse, RMSE, antal inom ±10/±20 år samt celler där 2025-åldern är lägre än modellerad 2010-ålder.
- Skillnader uppdelade efter **2010-åldersklass** och geografiska **20 km-block**, med krav på exakt 61 721 giltiga par och summeringsslutning.

## Vetenskapliga begränsningar
De två produktgenerationerna kan ha **olika åldersdefinitioner och modellfel**. Tall- och granålder 2025 är trädslagsspecifika och är inte automatiskt identiska med en generell 2010 års beståndsålder. En stor avvikelse från +15 kan bero på metodskillnader, naturlig avgång, oupptäckt avverkning, gallring, föryngring och skillnad i mätegenskap. En liten avvikelse är **inte självständig fältvalidering**. Att avverkning saknas i registret är inte bevis för orörd skog.

#248-urvalets krav på giltiga 2025-åldrar används **enbart för att återge samma existerande retrospektiva kohort**; ingen framtidsinformation får användas för att konstruera en prospektiv 2018-modell.

## Implementering och publicering
- `scripts/audit_paired_age2010_2025_255.py`: modell- och maskskild ackumulator med isolerat syntetiskt test (syntetiskt endast för kodtest).
- `scripts/pilot_same_cells_2015_species_biomass_189.py`: anropar ackumulatorn på samma riktiga cellmask som #254.
- `.github/workflows/pilot-same-cell-species-biomass-189.yml`: befintlig realtidskedja körs; verklig JSON skrivs till `docs/data/biomass_paired_age2010_2025_diagnostic_255.json` och verifieras till 75 423/61 721 celler.
- Resultat verifieras både som Actions-artifact och incheckad källbaserad fil.

## Beslut
**Ingen fysisk v2, ingen åldersframskrivning eller M4/M5 godkänns i #255.** Följande modellbeslut tas först när verkliga åldersavvikelser i varje klass/block analyserats och komponent-/tidsfrågorna från #251 hanterats. Om åldersöverensstämmelsen är låg måste vi hellre byta eller kalibrera ålderskälla mot fältdata än att optimera regressionen mot SGD3.
