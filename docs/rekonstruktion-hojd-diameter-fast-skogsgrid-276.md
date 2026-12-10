# #276 – Verklig höjd och diameter på exakt samma låsta skogsceller 2015 och SGD2

## Underlag
PR #275 är mergad och har fastställt en **helt låst population på 1 286 044 skogsceller (80 377,75 ha)** på verkligt **EPSG:3006/25m-grid**. Båda originala biomassaprodukterna 2015 och SGD2 2018 har giltiga data. Skogsceller med registrerad `Avvdatum`-avverkning **2003–2018** eller odaterad avverkningspolygon har uteslutits. Detta är inte bevis för att alla andra störningar är frånvarande.

De verkliga produkternas medelvärden på de **identiska** cellerna är 2015 **92,05982** och SGD2 **100,09223**, skillnad **8,03241** i ännu inte harmoniserad rå produktskala. Detta är **inte påvisad biologisk tillväxt**.

## Verklig rasteranalys #276
`scripts/fetch_locked_forest_structure_276.py` hämtar och klipper lokalt originala tillgängliga GeoTIFF-filer direkt från SLU:s källor:

- **SLU Forest Map 2015**: `HGV_leaf.tif` (höjd) och `DGV_leaf.tif` (diameter), förväntat original **EPSG:3006/12,5m**.
- **SGD2 Omdrev2**: `SGD2_HGV.tif` och `SGD2_DGV.tif`, förväntat original **EPSG:3006/10m**. Beteckningen *2018* används här för ankare-/produktetiketten, **inte** som verifierat datum då varje pixel laserskannades.

Hämtaren återanvänder projektets befintliga käll-CRS-/NoData-/skalverifiering och läser riktiga fjärr-GTIFF-pixlar; den publicerar **inte** stora källraster i repot. Källornas faktiska metadata måste godkännas för att körningen ska bli grön.

`scripts/audit_locked_full_city_structure_276.py` återskapar exakt #275:s native NMD2018-skogmask, avverkningsmask och gemensamma giltiga 2015-/2018-biomassapopulation. Sedan reprojiceras/omsamplas **hela respektive originalrastergrid** till analysens faktiska 25m EPSG:3006-grid. Endast där varje strukturraster har giltigt, ändligt **positivt** värde:

1. Antal och andel av den låsta populationen som har användbar höjd respektive diameter, separat per ankarprodukt.
2. Strukturrastrets medelvärde, samt medelvärdet av den **samma produktens** biomassa på de exakt matchade cellerna.
3. Beskrivande tvärsnitts-Pearsonkorrelation mellan höjd eller diameter och samma ankarprodukts biomassavärde.
4. Redovisning per geografiskt **20km-block**, med exakt avstämning av antal och summerade värden.

Det finns **inga** jämförelser av differenser 2015−SGD2 som regressionsmått på biologisk tillväxt. Särskilt är både biomassan och de skogliga variablerna **modellerade produkter** med potentiellt korrelerade fel. En hög Pearsonkorrelation mot biomassa i samma produkt är **inte oberoende validering**, inte ett tillväxtmått och inte en Marklund-/Petersson-koefficient.

## Nästa M1-beslut efter godkänd verklig körning
- Om höjd och diameter har hög täckning är de **kandidatvariabler**. Efter #276 behövs fortfarande verificerad tidsrelevant grundyta, SIS-/bonitetsenhet, trädslagsfunktion, modell för ålders-/beståndsutveckling och oberoende kontroll på rumsligt utelämnade 20km-block.
- Om en variabel saknar giltiga källpixlar ska den **inte imputeras** från biomassaprodukten utan explicit analys av bias.
- Ålderskartor 2000, 2005 och 2010 får inte användas som observerade årliga förändringar. 2025-produkter används inte; periodens **2000–2002** avverkningshistorik är fortsatt okänd.

Workflödet `.github/workflows/full-city-locked-structure-276.yml` kör hela kedjan och publicerar `docs/data/biomass_full_forest_locked_structure_276.json` först efter QA. **Ingen fysiskt validerad årsvis biomassa eller v2 beslutas i #276.**
