# #263 – Verifiera vattenandel i kustnära skogsceller och pröva nord–syd på jämförbar mark

## Varför den tidigare skogsmasken inte garanterar helt land
Det verkliga urvalet i #189/#248/#261 använder NMD2018-klassfraktionerna efter korrekt projektion från original **EPSG:3006/10 m** till faktisk **EPSG:3006/25 m**. En cell inkluderas om NMD-täckningen är minst **99 % känd** och minst **50 % skog**, inte om den är helt land. Resterande del av cellen kan potentiellt vara hav, sjö, vattendrag, annan marktäckning eller en strandnära klassningsosäkerhet. GSHHG-avståndet i #261 mäter minsta avstånd till havskusten, men är inte ett punkt-i-hav-/landtest. **Säker landstatus hade inte verifierats i #261 eller #262.**

Detta är en reell risk: projektets tidigare NMD-analys har dokumenterat höga modellerade biomassaråvärden i 2010 års havsklasser, se `docs/nmd2018-vatten-strandlinje-skogsspecifik-jamforelse.md`. Att ett fjärranalysproduktvärde finns på en cell är inte ett landbevis.

## Verklig mark-/vattenkontroll
`scripts/make_native_nmd_water_indicators_263.py` läser **samma original-NMD2018/10m-raster** som befintlig #189-kedja och skapar två nativeraster med korrekt grid:
- **62 = Hav**, avskilt från insjöar och vattendrag.
- **61 = Sjö/vattendrag**, hålls separat.

Kategorierna omvandlas till binära 10-metersindikatorer **före** arealmedelvärdesomprojicering till det befintliga faktiska 25-metersgridet. Ingen klasskod interpoleras. Käll-CRS och rastergridet verifieras, och omprojiceringen görs för hela rastergridet, inte med enbart transformerade hörn.

`scripts/audit_nmd_land_north_south_263.py` tar **samma 75 423 celler** som #248 och #261 och räknar för varje havsavståndszon antal celler med NMD2018-andel hav respektive sjö/vattendrag. Det publicerar även skillnaden mellan SGD2 och SGD3 före och efter en **strikt land-/skogsmask**:
- NMD2018 skog minst **99 %** av 25m-cellens yta.
- Känd marktäckning minst **99 %**.
- Hav (klass 62) högst **0,1 %** och sjö/vattendrag (klass 61) högst **0,1 %**.

Den stränga regeln ger **högre tilltro till NMD-klassad skogsmark år 2018**, men är fortfarande inte ett oberoende juridiskt strandlinjebesked, en verifiering av historisk markstatus 2015 eller en garanti mot alla positions-/klassificeringsfel.

## Separat nord–syd-kontroll: jämförbar mark
För att inte sammanblanda geografiskt läge med olika skogstyper jämför vi strikt NMD-klassade landceller med:
- **Nord**: EPSG:3006-northing minst **7 300 000 m**.
- **Syd**: northing under **7 300 000 m**.
- **Samma östliga 20 km-band** och **samma marina kustavståndszon** (0–1, 1–3 eller 3–10 km).
- Samma 2015-modellerade biomassaindelning: under 75, 75–125, minst 125 ton TS/ha.
- Samma 2015 års granandel: under 1/3, 1/3–2/3, minst 2/3.
- Samma råa tall-SIS-klass: under 18, 18–24 eller minst 24.

Minst **20 celler i nord och syd inom ett stratum** krävs. Varje stratum vägs med `min(n_nord,n_syd)`, och jämförelsen avser två separata produktkontraster, SGD2−SLU2015 samt SGD3−SGD2. **Nord minus syd** rapporteras som positivt/negativt produktdifferensmått. För stark geografisk överförbarhet krävs minst tre separata östliga 20 km-band, minst två kustavståndszoner och sammanlagd matchvikt minst 100. Om kraven inte uppfylls redovisas detta som **otillräcklig jämförbarhet**, inte som att någon region växer långsammare.

## Risker och tolkning
- Varken NMD2018:s 99-procentiga skogsfraktion eller GSHHG high L1 bevisar med säkerhet att en cell ligger helt på faktiskt land. Kontroll mot ett oberoende detaljerat land-/havsunderlag kan fortfarande behövas vid strandlinjen.
- Den befintliga #248-populationen är ett geografiskt systematiskt **piloturval**, och #261 visade att ingen cell låg längre än 25 km från havet. Detta test kan därför **inte besvara hypotesen för hela Luleås norra inland**, även om en nord–syd-skillnad visas inom pilotområdet.
- SIS kan själv vara påverkat av långsiktigt klimat; justeringen är inte en full kausal isolering av klimat.
- 2025 års modellerade ålder får endast definiera den redan befintliga retrospektiva kohorten, inte ingå i nord–syd-matchningen.
- De jämförda biomassavärdena är **modellprodukter**, inte verifierad fysisk tillväxt.

## Resultat och beslut
Den verkliga GitHub Action-kedjan ska publicera `docs/data/biomass_nmd_land_north_south_263.json` efter full rasterkörning, exakt populationstotal, vattenfraktions- och nord–syd-kontroll. Publicerade gruppmedel ersätter aldrig per-cell-analys. Ingen fysisk biomassaversion v2/M4/M5 godkänns i denna etapp.

Efter #263 bör ett **geografiskt bredare skogsurval** konstrueras och nord–syd- samt kust–inlandshypoteser prövas på hela kommunens skog med oberoende tillväxt-/fältankare.
