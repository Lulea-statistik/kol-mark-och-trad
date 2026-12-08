# #246 – Registrerat Avvdatum relativt 2025 års laserskanningsdag för SGD3

## Syfte
#245 visade avsevärt lägre SGD3-biomassa på celler med registrerad avverkning 2019–2025. Detta är inte i sig en observerad avverkningseffekt, eftersom en avverkning kan ligga före eller **efter** laserskanningen i augusti–september 2025.

## Verkliga källor som återanvänds
- Skogsstyrelsens faktiskt registrerade avverkningspolygoner, `Avvdatum`, redan hämtade till temporärt GPKG i #189 och använda av #239. **Inte** ärendeår `Arendear`.
- Officiella skanningsdatum från **Omdrev 3, 2025**, publicerade i #243, utifrån `Datum` per **2,5 km indexruta**. Denna vektor är inte rastertjänstens band-8 `UnixDay` och kan inte ensam bevisa enskild biomassapixels observationsdatum.
- Arkiverade, kontrollsummeverifierade källutklipp för SLU2015, SGD2 samt verklig officiell SGD3 från #242. Exakt tidigare skogskohort från #237, #239, #244 och #245. Samma **EPSG:3006/25m rastergrid**.

## Implementerad analys
- `scripts/analyze_real_harvest_vs_sgd3_scan_dates_246.py`: rasteriserar verkliga originalavverkningspolygoner med `Avvdatum` 2019–2025 mot faktiska rasterceller med datum för omdrev 3. Klassar händelser till **före skanning (>30 dygn före)**, **efter skanning (>30 dygn efter)**, **inom 30 dygn** och **odatad**. Flera händelser kan förekomma i en cell; därför används bitmask där överlapp redovisas.
- `scripts/audit_sgd3_2025_scan_harvest_timing_246.py`: korsar tidbitsen med **exakta tidigare 89 068 cellerna** där både SGD3-biomassa och 2025-indexet finns och **de exakta 75 423 cellerna** utan registrerad avverkning med giltiga 2025-åldrar. Delar upp i `no_registered_2019_2025`, `before_scan_nominal_only`, `after_scan_nominal_only`, `within_30d_or_mixed` och `undated_polygon_or_no_matching_timing_flag`. Redovisar de tre biomassaprodukternas råa medelvärden inom identiska celler både **med** och **utan** krav på giltiga åldrar.
- Exakt geografisk rasterisering i **EPSG:3006** av hela avverkningspolygoner med `rasterio.features.rasterize`, ingen bbox-ersättning, och återanvända rastergeometrier, ingen geopandas.
- Resultat lagras efter grön riktig GitHub Actions-körning i `docs/data/biomass_sgd3_harvest_scan_timing_246.json`. Separat källdiagnostik och temporära GPKG/GeoTIFF lämnas inte kvar som publika datafiler.
- Minsta testkrav: exakt samma originalurval och fullständig exklusiv uppdelning; syntetiskt isolerat klassifikationstest i quick-jobbet.

## Metodreservationer
**Två särskilda tidsosäkerheter**: För det första är `Datum` laserskanningens datum för indexrutan, inte slutligt fastslagen källdag för SGD3:s biomassapixel. För det andra är `Avvdatum` ett registreringsmått för utförd avverkning; det är inte nödvändigtvis samma dag som varje berörd rasterpixel verkligen avverkades. En 30-dagars marginal är känslighetsval, **inte** officiellt deklarerad dateringsprecision.

Fler händelser eller odaterade event i samma cell kan ge osäker klass. Även gruppen utan registrering kan innehålla oregistrerad avverkning. Grupper med 2025-skanning behöver inte ha samma geografi eller beståndssammansättning som grupper utan skanning.

**Samma modellerade biomassaprodukters differenser är inte självständigt verifierad nettotillväxt**. Orsakssamband eller historisk tillväxtmodell v2 kan inte härledas enbart ur att händelsedatum föregår skanningen.

## Nästa steg
Om registrerade avverkningar som föregår skanningen visar stora negativa produktskillnader, medan de som följer efter skanningen inte gör det, ökar trovärdigheten för att mönstret främst handlar om beståndsförändring snarare än en allmän modellförskjutning. Jämför därefter inom strata efter ålder, trädslagsandel och bonitet, och använd rumslig blockvalidering för en verklig framåträkning i stället för att kalibrera mot samma celler som utvärderas.
