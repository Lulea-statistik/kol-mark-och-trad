# #261 – Faktiskt avstånd till havskust för skogens biomassaprodukter 2015–2025

## Hypotes från användaren
Skogens biomassautveckling kan ha en icke-linjär kust–inlandsgradient: lägre i inre och nordliga delar, bättre i vissa kustnära lägen, men eventuellt hämmad tillväxt i direkt vindutsatt havsnära skog. **Hypotesen prövas nu geografiskt**, men tills oberoende biomassaförändring finns måste resultaten heta *skillnader mellan modellerade biomassaprodukter*, inte biologisk tillväxt.

## Verklig marin kustlinje
#260 visade verklig geografisk heterogenitet bland de 75 423 cellerna men **beräknade inte havsavstånd**. Nu används **GSHHG 2.3.7, high-resolution land–ocean boundary L1**, en öppen global kustlinje publicerad 2017, enligt NOAA och University of Hawai'i. Den använder lat/lon WGS84 (**EPSG:4326**) och innehåller även öars strandlinjer. Inlandssjöar ligger i andra nivåer och ingår **inte** i närmaste havskust.

Källor: https://www.soest.hawaii.edu/wessel/gshhg/ och https://www.ngdc.noaa.gov/mgg/shorelines/shorelines.html .

Originalarkivet hämtas till GitHub Actions och bara det relevanta L1-skiktet extraheras, utan att arkivet committas. Workflowen kontrollerar geografiskt käll-CRS. Den klipper **originalgeometrins faktiska gränslinjer** till ett generöst geografiskt arbetsområde och reprojicerar **alla kustlinjevertex** från EPSG:4326 till **EPSG:3006**. Det tillkommer inga falska kustlinjer längs clip-områdets bbox. På analysgridet används exakt kortaste plangeometriska avstånd i meter från varje skogscells mittpunkt till verklig L1-kustlinje; inte avstånd till en sjö, godtycklig 20km-blockmittpunkt eller omprojicerad bbox.

**Viktiga begränsningar:** GSHHG är inte en svensk detaljkarterad/modern strandlinje; särskilt inom 1 km från kusten kan generalisering, landhöjning och små öar påverka resultaten. Alla resultatzoner är ett **icke-slumpmässigt piloturval**, inte Luleå kommuns totala skogsareal.

## Exakt kohort och faktisk jämförelse
Den befintliga fulla realdatakörningen `scripts/pilot_same_cells_2015_species_biomass_189.py` använder samma #248-mask på **75 423 25m-celler i verifierat EPSG:3006**. `scripts/audit_real_marine_distance_261.py` anropas direkt efter `Decision248.add` med **identiska** cellfönster, rastervärden och maskindata. Inga nya rasterurval görs.

Publicera per fördefinierad marin kustavståndszon:
- **0–1, 1–3, 3–10, 10–25 och minst 25 km** från havskust;
- Areal och antal celler samt faktiska medelavstånd;
- SLU2015, SGD2, SGD3 nivåer och parvisa skillnader i **ton TS/ha**;
- Trädslagsandel från 2015, råa SIS tall/gran och modellerade 2025-åldrar (endast retrospektiv beskrivning);
- Hur många av de geografiska **20km-blocken** som ingår; avståndszon med färre än 100 celler eller färre än 3 block med minst 100 celler markeras som **otillräcklig för geografisk inferens**.

Det finns **ingen** automatisk tolkning av högre SGD3–SGD2-skillnad som verklig biomassatillväxt. 2025 års ålder får aldrig bli en historiskt tillgänglig prediktor. SIS-variablernas fysik och tid är inte fullständigt certifierade och kan därför endast användas diagnostiskt.

## Kvalitet och beslutssteg
1. Kontrollera verklig nedladdning och CRS, ett isolerat syntetiskt beräknings-/masktest, exakt 75 423 skogsceller och att alla zoner summerar till 75 423.
2. Jämför cellviktade medel för SLU2015/SGD2/SGD3 mot exakt publicerade #247-ankare; fel innebär **STOP** och ingen resultatsfil.
3. Efter grön realkörning pröva om flera avståndszoner har tillräcklig geografisk täckning. Testa därefter beskrivande icke-linjär form med kontroll för ålder, trädslag, SIS, grundbiomassa, avverkning och 20km-block.
4. Nästa robusthetstest kan använda alternativ kustgeometri som är minst lika detaljerad och juridiskt tillåten. SMHI:s SVAR2016 har särskilda villkor knutna till Lantmäteriet och väljs **inte som automatisk nedladdning**.
5. Ingen fysisk biomassaversion v2 eller ny regressionsmodell M4/M5 godkänns av geografiska produktkontraster.

**Planerat realresultat:** `docs/data/biomass_real_marine_coast_distances_261.json`. Publiceras först när GitHub Action klarat alla verkliga underlagskontroller.
