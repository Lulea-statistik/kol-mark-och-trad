# PR #207 – Tillgång till provytemedel-DBH per inventeringsår

## Observerat från #206 (verklig XLSX)

PR #206 är mergad, realdatafilen `docs/data/biomass_nfi_plot_header_readiness_206.json` finns på `main`. Den **äkta** SLU-arbetsboken `swe_nfi_plotdata2.xlsx` (14 381 338 byte vid revision 206) gick att öppna och fliken `2007-2025` har 47 kolumner. Nedanstående rubriker hittades faktiskt:

- `MeanDbhAll`, `MeanDbhPine`, `MeanDbhSpruce`, `MeanDbhBirch`, `MeanDbhContorta`, `MeanDbhOtherDec`.
- `MeanHeight`, `Year`, `SISpecies`.
- **Ingen identifierad kolumn för faktiskt stamantal eller diameterklasser.** Det är inte bevis att SLU saknar sådana data i andra produkter; det är resultatet för just denna XLSX.

SLU:s öppna provytedata är avsedda som **fjärranalysvalidering**. De är inte ett designviktat urval som direkt får användas för kommunala totalskattningar. Inventeringsytor kan ha exkluderats, vilket ger urvalsbias. Katalog: https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/riksskogstaxeringens-ytdata/

## Vad #207 faktiskt kontrollerar

Skriptet `scripts/audit_slu_nfi_mean_dbh_years_207.py`:

1. Hämtar **samma offentliga, verkliga XLSX-källa** direkt från SLU (högst 125 MiB), ingen syntetisk komplettering.
2. Läser samtliga rader på flik `2007-2025` med `openpyxl` i **read_only** och `reset_dimensions()`, eftersom vissa arbetsböcker deklarerar felaktigt radomfång.
3. Räknar antal provyterader per inventeringsår och **icke-saknade, positiva numeriska värden** i respektive `MeanDbh*` och `MeanHeight`. Noll markeras här **inte** som verifierat positivt träddiameter-värde. Detta är en **datatillgänglighetskontroll**, inte en beståndsmedelvärdesberäkning.
4. Redovisar även antal provyterader per år med samtidigt positiv `MeanDbhAll` och `MeanHeight`.
5. **Publicerar endast aggregerade årsantal** för år med **minst 20 rader**. Inga provyterader, koordinater, provyte-ID, trädlistor, medelvärden för små strata, eller geolokaliserad provytestatistik publiceras.
6. Om datakällan inte går att läsa, markeras **källåtkomst som ej verifierad** med en tydlig felstatus och inga ersättningsvärden.

Resultat: `docs/data/biomass_nfi_mean_dbh_years_207.json`, incheckad på PR-grenen **före merge** efter GitHub Actions realdatakontroll.

## Varför detta är ett eget steg

En `MeanDbh*`-kolumn visar potentiell tillgång till **medeldiametrar på provytenivå**. Den säger inget om antalet träd i provytan, frekvensen i respektive diameterklass eller huruvida medelvärdet är grundytevägt, aritmetiskt eller annat. Dessa definitioner kräver **SLU:s datadokumentation**, inte gissningar. Därför räknar vi inte stamantal med `G/DGV²` eller individträdsbiomassa genom att sätta `MeanDbh` in i Marklund/Petersson-funktioner.

Före en verklig kalibrering krävs:

- särskild kontroll av **ReadMe och officiell variabelbeskrivning** för MeanDbh, MeanHeight, eventuella urvalsvikter och produktens metodår,
- oberoende provytor med **antal träd, diameterklassfrekvenser eller trädlistor** under dokumenterad behörighet; alternativt en beståndsmodell med extern validering,
- kontroll av hur Riksskogstaxeringens ytor överlappar dem som användes när skogskartorna 2015 och SGD2 producerades,
- korrekt trädslags-, ålders- och ståndortsindexmatchning, och biomassafraktioner **ovanför stubbskär**.

**Ingen ny biomassafunktion används på Luleås skogsceller, ingen stamantalsskattning, inga avverkade ton och ingen v2.**
