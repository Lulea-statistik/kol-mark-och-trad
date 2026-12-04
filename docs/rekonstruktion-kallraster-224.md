# PR #224 – Direkt källgranskning av historiska skogsraster

## Varför detta steg behövs
PR #223 etablerade en preliminär rangordning av regressionskandidater men kunde **inte** verifiera att prediktorerna verkligen finns och är samdaterade för 2003–2018. Den här PR:n gör därför en första **ny direkt källkontroll** av ursprungliga rasterfiler innan vi går vidare med tidsserierekonstruktion.

## Verkliga raster som undersöks
Skriptet `scripts/audit_historical_raster_headers_224.py` kontrollerar direkt fjärråtkomliga GeoTIFF-headerfält för **14 namngivna källor** från faktiska befintliga SLU-endpoints:
- **2010**: originalet `BIOMASS_XX_P_10.tif` i **RT90 EPSG:3021**, 25 m enligt tidigare källproveniens; **endast osäker jämförelsereferens**, inte facit eller jämförbar fysikalisk torrsubstans.
- **2015**: totalvolym, tall-/gran-/lövvolym, DGV och HGV i förväntat **EPSG:3006**, 12,5 m.
- **SGD2/omdrev2**: totalvolym, DGV, HGV och SIS tall/gran i förväntat **EPSG:3006**, 10 m; **omdrev 2 är inte automatiskt ett gemensamt år 2018**.
- **2025**: separata modellerade åldersraster för tall och gran i förväntat **EPSG:3006**, 10 m; dessa är **inte uppmätt beståndsålder 2015 eller 2018**.

Skriptet läser faktiskt med GDAL /vsicurl/ (enbart header/range-frågor) och verifierar **CRS, pixelstorlek, bandantal, NoData, rasterutbredning, skalning/offset, enhetsmetadata**. Det offentliggör endast metadataposter och eventuella korta felorsaker, inte rasterceller eller provyteidentiteter.

## Skarp avgränsning: ingen påhittad pixelmatch
Det här är en **header- och källåtkomstkontroll**. Ingen läsning av pixelvärden, sammaskning över år, full rasterreprojektion, ny 2003-yta eller historisk geografisk täckning görs. Att en fullständig nationell rasterheader går att läsa innebär **inte** att samma giltiga Luleåskogsceller finns alla år. En 404/401, timeout eller server som nekar HTTP range betyder **åtkomstproblem**, inte bevis att källan inte existerar.

I tidigare #221 hade vi 132 527 gemensamma skogsceller för en pilot på 25 m **EPSG:3006**, men vi har inte utvidgat det beviset till 2003 och 2010. Vid framtida samkörning krävs kontroll av varje originalkällas CRS före reprojicering, maskning/join i raster-CRS och full reprojicering av hela rastergridet till verklig kart-CRS. Bounds/hörn räcker aldrig som rasterreprojektion.

## Vad skulle ge en tillräckligt bra modell?
**Det vi redan har:** kandidatval för 2015 och omdrev2 2018, geografisk pilotstabilitet vid 5–20 km, kontroll mot allometriskt modellerad biomassa från Riksskogstaxeringen samt flera källberoenderisker dokumenterade.

**Det vi inte har:** verifierad årskonsistent full variabeluppsättning för 2003, 2010, 2015 och 2018; oberoende skattning av årlig tillväxt, samdaterad ålder; verifierad fysisk ekvivalens mellan ZIP-råvärde för grundyta och officiell m²/ha-tjänst; en säker gemensam biomassadefinition i 2010/2015/2018; eller tillräcklig extern validering mot oberoende fältdata.

### Beslutsregel
1. Godkänd workflow och faktiskt publicerad JSON är **tekniskt verifierad källpreflight**, inte en historisk modell.
2. Varje lyckad källheader måste tolkas tillsammans med observationstid och produktversion. Sekretess-/källbegränsningar eller serverfel redovisas utan att tolkas som ekologiska fakta.
3. Innan fysisk rekonstruktion krävs en nästa rasteretapp med **verkliga gemensamma pixelvärden och arealer per tidslager**, tidsmässigt verifierade källor, NoData-, skogsmask- och avverkningskontroller samt en tydlig separat modellvalidering.

## Rimlighetskontroll
Vi är **nära ett tillfredsställande resultat för variabel- och metodval**, men **inte nära ett validerat historiskt kollager** enbart genom fler regressionsdiagnostiker. Risken är falsk precision: ett lågt testfel mot en annan modellprodukt kan se trovärdigt ut även när trädens faktiska historiska biomassa är okänd.

**Ingen modell-v2, fysisk kolförrådsberäkning eller ny biomassa 2003–2018 produceras i denna PR.**
