# PR #179 – Hur känslig är grundyteskillnaden för 25 till 50 meters aggregation?

## Utgångsläge och blockerad bildtjänst

PR #178:s verkliga GitHub Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46831901047 var **grön därför att ett HTTP 401-svar korrekt hanterades som ett åtkomsthinder**. Statusen blev `BLOCKED_RASTER_SERVICE_AUTHENTICATION_401_NOT_VERIFIED`, inte godkänt avläst tjänsteband. Den dokumenterade tjänsteenheten m²/ha för band 3 och tidsbandet UnixDay kan ännu **inte** jämföras numeriskt med original-ZIP. Ingen hämtning av pixelvisa UnixDay-datum har lyckats.

PR #177 kontrollerade däremot original-ZIP-källorna direkt och fann **12,5 m källcell för omdrev 1** och **10 m för omdrev 2**, scale=1, offset=0 och avsaknad av fysisk band-enhetsangivelse. Äldre jämförelser använde samma EPSG:3006 25m-rutnät genom WarpedVRT. Dessa rastervärden måste fortfarande beskrivas som **råenheter**.

## Vad detta steg faktiskt prövar

Den existerande realdatapiloten `pilot_matched_basal_area_scan_years.py` kompletteras med en **nästlad 25m/50m-aggregationskänslighet**, utan kontakt med den blockerade ImageServer.

För **exakt fyra av fyra intilliggande 25-metersceller** krävs:

1. Entydigt skanningsmetadataår i båda omdreven, identiskt inom blocket.
2. Giltig och **positiv grundyta i båda originalprodukterna** efter korrekt EPSG:3006 25m-WarpedVRT.
3. **Trädtäckt skog enligt NMD2018** för var och en av de fyra cellerna. De ursprungliga 10m-klasserna behandlas som binära indikatorer innan de förs till 25m med arealviktad reprojicering.
4. **Ingen registrerad Skogsstyrelsen-avverkningspolygon** berör någon av de fyra cellerna. Detta är inte bevis för att avverkning faktiskt saknats.

Den parvisa råvärdesskillnaden för vart och ett av de fyra 25m-pixelparen jämförs med medelvärdet av samma fyra differenser i ett nästlat **50m-analysblock**. De fyra 25m-cellerna och deras 50m-block täcker därmed **exakt samma geografiska provyta**. Redovisningen innehåller antal hela block och provfönster, median/medelvärde samt 10:e/90:e percentiler för 25m-differenserna och för 50m-blockens area-medel.

**Viktigt:** Detta är ett test av en **nästlad aggregering av 25m-analysresultat**, inte en oberoende direkt omprojektion av de två olika ursprungsrastren till ett nytt riksgemensamt 50m-rutnät. Blocken utgår från samma arbetsmaskens pixelorigin; resultaten kan därför påverkas av rutnätsankring och kravet på fyra av fyra intakta skogsceller.

Om urvalet inte omfattar minst 20 giltiga 50m-block i minst två provfönster underkänns realjobbet. Resultat utanför dessa hela block får inte blandas in i direkta 25/50m-jämförelsen.

## Bevarade metodgränser

- Stoppvillkoret från PR #178 kvarstår: ingen verifierad likhet mellan tjänstens band 3 och ZIP, och ingen fysisk enhet på original-GeoTIFF.
- Inga differenser här kallas `m²/ha`, `m²/ha/år` eller biologisk tillväxt.
- NMD2018 identifierar 2018 års marktäcke, inte säkert 2009 års. Även om samtliga fyra celler visar skog 2018 och inga avverkningspolygoner registrerats är tidsserieantagandet osäkert.
- Skogsstyrelsens avverkningspolygoner är inte ett fullständigt facit över skogliga ingrepp.
- Provfönstren är geografiskt valda, inte ett sannolikhetsurval för hela kommunen. Projektets arbetsgräns är inte officiell kommungräns.
- De cirka nio åren mellan laserskanningarnas metadataår får inte betraktas som exakt antal växtsäsonger eller antas ge en linjär grundyteförändring.
- Ingen historisk biomassa 2003/2010 eller årlig tillväxt estimeras.

## Nästa metodsteg

Om 25m och nästlat 50m ger tydligt skilda differensfördelningar bör vi undersöka **blockankring och heterogenitet** innan fördelningarna används för en framtida rekonstruktion. Därefter behövs officiell produktdokumentation som faktiskt knyter **grundytans numeriska ZIP-värden till en fysisk enhet och modellversion**; behörig bildtjänst kan i så fall användas för ytterligare oberoende verifiering.
