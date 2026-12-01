# PR #163: jämför SIS-värden och trädslagsvolym på identiska 25-metersceller

**Analysstatus 2026-12-01: metod och Actions definierade; resultat kräver godkänd verklig körning.**

## Verifierade tidigare utfall

- PR #162, GitHub Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46640515780: 43 416 giltiga SIS-tallceller (median råvärde 19) och 43 528 SIS-granceller (median råvärde 18) från högst 8 små samplingsfönster. Dessa är **råa värden**, inte verifierade H100-meter.
- PR #157 visade intern summakonsistens mellan SLU 2015:s totalvolym och tall+gran+löv på 184 102 skogsceller i ett separat diagnostiskt urval.
- Skogsstyrelsen publicerar produktbeskrivningen **Ståndortsindex 2025** på https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/skogsstyrelsens-geodata/ . Produktens exakta ekvation, tidsmässiga relevans och numeriska skalning har **inte** verifierats mot dessa raster.
- Skogsstyrelsens/Sveriges äldre boniteringssystem beskriver ofta SI som H100 i meter, men det bevisar inte automatiskt att den här GeoTIFF-produktens råpixelvärden är direkt H100 i meter.

## Ny pilot

`scripts/pilot_sis_2015_species_volume_pairs.py` gör på en **gemensam faktisk 25 m EPSG:3006-grid**:
1. Bygger rasteriserad tillfällig Luleåmask från projektets EPSG:4326-arbetsgeometri, helt utan Skogsstyrelsens avverkningstjänst.
2. Öppnar SIS Tall/Gran GeoTIFF i officiella ZIP-filer via GDAL och läser två SIS-serier i små geografiskt utspridda fönster.
3. Öppnar SLU 2015 `TallVol_leaf.tif`, `GranVol_leaf.tif`, `LovVol_leaf.tif`, `VolTot_leaf.tif`.
4. Gör riktig GIS-omgridning med WarpedVRT till gemensam 25m EPSG:3006 för alla källraster (SIS: närmaste granne; volym: medelvärde). Nodata och giltiga celler jämförs på exakt samma pixlar.
5. Behåller bara parade celler med positiv 2015-totalvolym och intern trädslagsvolymsummering inom max(1 rå enhet, 5%).
6. Delar celler i tallvolymsdominerade, granvolymsdominerade och övriga; beräknar SIS-raw median/p10/p90, respektive artvolymsandel och enkel diagnostisk Pearson-korrelation.

**Detta mäter endast association mellan olika modellprodukter.** Det är inte fältvaliderad bonitet, faktisk artsammansättning, historisk ålder, tillväxt, kausal effekt eller skattning för hela kommunen.

## Beslutsgränser

- Om parade källvärden inte kan läsas eller det finns högst 1 000 jämförbara celler underkänns realjobbet.
- Om SIS korrelerar med volymandel betyder det inte att SIS 2025 förklarar volym 2015 kausalt: geografiska och skogliga skillnader kan förklara båda.
- Om underlaget ser rimligt ut är nästa steg att läsa originalproduktbeskrivning och avgöra om **fysisk SI-enhet och modellens tidsrelevans** verkligen är dokumenterade. Därefter prövas grundyta och daterad ålder för att kunna välja litteraturbaserad tillväxtmodell.
- Avverkningar och NMD2018 har **inte** lagts till i denna begränsade SI-volympilot. Den bör inte användas som kommun- eller skogsarealskattning.
- Ingen 2003/2010-biomassa eller -volym räknas fram, och SLU 2010 behandlas inte som facit.
