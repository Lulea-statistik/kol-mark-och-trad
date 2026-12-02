# PR #187 – Ankarsårens osäkerhet i bakåträknade biomassascenarier

## Verifierad startpunkt

PR #186 är mergad. GitHub-repot har versionsfilen `docs/data/backcast_model_versions.json` med **v1 från PR #185** och en första uppföljning för **PR #186: UNCHANGED_NUMERIC_MODEL, 0 ton TS**. Detta visar registreringsfunktionen, inte avtagande biologisk modellförbättring.

## Ny analys på Biomassatrend

Ett femte diagram redovisar **skillnaden för varje gemensamt år 2003–2015** mellan
- ett scenario bakåträknat från det befintliga modellerade 2015-ankaret, och
- samma scenarios antagna årliga nettotillväxt bakåträknad från det befintliga modellerade 2018-ankaret.

Definition:

`D(y) = B(2018) − (2018−y)×g − [B(2015) − (2015−y)×g]`

Förenklas algebraiskt till:

`D(y) = B(2018) − B(2015) − 3×g`

Här är `g` den **antagna** årliga nettobiomassaförändringen i ton torrsubstans för samma befintliga cellpopulation. **Skillnaden blir därför konstant över tiden om båda scenarierna använder samma konstanta g**. En horisontell kurva är alltså väntad och kan inte användas som bevis för modellens biologiska realism.

Diagrammet visar en separat linje per faktiskt registrerad **numeriskt förändrad modellversion** när fler finns. Inga gamla PR:er fabriceras som nya versioner och ingen kurva genereras ur 2010 som tvingande facit eller ankare.

För varje befintligt scenario och befintlig kohort visar texten särskilt skillnaden vid åren **2003, 2010 och 2015**. Endast år med båda icke-negativa giltiga scenariovärden ingår; år 2016–2018 saknar 2015-backcast och får inget differensvärde. Celler, hektar och årslängd behöver vara identiska för meningsfull jämförelse.

## Källberoende som måste vara synligt

De illustrativa scenariernas trädslagsvikter bygger **indirekt på 2010 års modellerade gran-/tallvolymskvot**. Trots att 2010 inte används som ett bindande ankare eller kalibreringsmål är v1:s trädslagsantagande **inte helt oberoende** av den osäkra äldre modellen. Denna skillnad måste anges öppet.

Vi skapar inga nya tillväxtparametrar i PR #187. Nästa vetenskapligt betydelsefulla modellförändring behöver en bättre underbyggd **2015-baserad gran-/tallandel** med verifierad representativitet, en daterad åldersmodell eller ett publicerat biologiskt tillväxtsamband. Först då kan en ny numerisk modellversion jämföras på samma faktiska geografiska cellpopulation.

## Verifiering

Realdatajobbet återberäknar de befintliga scenariokurvorna från publicerade, faktiska aggregerade källor och kräver att den gemensamma ankardifferensen är algebraiskt konstant inom avrundning i ton TS, att år 2003–2015 är gemensamma och att år 2016–2018 inte återanvänds i 2015-bakåträkningen. Frontend kontrolleras med `node --check` samt HTML-elementtester.

**Ingen ny biomassa 2003–2010, biologiskt verifierad tillväxt eller nya rasterpubliceringar görs i denna PR.** Resultatet beskriver en modellkänslighet, inte en observation av skogen.
