# #314 – Pröva oberoende biomassareferens i SLU:s Riksskogstaxeringsprovytor

## Utgångspunkt
PR #313 är mergad. Dess granskning av SLU2015 kontra SGD2 på **1 284 667 celler där båda modellerna är positiva** visade **+7,998 ton TS/ha** (+8,68 %) och en positiv produktskillnad i samtliga **15 av 15 större geografiska 20km-block**. Av hela 2015–SGD2-skillnaden kom **99,47 % från dessa båda-positiva celler**. Det är inte fältobserverad ökad biomassa. Tidigare arbeten #206–#213 och #258–#259 visar att vissa SLU-Riksskogstaxeringsdata finns men inte att de är oberoende av biomassakartornas träningsdata.

## Faktisk prövning med originaldata
Skriptet `scripts/audit_nfi_biomass_reference_readiness_314.py` laddar ned **SLU:s verkliga `swe_nfi_plotdata2.xlsx`**, läser det dokumenterade bladet `2007-2025` och kontrollerar kolumnerna `Year`, `Easting`, `Northing`, `Inventory_Date`, `DwStem`, `DwBranch`, `DwRootStump`, `MeanHeight`, `LandUseClass` och `StandAge`.

- `DwStem + DwBranch` är **Marklundmodellerad ovanstubbebiomassa i kg TS/ha**, inte direkt uppvägd fältbiomassa; rötter och stubbar utelämnas. Enheten kan konverteras till ton TS/ha genom division med 1 000, men ingen sådant värde används som träning eller raster-kalibrering.
- Luleågränsen är `docs/data/lulea_boundary.geojson`, verifierat **EPSG:4326**. Alla gränsvertex projiceras korrekt till **EPSG:3006** innan punkt-i-polygon. Enligt #259 är workbookkoordinaternas EPSG:3006 fortfarande **provisorisk tolkning** tills specifik metadata eller SLU verifierar den.
- För nominella produktår **2015 och 2018** inventeras ±2 inventeringsår (2013–2017 respektive 2016–2020). För varje fönster redovisas bara aggregerat antal tänkbara provyterader inom arbetsgeometrin, antal med giltiga `DwStem`/`DwBranch` och antal positiva modellvärden.
- Även aggregerade årsantal 2007–2025 beräknas. Alla enskilda geografiska koordinater, provyteidentiteter och råvärden stannar i Actions-körningsmiljön. Alla redovisade gruppantal under **10** undertrycks, så detta ger inte detaljerade småområdesuppgifter.
- Det görs **ingen rasterpunktjoin**, ingen statistisk tillväxtmodell och ingen påstådd kommunalt representativ biomassatotal.

## Oberoende och tidsrelevans – obligatoriska grindar
**Innan faktisk validering tillåts krävs** (1) styrkt EPSG-kod och positionsnoggrannhet för exakt SLU-workbook; (2) dokumenterat att använda provytor inte ingår i 2015-kartans eller SGD2:s modellträning; (3) kompatibla käll-/fältobservationstidpunkter snarare än bara nominella år; (4) metod för skillnaden mellan cirkulär provyta (7m radie) och 25m-rastercell; samt (5) bedömning av urvalets designrepresentativitet.

**Ingen fysisk tillväxt, ingen uppmätt skillnad i fältbiomassa 2015–2018 och ingen V4 accepteras på denna genomförbarhetsprövning.** Behov av producentbekräftelse kvarstår även om provyteantalet blir stort.
