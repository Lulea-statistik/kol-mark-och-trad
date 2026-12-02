# PR #188 – Trädslagsandel från 2015 utan 2010 som indata

## Verifierat efter PR #187

Versionsregistret `docs/data/backcast_model_versions.json` innehåller numera en numerisk version **v1 från PR #185** och två utvärderade ändringar **PR #186 och #187, vardera 0 ton TS**. Detta betyder att de senare förbättrade visualiseringarna inte ändrade den befintliga illustrativa biomassamodellen.

Den aktuella v1-modellen bygger på antagen årlig nettotillväxt och modellerad gran-/tallvolymskvot från **2010**. Att 2010 inte är ett påtvingat facit betyder alltså **inte** att modellens parametrar är helt oberoende av det äldre 2010-underlaget. Den beroendekedjan behöver brytas.

## Ny verklig datakontroll

`scripts/pilot_independent_2015_species_share_188.py` läser **bara** följande fyra verkliga SLU Skogskarta 2015-raster:

- `TallVol_leaf.tif`
- `GranVol_leaf.tif`
- `LovVol_leaf.tif`
- `VolTot_leaf.tif`

CRS och cellstorlek måste verifieras i de faktiskt öppnade rasterfilerna: **EPSG:3006**, ursprungligt rutnät **12,5 m**. Alla fyra omräknas till **samma faktiska 25m EPSG:3006-grid** med full `WarpedVRT(Resampling.average)`. Detta görs i Python före statistikberäkning, inte genom transformerade rastergränser.

Per geografiskt vald fönstergrupp beräknas granandel:

`granandel_2015 = GranVol_2015/(GranVol_2015 + TallVol_2015)`

Villkor: alla fyra rasterkomponenterna giltiga och icke-negativa, totalvolym > 0, gran + tall > 0 och summan av tall/gran/löv ska överensstämma med totalvolym inom tolerans `max(1 råvolymenhet, 5 % av totalvolymen)`. **NoData är aldrig 0.** Lövvolym exkluderas från kvotens nämnare avsiktligt men är med i kontrollen mot totalvolym.

Två **separata, icke-slumpmässiga urval** kontrolleras:
1. **Geografiskt utspridda fönster** (uniformt urval längs arbetsgeometrins kandidatlisteordning, inte sannolikhetsurval);
2. **Artbalanserade fönster**, med både gran- och talldominerade delytor.

För båda urvalen redovisas antal giltiga 25m-celler, median/medel, P10/P90 för granandelen, decilklasser 0–10 % … 90–100 %, areal inom **just piloturvalet**, valda fönster och fördelning per fönster. Pilotens tillfälliga arbetsgeometri är **inte officiell kommungräns**; detta är **inte** en representativ hektar- eller trädslagsandel för hela kommunen.

2010 års biomassa och trädslagsraster läses **inte**. 2025 års ålder eller antaganden om 2018 års trädslag används inte heller.

## Varför detta inte skapar biomassamodell v2 än

v1:s biomassascenariokohorter har definierats efter 2010 års modellerade ålders- och gran/tall-klasser. Det nya piloturvalet är **inte samma exakta geografiska cellpopulation**. Att direkt byta granandel från det nya piloturvalet och redovisa skillnaden mot v1 i ton TS skulle blanda ihop **parametrisering med förändrat geografiskt urval**, vilket motsäger versionsjämförelsens beslutsregler från PR #185–187.

Dessutom:
- Pilotens urval saknar en NMD2018-skogsmask och har inte uteslutit alla registrerade avverkningar; därför redovisas detta uttryckligen som en **rå trädslagsdiagnostik**, inte en genomarbetad tillväxtpopulation.
- 2015 års modellerade tall/granvolymer är inte fältobserverade bestånd eller verifierade fysiska tillväxtfunktioner.
- Bonitet/SIS är **inte** realiserad årlig nettotillväxt; trädslagsspecifik ålder/gallring och regional tillväxtfunktion saknas fortfarande.
- 2010 får vara historisk jämförelsepunkt när en senare modell väl finns, **inte** facit.

## Nästa steg för verkligt v2

1. Beräkna **2015- och 2018-ankare samt 2015-baserad granandel på exakt samma 25m-celler** under gemensamt giltig skogsmask och kontrollerad registrerad avverkningshistorik.
2. Jämför valda parameterkurvor från v1 och nytt 2015-baserat scenario på denna **identiska** population. Dokumentera avvikande 2010-års-grupper och de celler där gamla modeller är NoData.
3. Separera skillnad p.g.a. **trädslagsandel** från skillnad p.g.a. **beståndsålder, tillväxtfunktion eller urval**.
4. Tillåt en verklig numerisk v2-linje i versionsdiagrammet **först efter att samma-populationskontrollerna är uppfyllda**; inga låtsasvärden eller automatiskt förväntat trendbrott.

## CI-kontroll

- Syntetiskt kodtest bekräftar korrekta granandelar, noll/nodata och closure.
- Verkligt GitHub Actions-jobb öppnar fyra originalfiler och kräver käll-CRS och cellstorlek, minst 1 000 verkliga celler i respektive urval, minst åtta fönster och konsistenta klasssummor.
- Bara aggregerad QA + maskproveniens bifogas som Actions-artefakt, aldrig fulla källraster.
