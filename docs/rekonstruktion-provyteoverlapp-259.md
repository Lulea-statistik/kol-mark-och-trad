# #259 – Geografisk genomförbarhet för fältvalidering av SLU:s historiska åldersraster

## Bakgrund
#258:s **verkliga** SLU-arbetsbokskörning räknade 43 892 nationella provytor med giltig `StandAge` under 2007–2025. Detta är inte 43 892 ytor i Luleå. Att göra en raster–fältmatchning direkt skulle riskera felaktig koordinattolkning och falska anspråk på oberoende validering.

## Faktiskt nästa steg
Den nya körningen läser verkliga `Year`, `Easting`, `Northing` och `StandAge` från `swe_nfi_plotdata2.xlsx`, och testar geografiskt antal provytor inom projektets Luleå-arbetsgeometri. **Enskilda koordinater, provyteidentiteter och radvärden lämnar aldrig körningsmiljön.**

Gränsfilen `docs/data/lulea_boundary.geojson` är uttryckligen en **arbetsgeometri, ej juridisk gräns**, med verifierat **EPSG:4326**. Alla gränsvertex reprojiceras till **EPSG:3006**, inte bara bbox/hörn. Koordinaterna i Excel tolkas **provisoriskt** som EPSG:3006 utifrån befintliga kataloguppgifter; innan en slutsats dras om vilka provytor som faktiskt ligger i Luleå krävs **officiell produkt- och koordinatverifiering för exakt workbook**.

## Automatiska leveranser
- Antal nationella rader med giltiga koordinatvärden.
- Preliminärt antal inom Luleå arbetsgeometri samt antal med giltig `StandAge`.
- Preliminära antal i ±2-årsfönster kring 2010/2015/2018, och ålder 0–100 respektive toppkodad 101.
- Fördelning efter bred åldersklass. **Cellvärden under 10 undertrycks** i publikt resultat.
- Explicit stopp: detta är *inte* faktisk rastervalidering, slumpmässigt eller designbaserat urval, bevis på att koordinater är exakta eller bevis på oberoende från SLU:s träningsprovytor.

## Nästa skarpa grind
Fortsätt till verklig anonymiserad rasterprovytejämförelse endast när producentuppgifter har verifierat (1) koordinat-CRS och positionsnoggrannhet, (2) vilka fältprovytor som inte använts i respektive åldersprodukts träningsdata, (3) mätår/observationstid och (4) hur provytors 7 m radie/markklass ska jämföras med 25 m-pixel och NMD-skog.

**Status:** #259 gör en riktad kontroll av genomförbarhet. Ingen ny fysisk M4/M5 eller v2 godkänns.
