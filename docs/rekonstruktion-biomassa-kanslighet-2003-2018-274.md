# #274 – Första numeriska bakåträkningen 2003–2018 på hela Luleås skogsgrid: känslighet, INTE validerad biomassa

## Vad vi har uppnått
Mergade #271 ger verkliga källproduktsummor från SLU2015 respektive SGD2 2018 på exakt de **1 425 058** strikt NMD2018-klassade skogscellerna, EPSG:3006/25m. Årsvisa Skogsstyrelsen-avverkningar (2003–2018) delas per målår och ankare upp i giltigt avverkningsscreenat produktbestånd, registrerat avverkat och odaterad polygon.

Mergade #273 visar att oberoende modellerade åldersprodukter 2000, 2005 och 2010 är tidsmässigt inkonsistenta på de stora gemensamma skogspopulationerna, varför deras differenser **inte** får användas för att lära en faktisk tillväxtparameter. Fältkalibrerad biomassatillväxt och harmonisering av biomassakomponenterna mellan 2015 och 2018 saknas.

## Faktisk leverans i #274
`scripts/build_full_city_historical_sensitivity_274.py` tillämpar för första gången **redan dokumenterade, explicit antagna relativa nettoförändringar från #235** på **verkliga kommunomfattande numeriska ankarsummor från #271**. Det är en numeriskt beräknad **känslighetsmodell**, inte en verifierad biologisk rekonstruktion.

För varje målår **2003–2015** från 2015-ankaret och **2003–2018** från 2018-ankaret:

- Använd endast antalet och de **faktiska råa ankarproduktvärdenas summa för just det målårets avverkningsscreenade kohort** från #271. Bestånd med registrerad mellanliggande avverkning och odaterad avverkningspolygon exkluderas från scenariot.
- Beräkna formeln `P_t = P_ankare / (1 + r)^(ankare - t)` där `P` är **rasterproduktens råa modellskala**, inte verifierade ton TS.
- Inom varje av #235:s scenarier `low`, `central`, `high` används **minsta och största redan antagna tillväxttakt för tall/gran** som två alternativa ändpunkter. Fullständiga, samtidiga trädslagandelar finns inte på den här exakta stora kohorten. Därför uppstår ett **känslighetsintervall**, inte en artviktad punktprognos. Intervallmitt är enkel aritmetisk mitt, **inte** en kalibrerad skattning.
- Bevara ankarsumman och index 100 vid varje ankarår; jämför inte 2015-/2018-produkternas råa nivåer som om de representerade samma oberoende uppmätta förråd. Tillåt inte negativa värden.
- Årsvisa målår har **olika underliggande avverkningsscreenade populationer**; en skillnad mellan två års totala scenariovärden är därför **inte ett rent biologiskt biomassaflöde för en fast skogspopulation**. En ren förändringsanalys kräver en separat låst cellkohort genom hela tidsperioden.

## Databaserade startnivåer
På målår 2003 (dvs. avverkningsscreenat intervall 2004–ankaret):
- **2015-ankare:** 1 294 522 giltiga, avverkningsscreenade skogsceller. Rå produktvärdessumma i ankaret **119 424 918,4167**. Genomsnitt i original produktmått ≈**92,254**.
- **2018-ankare:** 1 413 272 skogsceller, ankarsumma **138 305 119,0032**, produktmedel ≈**97,862**.

Dessa är **inte** uppmätta ton TS, trots att produkternas avsedda biomassavariabel kan uttryckas i ton TS/ha. Systemgränser och komponenter har inte tillräckligt verifierats för fysisk jämförbarhet.

## Stoppregler
- Modellen är **inte en fältkalibrerad M1-tillväxtfunktion**. Det är en konkret beräknad **M0+ numerisk känslighetsreferens** för kommande M1-prövning med tidssäker höjd/diameter/grundyta/SIS och oberoende valideringsdata.
- Historisk ålder får inte interpoleras efter differenserna i inkompatibla åldersprodukter; 2025-data ingår inte. Avverkade äldre bestånd förblir **okända**, ingen före-avverkningsbiomassa uppfinns.
- **2000–2002 får `null`** på grund av källlucka i registrerad avverkning. En eventuell extrapolation ska hållas åtskild.
- Ingen verklig nettoproduktion, biologisk tillväxt, kommuntotal år 2003 eller fysisk version 2 har verifierats. Ett känslighetsintervall från antaganden är **inte ett konfidensintervall**.

Körningen ska publicera `docs/data/biomass_full_city_historic_sensitivity_274.json` efter verklig QA med 29 års-/ankarkombinationer. Nästa tekniska PR bör validera **en låst kohort** och tidssäker trädstruktur innan vi tilldelar en fysisk tillväxtmodell.
