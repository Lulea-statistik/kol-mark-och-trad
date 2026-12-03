# PR #204 – Korrigera DGV-definition och spärra felaktig stamantalsberäkning

## Resultat efter mergad PR #203

PR #203:s publicerade `docs/data/biomass_basal_dgv_same_cohort_203.json` visar på **183 407** gemensamma skogsceller:

| Produkt | Giltiga celler | Medel, källråvärde |
|---|---:|---:|
| Modellerad DGV 2015 | 183 407 | 16,4139 |
| Modellerad DGV SGD2 | 183 407 | 15,8904 |
| Skogsstyrelsens grundyta omdrev 2 | 173 902 | 19,9020 |

Trevägsöverlappning är **173 902 celler (94,817 % av urvalet)**. De är inte ett representativt kommunurval, och olika rasterprodukter är inte nödvändigtvis direkt jämförbara över år. SIS-pilot PR #201 är fortfarande öppen och saknar publicerad JSON på `main`.

## Viktig källverifierad skillnad – DGV är inte Dg/Dq

Vi har nu verifierat från **SLU Skogkarta** och **Skogsstyrelsens officiella information om skogliga grunddata** att rasterprodukten DGV avser **grundytevägd medeldiameter**, inte grundytemedelstammens diameter eller kvadratisk medeldiameter.

Källor:
- SLU Skogskarta: https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/
- Skogsstyrelsen, skogliga grunddata: https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogliga-grunddata/
- Skogsstyrelsen, Skogsskötselserien, Gallring s. 16: https://www.skogsstyrelsen.se/globalassets/mer-om-skog/skogsskotselserien/skogsskotsel-serien-7-gallring.pdf

Matematiskt, för en **individuell trädlista** med brösthöjdsdiameter `d_i`:

- **Grundytevägd medeldiameter Dgv**: `sum(d_i³) / sum(d_i²)`.
- **Grundytemedelstammens diameter Dq/Dg**: `sqrt(sum(d_i²) / N)`.
- För verklig grundyta **G i m²/ha** och verklig **Dq i meter**, antal stammar per hektar `N = 4 G / (π Dq²)`.

**Dgv är alltså inte Dq.** Att sätta GIS-rastrets `DGV_leaf.tif` eller `SGD2_DGV.tif` direkt i det sista uttrycket skulle ge ett systematiskt fel i härlett stamantal vid diameterspridning, även om källornas fysiska enheter verifieras. Saknad diameterfördelning och eventuell modellskillnad gör felet svårare att avgränsa.

### Syntetiskt kontrolltest – inte Luleåmätningar

`scripts/test_dgv_vs_dq_stem_count_204.py` testar [10, 30] cm och [20, 20] cm med två syntetiska stammar. För det spridda diameterparet gäller **Dgv större än Dq**, och en felaktig insättning av Dgv i stamantalsformeln underskattar stamantalet. För två stammar med samma diameter är Dgv och Dq lika. Kodtestet använder verklig matematisk definition men **syntetiska, pedagogiska** ingångsvärden; inga kommunvisa estimat eller avverkningsmängder publiceras.

### Konsekvenser för biomassafunktioner

Marklund (1988) och Petersson (1999) kräver individuella träd- och fraktionsvariabler eller en bevisligen lämplig beståndsapproximation. För en sådan behöver vi en validerad fördelning av individuella trädstammar, diameterklasser eller åtminstone oberoende provytedata för diametervariation och trädslag. **Grundyta + Dgv är inte tillräckligt för att härleda verkligt stamantal och därmed inte tillräckligt för historisk biomassa med individträdsfunktionerna.**

Grundytans officiellt beskrivna produktmått är m²/ha, men **det är ännu inte oberoende verifierat att det äldre lokalt nedladdade omdrev2-ZIP-rastrets siffervärden är identiska med den specifika dokumenterade tjänsteversionen**. Tidsanknytning, utjämning och bias vid arealomsampling är också kvarstående osäkerheter. Det dokumenterades i PR #177–178.

## Vad PR:n faktiskt ändrar

- Korrigerar vår publika metodtext på `docs/biomass-trend.html#basal-diameter-same-cohort` med **verifierad DGV-vs-Dq-definition**.
- Testar konsekvensen av fel diameterform i en **syntetisk matematisk kontroll** utan några påhittade skogsvärden.
- Lägger till automatisk kvalitetskontroll som säkerställer att DGV inte blir underlag för ogrundat stamantal.
- **Ändrar inga verkliga biomassavärden eller raster.** Ingen historisk v2, ingen avverkad mängd och ingen fysisk beräkning av nya stammar görs.

## Nästa steg mot biologisk biomassabakåträkning

Sök och dokumentera oberoende **stamantal och diameterfördelning** på lämpligt tidsankare, alternativt skapa/validera en **beståndsbaserad funktion** mot Riksskogstaxeringens provytor med tydlig skillnad mellan geografisk representativitet och cellvis prediktion. Därefter verifiera SIS samt beståndsålder och pröva trädslagsvisa biomassakomponenter före en verklig historisk v2.
