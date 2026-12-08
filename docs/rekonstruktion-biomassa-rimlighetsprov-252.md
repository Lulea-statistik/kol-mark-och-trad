# #252 – Oberoende *känslighetsreferens* för biomassans produktdifferenser 2018–2025

## Syfte
Ta nästa steg efter #251 utan en ytterligare regression mot SGD3 och utan att presentera skillnader mellan modellerade raster som verklig biomassatillväxt.

## Två strikt åtskilda underlag
1. **Faktiskt produktutfall på identiska 75 423 celler:** SGD2 97,975504 ton TS/ha och SGD3 98,626464 ton TS/ha; skillnad **+0,650960 ton TS/ha**. Dividerat med nominella sju kalenderår blir **+0,0930 ton TS/ha/år**, men detta är *krävd årsvis produktdifferens*, inte uppmätt eller beräknad biologisk nettotillväxt.
2. **Tidigare hypotetiska bonitetsscenarier:** från `docs/data/bonitet_bakatrakning_scenarier.json`, framtagna för en ANNAN, större kohort. Parametrarna ger illustrativa årsvisa omräkningstal för tall och gran, utan beståndsvis åldersberoende tillväxt, gallring, avgång eller lokalt kalibrerad bonitet. Detta är ett konceptuellt känslighetsunderlag, **inte** ett tillväxtfacit för de 75 423 cellerna.

### Åldersgrupper – från samma publicerade #247-underlag
Ålder avser SLU:s **modellerade betaålder 2025** och används för retrospektiv diagnostik, inte som en historiskt tillgänglig prediktor.

| Modellerad tallålder 2025 | Celler | SGD3–SGD2 ton TS/ha | Differens / 7 nominella år |
|---|---:|---:|---:|
| 20–39 | 2 927 | +10,291 | +1,470 |
| 40–59 | 23 565 | +3,075 | +0,439 |
| 60–79 | 23 559 | −0,758 | −0,108 |
| 80–99 | 13 040 | −1,444 | −0,206 |
| 100–139 | 8 666 | −1,521 | −0,217 |

Negativa produktdifferenser i äldre klasser motbevisar inte biologisk tillväxt: modeller, trädavgång, gallring och tidsetiketter kan ge olika utfall. På motsvarande sätt bevisar de positiva skillnaderna i yngre klasser inte faktisk tillväxt. Det finns ingen direkt omräkning från **bonitet i m³sk/ha/år** till faktisk observerad tillväxt i **ton TS/ha/år** utan ytterligare empiriska komponent- och beståndsdata.

## Maskinell audit och begränsningar
`scripts/audit_biomass_growth_plausibility_252.py` reproducerar produktdifferenser per tall-/granåldersklass ur #247, kontrollerar cellpopulation, EPSG:3006, 25 m och #249:s stoppgrind samt läser de tidigare explicita låg/central/hög-scenarieparametrarna. `docs/data/biomass_growth_plausibility_screen_252.json` produceras endast som ett verifierat Actions-artifact. Ingen omprojicering, inget nytt raster, ingen regression och inga nyberäknade årsvisa fysiska biomassatidsserier skapas.

## Beslutsimplikation
**Behåll stopp för fysisk v2.** För en faktisk framåtberäkning behövs en självständig dokumenterad, ålders- och ståndortsberoende beståndstillväxtfunktion, historiskt giltiga rastervärden och oberoende bestånds-/fältvalidering, samt biomassakomponenternas och observationstidpunkternas proveniens enligt #251. Därefter kan man pröva om modellen uppfyller ett i förväg definierat kvalitetskrav – utan att justera modellen tills den liknar SGD3.

**Falsifierbar nästa fråga:** Kan tidsrelevant ålder från 2010/2015 och avverkningshistorik kombineras med en dokumenterad regional tillväxtfunktion och oberoende provytor på en definierad gemensam mask?
