# PR #180 – Testa fyra möjliga ankare för nästlade 50-metersblock

## Verifierad analys från PR #179

Godkänd verklig körning: https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46834102160 .

I sex provfönster omfattade samma-arealjämförelsen **21 544** positiva grundyteceller med NMD2018 trädtäckt skog utan registrerad avverkningspolygon, sammanlagda i **5 386** kompletta 2×2-block à 50 m.

För just denna population (inte för alla 31 179 positiva 2018-skogsceller utan registrerad avverkning):
- 25m: median **+1,970**, medel **+1,675**, p10 **−1,680**, p90 **+5,247** (råvärden).
- Nästlat 50m: median **+1,971**, medel **+1,675**, p10 **−1,335**, p90 **+4,849** (råvärden).
- 25m och nästlat 50m har *per konstruktion* samma medel, eftersom alla medtagna 50m-block är medelvärdet av exakt fyra likvärdigt areaviktade 25m-värden. Detta är inte oberoende validering av källrastren.

## Ny kontroll: känslighet för 50m-rutnätets ankare

`scripts/pilot_matched_basal_area_scan_years.py` kompletteras med fyra 2×2-grupperingsfaser som tillämpar **identiska** käll- och klassningsregler men väljer block med olika startpixel relativt det oförändrade 25m EPSG:3006-rutnätet:

| Fas | Radförskjutning | Kolumnförskjutning |
|---|---:|---:|
| row0_col0 | 0 m | 0 m |
| row0_col1 | 0 m | 25 m |
| row1_col0 | 25 m | 0 m |
| row1_col1 | 25 m | 25 m |

Samtliga fyra 25m-pixlar i ett block måste vara giltiga, ha positiv grundyta i båda omdreven, NMD2018 trädtäckt skog, exakt matchade skanningsmetadataår inom det fullständiga blocket, och **ingen registrerad avverkningspolygon**.

För varje fas redovisas antal hela 50m-block, exakt antal ingående 25m-celler, antal provfönster och median/medel/percentiler av råa differenser på 25m och 50m inom **samma fas och samma yta**. Resultat från olika faser kan ha olika mängd kvalificerade celler; differenser i mediannivå kan då också bero på förändrat urval.

Fas `row0_col0` måste ha samma antal block som den ursprungliga nästlade 25/50m-analysen i PR #179. Enheten och källupplösningen verifieras inte genom denna analys.

## Kontrollspärrar

- GitHub Actions testar med två oberoende syntetiska 2×2-block och ett exkluderat block att fel indexering inte återkommer. Dessa testdata är **enbart kodtest**, aldrig kommunresultat.
- Verkliga data krävs i varje fas: minst 20 kompletta 50m-block i minst två provfönster.
- Exakt fyra 25m-celler ska ingå per 50m-block, och deras samlade medelvärde ska exakt överensstämma inom flyttalsavrundning.
- NMD2018-ursprungligt 10m-kategoriskt grid omklassas **före** fullständig arealmedelvärdesomgridning av binära indikatorer till faktiska 25m-cellernas EPSG:3006.
- Registrerad avverkning saknas inte nödvändigtvis när källans polygon saknas. 2018 års skog är inte belägg för skog 2009, och tidsintervallen från 2,5km-metadata ersätter inte exakta skanningsdatum.
- Detta är **inte** direkt omsampling av de olika ursprungliga omdrevsrastren till 50m, och det validerar inte den blockerade ImageServer eller original-ZIP-rastrens fysiska enhet.
- Inga biologiska årsvisa tillväxttal, biomassa för 2003/2010 eller kommunrepresentativa arealer beräknas.

## Nästa steg

Om skillnaderna mellan ankare är små för median men tydliga i extrema percentiler ger det visst stöd för *aggregationsrobusthet inom det valda urvalet*, inte för fysisk enhet eller biologisk tolkning. Om de är stora måste vi utreda blockselektion och landskapsheterogenitet innan framtida biomassarekonstruktion.
