# PR #157 – Verifiera 2015 års trädslagsvolymer på samma 25 m-celler

**Analysstatus 2026-12-01: körning definierad, empiriska resultat kräver godkänd GitHub Actions-realdatakörning.**

## Fråga

Kan SLU Skogskarta 2015 användas som intern konsistent källa för trädslagsuppdelad **modellerad volym** (tall, gran och löv) när vi senare prövar tidsrelevant tillväxt? Vi testar om de tre 2015-rasterkomponenterna summerar till samma produkts totalvolym, med identiska pixlar och explicit NoData.

## Datakällor och arbetsflöde

- Fyra verifierat åtkomstbara originalraster: `VolTot_leaf.tif`, `TallVol_leaf.tif`, `GranVol_leaf.tif`, `LovVol_leaf.tif`, SLU Skogskarta 2015, ursprunglig 12,5 m EPSG:3006.
- NMD2018 Norrbotten originalklass 10 m EPSG:3006; klassificering till indikatorer innan fullständig omsampling till gemensamt 25 m EPSG:3006.
- Verklig registrerad SKS-avverkningstidslinje 2003–2018 på 25 m EPSG:3006; celler med avverkning utan datum exkluderas.
- Systematisk var-tredje-256-cellsblock-pilot, identisk urvalsprincip med PR #154; **inte en oviktad arealskattning för kommunen**.
- Råa källvärden jämförs; fysiska enheter och semantisk konvertering till biomassa är ännu inte oberoende verifierade.

## Utdata som realdatakörningen producerar

1. Antal sampelceller och antal med giltiga värden i alla fyra källor, för skog 2018 respektive annan/okänd klass.
2. Medelvärde av totalvolym och trädslagsvolymens summa; differens (summa - total), absolut differens median/p90.
3. Andel giltiga celler där komponenterna summerar nära totalen (tolerans är 1 **rå rasterenhet** eller 5 % av totalen, det högre värdet; diagnostisk gräns, ingen kvalitetsstandard).
4. Dominerande volymkomponent tall/gran/löv för celler med positiv summa. Detta är inte observerat dominerande trädslag över tid.
5. Ingen implicit imputering av NoData med noll, ingen modellering av 2003/2010.

## Övriga kritiska datakällor

| Datakälla | Faktiskt känd status från tidigare kontroller | Användning i #157 |
| --- | --- | --- |
| SGD2 SIS tall/gran | HTTP 404 vid tidigare GDAL-kontroll #152; originalraster/geometri ej säkrade | **Blockerad**, inga pixelvärden eller bonitetsklassningar |
| SGD2 märkta åldrar 2025 | HTTP 404 vid tidigare kontroll #153 | **Blockerade** |
| Separat SLU skogsålder 2025 tall/gran | CRS/upplösning/NoData verifierade enligt #153, men nominellt år 2025 | **Ej historisk ålder** |
| SLU Skogskarta 2015 art-/totalvolym | Fyra källheaders gick att verifiera i #152 | Här görs första riktiga parade volymsummekontrollen |

## Beslut efter körningen

- **God summeringskonsistens** är nödvändig men inte tillräcklig för att 2015 års volymandelar representerar faktiska bestånd 2010 eller 2003.
- **Stor mismatch** betyder att vi måste kontrollera definitioner, uppräkning, rasterutjämning och artmodeller innan trädslagsandelar används.
- **Nästa oberoende kontroll:** hitta annan fungerande officiell ståndortsindexkälla med metadata och verifierad klass-/årskoppling. Studera SLU åldersproduktens metoddokumentation innan något 2025-värde används i retrospektiv modell.

**Inga 2003/2010-volymer eller biomassamängder publiceras genom denna PR.**
