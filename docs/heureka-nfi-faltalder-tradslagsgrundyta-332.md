# PR #332 – Verkliga Riksskogstaxeringsprovytor för Heureka: fältålder och artvis grundyta

## Nyckelfynd efter PR #331

PR #331 verifierade att **932 539 låsta 25m-kandidatceller (EPSG:3006)** har modellindata för G, HGV/DGV, SIS och 2010-modellerad ålder, men **inte en verifierad samtida grundytevägd \`MeanAge\` eller trädslagsvisa grundyteandelar**. Det är en riktig stoppregel för fysisk årlig tillväxt.

Vi har nu verifierat att det finns en **konkret fältkälla** för de saknade mätstorheterna, även om den ännu **inte** är hopkopplad med de 932 539 cellerna:

- SLU Riksskogstaxeringen: [öppna provytedata 2007–2025](https://www.slu.se/en/about-slu/organisation/departments/forest-resource-management/miljoanalys/nfi/our-data/).
- [Original produktdokumentation – NFI data for calibration](https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf). Den intygar **SWEREF99 TM (EPSG:3006)**, ålder, trädslagsvis grundyta i **m²/ha**, volym per art, datummärkning och att provytor vid gränser inte ingår. Uppgifterna är för fjärranalysreferenser, **inte** skattning av kommunens totalsummor eller medelvärden.
- Tidigare originalskannad SLU-arbetsbok i projektet, [käll- och ReadMe-granskning #208](data/biomass_nfi_readme_schema_208.json), med **exakta fältnamn**:
  \`Year\`, \`Inventory_Date\`, \`Easting\`, \`Northing\`, \`MeanHeight\`, \`StandAge\`, \`SiteIndex\`, \`SISpecies\`, \`MeanDbhAll\`, \`PlotArea\`, \`BaPine\`, \`BaContorta\`, \`BaSpruce\`, \`BaBirch\`, \`BaOtherDec\` samt \`VolPine\`, \`VolContorta\`, \`VolSpruce\`, \`VolBirch\`, \`VolOtherDec\`.
- Källworkbookens egen \`ReadMe\` anger **fältåldern grundytevägd om \`MeanHeight >= 7 m\`**, annars aritmetisk. \`StandAge=101\` är **toppkodad** och betyder >100 år, **inte** exakt 101. Detta är särskilt viktigt för äldre skog i Luleå.

## Faktiska resultat från första godkända originalkörningen

Den **verkliga** SLU-arbetsboken analyserades i [Actions #49534904507](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49534904507). Den godkända lilla resultatartefakten heter `real-nfi-lulea-age-species-G-readiness-332`. Den innehåller **enbart aggregerade antal, inga koordinater eller provyte-ID:n**.

| Källmått | 2013–2017 (nära 2015) | 2016–2020 (nära 2018) |
|---|---:|---:|
| Originala provyterader inom arbetsgränsen | 101 | 70 |
| Positiv summa av fem artvisa grundytor | 100 | 67 |
| Ålder giltig som råklass 0–101, inklusive toppkodad >100 | 101 | 70 |
| Ålder grundytevägd eftersom `MeanHeight >=7m` | 76 | 56 |
| Giltig `SiteIndex` och `SISpecies` | 89 | 62 |
| **Samma provyta:** inventeringsdatum, grundytevägd ålder, artvis positiv G, DGV-relevant medeldiameter och SIS/indikatorart | **66** | **48** |
| Detsamma men `StandAge` inte toppkodad 101 | **51** | **39** |

Det finns **43 892** ursprungliga nationella provyterader och **241** inom projektets ej juridiskt fastställda Luleå-arbetsgräns, för alla tillgängliga inventeringsår. **161 provytor** har centrala variabler på samma rad under hela 2007–2025-perioden. Uppgifterna är verkliga **provyteantal**, inte areal eller kommunmedel. Dessutom delar de två femårsperioderna kalenderåren **2016–2017**, så deras antal är inte oberoende.

**Viktigt beslut:** Vi har nu belagd geografisk och tidsmässig *fältinformation* för ålder och artvis G i Luleå, men ännu inte bevisad representativitet, oberoende från SLU-modellernas träningsdata eller verkligt pixelvis överlapp med de 932 539 kandidaterna.

## Vad #332 faktiskt mäter

\`scripts/audit_nfi_lulea_age_species_basal_332.py\` läser **den verkliga offentliga NFI-arbetsboken**, validerar källans exakta 47 kolumner och enhets-/CRS-/åldersbeskrivning i dess egen \`ReadMe\`. Den ursprungliga Luleå-arbetsgränsen har **EPSG:4326** och transformeras som **hel geometri** med \`shapely.ops.transform\`/\`pyproj.Transformer\` till **EPSG:3006**. Provytornas källkoordinater är explicit dokumenterade som SWEREF99 TM, EPSG:3006. Vi antar aldrig okänt CRS.

På den **riktiga fältdatasetets provytor** inom arbetsgränsen kontrolleras:
1. Verkligt inventeringsår, datum och överensstämmelse \`Year\`–\`Inventory_Date\`;
2. Fältbaserad \`StandAge\` och \`MeanHeight >= 7\` för den grundytevägda definitionen, med särskild flagga för toppkodning >100 år;
3. Trädslagsvis **grundyta** \`BaPine+BaContorta+BaSpruce+BaBirch+BaOtherDec\` som **positiv artvis källfördelning** (inte 2015-volymfraktion, aldrig omräknad från DGV);
4. Positiv \`SiteIndex\` och verifierad \`SISpecies\` i Riksskogstaxeringens **10=tall, 20=gran**, medan Heureka-import använder annan kodnyckel; \`MeanDbhAll\` (mm) och fältens faktiska datum;
5. Antal observationer där **alla dessa relevanta värden verkligen finns på samma provyta**, dels inklusive >100-toppkodning, dels med **precis användbar ålder upp till 100 år**;
6. Data i två tidsfönster: **2013–2017** som referens nära 2015 och **2016–2020** nära skanning 2018. Fönstren **överlappar i 2016 och 2017**, och får därför inte adderas eller kallas oberoende paneler.

Beräkningarna ger **bara aggregerade provyteantal** och indikatorer för datatäckning. Talmängder mindre än 10 undertrycks. **Inga faktiska punktkoordinater, TractID, PlotID, fältmätvärden eller fulla datum exporteras** till repositoryt, Actions-artefakten eller loggen. Ingen \`geopandas\` används.

## Vad vi fortfarande INTE kan anta

- Dessa **7 meters radie-provytor** (cirka 154 m²) är **inte samma ytor som 25m-rasterceller** (625 m²), **inte** källsäkrade beståndspolygoner och är **inte** redan kopplade till de 932 539 kandidaterna.
- GPS-positionernas **faktiska mätnoggrannhet för 2015/2018**, möjlig positionsförskjutning, träning/valideringsläckage mot SLU:s kNN-modeller och tillhörighet till de exakta rastertäckningsmaskerna är ännu inte verifierade.
- **Topkodad ålder 101** kan inte skilja mellan t.ex. 110 och 150 år och kan **inte användas som exakt \`MeanAge\` för Heurekas äldre bestånd**.
- Särskilt viktigt: SLU:s provytedata är **ett urval av tillfälliga ytor avsedda för fjärranalysvalidering**, inte ett sannolikhetsvägt urval som ger Luleås skogsareal, arealmedel eller kommunala biomassasumma.
- Provyternas registrerade \`Ba...\`-andelar och \`StandAge\` är faktisk fälthärledd information. Men att de **finns i Luleå** betyder **inte** att de automatiskt är **oberoende av de fjärranalysmodeller** vi vill pröva. Utan den kontrollen får vi beskriva resultat som *referensdatadiagnostik*, inte som fältoberoende valideringsnoggrannhet.
- Inga 2025-betaåldrar bakåträknas för att fylla historiska 2015/2018-beståndsregister. Ingen större rastermosaik reprojiceras eftersom #332 endast analyserar källans **punktobservationer mot verklig fullständigt transformerad geografisk gräns**.

## Teknisk leverans och beslutsgrind

- \`scripts/audit_nfi_lulea_age_species_basal_332.py\` – verkligt NFI-källtest med CRS, fältenheter, datum, överlapp, åldersdefinition och artvis grundyta.
- \`.github/workflows/audit-nfi-lulea-age-species-basal-332.yml\` – reproducerbar realdatakörning, avbryter om originalschemat eller metoden ändras.
- \`scripts/publish_nfi_lulea_age_species_basal_332.sh\` – publicerar endast liten aggregerad verifierad JSON efter merge, med säker retry mot samtidiga GitHub-pushar.
- \`docs/data/heureka_nfi_lulea_age_species_basal_332.json\` – skapas **först efter att realdatakörningen är godkänd**.

**Nästa meningsfulla steg efter godkänt #332:** Kontrollera producentens dokumentation för provytornas positional precision och träningsindata, jämför bara då **verkliga daterade provyterader** med **faktiskt motsvarande 2015/SGD2/G/åldersrasterceller på deras native källgrider** och redovisa anonymiserad osäkerhet per trädslag/ålder. Ska även kontrollera att provytenivån och cellnivån är jämförbara. Ett sådant test måste självständigt visa överlapp, inga påhittade celler eller CRS. Detta är **inte samma sak som att #332 redan har fältvaliderat de 932 539 kandidaterna**.

**Stoppregel:** Ingen importerad Heureka-beståndsregisterrad, ingen fysisk tillväxtmodell V4 och inga ändringar i V2/V3 i PR #332.
