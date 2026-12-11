# #316 – Kontrollera provytornas GPS-metod och träningsoberoende före rastervalidering

## Varför detta steg behövs
PR #315 är mergad med godkänd Github Actions #48801987308. Både `Easting` och `Northing` i den exakta SLU-arbetsboken `swe_nfi_plotdata2.xlsx` har verifierad deklaration **SWEREF99 TM (EPSG:3006)**. Av totalt 241 preliminära Luleå-provyterader i arbetsgeometrin finns 101 inom perioden 2013–2017 och 70 inom 2016–2020. De motsvarar 81 respektive 70 unika provyteidentiteter och **39 identiteter finns i båda överlappande tidsfönstren**. Detta är inte 39 verifierat upprepade provytmätningar.

## Ny primärkälla från SLU
**NFI data for calibration**, https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf (kontrolleras direkt i workflow #316).

SLU dokumenterar att:
- de publicerade koordinaterna representerar positioner i SWEREF99 TM;
- navigering till provytornas **teoretiska position** **fram till 2023** utfördes med **handhållen Garmin-GPS**;
- **från och med 2024** används **Emlid RS3 RTK GNSS**, för vilken 2–5 cm anges som utrustningens/navigeringens noggrannhet;
- filen innehåller *tillfälliga* provytor avsedda för fjärranalysreferens/validering, men **inte** för att skatta en geografisk regions totaler eller medelvärden.

**Avgörande källtolkning:** 2–5 cm uppges **inte** för historiska Garminpositioner från 2013–2020, och dokumentet visar inte att filens exportkoordinater motsvarar *faktiska* provytecentra med samma precision som navigationsutrustningen. Inte heller är eventuella förskjutningar av publicerade koordinater kvantifierade. Dokumentets beskrivning av användningsområde som fjärranalysreferens visar **inte** att provytor saknas i träningsmängderna för exakt SLU2015 `Biomass_leaf.tif` och SGD2 `SGD2_BIO.tif`.

## Kod och maskinella stopp
`scripts/audit_nfi_location_method_independence_316.py` läser godkänd originalartefakt från #315 **och den aktuella SLU-PDF:en**. Den bekräftar metodbrytåret 2024, käll-CRS och begränsningar; spärrar automatiskt påståenden om historisk centimeterprecision, oberoende valideringsprovytor, faktiska biomassavalideringsfel och godkänd V4.

Inga provyterader, koordinater, identiteter eller biomassavärden lagras i artefakten. Stor rådata lagras inte i Git.

## Tydlig nästa datainsamling
Skicka eller begär följande producentuppgifter för de två **exakta** biomassarastren:
1. Är `Easting`/`Northing` provytornas verkliga eller teoretiska positioner, och är de anonymiserade/förskjutna? Hur ser typiskt/maximalt lägesfel ut för 2013–2020?
2. Ingick NFI:s tillfälliga provytor i träning, urval av modellparametrar eller validering av `Biomass_leaf.tif` respektive `SGD2_BIO.tif`? Kan ett säkert *icke-träningsurval* identifieras?
3. Vilka tidpunkter och samma biomassa-/allometrikomponenter gäller för de två exakta rasterprodukterna?
4. Hur bör cirkulär provyta med 7m radie jämföras med 25m EPSG:3006-grid när källraster är 12,5m respektive 10m?

Detta är en **källgrind, inte ett biomassamodelltest**. V2 historisk referens och V3 känslighetsanalys förblir oförändrade; ingen V4.
