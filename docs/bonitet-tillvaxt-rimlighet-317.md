# #317 – Bonitetsbaserad rimlighetsprövning av historiska biomassaprodukter i Luleå

## Utgångsläge och exakta mål
Vi går vidare från PR #307–313:s verifierade modellproduktskillnad (SLU Skogskarta 2015 `Biomass_leaf.tif` mot SGD2 omdrev 2 `SGD2_BIO.tif`). Det gäller **1 286 044 identiska 25-metersceller (80 377,75 ha)** på strict NMD2018-skogmask utan registrerad daterad eller odaterad avverkning 2003–2018. Medlen är **92,05982 och 100,09223 ton TS/ha**; differensen +8,03241 ton TS/ha (**+8,725 %** av 2015 års produktvärde). Det är ett **tvåproduktsresultat och inte tillväxt**.

#317 bygger nu en riktig, reproducerbar, **bonitetsstratifierad originaldatajämförelse**, inte en ny antagandebaserad årsmodell. Prioritet: koppla *faktiska* tall-/gran-SIS-pixlar till biomassaprodukterna, ett separat 2010-modellerat ålders- och trädslagsskikt samt en dokumenterad tabell över potentiell produktion och Riksskogstaxeringens regionala statistik. Därmed kan framtida årsmodellförsök bedömas mer kritiskt utan att först anta en påhittad tillväxttakt.

## Tre slags underlag – inte samma sak

| Underlag | Källa | Enhet / betydelse | Vad den **inte** betyder |
|---|---|---|---|
| Tall- och gran-SIS | Skogsstyrelsen/SLU:s Norrbotten-ZIP (`sks_SISTall25.zip`, `sks_SISGran25.zip`) | Källproduktens råvärde; officiell 2026-10-02 SIS-dokumentation anger H100 i meter | Fältobserverad tillväxt varje år, verifierat historiskt 2003-SIS eller bevisad samma produktversion som 2026 PDF |
| Skogshögskolans bonitetstabeller | Skogskunskap, baserat på Skogsstyrelsens handledning (Hägglund/Lundmark) | **Potentiell medelvirkesproduktion under omloppstiden** i m³sk/ha/år efter H100, plats och vegetation | Inte realiserad volymtillväxt i ett visst bestånd ett visst år; inte nettoförändring i ton TS |
| Riksskogstaxeringen, Skogsdata 2025, tema s.18/Figur 5B | SLU | **Norrbottens län 2,7 m³sk/ha/år, medelår 2019 (tillväxtåren 2015–2023)**, ett regionalt referensvärde | Inte ett enskilt års tillväxt, inte Luleå-siffra, inte ton TS/ha/år |

**Källrättelse i PR #319:** SLU:s tabell 3.31a anger uttryckligen tillväxtåren **2015–2023 (medelår 2019)**. Siffran 2,7 är ett genomsnitt av nio tillväxtår med 2019 som medelår, inte resultatet för enbart 2019. Den tidigare motsatta tolkningen var felaktig. Kontrollera alltid `År (Medelvärde)` och aktuellt rullande tillväxtfönster vid jämförelser.

Källor:
- [Skogsstyrelsen/SLU: Skogliga grunddata – Ståndortsindex SIS, 2026-10-02](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-skogligagrunddata-standortsindexsis---produktbeskrivning.pdf), s.3,5–7.
- [Skogskunskap: Om bonitet – Skogshögskolans system, tabeller tall och gran](https://www.skogskunskap.se/rakna-med-verktyg/mata-skogen/bonitet/om-bonitet---skogshogskolans-system/), senast korrigerad 2024-10-23.
- [SLU: Skogsdata 2025](https://internt.slu.se/globalassets/ew/org/centrb/rt/dokument/skogsdata/skogsdata_2025_web.pdf), tema "Tillväxt, avverkning och naturlig avgång", s.18.

## Beräkning på exakt samma pixlar
`scripts/audit_locked_biomass_sis_bonitet_317.py` är **rasterdrivet**:

1. Återskapa #275:s identiska giltiga population via original **NMD2018/10m**, registrerade `Avvdatum` 2003–2018, SLU2015 biomassa (original 12,5m), SGD2 biomassa (original 10m) och originalens NoData/skalverifiering.
2. Läs **båda** officiella läns-SIS 10m från Norrbottens läns aktuella Atom-ZIP: ingen produkt eller trädslagsvariant ersätts med en påhittad karta.
3. Läs ursprungligt, verifierat **modellerat AGE2010, VOL2010, PINEVOL2010 och SPRUCEVOL2010 i EPSG:3021/25m**. Dessa är *modellskattade*, inte observerade beståndsåldrar eller bevis för den ståndortsvisande trädarten.
4. **Fullständigt rastergrid** reprojiceras/omsamplas till den faktiska EPSG:3006/25m-analysgriden med `WarpedVRT` innan någon pikseljoin. Ingen förenklad hörn-/bounding-box-reprojicering, ingen geopandas. Original-AGE2010 reprojiceras med närmaste granne; biomassa/volym med medel, SIS med närmaste granne (H100-klass).
5. Redovisa varje SIS-karta **separat** i H100-råklasserna saknad, under15, 15–19, 20–24, 25–29 och 30–59. Produktens `-1`/NoData blir **saknat**, aldrig låg bonitet. Varje SIS-stratum bryts även efter 2010-modellerad åldersklass, 2010-modellerad trädslagsdominans (60 % av totalvolym för ren tall/gran; annars blandat/okänt) och geografiskt 20km-block. Källrastren och båda produkternas biomassavärden är **exakt samma celler per grupp**.
6. Koppla publicerade bonitetstabellers bonitet till giltiga H100-värden **som ett intervall från olika kända region-/vegetationsklasser**, inte som en skattning av lokal realiserad tillväxt. Linjär interpolation används **bara mellan dokumenterade tabellpunkter**: tall H100 10–28 och gran H100 10–24. Utanför intervallet **ingen extrapolation**. För gran används bara de två *norra* vegetationsklasserna, och tallens tillgängliga nordliga respektive platsberoende tabellkolumner. Vi har ingen verifierad vegetation-/höjdkategori för varje pixel – ett klassintervall är därför en **villkorad produktionskapacitet**, inte ett uppmätt eller heltäckande prediktionsintervall.
7. Kontrollera exakt populationsantal **1 286 044**, total biomasstvärsnittssumma/medel och summor per båda SIS-kartor mot #275. Redovisa bortfall utanför tabellens H100-område separat. Spara bara en liten, aggregerad JSON-artifact i GitHub Actions, inga stora GeoTIFF i Git-trädet.

## Analytisk tolkning – vad tillåts?
- Om produktskillnaden 2015–SGD2 samvarierar med SIS, 2010-modellålder och dominerande trädslag, är den **struktur- och ståndortsberoende**. Det identifierar **inte** hur stor andel som beror på biologisk tillväxt respektive produktmetod.
- SIS är ett mått på **långsiktig potential**. Även bonitet i m³sk/ha/år kan inte jämföras direkt med modellernas ton TS/ha eller med den numeriskt annualiserade treårsdifferensen (+2,677 ton TS/ha/år, som bara är en *kvot mellan två produktvärden*). Ingen omvandlingsfaktor eller kalibrering införs utan dokumenterade biomassaallometriska komponenter.
- Ståndortsvisande trädslag behöver **inte** vara det dominerande trädslaget. Båda SIS-kartorna förblir separata och rapporteras på *samma population*. Tillväxtpotential per art kan inte väljas automatiskt från 2010 års PINEVOL/SPRUCEVOL.
- 2010-modellåldern har känt metodbrott och får inte behandlas som observerad historisk ålder; resterande avverkningar och skanningsdatum kan vara ofullständigt fångade.
- Kartans produkt 2025 och officiell dokumentation 2026 får inte tilldelas exakta observationsår 2003/2015/2018. **Byte-identitet mellan dokumentets SIS och läns-ZIP är inte verifierad.**
- Inte ett konfidensintervall, inga nya V4-parametrar, ingen årlig fysisk biomassaserie och inget påstående om Luleås verkliga kolförändring.

## Beslut och nästa etapp
#317 är en extern **plausibilitets- och stratifieringskontroll**, inte ett nytt biologiskt tillväxtestimat. När dessa delresultat är numeriskt verifierade:
1. Kontrollera SIS-produktversion och värdekodning med leverantör där det går.
2. Använd extern, artspecifik **åldersberoende volymtillväxt** och dokumenterad artspecifik biomassafaktor (inte en godtycklig andel av bonitet), tillämpade på *samma* celler och olika tidsrelaterade antaganden.
3. Jämför först **rimlighetsintervall** med historiska V2/V3, håll referensprodukter och uppmätt tillväxt åtskilda och underkänn saknade/odokumenterade stratum.

**Ingen V4 ännu – V2 referens och V3 känslighetsanalys förblir oförändrade.**
