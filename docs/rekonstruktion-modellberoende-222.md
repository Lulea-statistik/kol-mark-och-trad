# PR #222 – Modellberoende och jämförbarhet mellan skogliga biomassamodeller

## Syfte
Avgöra **vad som faktiskt stöds** när vi kombinerar regressionsresultaten på samma 25 m-rasterceller i Luleå (#218–221) med redan publicerade, verkliga provyteanalyser från Riksskogstaxeringen (#210–213). Undvika att starka samband mellan modellprodukter beskrivs som oberoende validering av fysisk biomassa.

## Officiellt verifierad metodfamilj
Skogsstyrelsens aktuella beskrivning, https://www.skogsstyrelsen.se/skogligagrunddata, anger att skogliga grunddata för bland annat **grundyta och biomassa** är statistiska skattningar som kombinerar Lantmäteriets laserskanning och SLU Riksskogstaxeringens fältdata. SLU beskriver också att skogliga grunddatas rasterprodukter producerats genom sambearbetning av samma typer av källunderlag: https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/omraden/skoglig-fjarranalys/skogliga-kartproduktion/skogliga-grunddata/ .

**Detta verifierar inte** att exakt samma provyte-ID, train/test-delning, koefficienter, matematiska biomassaekvation, laserskanningsår eller modellversion har använts för de specifika Luleålagren. Gemensam metodfamilj gör ett inbyggt produktberoende **plausibelt**, inte bevisat. Inget belägg finns ännu för att SGD2-biomassa skulle vara en enkel multiplikation av grundytan.

## Tre nivåer av modellinformation
| Underlag | Verkligt genomfört test | Målvariabel | Vad det styrker | Vad det inte styrker |
|---|---|---|---|---|
| PR #212, Riksskogstaxeringens provytor | 36 518 accepterade rader; traktvis grupptest med 6 519 testprovytor | `(DwStem+DwBranch)/1000` från **Marklundmodeller**, ton TS/ha ovan stubbskär | Modellens prediktion av en allometriskt härledd målvariabel | Oberoende fältinvägd biomassa eller geografisk överföring till Luleås 25 m-celler |
| PR #219, Luleåraster | 132 527 gemensamma EPSG:3006-celler, 5 km grupper | SLU 2015 respektive SGD2 2018 **modellprodukt** | Variabelkombinationer som återskapar var och en av produkterna | Historisk tillväxt eller verkligt oberoende biomassa |
| PR #221, Luleåraster | Samma 132 527 celler, 9 distinkta 20 km-block i 5 grupper | Samma modellprodukter | Viss robusthet för geografisk fördelning av pilotceller | Ny oberoende fältvalidering, tillräcklig kommunrepresentativitet eller metodoberoende |

De numeriska RMSE-värdena för provytor och raster har **olika referensmått, kontrollpopulationer, prediktorer och modellfamiljer**. De får därför inte rangordnas eller viktas ihop som om de vore samma kalibrering.

## Faktiska redan publicerade resultat (inget nytt experiment här)
**Riksskogstaxeringens traktgruppstest #212:** när total grundyta (summa av fem trädslagsgrundytor) lades till en basmodell med artspecifika volymer, höjd och diameter ändrades RMSE **14,6282 → 8,2753 ton TS/ha** för Marklund-beräknad biomassa. Med fem separata artspecifika grundytor blev RMSE **13,1164** i samma experiment. Det kan bero på algoritm, kovariation och parameterisering; enbart resultatet visar inte att total grundyta innehåller mer råinformation än sina fem summander. Modellerna använde gradientboosting och ska inte utan vidare jämföras mot linjär GIS-regression.

**Luleå, geografiskt balanserad 20 km-validering #221:** fullmodellens test-RMSE var **11,4334** för 2015 års modellerade biomassa respektive **8,2295** för SGD2 2018. SGD2 med endast omdrev2-totalgrundyta hade RMSE **8,4150**. Urvalet har bara **nio 20 km-block** i fem testfolds, varav tre testfolds består av ett enda block.

Dessa resultat är förenliga med att SGD2 och grundytan har ett starkt gemensamt informationsinnehåll. De säger **inte** hur många procent fel vår framtida skattning av verklig biomassa kommer att ha.

## Kvalitets- och beslutskrav före fysisk biomassamodell
1. Kontrollera de två aktuella SGD2-produkternas exakta produktions- och träningsdokumentation, inklusive referensprovyteöverlapp, versionsskillnader och modellfunktioner. Om sådan information inte kan erhållas måste oberoendet stå som *okänt*.
2. Verifiera fysisk skala och numerisk likvärdighet mellan äldre grundyte-ZIP och Skogsstyrelsens specificerade tjänsteprodukt i m²/ha (#177–178); en 401-blockerad tjänst är inte godkänd enhetsverifiering.
3. Säkerställ att modellernas ovanjordiska biomassa avser samma träddelar och enheter, och att laserskanningsdatum faktiskt gäller jämförda bestånd.
4. Tillför ett samdaterat åldersunderlag och gärna oberoende provytor med känd geografisk och statistisk representation. Provytedata från #210–213 har Marklund-beräknad målvariabel; eventuellt träningsdataöverlapp med GIS-kartorna är ännu inte utrett.
5. Utvärdera därefter en **fysisk** biomassamodell med tydlig skillnad mellan modellkalibrering och oberoende sluttest. Undvik att använda resultat om SGD2-återskapande som facit för historisk biomassa 2003–2018.

## Automatisk revisionsrapport
`scripts/build_biomass_provenance_evidence_222.py` verifierar och sammanställer **enbart de existerande verkliga aggregaten** från #212, #219 och #221 till `docs/data/biomass_provenance_evidence_222.json`. Skriptet laddar inte ner fler raster, skapar inga syntetiska vetenskapliga resultat, exporterar inga provyte-ID eller cellkoordinater och tränar inte någon ny regression. GitHub Actions stoppar vid avvikande populations-/metodflaggor, så att en trasig källfil inte omtolkas tyst till ett verifierat resultat.

**Statusgräns:** Den nya JSON-rapporten blir verifierad först när PR-körningen lyckas och filen checkas in före merge. Ingen modell-v2, fysisk kolförrådskorrigering eller tillväxtserie skapas.
