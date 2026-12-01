# PR #162: pilot för verkliga SIS-rastervärden i Luleå

## Verifierat utgångsläge

PR #161, GitHub Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46638409230 , verifierade GIS-headers för `sks_SISTall25.zip` och `sks_SISGran25.zip`: båda GeoTIFF-filerna rapporterar **EPSG:3006**, **10 × 10 m** och godkända kontroller av band och NoData. Fysiska värdeenheter och tidskoppling är fortfarande **inte verifierade**.

## Vad piloten gör

- Bygger en **tillfällig 1-bands kommunmask** från `docs/data/lulea_boundary.geojson`, vars deklarerade EPSG:4326 granskas och vars polygon transformeras till 25 m EPSG:3006 med riktig rasterisering per fönster. Källan är uttryckligen en **arbetsgeometri**, inte en juridiskt verifierad kommungräns. Ingen hämtning av SKS avverkningsdata utförs i SIS-piloten.
- Hämtar URL:er till rätt officiella Norrbottensarkiv via Atom och väljer exakt GeoTIFF-medlem per trädslag.
- Läser verkliga rastervärden genom GDAL `/vsizip//vsicurl/`; inga fullständiga ZIP-filer eller originalraster publiceras.
- Kontrollerar källans CRS, band och NoData. Reprojicerar med WarpedVRT till **faktiskt 25 m EPSG:3006-grid** före sampling. Eftersom SIS är en modellbaserad cellvariabel används nearest i denna diagnostiska pilot, inte en outtalad interpolerad biologisk skattning.
- Väljer högst åtta deterministiskt utspridda små fönster inom kommunmasken och redovisar per trädslag antalet giltiga celler, täckning och råvärdenas minimum, p10, median, medel, p90, max och nollandel.

**Urvalet är INTE en representativ areal- eller kommunskattning.** Råa SIS-rastervärden får inte utan källverifiering beskrivas som meter eller H100. Båda trädslagens källvärden jämförs inte på en fysisk skala innan produktens variabeldefinition och skalning är säkrad.

## Godkännandekriterier

CI innehåller snabbtest på syntetiska sammanfattningsvärden och realdatakörning. Realkörningen ska **misslyckas** om inte minst ett faktiskt giltigt SIS-värde kan läsas för både tall och gran. Den exporterar enbart aggregerad QA-JSON och inga GIS-raster.

## Efter en lyckad körning

1. Kontrollera fysisk SI-definition och modellens tidsmässiga giltighet i Skogsstyrelsens metodbilaga. Ståndortsindex kan vara relativt stabilt, men den givna kartprodukten behöver inte beskriva samma skogstillstånd 2003.
2. Pröva avvikelse och datatäckning i fler geografiskt spridda celler och med NMD2018-skogsmasken. Undvik att kalla SI-råvärden bonitet eller faktisk tillväxt.
3. Först när SI är semantiskt verifierat kombineras det med 2015 års tall/gran/löv-volym och en tidsrelevant ålders- och grundytemodell.
4. Redovisa ej rekonstruerbara skogsbestånd separat; ingen historisk 2010-modell används som facit.

**Denna PR beräknar inte historisk volym, biomassa eller kolförråd 2003/2010.**

## Felrättning efter första körningen

Den första Actions-körningen https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46638741150 misslyckades **innan SIS-rastren lästes**. Orsaken var att det tidigare arbetsflödet i onödan anropade Skogsstyrelsens avverkningstjänst vid byggandet av kommunrutnätet. Tjänsten stängde anslutningen utan svar. Nytt script `scripts/build_lulea_sis_working_mask.py` bygger rastermasken enbart från projektets lokala GeoJSON, och `pilot_sis_lulea_pixel_values.py` kräver nu ett enbands EPSG:3006-maskraster. Utan SIS-värden för båda trädslagen ska realjobbet fortfarande misslyckas. Det föreligger ingen SIS-observation från den första misslyckade körningen.
