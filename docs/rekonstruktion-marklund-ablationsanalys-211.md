# PR #211 – Vilka variabler förbättrar Marklund-modellens prediktion?

## Faktiska resultat från mergad PR #210

Källfil: `docs/data/biomass_nfi_marklund_grouped_benchmark_210.json`. **36 518** SLU-provytor uppfyllde modellens krav. Gruppvalidering med **6 519** testytor, inga gemensamma `TractID` mellan träning/test:

| Modell | MAE, ton TS/ha | RMSE, ton TS/ha | R² mot Marklund-mål |
|---|---:|---:|---:|
| Bas: trädslagsvolym, medelhöjd, Dgv | 7,5604 | 14,6282 | 0,94982 |
| Utökad: + artspecifikt stamantal, diameter, grundyta, ålder och SI | 6,1433 | 12,9676 | 0,96057 |

**18,7 % lägre MAE** för utökad modell. Separat tidstest av 2018 med 1 916 testytor och helt andra trakter än träningen: **MAE 8,1481 → 6,8582 ton TS/ha**. Målvariabeln är `(DwStem+DwBranch)/1000`, **Marklund-beräknad** ovanjordisk torrsubstans, inte en oberoende uppvägd fältmätning.

### Vilken faktor ger effekten?

#210 tillförde många faktorer samtidigt. #211 skiljer effekterna genom kontrollerade **ablationsgrupper** med exakt samma ursprungsrader, algoritm, datadelningar och jämförelsemått:

1. Basmodell.
2. Bas + artspecifikt stamantal `NoStems*`.
3. Bas + trädslagsvis grundytevägd medeldiameter `MeanDbh*`.
4. Bas + artspecifik grundyta `Ba*`.
5. Bas + beståndsålder `StandAge` (toppkod 101 = >100 år, **inte** exakt 101 år).
6. Bas + `SiteIndex` och `SISpecies`.
7. Bas + de tre artspecifika strukturgrupperna.
8. Struktur + ålder.
9. Struktur + SI.
10. Full modell från #210.

Alla modeller körs med **samma originalfil**, samma `HistGradientBoostingRegressor`-konfiguration, samma frö (210), och samma **hela traktgrupper** för båda testerna. I tidstestet hålls **alla 2018-rader och deras trakter utanför träningen**. Endast aggregerade MAE/RMSE/R² och sample counts publiceras.

**Tolkning:** En förbättring när en variabelgrupp adderas separat visar prediktivt mervärde i just detta experiment. Samvarierande faktorer, som volym, diameter, grundyta och stamantal, innebär att effekter **inte kan tolkas kausalt eller adderas ihop**. Det är också möjligt att en extra variabel försämrar resultatet; det ska redovisas.

### Rasters tillämpbarhet

Vi har tillgång till modellerade trädslagsvolymer 2015, total DGV och höjd 2015/SGD2, omdrev2-grundyta och tall/gran-SIS på delar av samma skogsceller. De ligger på **verkliga EPSG:3006 25m-rutnät**. Men NFI-variablerna för stamantal/trädslagsspecifik grundyta finns ännu **inte** som verifierade 25m-raster. GIS-SIS-värdenas skala och tidsanknytning är inte oberoende verifierade och beståndsålder saknar jämförbar historisk anknytning. #211 prövar därför inte GIS-prediktion utan **vilka modellvariabler som i princip tillför mest på provytorna**.

### Spärrar

- Inga provyterader, `TractID`, koordinater eller individuella modellprediktioner publiceras.
- Ingen modell exporteras till karta eller används för att bakåträkna 2003–2018.
- SLU:s NFI-valideringsytor är inte ett designviktat Luleåurval; Marklund-värdet i filen är en **modellberäkning**, inte oberoende invägd biomassa.
- Åldern 101 är toppkod och modellen betraktar den som kodvärde, vilket medför extrapolationsrisk vid mycket gamla bestånd.
- 2018-årshållning är en **tidsöverföringskontroll av modelldata**, inte uppmätt skogstillväxt.

Efter denna kontroll kan vi prioritera nästa verkliga variabelgrupp och kontrollera dess mätdefinition, skalning, CRS och samtidiga täckning i Luleå, innan en möjlig fältkalibrerad biomassaserie tas fram.
