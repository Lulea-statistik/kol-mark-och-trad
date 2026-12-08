# #250 – Genomförbarhetsgrind för fysisk biomassarekonstruktion 2015–2025

## Beslut
**Ingen fysisk årsserie kan ännu försvaras med befintliga källprodukter.** PR #249 förhindrar sammanfogning av olika skogsurval. Detta steg återanvänder endast de publicerade, verkliga analysfilerna från #247, #248 och #249 på **75 423 25-metersceller (4 713,9375 ha)** i verifierat **EPSG:3006**. Det är ett piloturval, inte kommuntotal.

## Källvärden på identiska celler
- SLU2015: 90,27594036 ton TS/ha
- SGD2 (2018-produkt): 97,97550393 ton TS/ha
- SGD3 (2025-produkt): 98,62646413 ton TS/ha
- Parvisa differenser: SGD2–SLU2015 = +7,69956357; SGD3–SGD2 = +0,65096020 ton TS/ha.

Observera att produktnamnets år **inte bevisar samma biologiska observationstid per cell**.

## Vad åldersstratifieringen visar
Grupperna efter modellerad tallålder 2025 i #247 ger SGD3 minus SGD2 på +10,29 ton TS/ha för 20–39 år (2 927 celler), +3,07 för 40–59 år (23 565 celler), −0,76 för 60–79 år (23 559 celler), −1,44 för 80–99 år (13 040 celler), och −1,52 för 100–139 år (8 666 celler). Dessa resultat kan bero på kohortsammansättning, metodskillnader eller verklig förändring, och identifierar **inte** separat tillväxt.

## Maskinell kontroll
`scripts/audit_biomass_temporal_feasibility_250.py` verifierar att #247/#248/#249 använder exakt samma cellantal, cellstorlek, CRS, areal, sourceankare och åldersstrata, och att alla relevanta varningsflaggor kvarstår. Resultatet skrivs till `docs/data/biomass_temporal_feasibility_250.json`. Scriptet läser inte nya raster, omprojicerar inget, estimerar inga nya år och tränar ingen modell.

## Stopp- och återstartskrav
1. Fastställ **identiska biomassakomponenter** i SLU 2015, SGD2 och SGD3 (ton torrsubstans per hektar), annars bygg jämförbar komponentdefinition innan modelltest.
2. Verifiera tidsreferens i varje faktisk källa/pixel; SGD3:s 2,5-km skanningsindex är inte ett verifierat pixeldatum.
3. Säkerställ historiskt giltiga ålders-/SIS-data eller reproducerbar åldersrekonstruktion från före testperioden. **SLU betaålder 2025 får inte läcka in i 2018→2025-prognoser.**
4. Separera registrerade avverkningar före/efter relevant källtidpunkt, komplettera med felkällor och var uppmärksam på att utebliven registrerad avverkning inte betyder orörd skog.
5. Utvärdera mot oberoende fält- eller inventeringsdata och geografiskt utelämnade block; jämförelse mot SGD3 ensamt kan bara utvärdera återgivning av SGD3-produkten.

**Först när villkoren är verifierade kan nästa version av en fysisk 2015–2025-modell prövas.** M1 är tills vidare endast en godkänd *produktprediktionsreferens*, inte en validerad biologisk tillväxtmodell. Varken M4/M5 eller fysisk v2 antas här.
