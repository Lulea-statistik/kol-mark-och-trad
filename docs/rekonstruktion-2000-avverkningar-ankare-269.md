# #269 – Återgå till historisk rekonstruktion: 2015/2018-ankare och Skogsstyrelsens avverkningar mot 2000

## Beslut
**SGD3/2025 är inte en förutsättning för huvudmålet.** Rekonstruktionen ska i första hand gå **bakåt** från två befintliga oberoende modellerade rasterankare – SLU 2015 och SGD2 2018 – mot år **2003** och, efter separat underlagskontroll, **2000**.

Kända avverkningspolygoner är en viktig **händelsekälla**, men en polygon och ett registrerat år är inte automatiskt uppmätt avverkad volym, restförråd eller biomassa före avverkning. En allometrisk biomassafunktion (Marklund/Petersson) omvandlar daterad trädstruktur till biomassa; den ger **inte i sig** tillväxtekvationen som behövs för att föra strukturen bakåt från 2015/2018 till 2000.

## Två tidsmässigt skilda frågor

**A. Ingen registrerad avverkning mellan målår och ankare:** befintligt ankare kan användas för en *villkorad* bakåträkning på samma skogscell om det finns en historiskt validerad ålders-/diameter-/höjd-/grundyta-/SIS-funktion för ändringen. Saknad registrering bevisar inte att händelser saknas. Gamla pilotens #235-index är enbart känslighet med uttryckligen antagen relativ tillväxt.

**B. Registrerad avverkning mellan målår och ankare:** den senare pixelns biomassa kan avse ny skog efter avverkningen; bakåträkning genom händelsen vore fel utan särskild modell för **beståndet före avverkning**. Polygonens händelseår gör att vi kan identifiera dessa celler, men inte skapa deras historiska biomassa ur det yngre beståndets struktur. Händelsen ska klassas **historiskt bestånd behöver extern föravverkningsreferens** i stället för att interpolera över kalhygget.

**C. Målår 2000–2002:** projektets verifierade `Avvdatum`-tidslinje börjar **2003**. Det ger en okänd period 2000–2002, även för en cell som saknar 2003–2018-avverkningar. En enkel extrapolering till 2000 kan beräknas som uttryckligen antagen känslighet men får inte redovisas som avverkningskontrollerad historisk biomassarekonstruktion.

## Faktiskt kända data och avgränsning

PR #194:s verkliga avverkningspilot på **183 407 gemensamma EPSG:3006/25m-rasterceller** visar vid målår 2003:
- SLU2015-ankare: **1 898** celler med registrerad mellanliggande avverkning, **181 509** utan sådan registrering.
- SGD2-ankare: **3 110** celler med registrerad mellanliggande avverkning, **180 297** utan sådan registrering.

Detta är en **systematisk pilotpopulation, inte hela Luleås skogsareal**; de två avverkningsfönstren har olika tidslängd. #235:s separat definierade **fasta** population utan registrerade 2003–2018-avverkningar har **180 126 celler**, **11 257,875 ha**, för vilka två helt separata modellproduktankares känslighetsindex redan beräknats från 2003 till ankaret. Detta är inte fältkalibrerad torrsubstans. Inga 2010-raster används som kalibreringsfacit.

#265 verifierade därefter **89 066,125 ha strikt NMD2018-skog på kommunens 25m-arbetsgrid**, men den större populationen är **inte automatiskt samma sak som den gamla 183 407-cellers piloten**, och inga pilotindex får räknas upp till kommunvärden utan ny exakt pixelanalys.

## Implementerad etapp #269
`scripts/build_historical_harvest_backcast_gate_269.py` läser **bara två redan publicerade, verifierade verkliga analysfiler**:

- `docs/data/biomass_annual_harvest_eligibility_194.json`
- `docs/data/biomass_cellwise_fixed_noharvest_backcast_235.json`

För **varje år 2000–2018**, med 2015 och 2018 som separata ankare, redovisas:

1. Antal piloceller som blockeras av en registrerad avverkning mellan respektive målår och ankare samt antal utan registrerad mellanliggande händelse **från och med 2003**. Varje år/ankare sluter exakt mot 183 407.
2. **2000–2002: `null`** för avverkningsmask, modellindex och historisk biomassa, eftersom källans period inte täcker dessa år. `null` betyder **okänt**, inte noll.
3. De verkligt redan publicerade **#235-indexen på en annan, låst population om 180 126 celler** för lågt/centralt/högt antaget relativt tillväxtscenario – **inte** omdöpta till ton TS/ha och **inte** blandade med årliga 183 407-cellers populationer.
4. Biomassa före avverkning och borttagen biomassa: **`null`**. Skogsstyrelsens avverkningsgeometrier är inte kvantifierade uttagsmätningar.
5. Kontroll av CRS **EPSG:3006/25m**, area/cell (625m²), årskontinuitet, ankare 100, monotont avverkningsinterval, exakt antal undantagna celler, och strikt krav på att 2010 och 2025 **inte** används.

Filen publiceras som `docs/data/biomass_historical_harvest_backcast_gate_269.json` efter faktisk **GitHub Actions-verifiering utan nya stora fjärrnedladdningar**. Detta är en utförd källbaserad besluts- och täckningsanalys, **inte** ännu en ny regressionsmodell eller fysisk 2000-skattning.

## Beställd nästa rasteroperation efter grön #269
Nu bör vi göra en **ny kommunomfattande originalrasterbaserad analys på det strikta 25m-gridet från #265** med läsbara historiska lager:

1. **Separata ankarspår 2015 och 2018** med giltiga värden på respektive cell; jämför inte produkternas råa fraktionsmässigt oklar biomassa i en låtsad enhet.
2. Lägg på **alla 2003–2018 års daterade avverkningspolygoner** som årsbitar på EPSG:3006-grid. Prioritera kända **före-/efter-avverkningsrelationer** och redovisa odaterade samt fleråriga överlapp separat.
3. Tilldela historiska celler till tre kohorter: **utan registrerad mellanliggande avverkning**, **med registrerad avverkning som kräver modell för äldre bestånd**, **okänd/dateringslucka**. Ingen cell får tyst antas oförändrad efter avverkning.
4. Testa för första kohorten en **dateringskontrollerad, kalibrerbar tillväxt-/strukturmodell** med SIS och ålder där de faktiskt finns, jämfört med en enkel nollmodell och #235:s känslighetsnivå. Använd inte 2025-ålder. **Marklund/Petersson** prövas bara mot faktisk relevant träd-/beståndsstruktur och korrekt systemgräns.
5. Åren **2000–2002** markeras särskilt tills ett verifierat avverknings-/marktäckeunderlag för dessa år har kontrollerats; registrering av senare avverkning är inte bevis om dessa år.

### Beslutsstyrning
Prioritera historisk bakåträkning och avverkningshantering. Ingen M4/M5 på 2025-produkter; inga nya tillväxtkoefficienter hittas på. Välj större modellkomplexitet först när blind/geografisk blockvalidering ger stabilt bättre resultat och källkomponenternas definition är kontrollerad. 2010 kan användas senare endast som **separat, metodkänslig blind referens**, inte facit eller träningsmål.
