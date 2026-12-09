# #264 – Är den negativa nord–syd-skillnaden robust mellan geografiska block?

## Faktiskt resultat från #263
På exakt 75 423 celler enligt #248/#261:
- **54 377** kvarstår med strikt NMD2018-skog >=99%, känd yta >=99% och vardera vattenklass <=0,1%.
- **482** celler har identifierad NMD-vattenandel; 0–1km från havet har 186/18 116, varav 148 marina och 38 inlandsvatten.
- Minskningen till strikt urval beror **huvudsakligen på ett mycket strängare skogsandelskrav**, inte enbart vatten.
- Produktkontrasten SGD3−SGD2 för 0–1km blir **+5,982 ton TS/ha** efter strikt mask jämfört med +6,249 före masken.
- Bland **42** exakt jämförbara nord/syd-skogsstrata, med matchvikt 7 923 celler, är nord minus syd **−13,009 ton TS/ha** för SGD3−SGD2, men **−0,736 ton TS/ha** för SGD2−SLU2015.
- Jämförelsen har endast **två jämförbara östliga 20 km-band**, trots tre kustzoner. Det räcker inte för geografisk generalisering. Skillnaden är mellan modellprodukter, inte verifierad fysisk tillväxt.

## Konkret robusthetstest
`scripts/audit_north_south_block_robustness_264.py` tar endast **samma faktiska 263-ackumulator** med 25m-celler, exakt samma ursprungsraster, mask, geografisk latitud-/northingdelning vid EPSG:3006 nordkoordinat **7 300 000 m**, avståndszoner, biomassaklass, granandel och rå SI tall. Inga nya latitudgränser väljs efter utfallet.

Den beräknar:
1. Matched-standardiserad nord minus syd **per östligt 20km-band**, inklusive antal strata och matchvikt.
2. Matched-standardiserad nord minus syd **per havsavståndszon** (0–1, 1–3, 3–10 km).
3. **Lämna-ett-östligt-band-utanför**-diagnostik: ändras tecken och storlek när en av de två jämförbara regionerna tas bort?
4. Exakt reproduktion av #263: 42 strata, 7 923 matchvikt och båda produktdifferenserna, utan att förväxla rasterceller med oberoende fältprovytor.
5. Tydliga stoppflaggor om minst tre självständiga geografiska östband inte täcks; ingen artificiell p-värdes- eller konfidensintervallskattning baserad på 25m-rasterceller.

`scripts/pilot_same_cells_2015_species_biomass_189.py` kör klassens överlapp med full #263-landmask och omprojicerad NMD och marina GSHHG-avstånd genom flaggan `--north-south-block-264`. En grön verklig GitHub Action ska publicera `docs/data/biomass_north_south_block_robustness_264.json`.

## Viktig vetenskaplig tolkning
Stabilt negativ nord–syd-värde över två band vore ett intressant deskriptivt mönster, men **inte ett tillräckligt antal oberoende geografiska replikat för att avgöra inlandshypotesen**. Vid teckenbyte eller stor spridning mellan band bör slutsatsen vara särskilt försiktig. Inte heller ett robust produktmönster skiljer biologisk tillväxt från produkt-/täcknings-/skanningsbias.

**Efter #264:** utvidga målpopulationen till kommunens norra/inre skog, inklusive över 25km från havet, utan att villkora urvalet på 2025 års åldersprodukt. Kontrollera geografisk täckning och blockvis validering innan en fysisk biomassamodell kan övervägas.
