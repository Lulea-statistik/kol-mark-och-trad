# PR #169 – Skilj nollvärden från positiv grundyta i den parade jämförelsen

## Verifierat utgångsläge

PR #168:s faktiska Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46647529239 godkändes med **88 942 parade giltiga celler** i sex geografiska provfönster inom projektets preliminära Luleåmask. Råvärdesmedianerna i respektive omdrev var 5,25 (omdrev 1) och ca 3,96 (omdrev 2). Medianen för **cellvis parad differens** var 0,0.

Detta motiverar kontroll av hur stor andel som består av nollvärden och vilka rasterceller som har positiv grundyta i båda omdreven. Rå differens noll är inte bevis för oförändrad biologisk grundyta.

## Utökad realdatakontroll

Det befintliga skriptet `scripts/pilot_basal_area_lulea_omdrev_pixels.py` klassificerar **endast celler med giltiga värden i båda omdreven** i fem ömsesidigt uteslutande grupper:

- Positiv grundyta i båda omdreven.
- Positiv enbart i omdrev 1; noll i omdrev 2.
- Noll i omdrev 1; positiv i omdrev 2.
- Noll i båda.
- Negativt råvärde i något omdrev, för separat granskning av skalning/metadata.

För cellerna med **positiva värden i båda omdreven** beräknas separat fördelning av omdrev 1, omdrev 2 och den parade råvärdesdifferensen. Redovisar antal och andel för varje övergångsgrupp och granskar att grupperna summerar till samma population som det ursprungliga antalet jämförbara celler.

### Kvalitets- och tolkningsbegränsningar

- Ett exakt raster-nollvärde är inte NoData. Det bevisar inte heller att cellen saknade skog. Observera att NoData exkluderas **innan** övergångsgrupperna bildas.
- Piloten använder faktisk rasteromgridning till **25 m EPSG:3006**, inte transformerade bounds som ersättning för rasterreprojicering.
- Två grundyteraster med okända lokala skanningsdatum eller versionsskillnader ger **inte** en observerad årlig beståndstillväxt, oavsett om båda värdena är positiva.
- 2015 års trädslagsvolym och SIS ingår ännu inte i grundytepiloten. NMD2018-skogsmasken och registrerade avverkningar behöver tillföras innan historiska förändringar tolkas ekologiskt.
- Urvalet av sex provfönster och den befintliga arbetsgeometrin är inte en representativ eller juridiskt fastställd kommunskattning.
- Grundytans **fysiska enhet** (bl.a. eventuell råvärdesfaktor) och **exakta skanningstidpunkter** måste fortfarande verifieras i Skogsstyrelsens ursprungsdokumentation.
- Ingen biomassa eller kolförråd för 2003/2010 beräknas.

## Beslutsunderlag efter körning

Om realjobbet lyckas kan vi kvantifiera hur mycket som ligger bakom den tidigare medianen 0,0 och om det finns systematiska råvärdesskillnader bland celler med positiv grundyta i båda perioderna. Resultaten ska därefter användas till att prioritera kontroll av lokala skanningsår, enheter och avverkningar, **inte** till direkt bakåträkning.
