# PR #196 – Modellprodukternas förändring i avverkningsområden jämfört med en referensgrupp

## Föregående verifierade resultat

PR #195 är mergad. Källfilen `docs/data/biomass_preharvest_reference_195.json` finns på `main`. Analysen visade **1 212** unika celler på 25m EPSG:3006 med registrerad avverkning 2016–2018 och modellerad biomassaskattning för 2015 och 2018. Alla avverkningar bygger på verkligt registrerat `Avvdatum`; det modellerade stående förrådet 2015 är **inte den biomassa som faktiskt avverkades**. För avverkningsår 2018 var motsvarande modellerade biomassasumma 2015 cirka 7 514 ton TS jämfört med cirka 885 ton TS 2018. Den stora produktskillnaden får inte utan kontroll tolkas som 6 629 ton avverkad biomassa.

## Nästa faktorkontroll

Denna PR återanvänder exakt samma verkliga källraster och pilotpopulation som PR #195. Källornas CRS och ursprungliga rasterstorlekar är fortfarande explicit kontrollerade; samtliga volym- och biomassaprodukter omsamplas till samma faktiska **25m EPSG:3006**-grid; NMD2018:s 10m-klasser kategoriseras före arealomräkning. Ingen geopandas används.

**Referensgrupp:** Alla gemensamt giltiga celler utan registrerad avverkning 2011–2018. Denna grupp är inte garanterat opåverkad; annan skogshistoria kan förekomma.

**Händelsegrupper:** Celler med registrerad avverkning under 2016, 2017 respektive 2018, utan registrerad avverkning 2011–2015 och utan odaterade händelsepolygoner.

Båda delarna delas in efter samma tio *modellerade* granandelklasser år 2015. För varje klass beräknas kontrollgruppens kvot mellan dess modellerade biomassasumma 2018 och 2015. För en avverkningsgrupp beräknas en **referensprodukt** genom att multiplicera gruppens modellerade förråd 2015 med kontrollgruppens kvot för artklassen. Klasser utan tillräckligt stöd (mindre än 30 kontrollceller eller noll i referensens 2015-förråd) flaggas som exkluderade.

**Diagnostisk differens:**

`modellproduktdifferens = modellbiomassa 2018 på avverkningsceller − referensprodukt 2018 enligt kontrollkvot`

Beräkningen ger en *differens mellan modellerade rasterprodukter*, inte avverkad biomassa. Den är inte en återväxtmodell, mäter inte intensitet och representerar inte hela Luleå.

### Varför detta inte är en kausal kontrollstudie

- Kontrollernas **modellartklass** är densamma, men deras beståndsålder, totalvolym, bonitet, faktisk ståndort, lokal klimatzon, tidigare gallring och geografiska läge har **inte matchats**.
- Skog utan registrerad avverkning kan ha avverkats utan motsvarande registrering.
- Raster 2015 och 2018 kan skilja sig i biomassakomponenter, kalibrering och modellfel trots samma deklarerade enhet ton TS/ha.
- Den faktiska **skanningsdagen** 2018 är ännu inte kopplad till det individuella `Avvdatum`. Om avverkning registrerats efter skanning kan 2018 års produkt fortfarande visa förrådet före händelsen.
- Celler med flera registrerade avverkningsår kan ge dubbelräkning. PR #195 verifierade inga sådana i den aktuella pilotgruppen men multipliciteten testas fortsatt.
- För små händelsegrupper, särskilt 2016 (17 celler), är resultatet mycket känsligt för enskilda modellvärden. Kvotbaserad standardisering säger inget om statistisk osäkerhet.
- Inga målår 2003–2010 rekonstrueras och ingen v2-modell skapas.

## Webbvisning

En ny separat sektion på `docs/biomass-trend.html#harvest-model-product-difference` visar skillnader per registrerat avverkningsår, med antal celler med/utan tillräckligt stöd, modellerad 2018-biomassa på de celler som har stöd, kontrollgruppsjusterad modellreferens och differens.

**Statusmatrisen för faktisk avverkad biomassa ska fortfarande visa ”Nej”.** Resultatet ger ett relevant men otillräckligt metodtest inför nästa steg: matcha historiskt daterad ålder, totalvolym, ståndortsindex och faktisk händelse-/skanningstidpunkt, eller inhämta oberoende uppgifter om uttagen virkesvolym och restförråd.

## CI, publicering och redovisningssäkerhet

Den verkliga rasteranalysen `scripts/pilot_same_cells_2015_species_biomass_189.py` kompletteras med kontroll- och händelsegrupper per artklass. Alla grupper måste exakt summera till föregående granskade källpopulation. `scripts/audit_harvest_model_product_discrepancy_196.py` avvisar saknade metodflaggor, felaktig gruppindelning, icke-finita kvoter, dubbelräknade populationer och påståenden om kausal skattning.

Workflow kör verkliga källraster på nytt och checkar in den **verifierade aggregerade JSON-filen i PR-branchen före merge**. PR-testets godkännande måste också följas upp med att filen verkligen finns i PR-diffen, och senare på `main`. Inga originalraster eller SKS-geometrier publiceras.
