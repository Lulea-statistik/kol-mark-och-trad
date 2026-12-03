# PR #213 – Robusthetskontroll av total grundyta och trädslagsvisa grundytor

## Verifierat efter mergad PR #212

Det tidigare experimentet på **36 518 verkliga SLU-provytor** gav överraskande stora skillnader när total grundyta tillfördes en modell med trädslagsvolym, medelhöjd och total DGV:

| Modell | Traktvis MAE, ton TS/ha (6 519 testytor) | Separat 2018 MAE, ton TS/ha (1 916 testytor) |
|---|---:|---:|
| Basmodell | 7,5604 | 8,1481 |
| + Total grundyta | **3,5718** | **3,7150** |
| + Fem trädslagsvisa grundytor | 6,2228 | 6,8418 |
| + Total grundyta, ålder och SI | 3,5308 | 3,6784 |

Total grundyta gav **52,76 % lägre MAE** än basmodellen i den traktvisa valideringen och **54,41 % lägre MAE** i 2018-testet. Källan är faktiskt publicerad JSON från #212, inte en uppskattning.

**Den centrala metodfrågan:** Total grundyta är här en **exakt matematisk summa av fem artspecifika grundytevariabler**. Summan innehåller *ingen ny råinformation* jämfört med sina fem komponenter. Att en given gradientboostingmodell förutsäger Marklund-beräknad biomassa väsentligt bättre med summan kan därför bero på att sammansatt grundyta är en särskilt gynnsam regressionsvariabel för modellen (feature engineering), samt på dess regularisering och träduppdelningar. Det visar inte att SLU:s totalgrundyta generellt är överlägsen artuppdelningen.

## Ny verklig prövning

`scripts/pilot_nfi_total_basal_robustness_213.py` gör fyra strikt jämförbara modeller, samtliga på samma ursprungspopulation och samma held-out `TractID`:

1. Basmodell.
2. Bas + **total grundyta**, exakt `sum(BaPine, BaContorta, BaSpruce, BaBirch, BaOtherDec)`.
3. Bas + **fem trädslagsvisa grundytor**.
4. Bas + **samtliga fem grundytor och deras totala summa**.

Datadelningen upprepas med tre i förväg bestämda seed-värden **210, 211 och 212**, där varje körning har helt åtskilda traktgrupper. Ett **fjärde separat tidsstresstest** jämför hela 2018 mot övriga år med **alla 2018-trakter exkluderade ur träningen**. Exakt samma valideringsdefinition, modellparametrar och funktioner som i #210–212 används; kvalitetsmått: MAE, RMSE och R² mot `(DwStem+DwBranch)/1000` i **ton TS/ha**.

Nyckelfrågor:
- Är mervärdet av den **sammanlagda grundytan** robust över olika trakturval?
- Ger de fem artspecifika grundytorna **ytterligare förbättring när total grundyta redan finns**?
- Är skillnaderna förenliga med hur gradientboosting hanterar sammansatta icke-linjära regressorer, snarare än att summa innehåller mer information?

Resultatet publiceras enbart som små aggregerade mått i `docs/data/biomass_nfi_total_basal_robustness_213.json`; inga trakt-/provyte-ID, koordinater, observationer, punktprediktioner eller fitted-modellfiler lagras offentligt.

## Avgränsning

- Vi förutsäger **Marklund-beräknad provytebiomassa**, inte oberoende vägd fältbiomassa och inte dokumenterad biologisk tillväxt.
- SLU:s urval av tillfälliga Riksskogstaxeringsytor är ett **fjärranalysvalideringsurval**, inte en designviktad kommunskattning för Luleå.
- Det nedladdade omdrev2-rastrets grundytevärden har inte slutligt verifierats fysiskt mot den officiella tjänsteproduktens version; mycket olika modell-/skanningsår kan också påverka.
- Modellen appliceras inte på verkliga Luleå-rasterceller i denna PR. Ingen biomassav2 eller bakåträkning 2003–2018 skapas.
- Före ett nytt rastersteg måste korrekt analys-CRS och original-CRS verifieras (EPSG:3006 för nuvarande GIS-källor), tillsammans med samma verkliga 25m-celler, källornas NoData, fysiska enhet, artvolymernas överensstämmelse och total grundytas giltighet på samma celler.

**Beslutsregel:** Om mönstret står sig över oberoende trakturval är total grundyta en lovande *modellfeature* att pröva med GIS-källorna – men inte ett bevis för exakt historiskt skogligt förråd. Om variationen är stor krävs mer modelljämförelse innan någon slutmodell väljs.
