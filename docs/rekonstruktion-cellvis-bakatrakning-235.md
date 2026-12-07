# PR #235 – Första cellvisa känslighetsbanan 2003–2018 från SLU2015 och SGD2

## Varför detta steg?

Vi återupptar projektets huvudmål: **rekonstruera skogens biomassa tillbaka till omkring 2003** med **SLU Skogskarta 2015** och **Skogliga grunddata omdrev 2, SGD2** som två *separata* ankare. Den äldre SLU Skogskarta 2010 läggs åt sidan som analysreferens; den används **inte** som indata, facit eller målvärde i #235.

Det tidigare versionshanterade v1-diagrammet från [#185](rekonstruktion-biomassa-versioner-185.md) redovisar **illustrativa årsvisa banor** med en antagen konstant *absolut* nettotillväxt. Det finns ännu **ingen verifierad, biologiskt kalibrerad årsvis biomassamodell** i projektet. #235 ger en första faktisk *cellvis* beräkningskedja med oförändrad geografisk population och ett explicit scenario för relativ tillväxt. Det är ett **känslighetstest**, inte en fysiologisk tillväxtmodell.

## Källor och selektion

- Körs i befintliga verkliga rasteranalysen `scripts/pilot_same_cells_2015_species_biomass_189.py`. NMD2018-skogmask, registrerade `Avvdatum` 2003–2018 och de två biomassarastren har redan lästs i samma verifierade **EPSG:3006 25 m-grid** med full rasterreprojektion/omsampling från deras faktiska EPSG:3006-original (12,5 m respektive 10 m). Ingen ny eller separat CRS-överensstämmelse antas.
- Utgångspopulationen är det redan verifierade systematiska piloturvalet: **183 407 gemensamma skogsceller** med giltiga modellvärden från 2015 respektive SGD2 samt 2015-års trädslag. Det är **inte hela Luleå kommuns skogsareal**.
- Exkludera **alla celler med registrerad avverkning 2003–2018**. Denna avsiktligt strikta mask gör att en och samma cellpopulation används för varje måldatum och för båda ankare. Den är **inte** ett bevis att övriga celler aldrig avverkats, gallrats eller skadats.
- 2015 års granandel beräknas redan utifrån samstämda SLU2015-tall- och granvolymraster. Den behandlas som **tidskonstant scenarioindata** i detta test, men är inte verifierad som verklig trädslagsandel år 2003.
- SIS, grundyta och beståndsålder **finns redan som undersökta källor i projektet**, men deras rätta historiska enhet-/åldersrelation är inte biologiskt validerad som årstillväxt. De får därför **inte** smygas in som effektstorlekar i denna modellversion.

## Beräkning: relativ nettotillväxt antagen per cell

För varje cell `i` med giltigt biomassamodellvärde vid ankare `A`, granandelen `g_i` från 2015 och måldatum/år `y`:

```text
r_i = (1 - g_i) * r_tall + g_i * r_gran
B_scenario(i,y | A) = B_modell(i,A) / (1 + r_i)^(A-y)
```

Där `A=2015` för SLU Skogskarta 2015 (2003–2015) och `A=2018` för **den separat modellerade SGD2-produkten** (2003–2018). Biomassankarna jämförs **aldrig** som om deras fysiska enhet eller trädkomponent vore identisk, och inga differenser i ton TS/ha publiceras.

### Tre **antagna**, inte kalibrerade, årliga nettotakter

| Känslighetsscenario | Tallandelens rate | Granandelens rate |
|---|---:|---:|
| Låg | 0,5 % | 0,7 % |
| Central | 1,2 % | 1,4 % |
| Hög | 2,4 % | 2,6 % |

**OBS:** Talen är uttryckligen **syntetiska modellantaganden** för att testa beräkningskedjan, inte empiriskt uppmätt eller SLU-uppgiven tillväxt för Luleå, inte bonitet (potentiell produktion) och inte en härledning från Riksskogstaxeringens provytebiomassa. Positivt antagen nettoförändring ger en icke-negativ och monotont framåtriktad bana. Den garanterar inte att verkliga bestånd förändrats så.

## Presentation av resultat

För att inte utge oklar råskala som verifierade ton TS/ha ger publiceringsrapporten enbart **ankarnormaliserade indexserier**:

```text
I(y|A) = 100 * SUM[B_scenario(i,y|A)] / SUM[B_modell(i,A)]
```

Index **100 vid respektive ankare**. Antalen celler, arealer, andel exkluderade på grund av registrerad avverkning, och råvärdessummor med suffixet `not_tTS` redovisas så att massbalansen går att kontrollera utan att ange en falsk fysikalisk enhet. Rapporten innehåller också fem granandelsintervall: 0–20, 20–40, 40–60, 60–80, 80–100 %.

**Båda modellbanorna beräknas på exakt samma fasta population**, men deras relativa index är känslighetsexempel och inte observerade nivåer eller jämförbara ton TS/ha. Eftersom `r_i` definieras utifrån 2015 års trädslagsandel och inte verifierat datum för en 2018-biomassapixel, är detta inte verifierat faktiskt tillväxtförlopp från 2015 till 2018.

## QA och faktiska realdataresultat

- Ny algoritm: `scripts/audit_cellwise_noharvest_backcast_235.py`.
- Integrerad i befintligt ursprungsrasterflöde: `scripts/pilot_same_cells_2015_species_biomass_189.py --fixed-backcast-235`.
- Strikt publiceringsgrind: `scripts/publish_cellwise_noharvest_backcast_235.py`.
- CI: `.github/workflows/pilot-same-cell-species-biomass-189.yml`; `quick` provar endast syntetiska 10×12-data och kontroll av beräkningsvillkor, `real` använder originalraster och verkligt avverkningsraster.
- Maskinläsbar verifierad rapport **först efter att realkörningen lyckas**: [`data/biomass_cellwise_fixed_noharvest_backcast_235.json`](data/biomass_cellwise_fixed_noharvest_backcast_235.json).
- Rapporteringskrav: källkohorten ska stämma med **183 407** befintliga gemensamma 25 m-skogsceller; alla exklusioner och granandelklasser ska summera exakt; ankare vid index 100; inga negativa indexvärden; inga NaN; inga tidigare 2010-värden i modellformel; **ingen ny publicerad v2**.

## Fortsättning efter lyckad pilot

1. Kontrollera **den faktiska numeriska 2003–2018-profilen** för de tre antagna scenarierna, hur mycket den varierar med 2015-granandel och om det fasta urvalet blir onormalt selektivt jämfört med alla skogsceller. Detta visar *känslighet*, inte biologisk riktighet.
2. Nästa vetenskapligt meningsfulla steg är att pröva **verifierade ålders- och ståndortsindexspecifika funktioner**. Ålder är ännu inte ett verifierat samdaterat 2015/SGD2-lager; SIS-enheter och allometrisk koppling till biomassa är fortfarande en spärr för en fysisk rekonstruktion.
3. Därefter kan celler med avverkning prövas med explicita tids- och uttagsantaganden. Avverkningsdatum `Avvdatum` ger **inte** borttagen biomassa, och äldre SGD2-produkters pixelvisa skanningsdatum är inte bevisade genom enbart 2,5 km metadataindex.
4. Till sist jämförs nya källverifierade modeller mot oberoende provytor före ett eventuellt godkännande av biologisk **v2** och publicering som faktisk biomassarekonstruktion.

**Ingen 2010-trendanalys återupptas i detta steg.**
