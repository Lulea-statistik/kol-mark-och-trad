# #266 – Vilka delar av Luleås skog har jämförbara biomassaprodukter 2015, 2018 och 2025?

## Faktiskt nytt målpopulationsresultat efter mergad #265
#265 gick igenom **alla** 25-metersceller i Luleås befintliga geografiska arbetsgrid (**EPSG:3006**) utan spatial stride eller 2025-ålders-/skanningsvillkor. Av totalt **7 926 380** gridceller inom arbetsmasken uppfyller **1 425 058** (89 066,125 hektar) den strikta NMD2018-skogsmasken (minst 99 % skog/known, högst 0,1 % hav/sjö-vattendrag). **1 315 639** celler saknar registrerad daterad eller odaterad avverkning 2003–2025. Detta är inte garantier för orörd skog eller kommunens juridiskt fastställda skogsareal.

Arealen fördelas enligt den **approximativa** GSHHG-kustavståndsmodellen på ett 100m EDT-grid:

| Avstånd till havet | Strikt skog, ha | Skogsceller |
|---|---:|---:|
| 0–1km | 18 637,8125 | 298 205 |
| 1–3km | 12 495,5625 | 199 929 |
| 3–10km | 25 219,25 | 403 508 |
| 10–25km | 23 864,125 | 381 826 |
| 25km+ | **8 849,375** | **141 590** |

Hela 25km+-zonen ligger norr om nordgränsen EPSG:3006 northing 7 300 000m. Därmed kan den inte ensam identifiera en ren nord–syd-effekt, men den ger möjlighet att analysera inlandets biomassatäckning.

## Faktisk ny analys – inte en ny biomassamodell
`scripts/audit_full_city_biomass_coverage_266.py` itererar samma **samtliga geografiska 25m-fönster som #265** och använder samma officiella 10m NMD-klasskällor och havs-/inlandsvattenindelning, klassade **före** full faktisk rastergridomprojicering. 2015 SLU Forest Map native 12,5m och 2018 SGD2/2025 SGD3 native 10m läses på det faktiska 25m EPSG:3006-gridet med explicit original-nodata och areamedelvärde, efter separat CRS-/upplösnings-/skalningskontroll. Även registrerade daterade och odaterade avverkningar används.

Inget urval bygger på giltig 2025-modellerad ålder, scan-index, trädslag eller ståndortsindex. Den nya datakontrollen omfattar:
1. **För varje havsavståndszon:** antal strikt skogsceller, antal giltiga modellproduktceller separat för 2015, 2018 och 2025, andelar giltiga, samtliga tre giltiga, samt alla tre giltiga och utan registrerade 2003–2025-händelser.
2. **För samma exakt parvis giltiga celler:** SGD2 minus SLU2015, SGD3 minus SGD2, SGD3 minus SLU2015 i **ton TS/ha**. Medelvärden för endast de individuellt giltiga populationerna och för den gemensamma produktpopulationen redovisas åtskilt.
3. **För varje nord/syd-del och geografiskt 20km-block:** motsvarande antal, bortfall och produktkontraster, så att man kan avgöra om den norra delen och inlandet har jämförbar produktdatatäckning eller om frånvaron av data bestämmer resultatet.
4. **Strikt maskinell slutenhet mot publicerad #265:** exakt 1 425 058 skogsceller och 1 315 639 utan registrerade händelser samt identiska klassantal i alla fem kustzoner. Om datatäckningen eller masken skiljer sig från #265 STOPPAS publiceringen.

` .github/workflows/pilot-same-cell-species-biomass-189.yml` kör analysen på **verkliga** tidigare nedladdade biomassaprodukter i den redan etablerade GitHub-miljön och publicerar `docs/data/biomass_full_city_biomass_coverage_266.json` som artifact + PR-commit efter verifiering.

## Vetenskapliga begränsningar
- **Detta är inte biologisk tillväxt**. Produktkontraster mellan SLU2015, SGD2 och SGD3 kan bero på metodgeneration, scanningsdatum, komponentdefinition, avverkning, verklig tillväxt och modellfel.
- Ingen giltig 2025-produkttäckning innebär inte att skogen saknar biomassa. Produktfrånvaro måste redovisas.
- NMD2018-klassad strikt skog garanterar varken faktisk strandlinje eller samma markklass 2015/2025.
- Kustavståndsgridet är ett **100m approximativt distanstest** från #265, inte exakt strandgeometri närmare än enskilda rastergränser.
- Ingen faktisk täckning är bevis på oberoende fältvalidering. Fysisk biomassaversion v2 och regressionsmodell M4/M5 godkänns inte av dessa jämförelser.

## Beslutsgrind efter verklig körning
Om den gemensamma täckningen över inlandet och flera norra geografiska 20km-block är god kan nästa test genomföra **blockvaliderad och jämförbar kust-/nord–syd-produktkontrast** på den breda populationen med fasta mark-, art- och baslinjestrata. Om 2025 saknas systematiskt måste detta synliggöras, inte korrigeras med framtidsläckage eller dold interpolation. Oberoende fältankare krävs fortfarande för att kalla någon skillnad biologisk tillväxt.
