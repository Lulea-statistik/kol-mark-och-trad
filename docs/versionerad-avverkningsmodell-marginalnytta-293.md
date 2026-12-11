# #293 – Versionerad modell för avverkning i historisk biomassabakåträkning

## Syfte
Användaren behöver **total historisk biomassa inklusive verkliga
registrerade avverkningar**, inte enbart kurvor för aldrig avverkade
celler. En huvudfråga är när fortsatt modellförfining har för liten
marginalnytta för att motivera en ny version.

Faktiska källresultat kommer från #270 (registrerade Avvdatum-händelser
på EPSG:3006/25m-rutnätet), #271 (ursprungliga biomassasummor inom
avverkningsklasser) och #274 (historiska antagandescenarier för celler
utan registrerad avverkning mellan målår och ankare). De två
**biomassankarna är endast SLU2015 och SGD2**. Virkesvolym 2000/2005
är kontroll, inte ankare.

## Versioner, på samma population för varje ankar- och målår
- **V0 – referens.** Befintlig modell #274, endast celler utan
  registrerad senare avverkning. Detta är inte totalt skogsförråd.
- **V1 – kommunmedel.** Behåll V0 och lägg till de *verkliga
  registrerade avverkningscellerna*. Anta att deras biomassatäthet
  före avverkningen var densamma som den scenarioberäknade tätheten
  för bestånden utan senare registrerad avverkning inom hela kommunen.
  Detta är en proxy, inte observerat tidigare skogstillstånd.
- **V2 – geografisk differentiering.** Behåll samma verkliga
  avverkningsceller men anta att deras tidigare biomassanivå kan
  representeras av ej senare avverkade kontrollceller inom samma
  20 km-block. Ett block måste ha minst 1 000 kontrollceller;
  annars används V1:s kommunmedel som explicit reserv. Det
  antagna tidsförloppet kommer fortsatt från #274, inte från
  historisk virkesvolyms metodbrott.
- **V3 – inte godkänd.** En fysisk, cellvis modell med tidsrelevant
  beståndsstruktur, eventuella multipla avverkningar, trädslag,
  ålder och återväxt kräver historiska observationer eller
  separat oberoende validering. Den utvecklas inte enbart för
  att V1 och V2 skiljer sig.

## Beräkning och mått
V0/V1/V2 summeras som **illustrativa ton TS** genom källprodukternas
dokumenterade täthet och 25-meterscellarea 0,0625 ha. Datum och
avverkad senare area kommer från faktiska Avvdatum-register, inte
förmodade avverkningsår. Observera att avverkade bestånd kan ha
annorlunda storlek, ålder och biomassa än kontrollskog; V1/V2 är
därför inte kalibrerade eller verifierade totala biomassavärden.

För varje år och ankare redovisas:
- Avverkningspåverkan i antal celler och hektar.
- Modell V0, V1 och V2 i preliminära scenariomängder.
- Skillnaden V2–V1 som andel av hela scenariot och av
  enbart avverkningskomponenten.
- Antal avverkningsceller utan 1 000 lokala kontrollceller.

## Marginalnytta och stoppregel
**Två explicita arbetsgränser:** V2 ger liten *numerisk*
marginalförändring när den ändrar den summerade scenariosiffran
med mindre än 2 % och samtidigt ändrar den avverkningsrelaterade
delkomponenten med mindre än 5 %.

Dessa mått visar *stabilitet mot modellval*, inte minskning av
prognosfel eller större vetenskaplig validitet. Utan
oberoende kännedom om före-avverkningsbiomassa kan ingen av V1/V2
utses till korrekt modell genom dessa trösklar.
**Stoppbeslut:** pausa ytterligare förfining V3 om nya data
saknas. Om ett nytt oberoende före-avverkningsunderlag tillkommer
prövas då med geografisk blockvalidering om modellen förbättrar
förutsägelsen mätbart och konsekvent; enbart att den ändrar siffrorna
motiverar inte en ny fysisk version.

## Avgränsning
Det finns ingen oberoende verifierad tidigare biomassa på
verkligt avverkade celler. För SLU2015 saknas dessutom
biomassavärden på 127 004 av de strikta NMD2018-skogscellerna.
34 NMD2018-skogsceller tillhör odaterade eventpolygoner.
Tidsrelevant skogsmask 2003 är inte oberoende verifierad,
och enskilda ytor kan ha avverkats mer än en gång.
V1/V2 behandlar inte säkert efteravverkningsåterväxt eller flera
avverkningar. Rapportera inga V1/V2-kurvor som faktiska
kommunala totaler, fältmätt tillväxt eller uttagen mängd biomassa.

## Presentation
Nytt avsnitt högst upp på `docs/biomass-model-decision.html`
visar V0/V1/V2 som separata linjer för valt biomassankare och
låg/central/hög scenariotillväxt. Det finns också en tabell och
en dynamisk kommentar om marginalförändring. Den tidigare
avverkningsöversikten från #292 behålls separat.

Verifierande GitHub Actions skapar en JSON-rapport som artifact.
Inga stora rasterfiler läggs i Git; befintliga källdata används.
