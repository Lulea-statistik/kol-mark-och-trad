# #321 – Skogskunskaps bonitetskarta som extern kontroll och GIS-karta över Luleås skogsblock

## Källgranskning efter användarens tips (14 december 2026)

[Skogskunskap: Hur snabbt växer skogen?](https://www.skogskunskap.se/aga-skog/fakta-om-skogen/fakta-om-skogen/hur-snabbt-vaxer-skogen/) (senast korrigerad **2026-06-02**) innehåller en svensk **översiktskarta över regional bonitet**, med hänvisning till Riksskogstaxeringen. Artikeln anger en medelbonitet på ungefär **3 m³sk/ha och år i norra Norrland**, mot **8,6 m³sk/ha och år i Götaland**. Faktorer som stårort, klimat, mark, trädslag, ursprung och skötsel påverkar tillväxten.

**Avgörande:** Skogskunskaps bild är **inte ett 10 m eller 25 m geografiskt rådataskikt över Luleås realiserade beståndstillväxt**, och regional bonitet är **inte uppmätt årlig nettobio­massaförändring**. En sådan bild ska användas som kontroll av rimlig storleksordning, inte som en geografisk omräkningsfaktor för enskilda 25m-celler.

Vi har dessutom verifierat följande mer precisa externa källor:

- **SLU Skogsdata 2025, tabell 3.11b (2020–2024):** Medelbonitet för produktiv skogsmark i **nor­ra Norrland 3,2** utanför formellt skydd, **2,4** inom formellt skydd och **3,1** för samtliga; m³sk/ha och år. [Originalpublikation](https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/skogsdata/skogsdata_2025_web.pdf#page=113).
- **SLU arbetsrapport 558 (Fridman & Nilsson 2025), tabell 10, s.80:** För **nor­ra Norrland, alla ägare** redovisas för medelår **2018** en avsatt volymtillväxt på **3,2 m³sk/ha och år** och en bonitet på **3,2**, samt **101 %** för relationen tillväxt/bonitet. Relationen bygger på ej avrundade underlagsvärden och är **inte** ett tillväxttal för specifika celler i Luleå. Rapportens områdes-/tidsavgränsning skiljer sig från Skogsdata 2025. [Originalrapport](https://pub.epsilon.slu.se/36526/1/fridman-j-et-al-20250314.pdf#page=83).
- **SLU officiell åldersvis tillväxt (PR #319) och relativt medelfel (PR #320):** **Norrbottens län**, produktiv skogsmark utanför formellt skydd, medelår 2020 = tillväxtåren **2016–2024**: **3,0 m³sk/ha och år med relativt medelfel 1,2 %**. För **nor­ra Norrland** under motsvarande förutsättningar: **3,5 m³sk/ha och år med relativt medelfel 0,9 %**. Detta är skattningar av avsatt *volymtillväxt*, inte bonitet och inte ton TS/ha/år. Antalet matchade värden i #320:s godkända GitHub Actions **49269527779** var **864/864**.

## Verifierat geografiskt resultat från PR #321

**GitHub Actions #49271328159: godkänd full GIS- och referenskontroll.** Båda original-SIS-kartorna och 2015/SGD2-biomassaprodukterna har slutits på **17 verkliga 20km-geografiska block**, varav **2 har färre än 1 000 skogsceller** i den låsta populationen.

| Källa / kontroll | Tall-SIS | Gran-SIS |
|---|---:|---:|
| Samma låsta skogsceller | 1 286 044 | 1 286 044 |
| SIS-H100 giltiga celler | 1 060 581 | 1 061 039 |
| Celler inom publicerad bonitetstabell | 1 059 037 | 1 059 974 |
| Tabelltäckning | 82,35 % | 82,42 % |
| Villkorad min–max bonitet, medel över tabelltäckta celler | **3,506–4,074** | **3,362–3,675** |
| Skillnad i icke-harmoniserade biomassaprodukter på alla låsta celler | +8,032 ton TS/ha | +8,032 ton TS/ha |

Bonitetsenhet m³sk/ha och år; biomassaskillnadens enhet ton TS/ha och **inte uppmätt tillväxt**. Täckningsprocenten är uttryckligen beräknad med hela den låsta skogspopulationen i nämnaren. I bonitetsmedel ingår **endast** celler inom bonitetstabellens giltiga H100-intervall. Dessa resultat beskriver ett **villkorat, artspecifikt tabellintervall på skogsceller med SIS-täckning**, **inte** ett tillförlitligt kommunalt medel för bonitet. Orsaker till att siffrorna inte kan likställas med Skogsdata 2025:s 3,2 i norra Norrland är olika geografiskt urval, exklusion av registrerade avverkningar, modellsamband, förlorad SIS-täckning, eventuellt val av fel ståndortsvisande art samt okända skillnader i produktperiod och definition.

**Viktigt:** Både tall- och gran-SIS beräknades för **samma** 1 286 044 celler, inte för varsin delmängd som kan adderas. Skillnaden i modellerad biomassa återfås inom vardera och stämmer med PR #317:s totalt +8,0324 ton TS/ha. Därmed har kartan inte tappat skogsceller eller dubbelt räknat biomassan.

## PR321 – vad ska nu publiceras?

Vi skapar en **interaktiv karta med de geografiska 20 km-block som beräknats från faktiska ursprungliga GIS-data i PR #317**. Den finns som `docs/bonitet-tillvaxt.html` och nås från webbplatsens kartnavigation.

**Fasta källor** som återanvänds i verifierbar GitHub Actions:
- **Original GIS #317**, körning **49233725641**, artefakten `real-locked-biomass-sis-h100-bonitet-317`: på **1 286 044 identiska 25m skogsceller i EPSG:3006 (80 377,75 ha)** finns H100 för två *separata* officiella SIS-kartor (tall/gran), 2010-modellerad ålder och trädslag, originala biomassaprodukter från 2015 respektive SGD2 samt 20km geografiska block.
- **Original officiell statistik #320**, körning **49269527779**, artefakten `real-SLU-Norrbotten-age-increment-relative-SE-320`: verifierade Norrbottens och Norra Norrlands medeltillväxt och deras riktiga relativa medelfel.

### Reproducerbar beräkning

`scripts/build_verified_bonitet_growth_block_map_321.py`:

1. Läser enbart **de två verifierade originalartefakterna**, inte nytt syntetiskt raster eller GIS-data. Populationsstatus och källversioner måste matcha originalen, och exakt **1 286 044** celler återfås inom vardera SIS-produkten.
2. För varje 20km-block i den faktiska originalgriden summeras skogsceller, ursprungligt H100-bortfall och celler inom bonitetstabellens giltiga H100-intervall. **Ingen extrapolation** utanför tabellernas intervall. Hela låsta populationen ingår i nämnaren vid procentuell SIS-täckning.
3. Bonitetstabellens **villkorade lägsta och högsta potentialvärden** i m³sk/ha och år aggregeras endast över giltiga **tabelltäckta celler**. Både tall- och gran-SIS beräknas **var för sig**, aldrig summerade till dubbel areal. Det dominerande trädslaget i en modellcell antas inte automatiskt vara det ståndortsvisande trädslaget.
4. Biomassaproduktskillnaden (SGD2 minus SLU2015) redovisas separat som **modellerad produktnivåskillnad i ton TS/ha, inte biologisk tillväxt**. Alla block måste sluta numeriskt till PR #317:s globala ursprungssumma **+8,032409 ton TS/ha**, på exakt samma skogsceller.
5. Befintliga block-ID:n definieras i **EPSG:3006**, med 20km kvadrater. Kvadratpolygonernas fyra sidor densifieras till 2,5km-segment **innan varje gränsvertex omprojiceras från EPSG:3006 till EPSG:4326** med `pyproj`. Kartans Leaflet visar dem sedan i faktisk EPSG:3857. **Alla ursprungliga raster hade redan reprojicerats som hela grid till EPSG:3006 före PR #317:s GIS-join.** Vi lägger aldrig originalraster direkt i webbkartan baserat enbart på reprojicerade bounds.
6. Kvadraterna visar **analysblock**, inte exakt skogstäcke eller Luleås juridiska kommunpolygon. Den befintliga `docs/data/lulea_boundary.geojson` är verifierad EPSG:4326 men har endast status arbetsgeometri. Block med **färre än 1 000 skogsceller** särmarkeras.
7. Publiceringskontrollen använder #317:s faktiska celltal **1 059 037** bonitetstabelltäckta tall-SIS-celler respektive **1 059 974** gran-SIS-celler. Totalt motsvarar detta cirka **82,3–82,4 %** av kohorten. Bortfallet på knappt 18 % redovisas, aldrig som 0.
8. Enbart en liten **GeoJSON-baserad JSON** `docs/data/bonitet_growth_reference_321.json` produceras. Den granskas och publiceras till GitHub Pages efter merge till main med en separat `push`-körning. Vid PR-körning laddas samma källfil upp som Actions-artefakt utan att ändra huvudgrenen.

### Hur kartan ska användas och tolkas

Kartans valbara färgläggningar visar (a) lägsta eller högsta **villkorade** tabellbonitet från tall-/gran-SIS, (b) andelen låsta skogsceller där tabellen faktiskt ger ett tillåtet värde, och (c) skillnaden mellan de två ursprungliga modellerade biomassaprodukterna. Popup visar giltiga SIS-celler, hektar och bonitetsintervall.

**Skogskunskaps översiktskarta, SLU:s bonitet (3,2), Norrbottens faktisk tillväxt (3,0) och vår villkorade H100-tabellbonitet beskriver olika storheter och andra referenspopulationer.** De ska visas bredvid varandra för en kritisk nivåkontroll, men en numerisk skillnad mellan dem får inte beskrivas som bias eller växande/skadad skog i Luleå.

SLU:s 2025-bonitet avser **produktiv skog** med definierade skyddskategorier, medan vi använder ett låst urval utifrån **NMD2018-skogmask** utan registrerad avverkning. Ålder 2010 är modellskattad, käll-SIS-produkternas exakta version och observationstid är inte lika med antagen biologisk tillväxt 2003–2018, och rötter/blad/stamkomponenter i biomassaprodukterna är inte metodharmoniserade.

**Vi inför ingen överföring av 3,0, 3,2 eller 3,5 m³sk/ha/år till en cellvis tillväxtparameter. Ingen ton TS per m³sk-omvandling. Ingen V4. V2-referensen och V3-känsligheten är oförändrade.**

## Nästa värdeskapande modellsteg

Efter att GIS-vyn och den geografiska SIS-kontrollen är publicerade rekommenderas **litteraturstödda, ålders- och ståndortsberoende volymfunktioner för tall och gran** (med definitionskontroll mot svenska försöksdata), samt **trädslagsvisa biomassakomponentfunktioner**. Alternativa år/observationstid och osäkerhet ska redovisas, men **inte kalibreras för att tvinga de icke-harmoniserade biomassaprodukterna att överensstämma**.
