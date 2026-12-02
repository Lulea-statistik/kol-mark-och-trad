# PR #181 – Jämför verklig originalraster-omsampling direkt till 50m med vägen via 25m

## Verifierat i PR #180

Realdatakörning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46836213912 lyckades. Analysen av nästlade 2×2-block med positiv grundyta i två omdrev, NMD2018 trädtäckt skog, entydiga skanningsmetadataår och avsaknad av registrerad avverkningspolygon gav:

| Fas för 50m-ankaret | Antal 50m-block | Median av nästlad 50m-råskillnad |
|---|---:|---:|
| Rad 0 / kolumn 0 | 5 386 | +1,971 |
| Rad 0 / kolumn 1 | 5 169 | +1,973 |
| Rad 1 / kolumn 0 | 5 230 | +1,988 |
| Rad 1 / kolumn 1 | 5 064 | +1,930 |

Differensen mellan högsta och lägsta medianen är **0,0575 råenheter**. Varje ankare ger en delvis annan cellpopulation, så detta är kombinationen av rutnätsankring och urvalseffekt. Varje 50m-råvärde var tidigare framräknat som medelvärdet av fyra **redan omsamplade 25m-värden**.

## Vad PR #181 prövar

Denna kontroll använder samma Skogsstyrelsen-källarkiv som de tidigare piloterna:
- Omdrev 1: verklig originalrastercell 12,5 m, EPSG:3006.
- Omdrev 2: verklig originalrastercell 10 m, EPSG:3006.

Samma verkliga NMD2018-ursprungsraster med 10m-klasser, samma giltiga och entydiga skanningsmetadatarutor och samma registrerade avverkningspolygoner används. Inga nya källor eller antaganden om avverkningsfrihet införs.

För **exakt samma fullt kvalificerade 50m-block i varje fas** räknas två rastervägar:
1. **Direkt:** Öppna omdrev 1 och 2 som riktiga original-GeoTIFF och tillämpa `WarpedVRT(..., resampling=average)` **direkt från respektive källraster till ett äkta 50m EPSG:3006-målgrid**. Använd exakt samma målblock med korrekta affine-transformer och NoData-masker.
2. **Via 25m:** Använd de sedan tidigare verifierade `WarpedVRT`-värdena för samma 25m-celler, beräkna grundyteskillnad för varje pixelpar och ta det oviktade medlet av de fyra lika stora 25m-cellerna till samma 50m-block.

**Dessa två vägar använder olika omsamplingskedjor.** Resultaten ska därför **inte** på förhand förutsättas bli identiska när NoData, randceller eller intern beräkning ger annorlunda datatäckning. Ett direktmålblock räknas enbart om båda omdreven har giltiga direkt-50m-värden, och alla fyra ingående 25m-celler redan är giltiga för ursprungligt skogs- och datumurval.

Realdatarapporten ger per fas:
- antal verkligt matchade 50m-block och antal geografiska fönster,
- fördelning av parvisa grundyteråskillnader direkt från originalen till 50m,
- fördelning av skillnader för samma 50m-block beräknade via 25m,
- fördelning av `direkt minus via-25m`, inklusive median, medel, p10, p90 och 90:e percentilen av absolut skillnad.

Kodtest med syntetiska 12,5m- och 10m-raster i minnet säkerställer att de fyra 50m-ankringarna ger förväntat antal block och att en konstantsignal bevaras vid omsampling. Syntetiska testvärden används aldrig som resultat för Luleå.

## Tolkningsspärrar

- Den fysiska enheten för ZIP-rastrens råtal är ännu **inte certifierad**. Bildtjänsten är fortsatt behörighetsblockerad (HTTP 401), enligt verifierad PR #178-körning.
- En numeriskt stabil omsampling bevisar **inte** att två omdrevs modeller är likvärdiga, att skillnaden är biologisk tillväxt eller att originalvärdena har enheten m²/ha.
- Skanningsuppgifterna 2009/2018 avser metadata för geografiska 2,5km-rutor; pixelvisa exakta skanningsdatum har inte kunnat hämtas från bildtjänsten.
- NMD2018 beskriver marktäcke 2018, inte säkert år 2009. Ingen registrerad avverkningspolygon betyder inte att ingen verklig avverkning skett.
- Provet är geografiskt utvalt och Luleågränsen är en arbetsgeometri, inte verifierad officiell kommungräns.
- Ingen historisk biomassa 2003/2010, fysikalisk grundytetillväxt eller annualiserad beståndstillväxt beräknas.

## Beslut

Om de båda 50m-vägarna stämmer nära överens, stärks slutsatsen att **just omsamplingskedjan** inte dominerar grundyteråvärdesskillnaden för det strikta urvalet. Om de skiljer sig åt ska vi undersöka originalens NoData/rand- och grid-förhållanden innan fysisk tolkning eller bakåträkning.
