# #306 – Prioritera osäkerheter i historisk biomassa 2003–2018

## Fortsättning efter SIS-analysen #305

Den modellerade genomsnittliga åldern vid registrerad avverkning 2015–2025 är 95,7 år (#299), men #300–#305 visar att robusta gran-/tallskillnader inte kan beläggas med nuvarande SIS-täckning och få geografiska jämförelseblock. **Denna ålder används därför inte som en bakdaterad kalibreringsparameter för 2003–2018.** Ingen V4 skapas.

## Faktisk numerisk analys

Återanvänd de redan existerande, verkligt källankrade beräkningarna:
- #274: faktisk ursprunglig biomassa från SLU2015 respektive SGD2 2018, plus antagna låga/centrala/höga tillväxtkorridorer på registrerat avverkningsfria celler.
- #293: V0 (endast eventfria celler), V1 (stadens referensdensitet för avverkade celler), V2 (20 km-blockreferens med explicit fallback).
- #294: V3 på samma historiska Avvdatum-händelser med **antagen** avverkningsålder 65/80/100 år.

PR #306 beräknar för **samtliga 29 ankare×målår** (2015: 2003–2015 och 2018: 2003–2018) varje antagandekomponents relativa genomslag i ton TS-scenarierna, på en gemensam 25m EPSG:3006 analysdefinition och strikt NMD2018-skogmask om 1 425 058 celler:

1. Hur stor andel av V2 som bygger på imputerad biomassa för celler avverkade mellan målår och ankare? Denna andel är ett mått på antagandekänslighet, **inte** verifierad avverkad mängd.
2. Hur bred är låg/hög tillväxtkorridor i V3 80 års scenario?
3. Hur stor är skillnaden mellan V3 med avverkningsålder 65 och 100 år?
4. Hur mycket ändras totalen när V1:s kommunreferens ersätts med V2:s 20km-blockreferens och när ålderspåslaget i V3 80 används?
5. Hur mycket skiljer sig resultaten för **samma nominella målår** från källankare 2015 och 2018? **Ankarnas underliggande pixelpopulation och produktkomponenter är inte harmoniserade**, så denna differens är en varningssignal om icke-jämförbarhet, inte en uppmätt förändring eller sann prediktionsförlust.
6. Hur många källceller saknar observerad biomassa och hur många avverkningsceller har okända datum? Dessa bortfall får inte döljas eller imputeras utan källstöd.

Rapporten innehåller alla år samt fokusåren 2003, 2005, 2010, 2015 och 2018 och en separat prioriteringsöversikt per ankare.

## Stoppregler

- 2015 och 2018 har **separata ursprungliga källprodukter**, inte identiskt mätta celler. Beräkna aldrig differensen mellan källankarnas summor som biologisk tillväxt.
- Osäkerhetskorridorerna är uttryckliga modellantaganden, **inte** statistiska konfidensintervall eller fel från provytor.
- V0 utelämnar avverkade celler; V1/V2/V3 skattar dem utan verifierad historisk avverkad biomassa.
- Åren 2000–2002 saknar verifierad komplett avverkningshistorik. Inventera i stället eventuell bättre metadata/äldre Avvdatum innan årsserien förlängs.
- Ingen ny fysisk historisk biomassamodell V4 utan oberoende referens och provning av strukturella skillnader på samma celler. Ingen ändring av V3 utifrån den senare avverkningsåldern 95,7 år.

**Mål:** Bestäm vilken faktisk osäkerhetskälla som ger störst utslag innan ytterligare modeller eller webbdiagram byggs.
