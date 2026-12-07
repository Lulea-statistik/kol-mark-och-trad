# PR #228 – Avverkningsdag jämfört med faktisk UnixDay från Skogsstyrelsens bildtjänst

## Syfte
Avgöra om enskilda geografiska celler med **registrerad utförd avverkning 2016, 2017 och 2018** kan kopplas till en mer relevant **rasterrelaterad tidsuppgift** än den hittills använda 2,5 km-skanningspolygonens metadata. Syftet är att närma sig en empirisk restbiomassamodell, inte att tillskriva 2018 års SGD2-produkt en efteravverkningsobservation utan stöd.

## Varför den tidigare restbiomassan inte räcker
PR #227 verifierade på avverkningsplatser 2016/2017/2018 medelvärden för SGD2-modellprodukten **49,4 / 76,7 / 14,1** i källans rapporterade densitetsenhet (motsvarande den hittills angivna tTS/ha-definitionen, ännu inte oberoende harmoniserad). För 2018 var endast **22 celler** nominellt skannade efter registrerad avverkning enligt Skogsstyrelsens **2,5 km-metadata**, medan **980 celler** hade ±30-dagarsosäkerhet eller blandad information. Detta är inte ett verifierat fältmått på biomassa som lämnats kvar efter en skogsbruksåtgärd.

## Faktisk prövning
Projektet innehåller sedan tidigare `scripts/pilot_real_sgd2_scan_dates.py` som för **Skogsstyrelsens aktuella ImageServer v3.1** använder `mosaicRule where=Omdrev=2` och den nollindexerade bandidentifieraren **7** för **UnixDay (band 8)**. Den kan ge bildtjänstens datum i en punkt. PR #228 bygger vidare på den, men prövar nu punkter som ligger i verkliga avverkningspolygoner.

`scripts/pilot_harvest_imagedate_228.py`:
1. Verifierar käll-CRS och läser rastermasker i redan använda **EPSG:3006/25m**-gridet. NMD2018:s klasser beräknas i originalraster **EPSG:3006/10m** och arealandelar transformeras med en riktig rasterwarp till 25m.
2. Använder **verkliga avverkningar med Avvdatum** från officiell geopackage. En kandidat måste överensstämma med skogsmasken, ha giltig modellerad SGD2-biomassa och en registrerad avverkningssignal för 2016–2018.
3. Väljer högst **8 reproducerbara, geografiskt åtskilda punkter per år**, med högst en per 2,5 km-ruta, från samma systematiska piloturval. Urvalet är **inte slumpmässigt eller representativt** för hela Luleå.
4. Kräver **entydigt Avvdatum i den berörda punkten**. Flera avverkningsdagar i samma punkt räknas inte som verifierad entydig händelse.
5. Frågar aktuellt ImageServer med **explicit omdrev 2**, läser UnixDay, jämför med Avvdatum med ±30 dagars känslighetsgräns och rapporterar **antal** före/efter/nära. Bildtjänstfel och NoData hålls åtskilda.
6. Beräknar ett aggregerat **modellprodukt-medelvärde** för en datumklass enbart om minst **fem** provpunkter finns där; inte för att påstå ett representativt beståndsmedelvärde. **Inga punkter/koordinater eller ursprungliga polygoner publiceras.**

## Kritisk produktkoppling
**Skogsstyrelsens v3.1 ImageServer är inte automatiskt identisk med SLU:s äldre raster `SGD2_BIO.tif`**, som används i den historiska biomassajämförelsen. Omdrev=2 i den aktuella bildtjänsten begränsar källurvalet men verifierar inte på egen hand att datumet avser **exakt den rasterproduktversion och pixel som gav biomassavärdet**. Vi är därför inte berättigade att kalla ett service-datum för ett verifierat efteravverkningsdatum i biomassarastret.

Det krävs en oberoende källkoppling genom till exempel arkiverade rasterband/katalog-ID, käll- och mosaikproveniens eller producentbekräftelse. Fram till dess är varje avgränsat medelvärde en **modellproduktproxy på en punkt med tidsmetadata från en separat tjänst**, inte ett kalibrerat värde för fysisk restbiomassa.

En datakälla som är otillgänglig eller returnerar NoData förblir **ej verifierad**, aldrig automatisk 0-ton eller godkänd datumkoppling. Även efter källkoppling återstår fysisk definition (stående träd kontra avverkningsrester, stubbar etc.), korrekt arealviktning och fältbaserad verifiering.

## Resultat och beslut
`docs/data/biomass_harvest_imagedate_228.json` produceras genom realdatajobb och publiceras endast efter automatiska stoppvillkor. Rapporten innehåller:
- antal tillgängliga och utvalda verkliga avverkningspunkter per år;
- antal entydigt daterade Avvdatum, lyckade UnixDay-svar, fel/NoData och grupper med mer än 30 dagars före-/efterrelation;
- små gruppers **antal**, men inga instabila medelvärden;
- två uttryckliga spärrar: **`source_SGD2_BIO_raster_is_same_product_version_as_service_verified=false`** och **`publishable_physical_rest_biomass_tTS_ha=false`**.

**Ingen ny fysisk rekonstruktion 2003–2018 eller modell-v2 skapas.** Först när rasterversion, observationstid och biomassakomponenter är verifierade kan en empirisk postavverkningsparameter skattas och känslighetsprövas för den historiska bakåträkningen.
