# Avverkningslagrets påverkan på publicerade biomassavärden (#372)

## Resultat
Avverkningslagret är **explicit i V0–V3 och i urvalsgrindarna, inte i den äldre femåriga volymbaserade kurvan som en separat korrektion**. Huvudkurvorna på startsidan (#275/#339) utesluter celler med registrerad avverkning 2003–2018 och odaterad flagga. Dessa är inte historiska kommuntotaler. Avverkningsmodellerna tar bara med en begränsad del av registrerad avverkningsyta.

| Målår (SGD2-ankare) | Hela kommunen, senare avverkning (ha) | Modell, senare avverkning (ha) | Andel i modell | V2-tillägg (ton TS, antaget) |
|---|---:|---:|---:|---:|
| 2003 | 13 679,88 | 734,5 | 5,37 % | 61 825 |
| 2005 | 12 135,94 | 680,5 | 5,61 % | 58 915 |
| 2010 | 7 246,69 | 524,44 | 7,24 % | 48 682 |
| 2015 | 2 435,94 | 511,75 | 21,01 % | 50 748 |
| 2017 | 840,88 | 441,81 | 52,54 % | 45 139 |

Den kommunomfattande unika daterade registrerade ytan 2003–2018 är 14 798,44 ha (#350). Jämförelsen för målår 2003 använder i stället **2004–2018** med odaterad flagga utesluten både i kommunrutan och i den strikta skogspopulationen. Det är 218 878 respektive 11 752 celler, samma EPSG:3006/25m-rutnät. Utanför modell: 206 126 celler/12 945,375 ha. Arealen visar täckningsproblemet, inte hur mycket tidigare skog eller bortförd biomassa som saknas. Ingen extrapolering av biomassaproxy till hela registrerade arealen.

## Faktisk presentationslinje
| Publicerad del | Presentationskod → underlag | Effekt |
|---|---|---|
| Startsida, låst index | home-summary.js → #275 | Avverkningsceller utesluts från fast urval. |
| Startsida, A0–A2 | home-age-sis.js → #339 | Samma fasta urval; #293 visas separat, får inte adderas. |
| Biomassatrend 2000–2018 | biomass-trend-history.js → modelled_biomass_series_2000_2018.json och age_adjusted_biomass_2000_2005.json | 2000/2005 volymbaserad omräkning, inte explicit avverkningsjusterad; senare källraster kan själva återspegla avverkning. |
| Modellbeslut, V0–V3 | biomass-harvest-versions-293.js → #274 + #271, händelseklass från #270 | V0 exkluderar senare registrerad avverkning; V1/V2/V3 lägger till antagen tidigare biomassa på dessa celler. |
| Avverkningssida #349 | #349 → #270 + #339:s inbäddade #293 | V0 och V2-tillägg på varierande målpopulation, inte fast A0–A2. |
| Historiskt beslut #363 | historical_model_decision_363.json | V3_80 och alternativa åldersmetoder, inte ny kommunskattning. |

Körning av verklig JS-kod för V0–V3 med minimal test-DOM och Chart-testdubbel: alla 87 ankarår/målår/tillväxtkombinationer överensstämmer med #349 för V0 och V2, inklusive själva tillägget. Central V3_80 överensstämmer med #363 inom avrundningsprecision (9.313225746154785e-10 ton TS maximal differens). Detta testar diagrammens datavärden, **inte** renderad livewebbplats. Ingen numerisk ändring. Kodkommentar om första framtida avverkning rättas: differensen mellan successivt mindre kumulativa masker avser den sista händelsen i det valda intervallet när en cell avverkats flera gånger. 812 celler har flera registrerade år i hela kommunen; påverkan inom modellpopulationen ej separat kvantifierad.

## Fortsättning
1. Testa faktisk arealöverlapp per NMD2018-klass och registrerad avverkningsårgång på full grid; särskilt temporärt ej skog, ungskog och bortfall. Gallring saknar här separat verifierad intensitet.
2. Jämför historisk volym/ålder/biomassaprodukt före och efter registrerat år, med observationstidsosäkerhet, matchat urval och separata upprepade händelser.
3. Bygg ut historiskt analysstöd på verifierade historiska maskscenarier S0–S2, utan att förväxla registrerad avverkning med permanent skogsförlust. Pröva alternativkostnad för inkluderade respektive exkluderade ytor; ingen mekanisk skala från 5,4 % till 100 %.
4. Redovisa återväxt och avverkad mängd som separata komponenter om oberoende källor stöder detta. Fram till dess avser V2/V3 endast den redovisade populationen, inga nya fysiska felmarginaler eller V4.

[Källaggregat för hela kommunen](data/avverkning_rutnatsanalys_2003_2018.json) · [#349](data/biomass_harvest_2003_2018_349.json) · [#363](data/historical_model_decision_363.json) · [#350](data/historical_forest_mask_gate_350.json) · [Resultat #372](data/published_harvest_audit_372.json).

Reproducera: `node scripts/audit_published_harvest_372.mjs --check`. 
