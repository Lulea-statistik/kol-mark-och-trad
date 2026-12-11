# #312 – Hur stor del av 2015–SGD2-skillnaden berör celler med modellbiomassa noll?

## Källor och fråga
PR #311, mergad och godkänd, återanvände de ursprungliga höjd-, diameter- och biomassarastren på samma 1 286 044 låsta skogsceller i EPSG:3006/25m. För 1 159 celler där SLU2015:s höjdmodell var exakt noll var SLU2015-biomassan alltid noll, medan SGD2 hade ett genomsnitt på 66,7 ton TS/ha. För 260 celler med SGD2-höjd exakt noll var SGD2-biomassan alltid noll, men 2015 års biomassa var i genomsnitt 84,8 ton TS/ha. Dessa **höjdnollor** behöver inte vara exakt samma mängd som **biomassanollor**; dessutom är råkod till meter inte självständigt bekräftad.

## Verklig beräkning på exakt samma pixlar
`scripts/audit_biomass_zero_mismatch_312.py` använder det tidigare verifierade #276-arbetsflödet, original SLU2015 och SGD2-biomassaklipp, faktisk NMD2018-skogmask och daterad Avvdatum 2003–2018. Alla rastergrids hanteras i riktigt EPSG:3006/25m före cellvis beräkning. Samma par `Biomass_leaf.tif` och `SGD2_BIO.tif` delas i exakt fyra disjunkta grupper:

1. Båda originalmodellerade biomassavärdena **noll**.
2. **SLU2015 noll, SGD2 positivt**.
3. **SGD2 noll, SLU2015 positivt**.
4. **Båda modellerna positiva**.

För varje grupp publiceras antal celler, hektar, båda modellernas masssummor och **signerad** källproduktsdifferens i ton TS. Gruppen med noll i endast en modell bidrar positivt respektive negativt till skillnaden. Både en positiv och en negativ bidragskomponent kan finnas; deras nettosumma divideras med samma parvisa totala källproduktsdifferens (som tidigare var cirka +8,73 %). Att tolka absolutvärdena som en kvantifierad bias eller tillväxt vore fel.

Antal och totalsumma måste slutna till källproducerade originalresultat i #275 för **samma 1 286 044 celler**, annars misslyckas automatiskt testet. Vidare redovisas varje av de fyra grupperna per geografiskt 20 km-block med källproveniens.

## Begränsningar och beslut
- Produktnollor är modellkonventioner, inte fältobserverad total avsaknad av biomassa.
- Resultatens nollmönster kan vara förenliga med dokumenterad 3m-höjdgräns, men är inte bevis för exakt implementerad tröskel i de två originalprodukterna.
- Ingen korrigeringsfaktor för biomassa införs. Även celler med positiva värden i båda produkter kan ha olika produktdefinition, biomassaallometri och förvärvsdatum.
- V2/V3 lämnas orörda. Om nollcellernas nettobidrag är litet relativt hela skillnaden bör vidare felkälla sökas i **nivåskillnader bland celler med positiva biomassavärden i båda modellerna**, snarare än mer maskjustering. Om det är stort ska faktisk 3m-implementering och observationsdatum prioriteras.
