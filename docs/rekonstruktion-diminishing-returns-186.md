# PR #186 – Följa faktisk numerisk förändring av biomassabanor mellan PR-versioner

## Utgångsläge efter PR #185

Godkänd testkörning från PR #185: https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46857970871 . Efter merge finns den första verkliga versionsfilen `docs/data/backcast_model_versions.json` med en numerisk version, **v1 från PR #185**. Den har scenarier för ankare **2015 och 2018** och startår **2003**, baserade på antagna bonitets- och torrsubstansomräkningar.

**En enda modellversion räcker inte för att avgöra om modellförbättringar avtar.** Tidigare PR:er utan frysta tidsserier får aldrig fabriceras som separata historiska modeller.

## Nytt diagram

I `docs/biomass-trend.html#backcast-model-version-history` kompletteras panelen med ett **fjärde linjediagram**: *Förändringens storlek från PR till PR – diminishing returns*.

- X-axel: de faktiskt registrerade utvärderingarnas PR-nummer eller commit.
- Y-axel: **största absoluta differens i ton TS** över alla år, ankarsår, tillväxtscenarier och befintliga jämförbara kohorter, mellan den aktuella och föregående numeriskt skilda versionskurvan. Diagrammet gäller de **illustrativa scenarierna**, inte oberoende uppmätt biomassa.
- **Startversion v1:** ingen tidigare modell finns → **null**, inte falsk 0.
- **Kod-/metodändring utan ändrade biomassakurvor:** `UNCHANGED_NUMERIC_MODEL` → **0 ton TS**, verklig numerisk likhet för det redovisade modellflödet, inte ett mått på modellkvalitet.
- **Ny numeriskt ändrad version med jämförbar yta och år:** max absolut årsskillnad visas.
- **Ändrad cellpopulation, areal, årslängd eller ankare:** global skillnad är **null**, inte 0 eller en delmängd som felaktigt tolkas som hela populationsförändringen. Delgruppsjämförelser kan fortfarande analyseras separat i metadata.

## Kvalitetskontroller

`scripts/build_versioned_biomass_backcast_185.py` lagrar nu per utvärdering:

- `max_absolute_numeric_change_tTS`: null, 0 eller verifierad positiv differens.
- `comparable_year_scenario_points`: antal värden som kunde jämföras.
- `metric_is_across_cohorts_and_scenarios_not_a_prediction_error` = true.
- `zero_means_unchanged_curve_not_validated_model` = true.

Versionsfilens tidigare v1 är fortfarande giltig. Nya fält tillkommer för nya utvärderingar och webbdiagrammet kan läsa äldre format genom att härleda äldre differenser från befintlig fryst versionspost när det är säkert.

Workflowtests för **riktiga befintliga scenariokohorter** verifierar även logiken med syntetiskt ändrade kopior: noll vid oförändrade kurvor, verklig differens vid jämförbar ändring och null vid ändrad geografisk population.

## Tolkningsgräns

En kurva med återkommande små förändringar kan visa numerisk konvergens eller att utvecklingen rör andra delar än just de plottade bonitetsscenarierna. **Det bevisar inte att de beräknade biomassavärdena ligger närmare verkligheten.** När en framtida biologiskt kalibrerad modell tar över måste dess faktiska årsserier och proveniens läsas in uttryckligen. Ingen fiktiv tillväxt-, biomassa- eller carbon-serie skapas här.

Källraster och utdata ligger fortsatt på korrekt angiven arbetsgrid **EPSG:3006 25m**; ingen ny rasteroperation eller ogrundad koordinattransformation görs. 2010 är uttryckligen en kompletterande historisk referenspunkt, inte facit eller kurvankare.
