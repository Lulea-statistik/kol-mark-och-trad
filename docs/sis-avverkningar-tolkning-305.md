# #305 – Beslutsstyrd slutsats från realdataanalysen SIS × avverkningsålder

## Verifierad källa
PR #304 mergad, GitHub Actions **48776574911**, resultat genererat från original-SIS för tall och gran på samma 98 398 åldersgiltiga avverkningsceller (#299–#301). Detta steg hämtar analysens **verkliga GitHub Actions-artifact**, inte konstruerade värden.

## Resultat
Både SIS-H100-tall och SIS-H100-gran prövades mot historisk talldominans, grandominans och övrig skog. Bland de **529 grandominerade cellerna** från 2010-volymraster var **297 celler (56,1 %) giltiga i SIS-gran**, medan 232 saknade giltigt värde eller låg utanför prövade H100-klasser; för SIS-tall var 293 giltiga och 236 saknade/utanför. Detta är inte slumpmässigt bortfall visat i underlaget.

Tre jämförelser nådde minst 30 tall- och grandominerade celler i samma avverkningsår, 20 km-block, SIS-karta och H100-klass:
| År | Block | SIS-karta | H100 (m) | Tallceller | Granceller | Gran–tall, uppskattad ålder (år) |
| --- | --- | --- | --- | ---: | ---: | ---: |
| 2019 | 41:364 | Tall | 20–24 | 71 | 70 | +3,44 |
| 2019 | 41:364 | Gran | 15–19 | 38 | 50 | +18,83 |
| 2019 | 41:364 | Gran | 20–24 | 50 | 40 | −2,69 |

Alla tre kommer från **ett och samma geografiska block 2019**; eftersom såväl tall- som gran-SIS är tilldelade samma ursprungspixlar överlappar grupperna delvis. Raderna är inte oberoende replikat och kan inte aggregeras till robust korrigerad gran–tall-effekt.

## Modellbeslut
Tidigare +11,7 år (#302) utan SIS visar ett deskriptivt mönster inom ett enda block. Efter SIS-indelning varierar differensen från **−2,69 till +18,83 år**, inklusive teckenbyte. Det stödjer inte ett entydigt trädslagsspecifikt ålderspåslag.

Behåll **95,7 år** som preliminärt medel för registrerade avverkningar 2015–2025 (inte fältmätt slutavverkningsålder). Behåll V3:s känslighetsantaganden 65/80/100 år. Inför ingen separat granparameter och ingen biomassamodell V4. För ytterligare biologisk kalibrering krävs flera oberoende geografiska block, säker art-/SIS-källa och gärna historiska fältprovytor. H100 är en ståndortsskattning, inte observerad tillväxt.

**Täckningsreservation:** Ett stort SIS-bortfall bland grandominerade celler behöver analyseras innan skillnader mellan H100-klasser kan tillskrivas biologisk variation. Metadata #303 verifierar H100-produktbeskrivningen men inte identitet och dateringshistorik för aktuella länsraster.
