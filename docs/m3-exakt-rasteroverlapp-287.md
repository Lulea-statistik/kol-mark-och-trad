# #287 – Verkligt M3-rasteröverlapp utan förtida regression

Efter #286 räknas den **exakta cellintersectionen** på #275:s 1 286 044 låsta
skogsceller. Återanvänd verifierad SLU2015-/SGD2-höjd, diameter och biomassa
från GitHub Releases. Hämta originalålder 2010 (EPSG:3021/25m) ur verifierad
Release och SIS tall/gran från officiella käll-GeoTIFF i EPSG:3006/10m.

Varje raster omprojiceras som **ett helt rastergrid** med WarpedVRT till den
faktiska EPSG:3006/25m-tidslinjen före window-läsning; inga omräknade
bbox-hörn används i stället. Den faktiska låsta masken återställs från
NMD2018, vatten, båda biomassakartorna och skogsstyrelsens registrerade
avverkningsdatum 2003–2018. Alla avverkningar och odaterade polygoner
exkluderas som i #275.

Rapporten mäter gemensamma giltiga celler för M1, M2 och hypotetisk M3
(höjd, diameter, ålder 2010, SIS tall och gran) separat per ankare,
samt geografisk 20 km-blocktäckning. **Ålder 2010 är inte ett verifierat
samtida åldersvärde för 2015 eller SGD2. SIS källår och enheter är
fortfarande inte oberoende verifierade.** M3 är därför bara ett
datatäcknings-/möjlighetsprov, inte en regressionsmodell. Inget M3-RMSE
eller biomassa 2000/2005 skapas.

Nästa beslut: om överlappet är tillräckligt brett kan en tidsmässigt
korrekt, oberoende verifierad ålders-/SIS-uppsättning prövas med M1/M2/M3
på exakt samma observationer och samma utelämnade 20 km-block.
