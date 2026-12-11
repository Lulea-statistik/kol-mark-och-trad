# #307 – Samma skogsceller 2015 och 2018: modellproduktskillnad, inte automatiskt tillväxt

## Varför en ny källjämförelse
Mergad PR #306 fann att tillväxtkorridorerna styr V3:s historiska modellvärden kraftigt (upp till 21,8 % / 27,0 %), medan antagen avverkningsålder 65–100 år har ett mycket litet genomslag på totalsumman. Samtidigt fanns cirka 12,1 % differens mellan historiska modellserier från skilda 2015-/2018-ankare. **Denna 12,1 % är inte en ändring på exakt samma pixlar** och får inte blandas ihop med skillnad mellan de två ursprungliga biomassakartorna på den gemensamma låsta populationen.

## Redan låst verklig cellpopulation (#275)
- **1 286 044 skogsceller**, exakt samma 25m EPSG:3006 grid i båda produktankarna, med gemensamt giltig modellbiomassa, skogmask och utan registrerad avverkning 2003–2018 eller odaterad polygon.
- Areal 80 377,75 ha.
- Ursprunglig modellprodukt 2015: 92,05982 i produktens biomassaenhet ton TS/ha.
- Ursprunglig modellprodukt SGD2 (nominellt 2018): 100,09223 på samma celler.
- Skillnad **+8,03241 ton TS/ha**, eller cirka **+8,73 %** av 2015-produktnivån.
- Detta är en *källproduktskillnad*. Skillnader i ingående biomassa (barr/löv), höjdfiltrering, sensor, modellmetod och faktiskt observationstillfälle är inte helt harmoniserade (#289, #233). Även om polygoner med registrerad avverkning saknas är detta inte verifierat lika med ingen verklig avverkning.

## Analys #307
1. Kontrollera #275 originalkällhärledda exakt lika pixelpopulation och summera 2015/SGD2 *på de samma cellerna* i samtliga 20 km-block.
2. Beräkna per block faktisk modellsumma, medelvärde, kvot och relativ differens, särskilt block med minst 1 000 celler.
3. Läs PR #306:s **separata historiska scenarioberäkningar** och jämför samma nominella målår 2003–2015. Etikettera denna 12,1 %-typ av differens som både produkt- och kohortberoende.
4. Subtrahera **inte** 8,7 procent från 12,1 procent och kalla återstoden en uppmätt geografisk sammansättningseffekt. De två konstruktionerna har olika nämnare och scenarieregler.
5. Ingen biologisk tillväxt per år beräknas ur källprodukten 2018 minus 2015, inga regressioner godkänns utan oberoende referens och observationstidskontroll.

## Stoppregel och nästa datakrav
Dessa data kan användas till att prioritera nästa validering:
- jämförelse av barr/löv-biomassans definition och höjdtrösklar mellan exakt de två produkterna;
- spatialt kopplad faktisk observationstid för SGD2 och 2015-källan;
- en oberoende provytebaserad eller beståndsvis tidskontroll på samma skogspopulation för att skilja metodförändring från fysisk biomassatillväxt.

**Ingen ny V4** och inga påstått kalibrerade historiska ton TS 2000–2018.
