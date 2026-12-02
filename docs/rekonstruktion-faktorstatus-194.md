# PR #194 – Status för modellfaktorer och årsvis avverkningskontroll

## Syfte

Utveckla skoglig biomassarekonstruktion stegvis. Sidan `docs/biomass-trend.html#biomass-model-factor-status` visar nu för nio faktorer om de ingår i själva beräkningen: **Ja**, **Delvis** eller **Nej**, med tydligt angivna kvarstående begränsningar. Att ha tillgång till en datakälla är **inte** samma sak som att dess biologiska effekt är modellerad.

### Etapp 1: Avverkningsår i historisk beräkningsbarhet

Vi använder redan verifierade **riktiga Skogsstyrelsen-avverkningar, daterade med `Avvdatum`**, återgivna som årsbitar på EPSG:3006 25m. För varje modellankare (2015 respektive 2018), historiskt målår 2003–ankarsår-1 och varje cell i den **identiska, gemensamt giltiga pilotpopulationen** från PR #189 räknar vi:

- Har registrerad avverkning från **året efter målåret till och med ankarsåret**.
- Saknar registrerad avverkning inom samma period.

Klasserna summeras exakt till det ursprungliga antalet jämförbara celler för **varje målår och ankare**. Antalet kvarvarande celler måste vara **monotont icke-minskande när målåret närmar sig ankaret**. Detta testas med riktiga raster i Actions. Syntetiska fyra-cellsexempel används endast för enhetstest av årsbitar, aldrig som publicerade resultat.

NMD2018:s originala 10m-kategorier binariseras före full omsampling till det faktiska 25m EPSG:3006-rutnätet. 2015 års modellerade gran-/tall-/lövvolymer och biomassankare 2015/2018 måste vara giltiga på exakt samma celler. **Ingen 2010-modell används som facit eller som indata i denna nya årskontroll.**

### Vad årskontrollen inte betyder

- Inga avverkade kubikmeter eller ton TS har rekonstruerats.
- Ingen återväxt, gallring, mortalitet eller biologiskt kalibrerad tillväxt tillförs.
- Oregistrerade avverkningar kan ha skett, och kalenderår för avverkning kontra faktiskt observationsdatum kan avvika.
- Den befintliga pilotpopulationen är ett icke-slumpmässigt geografiskt urval och **inte** samma population som v1:s ursprungliga ålderskohorter. En skyddad versionshistorik får därför inte felaktigt få en `v2`.
- NMD2018-skogmasken beskriver **2018**, inte automatiskt skogsmark år 2003 eller 2010.
- Resultatet visar en *möjlig filterpopulation* för ett visst historiskt år, inte skattad biomassa för det året.

### Automatisk publiceringskontroll

Den vidareutvecklade **befintliga realdataanalysen** i `scripts/pilot_same_cells_2015_species_biomass_189.py` lagrar årskontrollens råa aggregerade QA. `scripts/publish_annual_harvest_eligibility_194.py` verifierar:

- strikt status, ursprunglig 25m EPSG:3006-analys och verklig avverkningstidslinje,
- exakt lika cellpopulation i varje år, binär och uttömmande klassning,
- årligen icke-minskande antal möjliga celler när man rör sig mot ankarsåret,
- flaggor som förbjuder att påstå att avverkad volym, skogstillväxt, historisk biomassa eller v2 beräknats.

Workflow `.github/workflows/pilot-same-cell-species-biomass-189.yml` skriver aggregerade årsresultat till `docs/data/biomass_annual_harvest_eligibility_194.json` och **checkar in resultatfilen i själva PR-branchen** efter verifierad realdatakörning. Vid misslyckad fjärrdataåtkomst görs ingen syntetisk fallback. Endast liten verifierad JSON hamnar i PR-diffen; originalraster och avverkningspolygoner publiceras inte. Detta undviker tidigare problem med bot-push efter merge i PR #191–193.

### Etappordning framåt

Efter årsvis avverkningskontroll behöver följande tillägg prövas ett i taget:

1. **Faktiskt avverkad biomassa per år:** en före/efter-modell eller oberoende produktionsunderlag med validerad volym och komponentdefinition. Avvdatum ensamt räcker inte.
2. **Återväxt efter avverkning:** daterad föryngrings-/beståndsålder och artberoende föryngringsfunktion.
3. **Beståndsålder:** korrekt daterad och validerad ålder; separata 2025-produkter kan inte enkelt användas som 2018-observationer.
4. **Ståndortsindex:** korrekt verifierade fysiska enheter och geografiska lager samt artberoende ålders-/tillväxtsamband.
5. **Gallring, mortalitet och störningar:** skilda daterade händelser och nettoeffekter i mängd och komponenter, inte en restterm som okritiskt läggs in.

**Ingen biologiskt kalibrerad 2003–2018-modell påstås färdig när denna PR är klar.**
