# PR #191 – Visa verkligt beräknad trädslagskänslighet som separata linjediagram

## Verifierat underlag

PR #190 är mergad. GitHub Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46876440500 är godkänd. Den öppnade riktiga raster för SLU:s gran- och tallvolymer från **2010 och 2015**, de arkiverade biomassaprodukterna för **2015 och 2018**, NMD2018 och en verklig avverkningstidslinje.

Realdatakörningen matchade **164 281** 25m-celler efter krav på båda årens trädslagsdata, inklusive **163 101** utan registrerad avverkning 2011–2018. Just den senare delgruppens **medelgranandel** var **33,8125 % i den äldre 2010-modellen** respektive **33,9670 % i 2015 års produkt**. Skillnaden är **+0,1545 procentenheter**. Därmed är den genomsnittliga artfördelningen i detta begränsade urval snarlik, men det motbevisar inte stora lokala skillnader eller modelleffekter inom delgrupper. Detta är inte ett sannolikhetsurval och inte en officiell kommunandel.

## Nya diagram i Biomassatrend

Sidan `docs/biomass-trend.html#species-weight-sensitivity` får en ny **separat sektion** med:

1. **Fyra illustrativa biomassabanor 2003–2018:** från ankare **2015 och 2018**, med **2010 års** gran/tall-andel respektive **2015 års** gran/tall-andel på **samma faktiska celler**. 2015-ankaret har endast år **2003–2015**.
2. **Två känslighetsdifferenslinjer:** illustrativt beräknat alternativ med **2015-andel minus alternativ med 2010-andel**, separat per ankarsår, i ton torrsubstans per år.
3. Filter för fyra registrerade avverkningsklasser (grupper med noll celler tas bort) och tre redan befintliga antagna tillväxtscenarier (låg/bas/hög).
4. Läsbara textvärden för verkligt **matchad areal**, gamla och nya medelgranandelar, skillnad i **antagen** årlig biomassaökning och scenariokänslighet för **2003**.

**Webbkälla:** `docs/data/biomass_species_weight_sensitivity_190.json`. Den genereras **endast från ett godkänt realdatajobb** genom att den redan existerande #190-workflowfilen återberäknar riktiga raster och avverkningsdata när PR:en mergas till `main`. Den publicerar bara det granskade aggregerade JSON-resultatet i ett GitHub Actions-commit med `[skip ci]`; originala GeoTIFF-filer och SKS-geometrier publiceras inte. Under själva PR-granskningen saknas ännu publikt JSON och webbpanelen visar därför ärligt att resultatfilen inte publicerats.

## Tydliga tolkningsoch jämförbarhetsspärrar

- Den äldre 2010-modellens **trädslagsandel används här avsiktligt som historisk jämförelse**, aldrig som biomassa- eller tillväxtfacit. Inga 2010 års biomassavärden väljs som ankare.
- De biologiska koefficienterna är **antaganden** om bonitet, realiserad produktion och ton torrsubstans per m³sk. Fast lutning och linjära serier är algebraiskt givna och **inte uppmätt eller kalibrerad skogstillväxt**.
- 2015- och 2018-ankarna är olika modellerade biomassaprodukter. Deras fullständiga enhets- och komponentjämförbarhet måste fortfarande verifieras.
- Inga negativa biomassamodellvärden visas som faktisk biomassa 0; en negativ beräkning ger `null`.
- En cell utan registrerad avverkning är inte bevisligen orörd; avverkade grupper visas bara som **matematisk känslighet**, inte giltig historisk backcast.
- Detta piloturval är **inte samma geografiska kohort som den existerande versionsserien v1** och inte en skattning för hela Luleå. Diagrammen kan därför **inte jämföras numeriskt med v1 i diminishing-returns-beräkningen**, och någon v2-modell skapas inte automatiskt.

## Acceptanskriterier

- GitHub Actions kör `node --check` och kontrollerar att alla sex HTML-element och den nya JS-länken finns exakt en gång.
- Realdatatestet från #190 måste lyckas med verkliga originalkällor och minst 1 000 gemensamma celler med samma geografi och NMD2018-kontroller.
- Publiceringsjobbet kräver uttryckliga flaggor: `scenario_comparable_with_v1_original_population=false`, `2010_biomass_used_as_calibration_or_target=false`, `historical_2003_2010_biomass_published=false` och `new_versioned_biomass_v2_created=false`.
- Sidan vägrar läsa ett aggregat om dessa spärrar saknas, eller om gridens CRS/upplösning avviker från **EPSG:3006 25m**.
- Resultat baseras **enbart** på verklig, godkänd JSON efter merge, inte på fabricerade värden i frontend.

## Nästa steg

En ny beräknad `v2` får först introduceras när 2015-baserad artfördelning och alternativt gammalt artunderlag räknas på **samma exakt dokumenterade, representativa geografiska cellpopulation**, med korrekta historiska skogsmasker och tillväxtdata. För biologisk kvalitet krävs dessutom ålders- och ståndortsspecifik kalibrering samt en separat analys av avverkning och mortalitet. En avtagande förändring mellan modeller är inte samma sak som minskad avvikelse mot skogens verkliga förråd.
