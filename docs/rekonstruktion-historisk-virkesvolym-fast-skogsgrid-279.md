# #279 – Historisk virkesvolym 2000, 2005 och 2010 på exakt samma låsta skogsceller

## Beslut efter mergad PR #278
#278 har verifierat ett tydligt och geografiskt robust **internt produktprediktorval**: SLU2015 biomassa har nästan ingen utomblocksnytta av DGV när HGV finns (RMSE 16,52667 mot 16,52479; vinst 0,0114 %). För SGD2 har HGV+DGV stor nytta (22,96259 mot 7,33114; 68,07 %), även på geografiskt utelämnade 20km-block. Dessa regressioner förklarar **modellprodukternas egna värden**, inte årlig biologisk tillväxt, och deras 2015/SGD2-källprodukter är inte slutligt biomassakomponentharmoniserade.

För att gå framåt mot verklig historik **byter vi nu ut inferens enbart från sena strukturprodukter mot tre befintliga äldre originalrasters faktiska virkesvolymvärden**, utan att förväxla volym med biomassa.

## Faktisk leverans i #279
`scripts/audit_locked_historical_volume_279.py`:

1. Återskapar exakt PR #275:s **1 286 044 låsta skogsceller** på **EPSG:3006/25m** utifrån original NMD2018 10m, SLU2015-biomassa 12,5m och SGD2-biomassa 10m och historiska `Avvdatum`-avverkningar 2003–2018 (utan odaterade eventpolygoner). **Detta är 2018 års skogsmask, inte en oberoende fastställd skogsmask år 2000.**
2. Hämtar och **SHA256-/proveniensvaliderar** redan arkiverade SLU-originalklipp från GitHub Release `total-wood-volume-lulea-2000-2010-v1`: `TOTALVOL` **2000, 2005, 2010**, alla förväntat **EPSG:3021/25m**. Källornas skogliga produktdefinitioner måste fortfarande jämföras separat.
3. **Omprojicerar/omsamplar hela de verkliga originalvolymrastren** till analysens faktiska **EPSG:3006/25m-grid** med Rasterio `WarpedVRT` och `Resampling.average`. En transformerad gräns/bounding box används **aldrig** som ersättning för rasterreprojicering.
4. Redovisar för varje år hur många av samma låsta ankarskogsceller som har giltiga modellerade ursprungsvolymvärden och exakt hur många som har **giltig volym i alla tre årgångar**. De tre produktvärdessummorna redovisas också på denna identiska tredubbelt giltiga cellpopulation.
5. På identiska, parvis giltiga celler redovisas produktförändringens råsummor och kvoter 2000→2005, 2005→2010 och 2000→2010, liksom andelen pixlar med minskad eller lika volym.
6. Alla antal och summor måste stänga på geografiska **20km-block**. Resultatet publiceras som `docs/data/biomass_full_forest_locked_historical_volume_279.json` efter verklig QA. Stora geodata läggs inte i repot.

## Vad detta kan och inte kan göra
Detta är en **verklig historisk produktundersökning**, men de äldre `TOTALVOL`-rastren är modellerade uppskattningar, inte oberoende uppmätt växt. Skillnader mellan dem kan omfatta metodbyte och verkliga skogsbruksstörningar, särskilt eftersom registret täcker först 2003 och framåt. 2000–2002 är avverkningshistoriskt okända. Ingen historisk virkesvolym får därför likställas direkt med **ton torrsubstans** eller med säker faktisk produktionsförändring.

**Inga antagna produktivitets-/biomassaomvandlingskoefficienter används i #279.** Framför allt skapar vi ingen falsk biomassaskattning för 2000, eftersom en osäker biomassa/volym-omräkning plus en okänd avverkningshistorik annars skulle ge skenprecision.

## Styrning av nästa etapp
Om källprodukternas historiska volymserier på den identiska populationen visar rimlig kontinuitet, bör nästa prövning koppla en **fysiskt dokumenterad och oberoende validerad volym-till-biomassa-funktion** till äldre volym, trädslag och beståndsstruktur. Om historiska produktårgångar är för inkonsistenta ska den nya M1 ha explicit produktårgångseffekt och geografisk osäkerhet snarare än att tvinga fram en falsk trendlutning. Ingen fysisk biomassaversion 2 godkänns i denna PR.
