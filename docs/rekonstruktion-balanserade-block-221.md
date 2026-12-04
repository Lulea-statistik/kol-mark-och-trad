# PR #221 – Balanserad geografisk validering med hela 20-km-block

## Bakgrund och verifierat problem
PR #220:s källdatabaserade 20-km-test gav fem testgrupper med **40 811, 41 981, 45 058, 0, 4 677 celler**, trots totalt **132 527** matchade celler i **EPSG:3006, 25 m**. En fold hade alltså noll celler och femdelad korsvalidering kunde inte genomföras. 10-km-testet fungerade, men hade ojämna foldpopulationer. Det var en begränsning i den deterministiska hashfördelningen, inte bevis att själva biomassa- eller regressionsmodellen var omöjlig.

## Ändrad metod
Varje källverifierad rastercell tilldelas ett **20 000 × 20 000 m block i EPSG:3006** utifrån den verkliga projicerade mittpunkten. Inom ett block summeras endast antalet celler och korsprodukter för regressionen (X'X, X'y, y'y); cellvärden och geografiska koordinater för enskilda celler publiceras inte. Ursprungliga rasterverifieringar, NMD2018-skogmask, NoData-spärrar och full reprojicering mot målgriden från #214–220 bibehålls.

När alla block är räknade ordnas blocken fallande efter **antal matchade skogsceller**. Varje helt block läggs deterministiskt i den fold som för närvarande har minst antal celler. Inget block får delas mellan träning och test. Algoritmen använder **inte biomassautfallen** för tilldelningen. Tilldelningen från samtliga **132 527** celler används oförändrad även för delurvalet **131 723** celler utan registrerad avverkning 2011–2018.

## Redovisning och spärrar
För varje fold redovisas både antal celler och **antal hela geografiska block**. Detta är avgörande eftersom många rasterceller inom ett block inte är lika många oberoende provytor. Om underlaget innehåller färre än fem geografiska block, eller om fold saknar celler, avbryts inte källräkningen men resultatet markeras som ofullständigt. För varje modell utan giltig regression publiceras `INSUFFICIENT_FOLDS` eller `UNSTABLE_COLLINEARITY`, aldrig en konstruerad RMSE.

Samma **18 kandidatmodeller**, exakt samma population och samma två modellerade biomassautfall (SLU 2015 respektive SGD2 2018) jämförs som i #219–220. De tidigare 5- och 10-km-testerna ändras inte. GitHub Actions publicerar endast källbaserad, kontrollerad `docs/data/biomass_balanced_blocks_221.json` efter faktisk realdatakörning och commit på PR-grenen före merge.

## Viktiga metodgränser
- 20 km-blocken är hela, men **angränsande block är inte buffrade**: rumsligt beroende kan kvarstå även mellan träning och test.
- En balanserad fördelning av **celler** garanterar inte ett stort antal oberoende skogsbestånd eller provytor. Antalet distinkta block redovisas uttryckligen.
- Det är en explorativ **modellproduktjämförelse**, inte en oberoende fältvaliderad biomassa, kolförråd eller tillväxt.
- Grundytans originalråvärden har ännu inte slutverifierad fysisk likvärdighet med officiell m²/ha-tjänst, SIS saknar verifierad fysisk/tidsmässig anknytning och samdaterad beståndsålder saknas i denna population.
- Ingen färdig regressionsmodell, årsrekonstruktion 2003–2018 eller modell-v2 skapas.

## Beslutsregel
Granska verkligt antal block i varje fold och geografiskt testfel för fullmodell och enklare kandidatmodeller. En grön körning är inte ensam tillräcklig: slutsatsen om modellstabilitet bygger på de faktiska resultaten och på kvarstående proveniensbegränsningar. Om något resultat är `UNSTABLE_COLLINEARITY` får det inte döljas med ett rangordnat substitut. Innan fysisk modellutveckling bör vi dessutom verifiera externa fältkontroller samt datakällornas metod- och tidsoberoende.
