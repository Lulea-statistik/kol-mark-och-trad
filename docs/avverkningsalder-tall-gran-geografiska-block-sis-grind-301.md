# #301 – Robusthet för skillnaden i avverkningsålder tall/gran: samma år och 20 km-block

## Bakgrund och kontrollerat basresultat
PR #300 gav uppskattad avverkningsålder för registrerade Avvdatum-händelser 2015–2025: talldominerad skog 98,99 år på 34 991 celler, grandominerad 115,16 år på endast 529 celler, samt blandad/annan 93,74 år på 62 820 celler. Alla tillhör den åldersgiltiga kohorten om 98 398 celler från #299, byggd på modellerad ålder och modellerade trädslags-/totalvolymer från **2010**. 115 år är alltså inte observerad slutavverkningsålder och 529 granceller är mycket litet underlag.

## Ny jämförelse
1. Återskapa **samma originalgrid, ålderskällor och Avvdatum-urval som #299 och #300**. Bekräfta EPSG:3006/25m i analysgriddet och EPSG:3021/25m för de ursprungliga ålders-, totalvolym-, tallvolym- och granvolymrastren. Samtliga originalraster omprojiceras fullt ut till 25m EPSG:3006 innan cellvis samkörning.
2. Dela dessa celler efter **samma första registrerade avverkningsår** och **samma 20 km-block** i analysens koordinatsystem.
3. Först när **både tall- och grandominerad skog har minst 30 giltiga celler i samma år och block** redovisas differensen i uppskattad avverkningsålder som en beskrivande jämförelse. Alla små grupper redovisas men får inte räknas som robusta oberoende belägg. 30 celler är ett praktiskt täckningskrav, inte ett statistiskt kvalitetskriterium eller en provytebaserad oberoende observation.
4. Redovisa antalet matchade år×block-grupper och de faktiska jämförbara cellernas storlek. **Blandad/annan/okänd population behålls** och ingen filtrering får ändra ursprungspopulationen i #299.
5. Ingen biologisk slutsats om gran/tall utan oberoende provytedata, hänsyn till spatial autokorrelation, registreringstidpunkt, gallring vs föryngringsavverkning och metodgranskning av åldersprodukten.

## Viktig stoppgrind för ståndortsindex
De verkliga SIS-rastren för tall och gran finns som officiella Norrbottensarkiv och deras rubriker/CRS har granskats i #200, men **källår och fysiska enheter har inte oberoende verifierats**. Därför är det inte tillåtet att utan vidare ge 2015–2025 års avverkade bestånd en historisk ståndortsindexklass genom att läsa en senare, odaterad SIS-produkt.

PR #301 **beräknar därför inte en påstådd SIS-kontrollerad skillnad**. Det är ett explicit återstående datakrav, inte ett nollresultat eller ett uteblivet arbetssteg. Avrapportera de år×20km-block-matchade verkliga grupperna först. Om SIS-produkternas år, betydelse, geografiska giltighet och stabilitet för historisk användning verifieras kan en följande PR koppla SIS på samma celler med samma tidsslutna metod.

## Beslut
Ändra inte åldersparametrarna i V3 enbart på grund av skillnaden 115 mot 99 år. Om år×block-datastödet är svagt eller saknar tillräckligt med gemensamma grupper ska slutsatsen vara **insufficient overlapping spruce cells**, med V3:s tidigare 65/80/100 år som transparent känslighet. PR:en skapar inte V4 eller en observerad fysisk biomassamodell.
