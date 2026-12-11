# #313 – Nivåskillnad mellan SLU2015 och SGD2 där båda biomassa­produkterna är positiva

## Utgångspunkt: verkliga resultat från mergad #312
Godkänd GitHub Actions-körning **48793504540** uppmätte samma 1 286 044 låsta skogsceller, EPSG:3006/25m, med total **+645 627 ton TS** skillnad i originalproduktvärden 2018 minus 2015. De är inte observerad biologisk tillväxt.

- **1 284 667 celler (80 291,6875 ha)** har positiv ursprunglig modellerad biomassa i **båda** produkterna. Deras signerade bidrag är **+642 174,58 ton TS**, i medeltal **+7,998 ton TS/ha**.
- 1 117 celler har SLU2015 noll och SGD2 positivt, **+4 830,97 ton TS**.
- 218 celler har SGD2 noll och SLU2015 positivt, **−1 378,59 ton TS**.
- 42 celler har båda modellerna noll.
- Nettot från olika modellnollor är **+3 452,38 ton TS (0,535 % av totalen)**. Båda positiva står för **99,465 % av den signerade nettoskillnaden**.

## Analys #313
Läs **exakt den verifierade JSON-artefakten från #312**, inte ett konstruerat eller annat cellurval. Härled separat för båda-positiva populationen medel från 2015/SGD2, rå medeldifferens, relativ differens och signerade ton TS, och kontrollera att de ursprungliga fyra disjunkta kategoriernas totalsummor återfås. Använd även de redan beräknade exakta **20 km-blocken** för att redovisa hur ofta båda-positiva celler har positivt respektive negativt källproduktsnetto, inklusive miniminivån 1 000 skogsceller per geografiskt block.

## Stoppregel
- Detta **identifierar storleken och geografisk spridning** av produktnivåskillnaden, inte varifrån den kommer.
- Allometri, barr-/lövdefinitioner, sensor- och träningsdata, samt faktisk tidpunkt för observation skiljer sig eller är otillräckligt harmoniserade (#308). Produktnivåskillnaden får **inte** beskrivas som uppmätt skoglig tillväxt, som en bias i SGD2 eller som grund för en korrigeringsfaktor.
- Varje 20km-block är fortfarande beroende av regionala modellmönster; flera miljoner celler ger inte oberoende provytor.
- V2 och V3 ändras inte; ingen V4 skapas.

## Beslut
Den starkaste kandidaten för ytterligare metodvalidering är **positiva värden i båda källorna**, inte nollklassificeringen. Nästa meningsfulla datatillskott är verifierad producentdokumentation för biomassaallometri/inkluderade delkomponenter, pixelvis observationstid och/eller oberoende bestånds- och fältbaserad biomassareferens.
