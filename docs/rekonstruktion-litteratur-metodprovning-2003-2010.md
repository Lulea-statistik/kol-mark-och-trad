# Litteraturbaserad metodprövning för rekonstruktion av skogsbiomassa 2003–2010

**Status 2026-12-01: metodgranskning och beslutsunderlag – ingen historisk biomassa beräknad.**

## Syfte

Välja och testa vetenskapligt förankrade metoder för att rekonstruera trädbiomassa ovan stubbskär i Luleå 2003/2010, utan att förutsätta att det äldre biomassarastret 2010 är korrekt. **Varken SLU Skogskarta 2015 eller SGD2 utgör facit för faktisk biologisk tillväxt.**

## Vetenskapliga utgångspunkter och lässtatus

| Källa | Dokumenterat metodvärde | Begränsning i detta projekt |
| --- | --- | --- |
| Fahlvik, Elfving & Wikström (2014), utvärdering av tillväxtmodeller i Heureka | Pröva etablerade tillväxtfunktioner och modellfel | Kräver bestånds- och/eller trädvariabler; modellen är inte direkt applicerbar på enbart HGV/DGV/VOL-raster |
| Aldea m.fl. (2023), *Evaluation of growth models for mixed forests used in Swedish and Finnish decision support systems*; https://pub.epsilon.slu.se/30357/1/aldea-j-et-al-20230308.pdf | Modellers prestanda varierar med blandning och tillämpningsområde | Förväxla inte blandade skogar och homogena bestånd |
| Grzeszkiewicz m.fl. (2025), *Evaluating the performance of mainstream Swedish growth models in uneven-aged forestry systems*; https://pub.epsilon.slu.se/36706/1/grzeszkiewicz-m-et-al-20250313.pdf | Valideringsbehov vid ojämnårig skog; Heureka är i grunden bestånds-/provyteorienterat | Extrapolering till cellnivå utan beståndsbeskrivning kan ge skenprecision |
| Marklund (1988), *Biomass functions for pine, spruce and birch in Sweden* | Möjlig väg till komponentvis biomassa från trädvariabler | Kräver rätt trädslag, diameter/höjd samt korrekt komponentdefinition och aggregering |
| Petersson & Ståhl (2006), funktioner för underjordisk biomassa | Relevant för eventuellt separat rotsystem | **Ej** tillämplig som direkt omräkning till projektets trädbiomassa ovan stubbskär |
| Användarens SLU-PDF https://research.slu.se/ws/portalfiles/portal/19293962/fulltext.pdf | Identifierad som möjlig källa för metodprövning | Fulltext kunde inte hämtas/verifieras 2026-12-01; titel, innehåll och ekvationer får inte tillskrivas publikationen innan läsning |

**Referensernas relevans är inte detsamma som validering av en viss ekvation eller parameteruppsättning.** Innan implementering: kontrollera originalpublikation, ekvation, tillämpningsområde, variabler, kalibreringsregion, enheter och osäkerhet.

## Indata som finns och som saknas

| Variabel | Känd status | Tillåten användning |
| --- | --- | --- |
| 2015 HGV, DGV, VolTot | Verifierade källraster i EPSG:3006 (12,5 m); parade till 25 m i PR #154 | Diagnostisk modelljämförelse, inte trädmätning |
| SGD2 HGV, DGV, VOL | Verifierade källraster i EPSG:3006 (10 m); parade till 25 m | Diagnostisk modelljämförelse, inte en daterad tillväxtobservation |
| NMD2018 | Ursprunglig 10 m klassificering; indikatorandelar till 25 m i EPSG:3006 | Indelning för 2018; inte automatiskt historisk klass |
| SKS registrerade avverkningar 2003–2018 | Årsvis händelsemask i 25 m EPSG:3006 | Tidpunkt för potentiella avverkningsbrytningar, inte säker tidigare volym |
| Trädslag, ålder, ståndortsindex/bonitet | Delvis tillgängliga från andra produktår; historisk och källspecifik representativitet ej visad | Endast efter särskild granskning av produkt och år |
| Grundyta, stamantal, beståndsvis gallring, individmått | Inte verifierade som jämförbara cellvisa historiska indata | **STOPP** för tillväxtfunktioner som fordrar dessa uppgifter |
| Oberoende fältdata för historiskt tillstånd | Inte verifierade för historiska 25 m-celler | Krävs för punktvis historisk validering; regionala riksskogstaxeringsvärden kan bara kontrollera aggregat |

## Tre prövningsbara spår, i prioriterad ordning

### A. Beståndsutveckling med oberoende daterad ålder och bonitet (villkorad pilot)
1. Identifiera daterade beståndsåldrar samt SI/bonitet i relevanta perioder, trädslag och geografier.
2. Välj dokumenterade höjd- och volymtillväxtfunktioner inom deras ursprungliga tillämpningsdomän.
3. Kör scenario med explicit skogsskötsel och avverkningshändelser.
4. Redovisa intervall, inte ett falskt exakt årsvärde på varje 25 m-cell.

**Stoppvillkor:** ingen tidsrelevant ålder/SI, eller saknade obligatoriska modellvariabler => ingen historisk beståndsrekonstruktion enligt modellen.

### B. Kalibrerad retrospektiv volymdifferens (känslighetsanalys, ej observationsbaserad tillväxt)
Pröva för stabila, ej registrerat avverkade bestånd om olika antaganden om årlig volymtillväxt ger rimliga utfall 2003/2010. Kalibrera mot oberoende tidsdaterade källor och stratifiera efter trädslag/bonitet. **Rå skillnad 2015–SGD2 används aldrig direkt som tillväxt.**

**Stoppvillkor:** modellskifte eller källår förklarar lika mycket eller mer än tidsförändringen; otillräcklig oberoende kalibrering.

### C. Avverkade områden med särskild händelsemodell
För avverkning 2011–2018 separeras före- och efteravverkningsbestånd. Undvik att bakåträkna med ungskog efter avverkning som proxy för äldre skog före avverkning. När före-händelsevolym inte kan identifieras klassas cellen **ej rekonstruerbar**, och redovisas separat. Markklass 2018 är inte 2010 års markklass.

## Biomassavariabel och omräkning

Projektets mål är **ton torrsubstans per hektar ovan stubbskär** (stam, bark, grenar och barr enligt produktens definition; kontrollera lövkomponent). Volym m³sk/ha är **inte** biomassa och kan inte få en universell omräkningsfaktor. För användning av Marklund-funktioner måste trädnivåparametrar och komponentdefinitioner kontrolleras; alternativ volymbaserad omräkning fordrar lokal källspecifik kalibrering och osäkerhetsintervall. Rotbiomassa får inte blandas in.

## Validering och osäkerhet

- Verifiera fysisk skala och tidsstämpel för 2015, SGD2 samt för relevanta SI-/åldersraster före slutsatser.
- Jämför samma celler per NMD-klass, registrerad avverkningsklass, trädslag och bonitet; rapportera median, p10/p90, RMSE och rumslig variation.
- Utvärdera alternativa parametrar och datakällor med känslighetsanalys, separat för skog utan/med registrerad avverkning.
- Jämför aggregat med Riksskogstaxeringen där stöd finns och med korrekta areal-/definitionsavgränsningar; blanda inte diagnostiskt blockstickprov med kommunskattning.
- Rapportera separat: säkert observerad källinformation, modellerade scenarier och celler som inte går att rekonstruera.
- Bevara CRS på ursprungsraster och bekräfta EPSG innan bearbetning. Utför mask/join på rasterreferensens CRS; 25 m EPSG:3006 är verifierat gemensamt analysgrid i PR #154. Vid webbvisning i EPSG:3857 krävs full rasterreprojicering.

## Nästa tekniska beslut

**Ingen automatisk historisk produktionskörning i denna PR.** Nästa experiment: verifiera originalpublikationer och daterade ingångsvariabler; skapa en matris över valbara tillväxtfunktioners obligatoriska indata; välj sedan högst två kandidater för transparent pilot med jämförelse mot oberoende data. Om obligatoriska indata saknas, dokumentera stopp i stället för att interpolera.
