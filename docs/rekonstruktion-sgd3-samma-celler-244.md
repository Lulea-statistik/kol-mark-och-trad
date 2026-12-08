# #244 – Faktiska SGD3-biomassaceller och 2025 års laserskanningsindex på exakt samma skogsurval

## Användarens mål
En tidsmässigt korrekt treankarsjämförelse **SLU Skogskarta 2015, Skogliga grunddata omdrev 2 (SGD2, laserindex 2018), Skogliga grunddata omdrev 3 (SGD3, laserindex 2025)** innan samma biologiska tillväxtprincip prövas framåt och bakåt. **Inte** en bakåträkning med nytt namn eller en oberoende fältvalidering ännu.

## Existerande originalunderlag som återanvänds
- [#237](data/biomass_fixed_joint_growth_sources_237.json): **130 623** exakt matchade EPSG:3006/25m-skogsceller med giltiga äldre biomassa- och strukturindata, utan registrerad avverkning 2003–2018.
- [#238](data/biomass_age2025_fixed_cohort_238.json), [#239](data/biomass_post2018_harvest_age_239.json): av detta har **109 651** celler båda giltiga **modellerade** betaåldrar 2025 och saknar registrerad avverkning 2019–2025. Detta garanterar inte beståndskontinuitet eller ålder 2015/2018.
- [#242](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/biomass-sgd3-omdrev3-lulea-v1): verkligt arkiverat **SGD3 omdrev 3**, källans EPSG:3006/10m, kommunutklipp, checksumma och proveniens. Rasterfilen är **endast biomassaband**, inte bildtjänstens tidsband 8.
- [#243](data/sgd3_lulea_scan_index_dates_243.json): faktiska Skogsstyrelsen-indexrutor från **Omdrev 3** i Luleå: **430** daterade polygoner under 2025 (12 augusti–25 september), **3 915 874** indexdaterade 25m-celler inom arbetsgränsen. Detta är inte samma sak som giltiga biomassapixlar.

## Vad som verkligen beräknas

`scripts/audit_sgd3_same_cohort_244.py` tillför **enbart en källkorsning** i den befintliga faktiska `scripts/pilot_same_cells_2015_species_biomass_189.py` där original `base`, `yearbits`, `joint`, de nya registrerade händelserna och båda 2025-åldersraster redan befinner sig **på exakt samma pixel**. Inga nya källskogsmaskelement har hittats på.

1. Läs tidigare arkiverade 2015-/SGD2-ankarna och **endast** #242:s faktiska SGD3-release. Verifiera TIFF:s SHA256, käll-CRS och original 10m-upplösning.
2. Anropa återanvända #243:s **officiella vektormetadata** och rasterisera verkliga `Omdrev = 'Omdrev 3'`-polygoner till en temporär datumgrid, med kontroll att källa och population stämmer med publicerad #243-rapport. Ingen extra ny källa eller påhittad skanningsdag.
3. Reprojicera hela SGD3-biomassarastret med `WarpedVRT(..., resampling=average)` till samma **verkliga** EPSG:3006/25m-grid som #189. Bevara NoData och nollvärden separat. Rasterisera skanningsindex till 25m och vid behov reprojectera det **fulla datumgridet** med närmaste granne till den faktiska analysgriden (inte enbart hörn eller bbox).
4. För **både** exakt #237 och snävare exakt #239 räknas exklusiva cellklasser: (a) giltig SGD3-biomassa + 2025-daterat skanningsindex, (b) endast SGD3-biomassa utan sådant index, (c) endast daterat index utan giltig biomassa, (d) ingetdera. Summorna måste exakt reproducera **130 623** respektive **109 651** originalceller, inte grannpopulationer eller matematiska överlappningsgränser.
5. Beräkna källprodukternas **beskrivande modellerade biomassanivåer på exakt samma celler** där alla tre raster och 2025-indexet finns. Redovisa produktvisa råmedelvärden och råa skillnader **utan** att kalla dem uppmätt tillväxt. Det finns ingen ny fysisk biomassamodell v2.

Ny publicerad rapport efter godkänd faktisk GitHub Actions-körning: `docs/data/biomass_sgd3_same_cohort_scan_244.json`. Om något urval skiljer sig från originalrapporterna eller om SGD3 bara finns utanför indexytorna skall jobbet stoppa eller tydligt rapportera verklig nolltäckning, **inte** fylla i uppskattade celler.

## Begränsningar
- Det källsäkra **laserskanningsdatumet är från 2,5 km-indexrutorna**, inte från källdatats specifika SGD3-biomassapixel. Band-8-`UnixDay` från den kombinerade bildtjänsten har inte hämtats (tidigare HTTP 401).
- Registrerad avverkning 2003–2025 är ett ofullständigt observationsregister, inte en fullständig störningshistoria.
- De tre biomassakällornas modellfamiljer, komponentdefinitioner, referensdatum och fel har **inte** kalibrerats om till en enda oberoende faktisk skogsbiomassatidsserie. Detta steg är produktjämförelse och tids-/täckningsscreening, inte biologiskt validerad framåträkning.
- Den befintliga #189-piloten är ett **spatialt systematiskt urval** av cellblock, inte full kommunstatistik eller slumpmässiga oberoende provytor.
- SLU2010 ingår **inte** i #244:s jämförda biomassaanakare och får inte tas tillbaka som träningsfacit.

## Följande steg
Verifiera rasterproduktens identifiering med skanningsindexet samt biomassa-komponenternas likvärdighet. Därefter testas 2015 → SGD2, 2015/SGD2 → SGD3 och motsatt riktning med **blind valideringspopulation och åtskild kalibrering**, annars blir en inverterbar modell ett skenbart bevis på sin egen giltighet.
