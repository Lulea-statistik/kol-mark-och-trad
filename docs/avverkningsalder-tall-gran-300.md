# #300 – Avverkningsålder efter talldominerad och grandominerad skog 2015–2025

Utgångspunkt är verifierade #299: arealviktad, extrapolerad ålder vid första registrerade avverkning 2015–2025 är 95,688 år på 98 398 celler (25m, 6 149,875 ha). Detta är inte fältobserverad slutavverkningsålder.

## Verklig ålders- och trädslagskälla före avverkning
- Använd samma riktiga `Avvdatum` och de samma åldersgiltiga 2015–2025-cellerna som #299.
- Använd ursprungliga 2010-produkter **AGE_XX_P_10, TOTALVOL_XX_P_10, PINEVOL_XX_P_10, SPRUCEVOL_XX_P_10**. Käll-CRS är verifierat EPSG:3021 och upplösning 25m. Reprojicera hela rastergriddet till analysens EPSG:3006/25m innan join. Källfiler för tall/gran hämtas från SLU:s officiella Raster/Rt90-distribution och kvalitetssäkras; inga konstruerade artandelar.
- Klassificera med 2010 års **trädslagsvolym dividerad med totalvolym**, minsta totalvolym 20 i originalkällans enhet. `Tall ≥60 %`, `Gran ≥60 %`, `bland/annat`, `saknad/inkonsistent`. Höga tal/gran-summor >120% av totalvolym flaggas som inkonsistenta.
- Lägg fram antal celler, hektar och arealviktad uppskattad ålder vid registrerat avverkningsår, samt 65/80/100-årsklasser, per skogstyp och år.
- **Samma åldersgiltiga population som #299** måste återfinnas exakt i summan över trädslagsklasser; inga celler får försvinna vid val av art.
- Använd aldrig 2025 års trädslag eller ålder på en cell som redan avverkats under perioden som om det beskrev tidigare skog. Denna uppdelning gäller det modellerade trädslaget 2010, inte nödvändigtvis 2015–2025 års verkliga beståndssammansättning.

## Modellgränser
Alla åldrar extrapoleras från en och samma modellerade AGE2010, som inte är fältvaliderad. Avverkningarna omfattar potentiellt gallring, registreringen efter 2018 har eftersläpning och NMD2018-skogmasken är urvalsbetingad. Ingen metodisk slutsats om biologiskt skillnad mellan tall/gran kan dras utan geografisk/åldersstratifiering och oberoende validering. Ingen ny fysisk V4 skapas.

Originalkällornas stora GeoTIFF lagras inte i Git, endast analyskod, arbetsflöde och genererad JSON-artifact i GitHub Actions.
