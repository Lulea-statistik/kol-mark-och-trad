# PR #200 – Korrigera källvägen för ståndortsindex tall/gran i Norrbotten

## Problem identifierat efter mergad PR #199

PR #199 är mergad, dess båda tester har lyckats, datafilen `docs/data/biomass_age_si_readiness_199.json` finns på `main` och båda JavaScript-sektionerna från PR #198/#199 är bevarade.

PR #199:s direkta källförsök med `https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/sis/SGD2_SIS_tall.tif` och motsvarande gran **kunde inte metadata-verifieras**. Det är viktigt att **detta inte innebär att ståndortsindex för Luleå saknas**: projektet innehåller sedan tidigare separata underlagskontroller av Skogsstyrelsens länsvisa SIS-arkiv i Norrbotten.

De faktiska officiella SIS-flödena är:
- Tall: `https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISTall.xml`, länsarkiv `sks_SISTall25.zip`.
- Gran: `https://geodpags.skogsstyrelsen.se/geodataport/feeds/SISGran.xml`, länsarkiv `sks_SISGran25.zip`.

Filerna nås genom Atom-katalog och länsvisa ziparkiv. Dessa källor är **inte automatiskt samma produkt eller version** som PR #199:s oprövade direkta SIS-adresser; identitet får inte antas. Projektets tidigare källkontroller har separata skript för ZIP-struktur, rasterhuvuden och begränsade råpixelprov. De använder EPSG:3006 och explicit spatial omsampling till analysens verkliga rutnät.

## Nya konkreta verifieringar

`scripts/reconcile_norrbotten_sis_sources_200.py`:

1. Läser **faktiskt publicerade** PR #199-revisionsdata som källunderlag.
2. Läser en **ny aktuell verklig körning** av `scripts/audit_sis_norrbotten_raster_headers.py`, som slår upp varje exakt länsarkiv via officiellt Atom-flöde, läser central katalog med begränsade HTTP-range-requests och öppnar själva GeoTIFF-medlemmen med GDAL.
3. Kontrollerar källans CRS (**EPSG:3006**), enbandsraster och giltig NoData, när fjärråtkomsten tillåter det. Eventuella fel rapporteras ärligt, utan syntetiska ersättningsvärden.
4. Redovisar för **tall** och **gran** om länsarkivets verkliga originalhuvud kunde läsas **separat från** 199 års misslyckade direkta GIS-adress.
5. Behåller explicit `physical_units_verified=false`, `observation_year_verified=false`, `valid_as_historical_growth_function=false`, `direct_and_county_product_identity_proven=false`. Inga historiska biomassavärden eller åldrar skapas.

Nytt resultat `docs/data/biomass_sis_source_reconciliation_200.json` checkas in i PR-branchen **efter** godkända verkliga källkontroller. Sidan `docs/biomass-trend.html#age-site-readiness` får ett nödvändigt metodförtydligande som hindrar tolkningen av ”fel direktadress” som ”SIS saknas i Luleå”.

## Vad PR:n INTE gör

- Ingen full rasterreprojektion av SIS/ålder till biomassakohortens **183 407** giltiga celler. Det är nästa faktiska pixelanalys, och dess källupplösning/CRS måste verifieras då.
- Inga antaganden om produktens verkliga fysiska SIS-enhet eller skannings-/modelleringsår.
- Ingen användning av åldersmodeller från 2025 som 2015/2018-års observationer.
- Ingen bonitetsberoende skattning av tillväxt, faktisk avverkad biomassa eller v2.

## Beslutskriterium inför nästa steg

Endast om Norrbottens ursprungliga tall- och gran-SIS är källverifierade och cellvis läsbara kan vi gå vidare med att pröva värdena i **samma EPSG:3006 25m-population** som PR #189–198. Även då måste fysisk tolkning, tidsrelevans, ålderskalibrering och källoberoende verifieras före historisk biomassarekonstruktion.

För detta steg är modellen fortfarande tydligt **Beståndsålder: Nej; cellvis bonitetsbaserad tillväxt: Nej**.
