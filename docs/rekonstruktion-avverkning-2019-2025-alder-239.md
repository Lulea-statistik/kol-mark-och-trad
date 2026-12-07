# PR #239 – Registrerade avverkningar 2019–2025 och tidskontinuitet för SLU skogsålder 2025

## Kunskapsläget – detta har redan gjorts

Läs [arbetsregistret #236](rekonstruktion-arbetsregister-236.md) och följande resultat innan fler datainsatser:
- [#194](data/biomass_annual_harvest_eligibility_194.json): **registrerade** Avvdatum-händelser 2003–2018 på EPSG:3006/25m-rutnät; **inte** avverkad mängd.
- [#237](data/biomass_fixed_joint_growth_sources_237.json): **130 623** celler med giltiga 2015-/SGD2-ankare, 2015-trädslag, SIS tall/gran, grundyta och diameter, utan registrerad avverkning 2003–2018; NMD2018-skogmask. Varken SIS eller biomassa är oberoende fältmätning.
- [#238](data/biomass_age2025_fixed_cohort_238.json): på exakt dessa celler har **120 344** båda giltiga SLU-skogsålder-2025-värden; **10 262** saknar båda, **17** har endast gran 2025. Detta är **modellerad 2025-ålder**, inte källverifierad ålder vid 2015 eller SGD2:s faktiska observationstid.
- [#199](data/biomass_age_si_readiness_199.json): ursprungliga 2025-åldersrasterhuvuden verifierades i **EPSG:3006/10m**. Metadata har redan reviderats och ska inte inventeras från början.

## Det tidigare dolda tidsproblemet

Den historiska avverkningsmasken från #194, #235 och #237 avslutas **2018**. Den säger inget om registrerad avverkning **2019–2025**. Detta är en särskild risk när man försöker överföra **2025 års modellerade åldersvärden** till **2015 eller SGD2**. Om ett område avverkats efter ankaret kan det bestånd som 2025 års åldersraster avser vara ett helt annat.

**Viktigt:** frånvaro av registrerad avverkning under hela 2003–2025 är inte bevis för trädbeståndskontinuitet. Registrerade data kan vara sena/ofullständiga. Brand, storm, gallring, röjning, markomvandling och produktens åldersmodell påverkar fortfarande. Observationstiden för det äldre SGD2_BIO-rastret är inte fastställd på varje pixel.

## Vad #239 faktiskt tillför

Den befintliga datahämtaren `scripts/fetch_real_harvest_grid_2003_2018.py` hämtar redan **verkliga geometrier** från Skogsstyrelsens `Utförd avverkning` via REST och sparar temporärt till `/tmp/harvest_private.gpkg`. Även avverkningar efter 2018 kan finnas i **samma originalfil** men tidigare rasterbyggare `scripts/build_harvest_timeline_2003_2018.py` filtrerar bort dem från **årsbitfältet 2003–2018**. Därför används **ingen ny källa eller parallell polygonhämtning**.

1. `scripts/build_post2018_harvest_timeline_239.py` läser **samma lokala verifierade GPKG** och ursprungliga kommunruta `/tmp/lulea_25m_grid.tif` för åren **2019–2025** med faktiskt källfält `Avvdatum`, aldrig `Arendear`. Separat `uint16`-tidsraster med sju årliga bitar (bit 0 = 2019, bit 6 = 2025); **befintliga historiska raster för 2003–2018 ändras inte**.
2. Vektorns ursprungs-CRS verifieras från GeoPackage och alla polygoner transformeras till faktisk **EPSG:3006/25m**-gridgeometri. Rasterisering sker med identiskt georefererat rutnät; gammal och ny årsindikator jämförs för exakt samma `transform`, shape och CRS i analysen.
3. `scripts/audit_post2018_harvest_age_239.py` återanvänder #237:s cellmask och #238:s **samma original 2025-åldersvärden**. Redovisar:
   - antal celler med registrerad avverkning 2019–2025 respektive inga registrerade händelser under perioden,
   - antal som samtidigt har båda giltiga 2025-åldersprodukterna, samt tall respektive gran enskilt,
   - händelser per år och celler med registrerad händelse flera år (årssummorna är **inte additiva**),
   - cellantal och areal på 25m-grid utan att publicera originalpolygonerna.
4. `scripts/publish_post2018_harvest_age_239.py` kontrollerar att rapporten faktiskt följer publicerade #237 (**130 623**) och #238 (**120 344**) på **samma population**, att årtalen är 2019–2025, att gammal/new raster jämförts och att inga biologiska tillväxt-/bakdateringspåståenden smugit sig in.
5. Befintlig realdata-workflow `.github/workflows/pilot-same-cell-species-biomass-189.yml` utökas med ett nytt efterföljande datumrastersteg, syntetisk aritmetikkontroll och **verklig originalkällekörning**. Rapport publiceras **först efter grönt realdatajobb** som `docs/data/biomass_post2018_harvest_age_239.json` i PR-grenen, utan att publicera privat rå-GPKG eller ny rasterprodukt.

## Vad analysen INTE berättar

- Den mäter **inte** fullständigheten hos Skogsstyrelsens registreringar; 2025 kan dessutom vara ofullständigt beroende på handläggning och rapporteringsfördröjning.
- En cell **utan** registrerad avverkning 2019–2025 får inte en observerad ålder 2015/2018 genom `2025_ålder - antal år`.
- Den verifierar **inte** datum, beståndsdefinition eller fel hos SLU:s 2025-åldersmodell genom trädringräkning/fältmätning.
- Den rekonstruerar **inte** årlig tillväxt eller biomassa 2003–2018 och lanserar ingen v2.
- Ingen 2010-modell används i nya kontrollen.

## Nästa faktiska vetenskapliga steg

Efter att den verkliga händelsekontrollen är godkänd:
1. Läs och verifiera SLU:s **produktbeskrivning** för separat skogsålder 2025: åldersdefinition (bestånd/trädhöjd/åldersmått), årsreferens och metodens fel mot verkliga bestånd samt överförbarhet till Luleå.
2. Bedöm om **ytterligare daterade oberoende historiska källor** för föryngring och beståndsålder nära 2015/SGD2 finns (beståndsregister, fältinventeringar, höjd-/SI-baserade modeller) innan bakdatering.
3. Endast när tidskontinuiteten och ålderns osäkerhet är rimligt kända får en separat tydligt osäker **villkorad åldersrekonstruktion** testas mot #235:s antagna scenarier.
4. Håll SLU2015 och SGD2 som **skilda ankare** och 2010-analysen fortsatt pausad.
