# PR #185 – Årsvisa biomassascenarier 2003–2018 och numerisk versionshistorik

## Syfte

Ge användaren ett sätt att följa hur scenarier för **bakåträknad biomassa** utvecklas när modellens underlag och parametrar förbättras, samtidigt som vi kan se om nya PR-ändringar leder till mycket små numeriska justeringar (möjlig *diminishing returns*).

Webbsida: `docs/biomass-trend.html#backcast-model-version-history`

Denna sida innehåller **två separata linjediagram för 2003–2015 respektive 2003–2018**, ett diagram över förändringar mot föregående numeriska version och en historiktabell. Filter finns för befintlig historisk kohort (ålder ≥20, ≥60, ≥80, ≥100, **överlappande och inte summerbara**) och befintliga antagna tillväxtscenarier låg/bas/hög.

## Varifrån värdena kommer

Den tidigare godkända realkörningen för PR #184 (https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46855313735) verifierade att `scripts/bonitet_backcast_scenarios.py` reproducerar **illustrativa scenarioberäkningar** från källdata `docs/data/gran_tall_balans_2005_2010.json` och att underlagen **inte är fält- eller biologiskt kalibrerade**.

Kurvorna i PR #185 är en **presentation av exakt samma antagna algebra, utsträckt årsvis bakåt till 2003**:

`B_scenario(y | ankare A) = B_modell(A) − (A − y) × antaget årligt netto i ton TS`

- Ankare **A=2015**: giltiga år 2003–2015, **inga värden 2016–2018** från denna kurva.
- Ankare **A=2018**: giltiga år 2003–2018.
- Varje kurvas värde vid ankarsåret måste exakt reproducera källans modellerade biomassasumma i ton TS på **samma befintliga urval av celler**.
- 2010:s modellvärde anges som **fristående referenspunkt** i båda panelerna. Det får inte justera lutningen, väljas som träffmål eller bestämma parametrar.
- Om en algebraisk bakåträkning ger **negativ biomassa** avbryts kurvan för dessa år med `null`; värdet får aldrig beskrivas som uppmätt noll eller kalibreras om i tysthet.

För att undvika felaktig jämförbarhet använder varje enskild kohort exakt den area och de celler som redan finns i den ursprungliga källrapporten i **EPSG:3006, 25 m**. Inga nya rasteroperationer sker i JavaScript; all befintlig geoprocessning och käll-CRS ärvts från tidigare rasterberäkningar.

## Numerisk versionshantering – inte en linje per kosmetisk kodändring

`scripts/build_versioned_biomass_backcast_185.py` genererar / uppdaterar:

`docs/data/backcast_model_versions.json`

Första körningen efter merge skapar `v1` med **verkliga scenariovärden** från det då publicerade tillståndet, Git-commit och PR-nummer där detta finns. Tidigare PR #1–184 görs **inte** om till konstgjorda historiska modellkurvor.

För senare pushar till `main` som berör skript eller relevanta data:

1. Bygg aktuella befintliga bonitetsscenarier på nytt från befintlig källa.
2. Beräkna ett SHA-256-fingeravtryck av **enbart numeriska årsserier samt area/cellpopulation**. Ändringar av dokumentation eller referens-2010-värdet ensamt skapar **inte** en ny fiktiv modellkurva.
3. Om fingeravtrycket skiljer sig från tidigare version → registrera **en ny numerisk version** med alla sex årsserier per kohort (låg/bas/hög × ankare 2015/2018).
4. Om inget numeriskt har ändrats → registrera endast en `UNCHANGED_NUMERIC_MODEL`-utvärdering med commit/PR, **inte en överlappande dubblettlinje**.
5. Vid jämförbar geografisk population: beräkna **årsvis delta i ton TS** för samtliga gemensamma år, separat per kohort/scenario/ankare. Rapportera största absoluta årsskillnaden. Vid ändrad cellpopulation **spärras deltasubtraktion** och markerar grupper som ej jämförbara.
6. Alla automatiska uppdateringar sparas med commit `[skip ci]`; workflow använder `GITHUB_TOKEN` och publicerar **endast versions-JSON**, inte omräknade originalraster. PR-körningarna gör en förhandsberäkning till `/tmp` och publicerar preview-artefakt men ändrar inte `main`.
7. Webbsidan har fallback till scenariokällan om den första versionsfilen ännu inte har hunnit publiceras. Fallbacken märks **förhandsmodell** och får inte påstå att tidigare versioner finns.

**Viktigt:** Om en PR modifierar en framtida separat rekonstruktionsmodell, men inte de befintliga bonitetsscenarierna som detta diagram läser, blir de plottade kurvorna fortfarande identiska och händelsen registreras som oförändrad. För att följa en senare *ny biologisk modell* måste den verkliga, verifierade årsserien först göras till ett uttryckligt nytt datainflöde till versionsbyggaren, med gemensam yta och källproveniens; ingen sådan modell finns ännu.

## Tolkning av diminishing returns

En låg `max_abs_tTS` eller många på varandra följande `UNCHANGED_NUMERIC_MODEL` betyder **endast att modellens redovisade årsserier är numeriskt stabila** under de genomförda ändringarna. Det är **inte ett bevis** för god biologisk riktighet: konstant men felaktig modell kan vara helt stabil.

För att diskutera slutligt modellval behövs en oberoende valideringskälla samt osäkerhet som kan jämföras mellan modellversioner. Det befintliga SLU-rastret för 2010 är uttryckligen en **osäker historisk referenspunkt, inte facit**. Antagna bonitetsnivåer, antagen realiserad produktion, antagen TS/volym-faktor, brist på daterad beståndsålder och ofullständigt avverkningsregister kvarstår som huvudbegränsningar.

## Godkännandekriterier

- `node --check` godkänner frontendens JavaScript.
- Reala scenariokohorter reproduceras från befintlig datakälla, och kurvor slutar vid ankaret.
- 2010 påverkar inte någon lutning/ankarsumma.
- Oförändrade numeriska kurvor ger en registrerad utvärdering men ingen ny version.
- Ändrat 2010-referensvärde utan ändrade biomassakurvor får inte skapa ny modelllinje.
- Ändrad biomassakurva skapar en ny version och rätt `max_abs_tTS`.
- Ändrad geografisk population får inte ge falska differenser i ton TS.
- Inga negativa biomassavärden eller fiktiva senare år visas.
- Uppdateringen påverkar inte publika biomassaraster, ursprungliga datakällor eller publicerade totalsummor.
