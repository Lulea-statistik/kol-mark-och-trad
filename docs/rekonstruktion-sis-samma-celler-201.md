# PR #201 – Faktiska SIS-råvärden på identiska biomassaceller

## Föregående verifiering

PR #200 är mergad och `docs/data/biomass_sis_source_reconciliation_200.json` ligger på `main`. Båda originalarkiven för **Norrbottens tall-SIS och gran-SIS** har nu verifierat GIS-rasterhuvud:

| Källa | Original CRS | Originalcell | Källstatus |
|---|---|---|---|
| Tall-SIS | EPSG:3006 | 10m | Verifierat originalrasterhuvud |
| Gran-SIS | EPSG:3006 | 10m | Verifierat originalrasterhuvud |

Originalet hämtas via Skogsstyrelsens faktiska Atom-flöden `SISTall.xml` och `SISGran.xml`, exakt läns-ZIP `sks_SISTall25.zip` och `sks_SISGran25.zip` och dess verkliga GeoTIFF-medlem. Tidigare misslyckade direktadresser i `SGD2/data/sis/` ska **inte** användas som bevis för datans frånvaro eller ersättas med syntetiska värden.

## Denna PR – första sammanföringen med samma biomassaceller

Vi återanvänder **verkliga originalkällor och exakta urvalsregler från PR #189–198** i `scripts/pilot_same_cells_2015_species_biomass_189.py`:

- SLU biomassaraster 2015 och SGD2 2018, modellerade total-/gran-/tall-/lövvolymer från 2015.
- NMD2018-skogmask, vars kategorier först bestäms på **ursprunglig EPSG:3006 10m-grid**, och sedan arealviktas till exakt EPSG:3006 25m.
- Skogsstyrelsens verkligt daterade `Avvdatum` 2003–2018 samt odaterade polygoner, med oförändrad händelseklassning.
- Samma systematiska pilotpopulation på **183 407 verkliga giltiga, identiskt matchade 25m-celler**.

De två extra länsbaserade SIS-rasterkällorna öppnas från original-ZIP via GDAL VSI och verifieras: **EPSG:3006, 10m, enbandsraster, deklarerat NoData, identitetsskalning och verifierad källa**. Deras fullständiga koordinatgrid omsamplas till den **faktiska 25m målgridens transform, form och CRS** med `WarpedVRT` (`nearest` för råvärdesklassning och för att undvika interpolation av okänd originalskala). Vi samlar endast aggregerat antal giltiga/ogiltiga matchade celler och råvärdesfördelningar per trädslag och registrerad avverkningsklass.

Viktiga QA-spärrar:

1. Nämnaren är **samma 183 407 celler**. En SIS-NoData får aldrig felaktigt ge 0, räknas som tillgänglig SIS eller ändra ursprunglig biomassa-/skogs-/avverkningspopulation.
2. För både tall och gran måste giltiga + ogiltiga summera till exakt nämnaren.
3. De fyra händelseklasserna och råvärdeshistogrammens åtta intervall måste exakt summera till giltig SIS-population.
4. Gemensam giltig tall- och gran-SIS får aldrig överstiga någon av enskilda produkternas giltiga populationer.
5. Ingen kroppslig tillväxt, åldersberoende biomassaförändring eller avverkad mängd räknas.
6. Om källservern inte tillåter verkliga pixelavläsningar, **faller realdatajobbet**; inga låtsassiffror eller antagna förekomster får publiceras.

## Resultat och publiceringssätt

`scripts/publish_sis_same_biomass_cohort_201.py` kontrollerar alla käll-, populations- och metodflaggor och genererar **endast** `docs/data/biomass_sis_same_cohort_201.json`, med sammanfattande råvärden och inga originalraster. Resultatfilen **checkas in i PR-branchen innan merge**, så att GitHub Pages kan publicera den med befintliga `docs` efter merge.

Ny webbsidessektion `docs/biomass-trend.html#sis-same-biomass-cohort` presenterar tall och gran sida vid sida i stapeldiagram och kontrolltabell. Varken histogrammets råvärden eller dess medelvärde presenteras som fysiskt verifierad SI i meter, m³sk/ha/år eller ton TS/år.

## Vetenskaplig begränsning och nästa steg

**SIS är ett modellerat ståndortsindex, inte direkt realiserad skogstillväxt.** Källornas fysiska enhet, tillkomst-/observationsår och eventuella samband med gran-/tallålder är **inte självständigt verifierade**. Även om samma-cell-kopplingen blir klar står **Beståndsålder och åldersberoende tillväxt = Nej** och **Cellvis ståndortsindex i tillväxtmodellen = Nej** i den faktiska biomassaberäkningen.

Nästa steg efter denna kontroll: verifiera oberoende SIS-definition och källversion med Skogsstyrelsen; därefter koppla till tidsmässigt korrekt beståndsålder och validera art-/ålders-/SI-baserad tillväxt med fält-/provytedata, med explicit osäkerhet innan en beräknad v2 övervägs.

Ingen geografisk total för kommunen och ingen omkalibrerad historisk biomassa 2003–2010 utges i denna PR.
