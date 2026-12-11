# #294 – Åldersstyrd uppskattning av biomassa före verkliga avverkningar

## Varför den nya versionen behövs
V1/V2 i #293 tillför verkliga registrerade avverkningsceller men skattar deras historiska biomassa utifrån bestånd som inte senare avverkats. Användaren vill nu använda **faktiska avverkningsår** och en preliminär slutavverkningsålder.

## Källkorrigering
SLU Skogskarta 2015 omfattar **inte** ett separat åldersraster enligt SLU:s produktsammanfattning; åldersprodukter finns för **2000, 2005 och 2010**. Ålder på ett bestånd efter avverkning ska aldrig föras bakåt som om det vore det avverkade beståndets ålder. Tidigare #272 verifierade historiska åldersraster (EPSG:3021/25m, full rasterreprojektion till EPSG:3006/25m) men visade stora fel när åldrar jämfördes naivt över femårsperioder: de är **modellerade produkter, inte observerade årliga beståndsåldrar**.

## Ålder vid slutavverkning
Antaganden: **65, 80 och 100 år**, med 80 år som central *känslighetsparameter* – inte uppmätt eller belagt genomsnitt i Luleå. Skogsvårdslagstiftningens lägsta föryngringsavverkningsålder för tall/gran i norra Sverige varierar med ståndortsindex: G/T28 = 65 år, G/T24 = 70, G/T20 = 80, G/T16 = 90, G/T12 = 100. Minimiålder är inte faktisk slutavverkningsålder och inkluderar inte nödvändigtvis gallring.

Källor: https://www.skogskunskap.se/skota-skog/slutavverka/slutavverkningens-grunder/nar-ska-jag-slutavverka/ samt https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/

## Explorativ V3
- Källan är befintliga #270/#271/#274 på **EPSG:3006/25m**, samma 2015/SGD2-ankare och verkliga `Avvdatum`-avverkningsmask. Kumulativa avverkningsceller differentieras mellan två intilliggande målår per 20 km-block så att varje cell kopplas till det **första registrerade senare avverkningsåret**, utan att avverkningsår hittas på.
- För just avverkningsåret används den senast inte avverkade *referensskogspopulationens* modellerade biomassanivå, lokalt per 20 km-block vid minst 1 000 kontrollceller (annars kommunmedel). Detta är endast proxy för det tidigare beståndet, aldrig dess faktiska biomassa.
- Återför sedan den hypotetiska biomassan från avverkningsåret `h` till målåret `y` med andelen `max(1,A-(h-y))/A`, där A är antagen ålder 65, 80 eller 100 vid avverkning. **Linjär biomassa-ålderform är uttryckligen en oprövad räkneparameter**, inte empiriskt skattad tillväxt eller verklig virkesvolym.
- Samma verkliga avverkningsår och källpopulation jämförs för tre åldersantaganden; ingen 2015-ålder eller historiskt observerad biomassa uppfinns.
- Rapporterar effekten på **hela preliminära scenariomängden** och på **avverkningskomponenten**. Mindre än 2 % total skillnad mäter bara marginal påverkan på kommunresultatet, inte modellens träffsäkerhet.
- Åldersprodukter och volym 2000, 2005, 2010 används i nästa steg som *faktisk historisk kontroll*, aldrig som extra biomassankare.

## Stopp och fortsatt arbete
Denna version V3 är **en ålderskänslighet**, inte en accepterad fysisk rekonstruktion; resultatet är fortfarande ofullständigt för NMD2018-skogmask, odaterade händelser och SLU2015-celler utan giltig biomassa. För att faktiskt beräkna beståndsålder vid avverkningsåret krävs att 2000/2005/2010 års åldersraster kopp­las till verklig avverkning **med historisk ålder före händelsen**. Matcha till samma celler och eventår; använd aldrig efter-avverkningsålder som ett mått på tidigare skog.
