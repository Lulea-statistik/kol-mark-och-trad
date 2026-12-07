# PR #238 – SLU skogsålder 2025 på exakt samma skogsceller som rekonstruktionsunderlaget #237

## Syfte och kontroll mot tidigare arbete
I [arbetsregistret #236](rekonstruktion-arbetsregister-236.md) och [#237](rekonstruktion-exakt-sis-overlapp-237.md) har vi redan fastställt de **130 623** EPSG:3006/25m-skogsceller med giltiga SLU2015-/SGD2-biomassankare, 2015 års trädslag, SIS tall/gran, grundyta och diameter, **utan registrerad avverkning 2003–2018**. Denna PR **upprepar inte** SIS-, grundyta-, källmetadata- eller överlappsanalyserna.

Tidigare [#199](rekonstruktion-alder-standortsindex-199.md) och [åldersinventeringen 2015–2025](rekonstruktion-alder-indata-2015-2025.md) verifierade att separata originalraster för SLU **skogsålder 2025** för tall och gran finns med **EPSG:3006, 10m, NoData** och kan nås med GIS. Men **2025-års åldersvärden har aldrig lästs direkt på #237:s skogsceller**. Det är denna avgränsade datalucka #238 fyller.

## Ålderskällor och vad de faktiskt representerar
- `https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/PINE_AGE_2025.tif`
- `https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/SPRUCE_AGE_2025.tif`

Dessa är modellerade **2025-produkter**. De får **inte** automatiskt behandlas som observerad ålder år 2015, 2018 eller 2003. Åldersrastren ur en separat produktfamilj är **inte samma produkt** som SGD2:s 2025-filer, som tidigare gav fjärr-GIS 404. Ålderns exakta produktdefinition och åldersmodellers noggrannhet bör kontrolleras mot SLU:s metodbeskrivning innan en åldersbaserad tillväxtmodell byggs.

## Den enda nya rasteroperationen
Med `--age2025-fixed-cohort-238` i **befintliga** `scripts/pilot_same_cells_2015_species_biomass_189.py`:

1. Återanvänd exakt #237:s gemensamma cellmask: `valid SLU2015/SGD2 + 2015-trädslag + NMD2018-skog + giltig SIS tall/gran + grundyta + DGV2015/SGD2 + yearbits[2003..2018]==0`.
2. Öppna **bara de två nya 2025-års åldersraster som tidigare verifierades i #199**. Kontrollera direkt rasterheader, native **EPSG:3006**, native **10m**, band, skala och NoData.
3. Gör full raster-reprojicering/omsampling till exakt samma EPSG:3006/25m-transform och dimensioner i en `WarpedVRT` (`nearest` för att inte uppfinna mellanåldrar). Ingen bounds-only rastervisning.
4. Redovisa **antal giltiga, noll och NoData/ogiltiga** 2025-års modellvärden för tall/gran. Giltiga råvärden redovisas deskriptivt med medelvärde, standardavvikelse och intervallhistogram. Båda åldersrastrens samstämmiga täckning summeras till `#237`-nämnaren. Fördela giltiga celler efter **2015 års granandel**.
5. Resultatet innehåller **inte någon skattad beståndsålder år 2003, 2015 eller 2018**. Exakt **datum, åldersdefinition och daterad beståndskontinuitet** behövs innan någon retrospektiv åldersmetod kan motiveras.

### Avgörande metodrisk: saknade avverkningar 2019–2025

#235 och #237 är konstruerade på Skogsstyrelsens verifierade registrerade avverkningar **2003–2018**. Att en cell saknar händelse i denna historiska mask **säger ingenting om avverkning, föryngring, brand eller större störning 2019–2025**. Att subtrahera sex eller tio år från en 2025-års modellskattad ålder för att ”få åldern år 2018/2015” vore ett tidsmässigt obefogat antagande – särskilt för omställningar efter 2018. Därför ska nästa steg, innan någon bakdatering, undersöka **registrerade avverkningar 2019–2025**, och vid behov föryngringshistorik samt produktens angivna referensdatum. Även en komplett avverkningsmask ger inte automatisk bevisning om biologisk ålder eller störningsfri kontinuitet.

## Implementerat och kontrollsteg

- Nytt underlag: `scripts/audit_age2025_on_fixed_growth_cohort_238.py`.
- Nytt strikt publiceringstest: `scripts/publish_age2025_fixed_cohort_238.py`.
- Utökning av befintligt `.github/workflows/pilot-same-cell-species-biomass-189.yml`; `quick` provar endast markerade **syntetiska** testceller; `real` öppnar **verkliga** ursprungliga åldersraster och samtliga redan ingående 2015/SGD2/SIS- och avverkningskällor.
- Bara efter godkänt realdatajobb publiceras `docs/data/biomass_age2025_fixed_cohort_238.json`, med explicit **2025-etikerad källa**, giltighetsfördelning och boolean-spärr mot bakdatering.
- Skall verifiera **exakt 130 623** #237-celler. Om fjärrdata fallerar utgår ingen syntetisk fallback; ingen modell v2 publiceras.

## Vad nästa steg får och inte får göra
- **Får:** analysera original 2025-produktens metod och datum, koppla till avverkningar 2019–2025 samt pröva *tidsmässig plausibilitet* i ett transparent, nytt urval.
- **Får inte:** härleda 2015/2018-åldrar genom blind subtraktion, likställa 2015-höjd eller diameter med uppmätt ålder, modellera SI till faktisk ton TS/ha/år utan kalibrerad funktion eller använda 2010-modellen som facit.
- Den befintliga #235:s separat ankarnormaliserade, **antagna** årliga känslighetsbanor och tidigare v1 förblir oförändrade.
