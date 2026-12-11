# #298 – Publicera #297:s verifierade ålder och virkesvolym på identiska celler

Den redan godkända GitHub Actions-körningen **48754589042** från PR #297 analyserade 8 187 registrerat avverkade skogsceller 2016–2018. Av dessa hade **7 428 (90,73 %)** giltig ålder och TOTALVOL i samtliga tre historiska produkter 2000, 2005, 2010.

## Resultat
| År | Modellerad medelålder (år) | Modellerat medelvolymvärde (historisk källprodukt) |
| --- | ---: | ---: |
| 2000 | 87,5223 | 158,9566 |
| 2005 | 72,0672 | 155,2761 |
| 2010 | 84,9937 | 190,8309 |

Medelålder 2000→2005: **−15,46 år** trots fem passerade år. Medelålder 2005→2010: **+12,93 år**. I den individuellt parade 2005–2010-kohorten är MAE från fem års förväntad åldersökning **21,168 år**; volymproduktens förhållande 2010/2005 är **1,22994**. Paret kan ha annan täckning än de 7 428 sexfaldigt kompletta cellerna; redovisa därför dessa två parvisa diagnostiska mått med den reservationen.

## Tolkning och stoppregel
Samma geografiska och temporal avgränsning är verifierad: historiska raster ursprungligen EPSG:3021/25m omprojicerades med riktig rasterwarp till analysens EPSG:3006/25m; endast rasterår **före** verkligt registrerat avverkningsår ingår. Alla tre historiska åren ligger före avverkningarna 2016–2018.

Ålders-/volymprodukterna är modellerade. Mönstret bevisar **inte** ett visst metodbrott, eftersom skogliga ingrepp 2000–2002 och andra händelser kan vara oregistrerade. Däremot motiverar det **stopp för att använda produktförändringarna som en biologisk tillväxtserie**.

På `docs/biomass-model-decision.html` visas två egna linjediagram med samma 7 428 celler och en synlig varning; inga nya biomassamodeller eller V4 skapas.

Siffrorna ligger som en **liten, härledd JSON-kopia av de verifierade värdena i #297-loggen**, med körnings-ID och kontroll av varje siffra i GitHub Actions. Ursprungliga GeoTIFF ligger kvar i GitHub Releases.
