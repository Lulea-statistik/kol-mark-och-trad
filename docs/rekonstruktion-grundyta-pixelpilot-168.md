# PR #168 – Verkliga grundytevärden från båda omdreven på samma Luleåceller

**Metodstatus 2026-12-01: pilot definierad. Reella pixelresultat ska verifieras i GitHub Actions före publicerade slutsatser.**

## Kontrollerat underlag

PR #167:s [realdatakörning #46647029394](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46647029394) godkändes. Officiella ZIP-arkiv för omdrev 1 och 2 innehöll vardera två filer, där en GeoTIFF kunde öppnas med giltig EPSG:3006-header. Varken fysisk enhet, specifika skanningstidpunkter inom Luleå eller verkliga rasterpixelvärden verifierades då.

## Vad PR #168 gör

- Rasteriserar projektets befintliga **arbetsgeometri** för Luleå (deklarerad EPSG:4326) till en faktisk enbandsmask på **25 m EPSG:3006**, via det beprövade självständiga `build_lulea_sis_working_mask.py`. Ingen avverknings-API behövs.
- Identifierar de två officiella Norrbottensarkiven på nytt via Atom-flöden, läser ZIP-katalogerna med begränsade HTTP-range-anrop och öppnar deras verkliga GeoTIFF-filer direkt via GDAL.
- Kontrollerar källrastrens EPSG:3006. Använder **WarpedVRT** för riktig rasteromgridning och arealmedelvärde av källpixlar till exakt samma målgrid på 25 m EPSG:3006; enbart transformerade hörn eller bounds används inte.
- Väljer upp till åtta utspridda små samplingsfönster (128 × 128 celler) inom arbetsgeometrin. Redovisar antalet giltiga pixlar per omdrev, NoData-bortfall samt antal faktiska **parade celler** och geografiska provfönster med data från båda omdreven.
- Rapporterar råvärdenas minimum, p10, median, medel, p90, max och noll/negativandel per raster samt i den parade populationen. Beskrivande differenser beräknas **enbart i råa rasterenheter**; de kallas uttryckligen inte årlig tillväxt eller biologisk grundyteförändring.

**Urvalet är deterministiskt och icke-representativt**. Rasterceller är rumsligt beroende, och geografisk fönsterspridning är inte ett bevis för statistiskt oberoende. Arbetsgeometrin är inte en juridiskt verifierad kommungräns.

## Säkerhets- och kvalitetsspärrar

- GitHub Actions realjobb måste läsa minst 1 000 verkliga parade celler från minst två olika samplingsfönster och minst 1 000 giltiga celler per omdrev. Vid åtkomstfel eller otillräcklig datatäckning är utfallet **misslyckat**, inte ett godkänt test av källan.
- Ursprunglig råskala och fysisk enhet är fortfarande **inte verifierade**. Även om Skogsstyrelsens sammansatta ImageServer beskriver grundyta som m²/ha betyder det inte automatiskt att dessa ZIP-raster lagrar samma numeriska råskala.
- **Omdrev 1 (2008–2016) och omdrev 2 (2018–2025)** täcker olika skanningsperioder; exakt tidpunkt varierar geografiskt. Direkt differens mellan två pixlar får inte beskrivas som tillväxt utan att faktiska skanningsår, modellversioner, kalibrering och mellanliggande avverkningar analyserats.
- 2015 års artvolymer och SIS är separata modellerade produkter; förenligheten mellan grundyta och volym måste kontrolleras på samma datum och celler innan modellval.
- Ingen rekonstruktion av biomassa/volym för 2003 eller 2010 och ingen bakåtdatering av ålder 2025 i denna PR.

## Följande etapp

Verifiera rastervärdenas enhetsdefinition och skanningsår för Luleås aktuella delar. Därefter kan grundyta och SLU 2015-volym jämföras på samma 25 m-cellgrid, helst uppdelat efter skanningsår, NMD2018-skogsmask och registrerade avverkningar. Rekonstruktion med litteraturbaserad tillväxtmodell kräver fortfarande tidsrelevant ålder och övriga modellindata.
