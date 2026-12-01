# NMD2018-skogsmask for rekonstruerbarhet 2010 och 2003

**Status:** Metod och kallbaserad workflow. Resultat far bara anges nar Github Actions-verifiering har slutforts. Detta ar inte en historisk biomassarekonstruktion.

## Auktoritativ kalla
Naturvardsverket, NMD2018 basskikt, ogeneraliserat version 1.1, lansfil BD (Norrbotten):
https://geodata.naturvardsverket.se/nedladdning/marktacke/NMD2018/bas_lan_ogen/BD_lan_nmd2018bas_ogeneraliserad_v1_1.zip

Officiell produktbeskrivning: https://geodata.naturvardsverket.se/nedladdning/marktacke/NMD2018/NMD_Produktbeskrivning_NMD2018Basskikt.pdf

Klassgrupper:
- **Tradbarande skog (NMD cirka 2018):** 111-117 (utan vatmark), 121-127 (pa vatmark).
- **Temporart ej skog (NMD cirka 2018):** 118 respektive 128. Innehaller bl.a. hyggen och ska behallas som egen klass, inte exkluderas fran den historiska analysen.
- **Annan marktackning:** 2, 3, 41, 42, 51, 52, 53, 61, 62. 61 och 62 omfattar vatten.
- **NoData eller okand klass:** egen klass; inte noll biomassa och inte automatiskt "ovrig mark".

## Exakt arbetsflode - urvals- och arealandelar

1. Kontrollera NMD-kallans EPSG:3006 och 10 m x 10 m. Kontrollera argang och version, inte en senare NMD-klassuppsattning.
2. Klipp till kommunens bounding box i ursprungs-CRS; anvand hela originalgridet inom rutan, utan att forvaxla transformerade bounds med reprojicerade celler.
3. **Klassificera kallrastret pa dess ursprungliga 10-metersceller forst:** binara lager for tradbarande skog, temporart ej skog, ovrig kand mark och giltigt NMD-varde.
4. **Fullstandig omprojektion/omsampling av indikatorrastren** till avverkningsmaskens faktiska 25-metersgrid EPSG:3006 med WarpedVRT och Resampling.average. Det ar andelar, inte originalklasskoder, som medelvardesbildas.
5. For varje 25-meterscell klassas dominant NMD-klass bara om kand NMD-tackning ar minst 99 procent och en klass tacker minst 50 procent av cellen. Annars blandklass eller okand. Dessutom summeras fraktionell areal for varje klass, vilket undviker att majoritetsklass automatiskt antas tacka hela malcellen.
6. Koppla klass/andelar till samma verifierade registrerade avverkningsgrid 2003-2018 och 2015-/2018-modellraster som i PR #149; separera de sex exklusiva potentiella ankarklasserna for 2010 och 2003. Anvand inte 2010 ars biomassamodell.
7. Redovisa klassernas cellantal och delarealer samt hur stor del av varje klass som har ett potentiellt anvandbart modellankare.

## Metodavgransning

- **NMD2018 ar markklass omkring 2018, inte historisk skogsmarkskarta for 2010 eller 2003.** Att en cell ar skog 2018 bevisar inte att den var skog 2003.
- NMD:s klass temporart ej skog ar sarskilt viktig for rekonstruktion av omraden dar trad avverkats.
- 25-meters rutnatets kommungransceller kan vara delvis utanfor sjalva kommunpolygonen: resultat ar rutyta inom gransmask, inte exakt polygonklippt markareal.
- Varken NMD2018-basskikt, SLU Skogskarta 2015 eller SGD2 2018 har i detta steg omvandlats till verifierad historisk biomassamangd i ton TS eller m3sk.
- Saknad registrerad avverkning ar inte bevis att aldre bestand inte avverkats.
- Alders-, tradslags-, volym- och bonitetsraster ar **nasta separata verifieringssteg** innan fysikaliskt och biologiskt forsvarbar bakatrakning.
- Kvalitetssparren forutsatter verkligt nedladdad NMD, kall-CRS, korrekt 10 m klassindelning, exklusiva malarsklasser, sammanfallande 25-metersgrid och faktiska avverkningsdatum.
