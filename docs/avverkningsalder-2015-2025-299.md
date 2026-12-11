# #299 – Preliminär genomsnittsålder vid registrerad avverkning 2015–2025

**Syfte:** Beräkna ett faktiskt numeriskt, arealviktat genomsnitt för registrerade avverkningsceller i Luleå 2015–2025, där samma källprodukt för ålder används före avverkningen. Avverkningsålder kan inte direkt mätas från biomassaprodukterna 2015 och SGD2/2018: de är **biomassa**, inte åldersraster.

## Beräkning
- Skogsstyrelsens riktiga `Avvdatum` för 2015–2018 (originalregistret #270) och 2019–2025 (originalregistret #239) sammanfogas på exakt samma EPSG:3006/25m-rutnät. Varje cell räknas vid sitt **första registrerade år 2015–2025**, aldrig två gånger.
- För varje cell tas **SLU:s ursprungliga åldersraster 2010**, verifierat på källgriddet EPSG:3021/25m och fullt omprojicerat till EPSG:3006/25m med nearest. Ålder vid avverkningsåret skattas som 2010-års modellålder + verkligt tidsavstånd till `Avvdatum`.
- Celler med registrerad avverkning 2010–2014 utesluts från åldersskattningen för att minimera risken att 2010 års ålder gäller ett tidigare uppmätt bestånd som redan ersatts. Originaltidslinjens odaterade polygoner utesluts; oregistrerade ingrepp kan ändå förekomma.
- Skogspopulationen är strikt skog i NMD2018-referensen (2018 års marktäcke, **inte** historisk skogsmask för varje avverkningsår). Enhet 25m/cell = 0,0625 ha och sammanvägningen är cell-/arealviktad på inkluderade celler.
- Redovisa per avverkningsår 2015–2025 och totalen: antal registrerade celler, antal åldersgiltiga celler, täckning och beräknad medelålder. Rapporten ger 10 års lägre/högre åldersantagande **som scenario**, inte konfidensintervall.

## Metodgränser
- 2010 års historiska åldersraster har dokumenterade avvikelser gentemot 2000 och 2005 års produkter (#297): för 7 428 celler som senare avverkades 2016–2018 var medelåldern 87,5 (2000), 72,1 (2005) och 85,0 år (2010), vilket inte följer en ren biologisk serie. Genom att använda **endast 2010 års produkt** undviks metodblandning i det beräknade genomsnittet, men källproduktens eventuella bias och återväxt/oregistrerade ingrepp försvinner inte.
- Avverkning 2019–2025 kommer från ett register som kan ha efterrapportering. Det finns inte här ett verifierat komplett 2026-register.
- Samtliga avverkningspolygoner kan innefatta gallringar och andra ingrepp, inte bara föryngringsavverkning; ett totalt avverkningsmedel är därför inte ett validerat **slutavverkningsåldersmedel**.
- 2025 års betaåldrar på celler som avverkats före år 2025 får inte användas retrospektivt som ålder på den tidigare skogen. 2015 och SGD2-källprodukterna beskriver biomassa på sina modellerade ytor, inte en fältverifierad ålder.
- Inga 2026-avverkningar läggs till utan tillförlitligt aktuellt underlag. Inga V4-modeller skapas på grundval av enbart skenbar stabilitet mellan åldersprodukter.

**Beslutsregel:** Rapportera ett preliminärt medelvärde, täckning och ett intervall som känslighetsanalys. Pröva avverkningsårsfördelning och eventuell ålderskälla för 2015/2018/2025 i separata valideringar, inte genom att jämställa biomassaprodukter med ålder.
