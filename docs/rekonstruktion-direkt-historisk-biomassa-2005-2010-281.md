# #281 – Direkt historisk biomassa 2005 och 2010 på Luleås låsta skogsceller

## Verifierat i #280
På **1 161 208 exakt samma 25m-celler** har de ursprungliga kNN-volymkartorna 2000, 2005 och 2010 modellvärden. Källproduktens råa volymsummor ändrades **−1,56 % 2000–2005** och **+27,77 % 2005–2010**. Ökningen under det senare intervallet fanns i **alla 14** tillräckligt stora 20km-block och kvarstod på **+23,23 %** när det största geografiska blocket uteslöts. Det är **inte uppmätt trädtillväxt**.

## Ny viktig källa: SLU:s metodbeskrivning
SLU dokumenterar i `https://gis.slu.se/data/slu_forest_map/2005/Data/SegmentShape/kNN-2005-2010-info.pdf` att kNN-Sverige 2005 och 2010 har **olika behandling av spektral MODIS-kalibrering**. För 2005 användes MODIS-baserad kalibrering, för 2010 gjordes detta bara undantagsvis. SLU beskriver hur kalibrering för 2010 riskerade överdriven generalisering och att **216 av 256** satellitscener då skattades från egna eller angränsande scener. Dessutom kunde satellitbilder från äldre år användas. Originalprodukterna använder Riksskogstaxeringens provytor och kNN; skillnad mellan produktårgångar är således varken oberoende fältobservationer eller per automatik nettotillväxt.

**Ännu viktigare:** samma SLU-metodbeskrivning anger att kNN 2005 och 2010 skattar **biomassa ovan och under mark**. SLU:s äldre rasterserver listar en direkt biomassaprodukt för 2010: `https://gis.slu.se/data/slu_forest_map/2010/Data/Raster/Rt90/BIOMASS_XX_P_10.tif`. Vi har redan en verifierad lokal release-kopia av 2010-produkten. SLU anger även 2005 års biomassaprodukt i metoddokumentationen. En ny självständig hämtning mot `https://gis.slu.se/data/slu_forest_map/2005/Data/Raster/Rt90/BIOMASS_XX_P_05.tif` prövas; **URL:ns och rasterfilens faktiska tillgänglighet måste bevisas av körningen** innan något resultat tillåts. Ett metadata- eller åtkomstfel får inte ersättas med antagna värden.

## Vad #281 faktiskt beräknar
`scripts/fetch_historical_biomass_2005_281.py` hämtar och klipper den verkliga 2005-kNN-biomassaprodukten i **native EPSG:3021/25m** och kontrollerar NoData och källrastermetadata. Verifierad 2010-originalbiomassa hämtas från befintlig Release med källproveniens.

`scripts/audit_locked_direct_historical_biomass_281.py` använder samma fullständigt omprojicerade originalskogs-/avverkningsmask och de exakta **1 286 044 låsta 25m EPSG:3006-skogscellerna** från #275. Den tar fram de två kNN-biomassaprodukternas giltiga pixelantal, gemensamma cellpopulation och de **direkta råbiomassaprodukternas faktiska summor och differenser** både totalt och per **20km-block**. Varje källraster **omprojiceras i hela rastergridet** från känd original-CRS till verkligt visnings-/analys-CRS innan mask-/celloperationer.

Detta är en väsentlig skillnad från att använda **virkesvolym som indirekt biomassaproxy**. Ingen volym-till-biomassa-faktor från 2010, 2015 eller 2018 behövs för att faktiskt läsa 2005 års biomassaprodukt.

## Förbehåll och stoppregler
- Direkt kNN-biomassa **2005 och 2010** behöver fortfarande verifiering av fysisk enhet, trädkomponenter, årgångarnas metodskillnader, originalens pixelstöd och produktdefinition. Dessa är **modellvärden**, inte oberoende fältmätningar.
- Biomassa **2015** är en annan produktfamilj som i projektets tidigare utvärdering avser **ovanmarksbiomassa**. Den får inte jämföras numeriskt med 2005/2010:s ovan+undermarksbiomassa förrän systemgränserna harmoniserats.
- Biomassa år **2000** är ännu inte verifierad i samma produktform. Ingen interpolerad eller artificiell sådan beräknas i #281.
- Avverkning 2000–2002 saknar verifierad händelsehistorik; NMD2018-skogmask är inte bevis för skog år 2000.
- Ingen 2025-data, ingen tillväxtregression på inkompatibla produktårgångar, ingen fysisk kolförråds-v2 eller verifierad faktisk tillväxt.

En GitHub Action `.github/workflows/full-city-historical-biomass-281.yml` kör originaldata och publicerar `docs/data/biomass_full_forest_direct_historical_biomass_281.json` **bara efter att verklig 2005-källa hittats och alla raster-, populations- och blockkontroller passerat**.

### Beslutsstyrt nästa steg
Om direkt historisk 2005/2010-biomassa faktiskt finns och summeringarna klarar QA, använd den som **ny historisk referens** och jämför dess diskontinuitet med volymseriens. Prioritera produktkomponenter och oberoende tidig skogsinventering framför fler interna 2015/SGD2-regressioner. Metodbrottet 2005–2010 kan inte korrigeras bara genom att anta en årlig biomassatillväxt.

## Verifierad källbrist och korrigering efter misslyckad körning

Det ursprungliga antagandet om adressen `https://gis.slu.se/data/slu_forest_map/2005/Data/Raster/Rt90/BIOMASS_XX_P_05.tif` var **felaktigt som verifierad tillgänglig nedladdningsväg**. Den verkliga GitHub Action-körningen fick **HTTP 404**. SLU:s publicerade katalog `https://gis.slu.se/data/slu_forest_map/2005/Data/Raster/Rt90/` listar AGE, HEIGHT, TOTALVOL och trädslagsvisa volymraster, men **inte BIOMASS** för 2005. Dokumentationen anger att biomassaskattning finns som variabel; den visar däremot inte att just den här enskilda GeoTIFF-filen är öppet åtkomlig på den aktuella webbservern.

En äldre inventering av en FTP-server (2015) nämner `/download/skogskarta/2005/_Swedenxx/Biomass_XX_P_05.tif`. Det är **historisk arkivreferens, inte en verifierad aktuell nedladdningsväg**. Vi ska inte gissa en ny URL, kalla 2010 års biomassa för 2005 eller ersätta 2005-biomassa med virkesvolym utan godkänd konvertering.

#281 har därför en villkorad källa: vid faktiskt verifierad 2005-rasterhämtning får den jämförande realdataanalysen köras; vid 404 publiceras **endast** `docs/data/biomass_2005_source_access_281.json`, med explicit `null` för biomassa och jämförelser, och den numeriska `docs/data/biomass_full_forest_direct_historical_biomass_281.json` skapas **inte**. Denna källstatus är ett **källåtkomstresultat, inte slutförd biomassa- eller tillväxtrekonstruktion**. För att få direkt 2005-biomassa krävs ett återfinnbart original i annan officiell datakatalog, ett arkiv eller leverans från SLU.
