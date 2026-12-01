# PR #174 – Särredovisa faktisk 2018-skog i datumparade grundytevärden

## Verifierat realdatautfall

PR #173:s GitHub Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46667264429 slutfördes med godkänt realdatajobb. Totalt **88 142** datumparade 25-metersceller (2009 respektive 2018 i metadata). NMD2018-klass på exakt dessa celler:

| Klass enligt NMD2018 | Antal celler |
|---|---:|
| Skog med trädtäckning 2018 | 31 300 |
| Tillfälligt trädlös skogsmark 2018 | 7 223 |
| Övrig mark 2018 | 49 134 |
| Blandad klass 2018 | 485 |
| Saknat/partiellt NMD-värde | 0 |

Alltså är **55,7 % av alla datumparade grundyteceller klassade som annan mark** år 2018. Därför kan tidigare medianer över hela urvalet inte beskrivas som skogens förändring.

Den tidigare rapporten för PR #173 beräknade redan *råa grundyteskillnader för positiva värden i båda omdreven per NMD-klass*, men de detaljerna visades inte i Actions-körningens korta konsollogg. De får inte antas vara lika med medianen +0,64 för hela delpopulationen med positiv grundyta.

## Utökad empirisk redovisning

`scripts/audit_nmd2018_forest_basal_differences.py`:

1. Läser enbart **den faktiska aggregerade JSON-rapporten** från den godkända rasterkörningen, utan att skapa syntetiska observerade värden.
2. Verifierar att alla fem marktäckeklasser summerar till samma **88 142** datumparade celler som källan. Antalet med positiv grundyta i båda omdreven ska också summera över klasserna.
3. Visar **för varje NMD2018-klass** antal celler, antal positiva i båda omdreven, andel positiva inom klassen samt median och p10/p90 för de **cellvisa råvärdesskillnaderna bland enbart positiva par**.
4. Redovisar skog med trädtäckning 2018 som separat huvudkategori och tillfälligt trädlösa celler som en annan. Det geografiskt snedfördelade provet är inte en kommunskattning.
5. Skriver bara aggregerad QA i artefakt, och skriver nyckeltal per klass till Actions-loggen så att resultaten kan kontrolleras utan rågeodata.

## Vad detta inte visar

- NMD2018 visar marktäcke **2018**, inte nödvändigtvis 2009. Ingen klass utan avverkning säger att ett bestånd varit oförändrat.
- Grundyteråvärdenas fysiska enhet och produktens kalibrering/skalning är fortfarande inte fullt verifierade.
- Metadataår för laserskanning per 2,5 km-ruta är inte säkerställd **exakt insamlingstid för varje 25-meterspixel**.
- Rå differens mellan omdrev är **inte biologisk tillväxt**; slutavverkning, gallring, väder och modellskillnader är möjliga förklaringar.
- Inga faktiska avverkningspolygoner 2009–2018 har kopplats till just dessa celler i denna körning. Det tidigare instabila SKS-API:et får inte ersättas med antagandet om noll avverkningar.
- Ursprunglig NMD2018 10-metersklassning görs före riktig arealmedelvärdesomgridning av *hela rastergridet* till 25 m EPSG:3006 med samma transform som grundytecellerna. Ingen geopandas används.
- Arbetsgeometrin är inte officiell Luleågräns; resultatet är inte representativt för hela kommunen.
- Ingen historisk biomassa 2003 eller 2010 beräknas.

## Nästa steg

Efter kontroll av de faktiska skogsstratifierade positiva paren: analysera registrerade avverkningar från 2009–2018 på samma verkliga 25 m EPSG:3006-celler och knyt resultaten till NMD2018-klass och skanningsmetadata. Fortsatt verifiering av grundytans m²/ha-enhet och modellversion är ett eget stoppvillkor innan årsvisa modeller.
