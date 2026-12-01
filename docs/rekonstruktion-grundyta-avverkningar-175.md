# PR #175 – Registrerade avverkningar för datumparade grundyteceller med NMD2018-skog

## Utgångsläge: verkligt och granskat

PR #174:s GitHub Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46668937212 rapporterade **88 142** datumparade grundyteceller från Skogsstyrelsens omdrev 1/2 med metadataåren 2009 och 2018. Av dem var 31 300 NMD2018 trädtäckt skog, varav **31 250** hade positiv grundyta i båda omdreven. För dessa 31 250 var **medianen av råa cellvisa differenser +1,65**. För 6 526 positiva par inom tillfälligt trädlös skogsmark var motsvarande råmedian **+0,41**; inom övrig mark (15 521 par) **−0,63**. Enheterna är ännu inte verifierade som m²/ha för dessa ZIP-raster.

## Ny verklig avverkningskoppling

Den befintliga `scripts/pilot_matched_basal_area_scan_years.py` kompletteras med valfria argument `--harvest` (tillfällig källdata som GeoPackage) och `--harvest-layer`.

Arbetsflödet:
1. Använder projektets redan existerande `fetch_real_harvest_grid_2003_2018.py` för att hämta **verkliga polygoner från Skogsstyrelsens registrerade/identifierade avverkningar**, utan att spara källpolygonerna i GitHub och utan att publicera dem i artefakter.
2. Avverkningspolygonernas deklarerade CRS verifieras; geometrin reprojiceras till **EPSG:3006** och rasteriseras på de **faktiska 25-meterscellerna** som också bär NMD2018-klass och de två daterade grundytevärdena. Spatial filtrering begränsar datahantering per provfönster. Ingen geopandas används.
3. Använder **Avvdatum**, aldrig `Arendear`, som tidsattribut. Skiljer **2010–2017** (helt mellan de kända kalenderåren 2009 och 2018) från **2009/2018** (gränsår där skanningsdagen är osäker) och polygoner utan giltigt avverkningsdatum.
4. Tillåter flera registrerade polygoner med olika osäkerhetsklass på samma cell. Dessa klassas separat som blandade/tvetydiga. Inga sådana event kastas bort.
5. Räknar på exakt samma datumparade grundyteceller och delgruppen **NMD2018 trädtäckt skog med positiv grundyta i båda omdreven**: antal celler med registrerade avverkningar i de olika kategorierna och median/p10/p90 för de **råa parade grundyteskillnaderna**.
6. Realkörningen måste klara faktisk Skogsstyrelsen-källhämtning och alla strikt summerande korsklassningar. Om API:t stänger anslutningen ska realjobbet **misslyckas**, inte ersätta saknade polygoner med klass `no_registered_polygon`.

## Viktiga metodgränser

- **Inga registrerade avverkningspolygoner är inte samma sak som ingen faktisk avverkning.** Registret kan sakna anmälan, tidpunkt eller geometri. Klasserna beskriver endast vad som finns **registrerat**.
- Skanningsuppgifterna för 2009 och 2018 är kalendariska metadata från 2,5-km-rutor och behöver inte motsvara exakt dag för varje grundytecell. Därför räknas 2009 och 2018 inte som säkert mellanliggande avverkningar.
- Även om en cell varit skog 2018 och har positiv grundyta i två produkter har den inte därmed uppmätt oförändrad ståndortsstruktur. Gallring, kalibrering, beståndsblandning, stormsakador och metodförändringar kan ge skillnader.
- Original NMD2018 10-meters **kategoriska** raster hanteras som binära indikatorer **före** arealmedelvärdesomgridning till faktisk gemensam 25m EPSG:3006-grid. Endast sedan görs NMD-klassning per målcell.
- Studieområdet bygger på en **projektarbetsgeometri**, inte officiellt fastställd kommungräns, och provfönstren är inte ett sannolikhetsurval. Rapporterade andelar är alltså **inte** kommunstatistik.
- **Grundyterasternas fysiska enhet** och faktisk skillnad mellan modellgenerationerna är ännu inte fullständigt verifierade. Inga differenser divideras med nio eller kallas tillväxt m²/ha/år.
- **Ingen** rekonstruktion av biomassa eller kolförråd för 2003 eller 2010 utförs.

## Nästa steg

Efter verklig körning redovisas hur de **31 250 NMD2018 skogscellerna med positiv grundyta i båda omdreven** fördelas efter registrerade avverkningar och vilka råvärdesdifferenser som ses. Kontrollera samtidigt Skogsstyrelsens källproduktbeskrivning för fysisk enhet, och utvärdera om ett mer representativt skogsurval behövs innan någon modellerad årstillväxt härleds.
