# #245 – Separera registrerad avverkning och ålderstäckning vid tre biomassaankare

## Frågan
Efter #244 fanns **89 068** celler med samma skogliga källurval och giltig SGD3-biomassa + skanningsindex 2025, men bara **75 423** celler i det snävare urvalet med både giltiga SLU-betaåldrar och **ingen registrerad avverkning 2019–2025**. Minskningen med 13 645 celler har **två möjliga orsaker**, inte bara avverkning. Därför får skillnaden mellan #237:s och #239:s biomassamedel inte automatiskt kallas en avverkningseffekt.

## Faktisk prövning – exakt samma celler
I `scripts/audit_sgd3_harvest_age_strata_245.py` integreras ett extra statistikobjekt i **den redan verifierade faktiska #189-pilotens inläsning**. Den använder exakt samma `base`, `joint`, registrerade årsbitmasker och med samma 25m EPSG:3006-grid:
- Tre **arkiverade och verifierade källbiomassaprodukter** SLU2015, SGD2, SGD3. Ingen 2010-biomassa får kalibrera modellen.
- Verkligt omdrev-3-index för **2025**, med korrekt skillnad mellan daterat index och verifierad modellpixelobservation.
- Två åldersmodeller från SLU beta 2025, där giltighet kontrolleras för **båda**.
- Skogsstyrelsens registrerade avverkningar 2019–2025, utan att förväxla ingen registrering med bevisat intakt bestånd.

På de **89 068** faktiskt matchade 2025-cellerna görs exklusiv fyrdelning: (1) båda åldrar giltiga, ingen registrerad avverkning; (2) båda åldrar giltiga, registrerad avverkning; (3) saknade åldersdata, ingen registrerad avverkning; (4) saknade åldersdata, registrerad avverkning. Antalen måste summera exakt och grupp 1 måste reproducera #244:s **75 423** celler.

För varje delgrupp redovisas **identiskt cellparade** källvärden för 2015, SGD2 och SGD3, liksom tre modellproduktsdifferenser. I grupper där åldrar är giltiga finns ytterligare fördelning på (a) tallålder 2025, (b) granålder 2025, (c) trädslagsandel gran enligt 2015. Registrerade avverkningsår 2019–2025 redovisas också, **icke-exklusivt** (flera år kan finnas för samma cell).

## Viktig tolkning
- Denna fördelning håller åldersdatatäckning lika mellan händelsegrupperna, men kontrollerar **inte** för skillnader i åldersstruktur, ståndort, skogssammansättning eller metod-bias mellan generationerna.
- **Modellerad ålder 2025 är inte samma sak som validerad ålder 2015/2018**, och SLU beta-ålderns exakta produktmetod är alltjämt en separat källfråga (#240).
- Att den ursprungliga källan betecknar biomassa i ton TS/ha fastställer inte att samtliga tre produkter mäter samma biomassa-komponenter med samma bias.
- SGD3:s skanningsdatum är hämtat från **2,5 km-vektorindex**, inte från produktens rasterpixelband 8.
- 2025 års registrerade avverkning kan ligga före eller **efter** laserskanningen (12 augusti–25 september 2025) och klassas här i samma grupp; därför är denna gruppjämförelse **inte ett kausalt avverkningstest**, än mindre en årsvis tillväxtskattning. En senare analys bör jämföra exakta `Avvdatum` med respektive skanningsdag innan slutgiltig tolkning.
- 89 068 celler är ett spatialt systematiskt **piloturval**, inte sannolikhetsurval eller kommunens totala skogsareal.

## Arbetsflöde
`pilot-same-cell-species-biomass-189.yml` utökas med syntetiskt konserveringstest och reell källkörning från samma originalfiler och masker. Resultatet blir `docs/data/biomass_sgd3_harvest_age_strata_245.json` efter verifierad PR-körning; inget resultat skrivs med antagna celltal. Ingen fysisk biomassamodell v2.

## Därefter
Jämför (1) återstående skillnader inom identiska ålders- och trädslagsklasser; (2) kontrollera exakt tid mellan varje modellprodukts källa och laser-/avverkningsdatum; (3) pröva bias, spatial blockvalidering och blind framåtvalidering 2015/SGD2 → SGD3 separat från historisk bakåträkning.
