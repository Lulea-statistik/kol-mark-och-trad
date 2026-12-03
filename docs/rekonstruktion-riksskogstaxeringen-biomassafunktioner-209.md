# PR #209 – Verifiera gemensam tillgång till stamantal och Marklund-biomassa på verkliga SLU-provytor

## Korrigerad källbild efter PR #208

**PR #208 är mergad.** Den publicerade källrapporten `docs/data/biomass_nfi_readme_schema_208.json` innehåller hela SLU-arbetsbokens **47 kolumnnamn** och originaltext ur dess `ReadMe`. Där framgår nu uttryckligen:

| SLU-variabel | Enhet/definition i originalets ReadMe | Tolkningsgräns |
|---|---|---|
| `NoStemsPine`, `NoStemsContorta`, `NoStemsSpruce`, `NoStemsBirch`, `NoStemsOtherDec` | Antal stammar per hektar (no/ha) | Provyteskattade artspecifika tätheter, inte individuella trädlistor |
| `MeanDbhAll`, trädslagsvisa `MeanDbh*` | Grundytevägd medeldiameter i **millimeter**, BA weighted | DGV, **inte** Dq |
| `MeanHeight` | Grundytevägd medelhöjd vid höjd över 7 m, annars aritmetiskt medel, meter | Måttet ändrar definition beroende på beståndshöjd |
| `StandAge` | Grundytevägd ålder vid MeanHeight minst 7 m, annars aritmetiskt medel | `101` är toppkod för **alla bestånd över 100 år** och inte exakt 101 år |
| `SiteIndex`, `SISpecies` | Meter; SISpecies 10 tall, 20 gran | Inte automatiskt identisk med GIS-SIS-produktens modellversion |
| `DwStem` | Stam inklusive bark, **kg TS/ha**, Marklunds funktioner | Modellberäknat från provytors trädmaterial, inte direkt fältvägd biomassa |
| `DwBranch` | Grenar inklusive barr/fina grenar, men utan löv, **kg TS/ha**, Marklunds funktioner | Kan summeras med DwStem för beskriven ovan-stubbskär-systemgräns |
| `DwRootStump` | Stubbar och rötter, **kg TS/ha**, Petersson & Ståhl | Ska **inte** adderas till ovanjordiskt förråd |

Den tidigare slutsatsen i PR #206–207 om att filen saknar stamantal var **fel** eftersom namnen `NoStems*` inte identifierades av rubriksökningen. Det är nu korrigerat utifrån originalfilens faktiska `ReadMe`.

## Vad denna PR genomför

`scripts/audit_slu_nfi_stem_biomass_components_209.py`:

1. Läser **hela den riktiga** SLU-arbetsboken `swe_nfi_plotdata2.xlsx` som förra revisionen på **43 892** provyterader (2007–2025) öppnade.
2. För varje inventeringsår räknas hur många rader som verkligen har fem numeriska, icke-negativa stamantal (`NoStems*`) och en positiv total, minst en positiv trädslagsvis diameter–stamantalskombination, giltig beståndsålder och SI/trädslag, och giltiga ovanjordiska biomassakomponenter (`DwStem`, `DwBranch`).
3. Kontroll på **samma provyterad** om stamantal, artdiameter, ålder, SI, höjd och Marklunds ovanjordiska två komponenter finns **samtidigt**. Topkodade 101-åringar räknas separat som censurerade äldre bestånd, inte exakta mätåldrar.
4. Redovisar enbart **aggregerat antal rader per år**, och aldrig små årsurval under 20 rader. Inga provyterader, identifierare eller koordinater lämnar skriptet till källrapporten.
5. Resultatet `docs/data/biomass_nfi_stem_allometry_209.json` checkas in i PR-grenen **före merge**, så att metoden är granskningsbar.

### Vetenskapliga spärrar

- Fältprovytornas **Marklund-biomassa är en modellbaserad framskrivning av mätta trädvariabler**, inte en oberoende uppvägd biomassa från en fältvåg. Det kan användas som relevant allometrisk **tränings-/jämförelsestorhet**, men inte automatiskt som oberoende facit för GIS-produkter som eventuellt använder samma funktionsfamilj eller träningsytor.
- `DwStem+DwBranch` har en dokumenterad ovanjordisk komponentgräns; **`DwRootStump` ingår inte**. Detta bör också kontrolleras mot exakt fraktionsdefinition i varje GIS-produkt innan full samstämmighet påstås.
- Inga av dessa allmänna publika provyterader är ett **designviktat urval för Luleå kommuns totalskattning**. Ingen direkt enkel extrapolering till kommunens 183 407 biomassa-pilotceller görs.
- `MeanDbh*` är grundytevägd, **inte** kvadratisk medeldiameter. De verkliga `NoStems*` får användas för en senare empirisk kalibrering – men inte för att bevisa att formeln `4G/(πDGV²)` skulle vara korrekt.
- Detta är en **tillgänglighets- och metodrevision**, inte en färdig skoglig tillväxtmodell eller historisk v2. Årsvisa provytegrupper är inte verifierat återbesökta identiska bestånd.

## Nästa steg om data är tillräckligt kompletta

Enbart efter kontroll av samtidig täckning: pröva trädslagsvis **provytbaserad modell för relationen mellan** `NoStems*`, `MeanDbh*`, `Ba*`, `MeanHeight`, `StandAge`, `SiteIndex` och `DwStem+DwBranch` med **traktvis** korsvalidering för att undvika läckage mellan provytor i samma kluster. Separera tränings- och valideringsdata och pröva Luleås geografiska/ekologiska överförbarhet; viktning, framtida rastertillämpning och eventuella modelldelningar kräver egen granskning. Källornas mätår får aldrig förväxlas med historiska rasterår utan verifiering.

En konkret beståndsbaserad funktion kan därefter vara en komplettering till de allmänna individträdsfunktionerna. Det innebär **inte** att Marklunds funktioner rakt av kan appliceras på DGV i kartan.
