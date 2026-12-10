# #277 – Rumsligt blind strukturmodell på låst skogspopulation (produktprediktion, INTE tillväxt)

## Utgångsläge och verifierade tal
Efter mergad #275: **1 286 044 låsta skogsceller** och 80 377,75 ha med giltig biomassa i både SLU2015 och SGD2 och ingen registrerad avverkning 2003–2018. Alla raster analyseras på verkligt **EPSG:3006/25m-grid** med originaldata omprojicerade/omsamplade från native 2015 12,5m och SGD2 10m. Efter #276 är faktiskt positiva höjd- och diametervärden tillgängliga på **1 284 885 (99,91%)** respektive **1 285 784 (99,98%)** celler för de två ankarprodukterna.

Höjdens tvärsnittskorrelation med källproduktens biomassa var 2015 **r=0,897**, SGD2 **r=0,817**; diameterns **0,877** respektive **0,706**. Detta är **inte självständigt bevis för tillväxt**, eftersom produkterna delar modell- och mätursprung.

## Varför #277 behövs
En Pearsonkorrelation redovisar inte om en modell extrapolerar till andra geografier eller om en andra förklaringsvariabel faktiskt tillför information. #277 genomför därför för första gången **kvantitativ, rumsligt blind jämförelse** på källprodukternas ursprungliga rastervärden:

- **M0:** intercept (medelbiomassa från träningsblock).
- **M1a:** höjd som ensam prediktor.
- **M1b:** diameter som ensam prediktor.
- **M1c:** höjd + diameter på **exakt samma celler** som de två enklare alternativen.

För varje ankarprodukt separat skattas en linjär modell på alla **20km-block utom ett**. Utelämnat block används enbart till test. Testfel (RMSE på den råa biomassaproduktens skala) beräknas på samtliga testblock, tillsammans med vinst mot träningsmedlets baslinje, och antal geografiska block där kandidatmodellen slår baslinjen. Varje träningsuppgift sammanfattas som `X'X`, `X'y` och `y'y` **per geografiskt block**. Detta gör blockutlämning och förutsagd felkvadratsumma numeriskt reproducerbar, utan att någon testcell används i modellskattningen.

Ett separat test om `höjd + diameter` förbättrar RMSE jämfört med enbart höjd ger ett **explicit marginalnyttobeslut** på varje källprodukt. Resultatet redovisar även de rumsliga enskilda blockens testfel. Ingen framtida 2025-års produkt används.

## Vad analysen inte kan bevisa
Denna regression skattar **samband mellan samtidiga skogliga produktvariabler och samma produktfamiljs biomassa**, INTE en tillväxtfunktion över tid. SLU2015 och SGD2 kan ha modellberoende fel, olika laserskanningsperioder och **icke verifierat harmoniserade biomassakomponenter**. SGD2:s exakta pixeldatum och höjd-/diameterenheternas oberoende metadata är ännu inte fullt verifierade. Höga geografiskt blinda prediktionsvärden räcker inte för en årlig historisk biomassarekonstruktion.

För en egentlig biologisk M1 krävs daterad beståndsutveckling, exempelvis verifierad art, höjd-/diametertillväxt, grundyta, SIS-/ståndortsindex, ålder där rimlig, registrerade avverkningar och *oberoende* provyteinformation. Skillnaden **2018−2015** används inte som en observerad årlig tillväxtetikett. Åren 2000–2002 är fortfarande avverkningshistoriskt okända.

## Körning och beslut
`scripts/validate_locked_structure_blocks_277.py` och `.github/workflows/full-city-structure-block-validation-277.yml` kör verkliga NMD-, avverknings-, biomassa-, HGV- och DGV-originalkällor och publicerar `docs/data/biomass_full_forest_structure_block_validation_277.json` först efter QA. M0/M1a/M1b/M1c jämförs på samma celler med rumsligt utelämnade 20km-block, separat per ankarprodukt.

**Stoppregel:** Ingen fysiskt validerad 2003–2018-förändring eller biomassamodell v2 godkänns i denna PR. Framtida mer komplexa modeller introduceras endast om de ger mätbar utomblocks-förbättring och relevant historisk källa, inte bara högre intern korrelation.
