# Oberoende valideringsunderlag – källinventering 364

Inventerad 2026-12-18. Detta är en käll- och anskaffningsbedömning, inte en numerisk validering. Inga nya bestånds- eller provyteposter har hämtats. Besluten i #348 och #363 gäller fortsatt; #359 finns på main. V3, historiska scenarier, populationer och publicerade värden ändras inte.

## Prioriterade dataspår

| Källa | Potentiell användning | Tillgänglighet och viktig begränsning | Nästa steg |
|---|---|---|---|
| Luleå kommuns skogsbruksplaner | Daterade fältobservationer av ålder, volym, trädslag och beståndsegenskaper; lokalt jämförelseunderlag | Kommunens skogspolicy anger ca 7 000 ha produktiv kommunägd skogsmark 2025 och årlig uppdatering med framräkning och åtgärder. Planvärden är inte automatiskt observerade eller oberoende; kommunägd skog är inte representativ för all skog. | Fråga efter ursprungliga observationer och historik, inte bara aktuell planversion. |
| Skogsstyrelsens ÖSI (översiktlig skogsinventering) | Historisk beståndsålder, volym, trädslag, ståndortsindex före år 2000; kontroll av ålders- och utvecklingsantaganden | Produktbeskrivningen anger inventeringsperiod 1982–1993, cirka 90 % av privat skogsmark nationellt. Lokal täckning okänd. Punkterna representerar bestånd, inte mätprovytor. EPSG:3006 enligt metadata; verifiera den faktiska filen. Norrbottens nedladdningspost identifierad, filinnehåll ej verifierat. | Hämta Norrbotten, kontrollera Luleå (2580), verkliga år, enheter och täckning innan jämförelse. |
| Riksskogstaxeringen (SLU) | Daterade fältprovytor, ålder, volym och komponentbaserad biomassa. Möjlig blind validering | Offentliga tillfälliga ytor 2007–2025; särskild tillgång kan behövas för permanenta ytor och precisa positioner. Offentligt urval är inte underlag för kommunens totalskattning. Träningsöverlapp med respektive skogsprodukt måste klarläggas. #342 har redan granskat denna väg. | Begär, om tillåtet, leverantörsutförd spatial matchning och oberoendeflagga för varje produkt/år; uteslut inte automatiskt all fältinformation men håll beroende tester separata. |
| Silvaboreal / långsiktiga fältförsök | Tillväxt, ålders- och trädslagssamband, respons på gallring; mekanismkontroll | Register över cirka 4 000 försök, faktisk datatillgång och urval för Luleå ej klarlagda. Ätnarova i Gällivare har andra höjd- och klimatförhållanden. | Inventera jämförbara lokaler endast om de kan fylla en identifierad modellucka. |
| Krycklan, SLU | Extern kontroll av volymmodellering i boreala bestånd | Vetenskaplig studie med 357 provytor 2019; exakt datatillgång, jämförbarhet med Luleå och oberoende gentemot aktuella produkter ej verifierade. Volym är inte direkt uppmätt biomassa. | Sekundärt test av överförbarhet, inte lokal kalibrering. |
| Avverkningsanmälningar | Historisk avverkningsindikator som komplement till utförda avverkningar | Digitala anmälningar från 1998 enligt Skogsstyrelsen; anmälan är inte en utförd avverkning. Äldre lokal täckning ej verifierad. | Skilj planerat från faktiskt utfört, pröva endast kompletterande täckning. |

## Beställningsspecifikation för kommunalt underlag (utkast, inte skickat)

Fråga om en liten pilot från kommunens skogsförvaltning, med historiska planversioner kring 1995–2005, 2010, 2015, 2018 och 2025, där sådana finns.

- GeoPackage eller File Geodatabase med beståndsgeometrier, geografisk avgränsning, faktisk EPSG-kod, stabilt bestånds-ID och daterade geometriversioner.
- Ursprungligt inventeringsdatum, inventeringsmetod, källa och uppdelning mellan fältobservation, fjärranalys, modellskattning och framräkning.
- Ålder (definition), virkesförråd (enhet och om per hektar eller total), höjd, diameter, grundyta, stamantal, trädslagsandelar (enhet), SIS; faktisk provyte-/träddata om tillgänglig, inklusive urvalsdesign och osäkerhet.
- Utförda åtgärder med datum och typ, skilda från planerade; avverkning och gallring. Biomassakomponenter och använda ekvationer om sådana finns.
- Upplysning om användning av SLU/SGD-data eller andra modeller vid framtagning, så att oberoendet går att bedöma per observation och produkt.

Inga enskilda exakta provytepositioner eller åtkomstbegränsade bestånd publiceras utan tillstånd. Börja med datadictionary och pilot; använd behörighetsstyrt underlag vid behov. Kommunägd mark kan vara selekterad på skötsel, naturvärde, läge och ålder: redovisa täckning och strata, extrapolera inte utan stöd.

## Nästa etapp: ÖSI teknisk verifiering

1. Hämta officiell Norrbottenleverans; logga faktisk URL, licens, hämtdatum, filstorlek, SHA-256 och leveransversion. Arkivera stor offentlig råfil i GitHub Release om villkoren tillåter; inte i Git-historiken.
2. Verifiera faktiskt CRS i filen och kommungränsens CRS före urval. Transformera kommungränsen till käll-CRS och jämför spatialt urval med KommunKod 2580; hantera avvikelser explicit. Ingen geopandas. Vid kartvisning reprojiceras hela rastergridet till visnings-CRS, inte bara bounds.
3. Kontrollera fälten KommunKod, ArealHektar, Inventeringar, Alder, Alderdag, Standortsindex, VirkesforradHektar, Tall, Gran, Lov, Diameter, Huggningsklass och UpprattadDatum mot faktisk leverans. Fältnamn kan vara förändrade/trunkerade. Verifiera tidsdefinitioner och enheter, nollor, saknade värden, dubbletter och rimliga intervall.
4. Redovisa antal bestånd och areal där unikhet/enhet finns belagd; summerad beståndsareal är inte automatiskt unik geografisk areal. ÖSI-punkter är inte provytor eller polygoner; använd inte punkterna som exakt cellreferens. Sök historiska beståndskartor om arealöverlagring krävs.
5. Ingen automatisk framräkning till 2000: pröva tidsgap och avverkning/gallring med separat osäkerhet om täckningen motiverar det. Historisk stöddata är inte direkt fysisk biomassareferens.

## Beslutsregel och alternativkostnad

Använd grindarna G1–G5 i [protokoll #342](biomassa-oberoende-validering-protokoll-342.md): oberoende, biomassakomponenter/enheter, tid, spatialt stöd och urval. Ett underlag kan tillföra information trots att en grind inte uppfylls för oberoende fysisk validering: använd det då som historiskt stöd, mekanismtest eller känslighet, med tydlig märkning. Jämför alltid alternativet att inkludera med att avstå på samma utvärderingspopulation, och redovisa både risk för bias och bortfalls-/täckningskostnad. Ökad täckning är inte i sig bevis på förbättrad precision. Om inga oberoende referenser tillkommer, stannar modellbeslutet vid V3 enligt #363.

## Källor och verifieringsstatus

Officiell dokumentation/litteratur identifierad 2026-12-18; ingen ny numerisk källfil verifierad.

- [Luleå kommuns skogspolicy](https://www.lulea.se/boende--gator/natur-park-och-skog/skogspolicy-lulea-kommun.html)
- [Skogsstyrelsens ÖSI – produktbeskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/osi---oversiktlig-skogsinventering-punkter---produktbeskrivning.pdf)
- [ÖSI nedladdningskatalog](https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=Osi.xml)
- [SLU: National Forest Inventory sample plot data](https://www.slu.se/en/environment/statistics-and-environmental-data/environmental-data-catalogue/swedish-national-forest-inventory-sample-plot-data/)
- [SLU: kontakt Riksskogstaxeringen](https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/kontakta-oss/)
- [SLU: långsiktiga fältförsök](https://www.slu.se/om-slu/organisation/institutioner/skoglig-faltforskning/langsiktiga-faltforsok/)
- [SLU: Ätnarova försökspark](https://www.slu.se/om-slu/organisation/institutioner/skoglig-faltforskning/forsoksparker-och-stationer/atnarova-forsokspark/)
- [Axelsson m.fl., 2026, Krycklan](https://pub.epsilon.slu.se/39432/1/axelsson-c-et-al-20260213.pdf)
- [Skogsstyrelsens geodata](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogsstyrelsens-geodata/)

**Rekommendation:** ÖSI teknisk verifiering som separat etapp; kommunens originalobservationer parallellt om de kan erhållas. Ingen V4 på dessa källbeskrivningar ensamma.
