# #251 – Källgrind för biomassakomponenter, rasterversion och observationstid

## Slutsats
**Delvis känd komponentdefinition, men inte verifierad fysisk jämförbarhet för SLU2015–SGD2–SGD3.** Fortsätt inte med M4/M5 eller fysisk v2 innan luckorna har belagts.

## Återanvänd verifierad kunskap, inte fler preliminära regressioner

| Produkt | Känt | Ännu ej styrkt |
|---|---|---|
| SLU Skogskarta 2015 `Biomass_leaf.tif` | Dokumenterad biomassa ovan jord, stam/grenar/toppar, ton TS/ha; EPSG:3006, 12,5 m | Barr/löv i exakt produkt; biologisk observationstid i varje pixel; skillnader i modellkomponenter mot SGD2/3 |
| SGD2 original `SGD2_BIO.tif` | Originalheader: EPSG:3006, 10 m, ett band; produktbeskrivningen anger ton TS/ha och ved/grenar/toppar, exkl. rötter/stubbar; 2018 års skanningsindex | Barr/löv i exakt original; koppling mellan varje biomassa-pixel och laserskanningens index-/datumfält |
| SGD3 omdrev 3, arkiverad för Luleå | Officiella omdrev-3-indexrutor daterade 2025 i det granskade urvalet | Exakta biomassakomponenters jämförbarhet och verifierad pixel-till-skanningsdatum-koppling för arkivet |

**Källår och indexrutedatum är inte liktydiga med biologiskt observationsdatum per biomassacell.** Inga generella procentuella korrigeringar för barr/löv kan härledas ur detta material.

## Automatiserad kontroll
`scripts/audit_biomass_component_time_lineage_251.py` läser de verkliga rapporterna från #231, #243, #247, #249 och kontrollerar att deras dokumenterade begränsningar fortfarande gäller. Resultatet `docs/data/biomass_component_time_lineage_251.json` produceras genom GitHub Actions och publiceras som artifact. Det innehåller en tydlig treproduktsmatris, fem hårda stoppgrindar och tre avgränsade frågor till berörda dataproducenter.

## Beslut
Den godkända referensen M1 från #249 är **endast en 2025-produktprediktionsreferens**. Varken biologisk tillväxt eller en kommuntotal följer därav. Även #250:s fasta urval är ett systematiskt piloturval.

## Återstart för fysisk rekonstruktion
Kräv producentstyrkt identifiering av exakt rastervariant, identisk/omräkningsbar biomassa-komponentdefinition, verklig tidskoppling, historiskt giltiga åldersindata och oberoende fältvalidering. Om ett krav inte kan verifieras redovisas det som **okänt**, inte som negativt eller automatiskt godkänt.

## Relevanta tidigare källgranskningar
- `docs/biomassa-kallgranskning-komponenter-och-nollregler-2010-2018.md`
- `docs/rekonstruktion-original-sgd2-metadata-231.md`
- `docs/rekonstruktion-sgd3-skanningsdatum-243.md`
- `docs/rekonstruktion-biomassa-genomforbarhet-250.md`
