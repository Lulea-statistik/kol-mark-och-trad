# PR #184 – Vilka biologiska indata klarar kraven för bakåträkning 2003–2010?

## Verifierat efter PR #183

GitHub Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46849452282 lyckades, med 2 455 751 jämförbara celler i blindtestet. Den äldre biomassaprodukten från 2010 är nu uttryckligen **tillåten som historisk jämförelse och rimlighetskontroll**, men inte som facit, tvingande kalibreringsmål eller självständig bekräftelse på biologisk tillväxt.

## Befintliga bonitetsscenarier är redan publicerade

Projektet har sedan tidigare `scripts/bonitet_backcast_scenarios.py` samt `docs/data/gran_tall_balans_2005_2010.json`. Detta använder reala historiska modellberäknade biomassasummor och en spridning av **antagna** bonitetsnivåer, antagen realiserad andel av bonitet och antagna omräkningar från m³sk till ton torrsubstans. Därmed kan det pröva *scenarioalgebra*, men ännu inte beskrivas som en fysiologiskt kalibrerad modell för beståndens verkliga biomassatillväxt.

**Bonitet/produktionsförmåga är inte samma sak som realiserad årlig nettotillväxt i stående biomassa.** Gallring, slutavverkning, mortalitet, åldersberoende tillväxt och återskogning påverkar utvecklingen. En fast produktivitetsfaktor kan därför ge stora systematiska fel när man räknar flera år bakåt.

## Vad den nya verifieringen gör

`scripts/audit_biological_backcast_readiness_184.py` prövar verkliga redan publicerade indata och omräknar de existerande scenarierna från källan i ett separat GitHub Actions-jobb. Den:

1. Kräver att källrapporten deklarerar **25 m EPSG:3006** som gemensam analysgrid, samt att de härledda scenarierna fortfarande tydligt anger **illustrativ, inte fältkalibrerad** status.
2. Kontrollerar att alla tre antagna scenarier finns, att koefficienter är ändliga och positiva, och att varje scenario återger den dokumenterade bakåträkningsformeln för samma cell- och hektarunderlag.
3. Kontrollerar att trädslagsvikten uttryckligen bygger på 2010-produktens **modellerade gran-/tallvolymskvot**. Denna uppgift är då **historisk osäker kontext**, inte oberoende uppmätt trädslag eller facit.
4. Redovisar per befintlig kohort och scenario de tidigare beräknade värdena för 2010 från 2015 respektive 2018, **eventuellt negativa bakåträknade totalsummor**, skillnaden mellan de två scenarioankarna och skillnaden mot den äldre 2010-produktens summa. Den sistnämnda används *endast som kontextuell differens*.
5. Behåller explicita stoppflaggor för saknad daterad beståndsålder 2015/2018, ej verifierade SIS-måttenheter och tillväxtfunktioner, antagna TS/volymfaktorer, ej fullständig avverkningshistorik samt att ingen ny biomassarekonstruktion är produktionsklar.
6. Exporterar bara aggregerad QA i JSON. Originalgeodata och källraster publiceras inte. Ingen ny biomassa- eller kolförrådskarta skrivs.

## Det som inte är löst

- De faktiska indata beskriver olika produktgenerationer: skogskarta 2015, SGD2 omkring 2018 (lokala laserskanningsmetadata) och 2025 års åldersmodell. **2025 års ålder får inte automatisk räknas om till 2018 eller 2010.**
- Ståndortsindex för tall och gran måste verifieras både vad gäller fysisk betydelse, giltigt år och användbarhet i art- och åldersberoende tillväxtsamband.
- Ett botaniskt/metodologiskt rimligt trädslag för en cell behöver inte vara identiskt med produktens modellerade gran-/tallkvot. Den äldre 2010-produktens trädslag är uttryckligen osäkert.
- NMD2018:s skogsklass gäller 2018, inte utan vidare 2003/2010. Avsaknad av registrerad avverkning bevisar inte orörd skog.
- Enhetsdefinition, torrsubstanskomponenter (hela trädet ovan stubbskär) och samband mellan skogsvolym och torr biomassa kräver egen verifiering.
- Scenariovärden i ton TS är redan beräknade enligt tidigare *antaganden* och får **inte** betraktas som ny empirisk biomassa 2010.

## Föreslagen fortsättning

1. Hitta och kvalitetssäkra **tidsrelevant ålder kring 2015 och 2018**, eller ett fältbaserat ålders-/höjd-/ståndortsindexsamband där parametrar gäller i Luleå.
2. Koppla **2015 års trädslagsuppdelade volymer**, SGD2:s volym/höjd/diameter och SIS tall/gran på samma celler med daterad laserskanning, samt verklig avverkning.
3. Bygg en biologiskt definierad, avverkningsmedveten bakåträkning med explicita osäkerhetsintervall. Använd den äldre **2010-produkten som historiskt osäker referenspunkt**, inte som träningsmål.
4. Pröva först en begränsad valideringspopulation innan beräkningar för hela kommunen eller år 2003 publiceras.
