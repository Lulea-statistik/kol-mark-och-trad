# #248 – Beslutsstyrd biomassamodell: fast M1–M3-jämförelse, blocktest och stoppregler

## Varför ändra arbetssätt?
Projektet har genomfört omfattande förstudier #150–247, men användaren behöver kunna se **vad varje modellversion faktiskt ger för 2015, 2018 och 2025**, vilken version som bör väljas, när ytterligare komplexitet motiveras och när nyttan avtar.

### En avgörande namn- och metodskillnad

- **Historiskt arkiverad `v1` från #185** i `docs/data/backcast_model_versions.json` är **en illustrativ, biologiskt okalibrerad bakåträkning 2003–2018** med antagna årliga nettoökningar och ankare 2015/2018. Den varken innehåller eller predikterar 2025; det är fel att märka om v1 som en ny framåtmodell. Dess versionslogg har oförändrade numeriska kurvor genom PR #247; detta är **inte evidens för att modellen är träffsäker**.
- **Nya diagnostiska modellalternativ `M1–M3` från #248** definieras på **exakt samma 75 423 celler**, EPSG:3006/25 m, utan registrerad avverkning 2003–2025, med faktiskt giltiga modellerade biomassaankare i 2015, SGD2 respektive SGD3, daterat omdrev-3-vektorindex och giltig modellerad ålder. Förekomsten av giltig ålder är ett urvalsvillkor, inte ett bevis för korrekt ålder.

## Jämförelse – varifrån kommer X, Y, Z?

För **varje** M1/M2/M3 visas **exakt samma, låsta, källmodellerade observerade ankare** i ton TS/ha: SLU2015 **90,275940...**, SGD2 **97,975504...** och SGD3 **98,626464...** på det urval som godkändes i #247. Dessa är **modellproduktvärden, inte uppskattningar av den nya M1–M3-modellen**. Det är en särskild kolumn och inga nya kandidater får ändra dessa värden när de jämförs.

Skillnaden mellan M1–M3 är **en prediktion av SGD3-produkten vid 2025**. Varje kandidat har:
- samma historiska källankare 2015 och SGD2,
- predikterad 2025-biomassa på **geografiskt utelämnade testblock** (out-of-fold, ej in-sample),
- faktiskt SGD3-produktmedel på samma testceller,
- RMSE, MAE, bias och total modellberäknad ton TS på den gemensamma *pilotytan*.

Ingen prediktion från M1–M3 är än en biologisk fysisk rekonstruktion 2003–2025.

## Tre modeller – förregistrerade och jämförbara

| Alternativ | Funktion | Tillgänglig information | Status |
| --- | --- | --- | --- |
| **M1, nollmodell** | `pred_SGD3 = SGD2`; oförändrad biomassa från omdrev 2 till skanning 2025 | Modellerad SGD2-biomassa | Baslinje; avsiktligt ofysisk långsiktig tillväxt |
| **M2, SIS-modell** | Regulariserad linjär prediktionsmodell av SGD3 med SLU2015-biomassa, SGD2-biomassa, råa SIS tall och gran (ridge α = 10) | Äldre biomassaprodukter och SIS som måste verifieras vara tillgängliga och tidsrelevanta vid simulerat prognosdatum | Möjlig enklare *produktprediktionsmodell*; inte biologiskt validerad |
| **M3, ålders- och trädslagsmodell** | M2 + modellerad SLU-betaålder **2025** för tall/gran + 2015 års granandel | Inkluderar en **2025-variabel, alltså framtidsinformation från perspektivet 2018** | **Retrospektiv modellkontroll, spärrad** som 2018→2025-prognos |

Alla indata är samma exakta källraster och giltiga källceller som i #244–247. Ingen 2010-referens får läcka in i träningen. Ingen kalibrering mot det egna testblocket.

## Blind kontroll i rumsliga block
`scripts/audit_biomass_model_decision_248.py` lagrar endast 8 källkolumner temporärt för verkliga exakta 25m-celler; organiserar dem i de **sex hela geografiska 20km-block** som #247 redan verifierat. Varje block lämnas ut **i sin helhet** vid modellträning; M2 och M3 tränas om på de andra fem blocken och predikterar enbart i det utelämnade. M1 tränas aldrig, utan för vidare SGD2-biomassan.

Måtten viktas mot antalet **testceller** vid sammanslagning men rapporterar också per block för att undvika att ett stort block ensamt ger falskt generaliseringsstöd. Blocken är få och ligger inom samma Luleåpilot; detta är inte oberoende nationell validering. M3:s 2025-ålder ger dessutom tidsmässigt läckage och får inte väljas som verklig framtidsmodell även om dess RMSE är lägre.

## Beslutsregler beslutade före modellen tränas
- M2 väljs som diagnostisk framför M1 bara om den minskar geografiskt utelämnat RMSE med minst **5 %** och förbättrar RMSE i minst **fyra av sex** hela block.
- M3 redovisas med RMSE/MAE/bias men får **inte** väljas för retrospektivt simulerad 2018-prognos på grund av åldersvariabeln från 2025.
- Ett enkelt **50/50-medel av M1 och M2** väljs bara om det i *samma utelämnade block* ger minst **2 %** lägre RMSE än den bästa tillåtna enskilda modellen och vinner i minst fyra av sex block. Ett medel med M3 är spärrat (tidsläckage). Ett medelvärde av tre modeller får alltså **inte** automatiskt framstå som säkrare än en.
- Förslag om **M4/M5** tillåts endast om det finns **en dokumenterad ny prediktor som verkligen var tillgänglig vid simulerat prognosdatum**, rimlig biologisk mekanism och en **förregistrerad möjlig förbättring** (minst 5 % RMSE eller annan beslutad nyttotröskel) i blockvalidering. Mer komplexitet är ingen egen merit.
- Om senaste nya varianten endast förbättrar RMSE med under **2 %** och färre än fyra block förbättras, noteras **låg marginalnytta**; arbetet bör då styras till källjämförbarhet, oberoende provytor och observationsår hellre än nya modellvarianter.
- Numerisk stabilitet mellan versioner är **inte ett självständigt bevis för träffsäkerhet**. Inget modelval markeras som biologiskt verifierat utan stöd i oberoende fältdata och tids-/komponentharmonisering.

## Styrt arbetsbeslut efter #248
Beslutsloggen `docs/data/biomass_model_decision_248.json` måste innehålla källankare 2015/SGD2/SGD3, out-of-block M1/M2/M3-värden 2025, samtliga RMSE/MAE/bias, blockvisa utfall, beslut om M1/M2/50:50, varning för M3:s 2025-läckage, stoppvillkor, om M4 motiveras och en uttrycklig **nej-markering till fysisk tillväxtmodell**.

Webbsida: [Biomassamodeller – jämförelse och modellval](biomass-model-decision.html). Den visar alltid publicerade värden från den auditerade JSON-filen, eller ett meddelande om att den ännu inte är klar. Den hittar inte på resultat före lyckad verklig datakörning.

## Kritisk nästa prövning – annan fråga än den här
Framåträkning 2015/2018→2025 och bakåträkning mot 2003 i **biologisk biomassa** kräver tidsmässigt giltiga ingångsvariabler, observerad eller defensibelt validerad tillväxt/störningshistorik, harmoniserad biomassa-definition samt oberoende valideringsunderlag. En modell som bara lär sig reproducera SGD3:s algoritmiska raster kan inte på egen hand avgöra verklig skogsutveckling eller kolförråd.
