# #311 – Faktiska råskalor, höjdtrösklar och nollvärden i SLU2015 kontra SGD2

## Bakgrund och avgränsning

I PR #309 var produktavvikelsen SLU2015 kontra SGD2 större i relativa tal för lägre höjd- och diameterklasser. PR #310 är vid skapandet av denna PR **öppen med grön CI** och har funnit återkommande geografiska mönster. Dessa mönster är inte fältobserverad tillväxt.

**Målet för #311 är en verklig rådata- och metadatakontroll**, inte en ny regressionsmodell. Ursprungliga SLU2015 `HGV_leaf.tif`, `DGV_leaf.tif` (EPSG:3006/12,5m), SGD2 `SGD2_HGV.tif`, `SGD2_DGV.tif` (EPSG:3006/10m) och motsvarande biomassa hämtas ur verifierade SHA256-säkrade GitHub Releases. Native NMD2018 och de faktiskt registrerade avverkningarna 2003–2018 återanvänds från #276.

## Två olika skalfrågor

1. **GeoTIFF scale/offset** måste läsas från *faktiska källfilers metadata*. Skala 1/offset 0 betyder att GDAL inte automatiskt multiplicerar cellvärdena, **inte** att HGV-råvärde 30 därmed är 30 meter. Produktens egen kodenhet och eventuella skalfaktor från exempelvis decimeter till meter kräver separat dokumentation.
2. **3-metersregeln** beskrivs på produktnivå för både SLU Skogskarta 2015 och Skogliga grunddata. Att exakt `HGV_leaf` eller `SGD2_HGV` har nollor nära en råvärdesgräns är ett diagnostiskt samband, inte bevis för den faktiska tröskelimplementeringen i `Biomass_leaf` och `SGD2_BIO`.

## Ny verklig kontroll

`scripts/audit_height_scale_zero_rule_311.py` utgår direkt från den fullständigt omprojicerade, låsta **1 286 044**-cellspopulationen i EPSG:3006/25m från #275/#276. För vardera 2015- och SGD2-HGV läser det:

- käll-CRS och rasterstorlek/upplösning, datatyp, GeoTIFF scale/offset, NoData, bandets enhet och beskrivning, dataset-/bandmetadata;
- fördelning av *råa* HGV-värden på samma giltiga biomassaceller: exakt noll, (0,3), [3,30), [30,100), [100,150), [150,200), ≥200 (rubrikerna avser **råkoder**, inte meter);
- andelen faktiskt modellerade biomassanollor i **båda** biomassaprodukterna på exakt samma höjdceller i varje klass och respektive biomassaprodukts medelvärde;
- full kontroll av mängden kodade eller frånvarande värden, samma NMD2018-skogmask, avverkningsmask och GIS-grid.

Analysen skiljer mellan `height2015` och `height2018`. Eftersom de kommer från olika modellfamiljer är de inte oberoende facit för varandra. Värden från SGD2 har ännu ingen verifierad exakt pixelvis skanningsdag, trots officiellt 2,5 km-tidsindex.

## Stoppregel och fortsättning

Även om den ena produkten nollställer biomassa i en viss höjdkodklass får **ingen godtycklig meterkonvertering, nollkorrigering eller tillväxtparameter** införas. En övergång kring kod 3 eller 30 är inte automatiskt en fysisk 3m-gräns. Krävs därefter:

1. Exakt käll-/produktdokumentation som anger HGV/DGV:s **kodningsenhet och eventuell multipliceringsfaktor** för respektive fil.
2. Producentbekräftelse på om biomassanollan styrs av samma HGV-variabel, särskild grundytevägd höjd, och om utsläckningsregeln är före eller efter rasterskattning.
3. Eventuellt jämförbara lokala fältdata om höjd/biomassa innan 2015−SGD2 skillnad tillskrivs metodfel eller biologisk tillväxt.

Ingen V4 skapas. V2 förblir referens och V3 är fortsatt en osäkerhetssensitivitet. Stora GeoTIFF ligger kvar i GitHub Releases, endast liten JSON-artefakt distribueras.
