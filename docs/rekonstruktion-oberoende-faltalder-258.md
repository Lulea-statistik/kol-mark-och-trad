# #258 – Pröva oberoende fältreferens för beståndsålder efter #257

## Beslut efter verifierad #257
**59 224 identiska celler** har modellerad ålder 2000, 2005 och 2010. I #257 ligger 2005 års åldersprodukt i medeltal **−13,077 år** från den aritmetiska mittpunkten mellan 2000 och 2010; **44 099 celler** har negativ avvikelse. RMSE är **26,085 år**. I den äldsta åldersgruppen (2010-ålder 140–199 år) är medelavvikelsen **−38,944 år**. Resultatet visar en systematisk produktkontrast men kan inte visa vilken produkt som är sann.

Det är **inte motiverat** att bygga ännu en åldersmodell eller fysisk M4/M5 genom att justera 2005 eller 2010 för att matcha varandra. Vi behöver en oberoende åldersreferens.

## Faktisk redan känd fältkälla
SLU publicerar `swe_nfi_plotdata2.xlsx` med **2007–2025 års tillfälliga Riksskogstaxeringsprovytor**, tidigare nedladdad och rubrikgranskad inom #206–#208. De verifierade kolumnerna omfattar bland annat `Year`, `Inventory_Date`, `StandAge`, `SiteIndex`, `SISpecies`, `DwStem`, `DwBranch`, `DwRootStump`, koordinater och stamantal. Information i SLU:s metod-PDF förklarar att ålder över 100 år **är toppkodad 101**, vilket utesluter direkt validering av finare ålder i den äldsta skogen. Från 2007 finns fältdata – **inte från 2000 eller 2005**.

Officiella källor:
- https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/
- https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf
- https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/riksskogstaxeringens-ytdata/

## Vad detta steg faktiskt gör
`scripts/audit_nfi_field_age_availability_258.py` hämtar och analyserar **verkliga Excelrader**, inte enbart tidigare rapporter. Validerar konkret SLU-schema och summerar **enbart nationella antal provytor per inventeringsår, fältåldersklass och tre nominella ±2-årsfönster kring 2010, 2015 och 2018**. Den publicerar inte provyte-ID, koordinater, råvärden eller en kommunal skattning. `.github/workflows/audit-nfi-field-age-258.yml` kör ett isolerat kodtest och verklig arbetsbok, och publicerar en kontrollerad JSON som Actions-artifact.

## Nästa verkliga fälttest efter denna täckningskontroll
1. Kontrollera provytors avstånd till relevanta rasterceller, fältinventeringsdatum och säkra ursprungs-CRS (Riksskogstaxeringens metadata anger SWEREF99 TM); inga antagna geografiska överlapp.
2. Avgör med SLU vilka provytor som användes för träning av historiska ålderskartor. **En fältprovyta som redan använts i kNN-modellens träning är inte oberoende valideringsdata.**
3. Utför separat anonymiserad validering med faktisk provytålder, matchat inventeringsår och samma rasterobservationstid, stratifierad efter ålder, trädslag och geografiskt block. Ingen publikation av detaljerade provytepositioner.
4. Rapportera skillnad mot modellprodukten i rätt skala och undvik att estimera kommunmedel från fjärranalysvalideringsurvalet.
5. För åldrar över 100 år: be om tillgång till **icke-toppkodad** och tillräckligt oberoende fältålder eller annan valideringsmetod.

## Stoppgrindar
Publicerade nationella provyteantal innebär **inte** att provytorna täcker Luleå, att de går att matcha med historisk källtid, att träningoberoende är verifierat eller att en biologisk tillväxtmodell nu är validerad. M1 är fortsatt endast en produktbenchmark. Fysisk biomassaversion v2 och regressionsmodell M4/M5 är inte godkända.
