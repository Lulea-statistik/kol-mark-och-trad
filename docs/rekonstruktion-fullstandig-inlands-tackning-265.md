# #265 – Hela Luleås skogsgrid: täckning i kust, nord–syd och inland innan biomassamodell

## Varför ny målpopulation?
#264 visar **−11,29 respektive −16,06 ton TS/ha** för nord minus syd i de två jämförbara östliga 20 km-banden 40 och 41 (SGD3−SGD2), men 2015–2018-kontrasten ändrar tecken mellan banden (−6,60 respektive +9,69). Bara två geografiska replikat och ett kustdominerat retrospektivt urval på 75 423 celler uppfyller inte kraven för en påstådd kommunal biologisk tillväxtgradient.

Vi måste etablera en **geografiskt bredare målpopulation** innan fler regressionsmodeller M4/M5 byggs.

## Ändring jämfört med #248–#264
Den nya körningen `scripts/audit_full_city_forest_coast_265.py` itererar **alla block/fönster i det faktiska 25-metersgridet** för Luleå, **utan `--stride 3` och utan att kräva giltig modellerad 2025-ålder, SGD3-värde eller särskilt skanningsdatum**.

Verkliga ursprungliga data och CRS:
- Registrerad avverkning och arbetsgeografi 2003–2018: 25m EPSG:3006 `/tmp/harvest_timeline_private.tif`; band 3 är befintlig innanför-mask, band 2 är odaterade händelser och band 1 daterade bitflaggor.
- Senare registrerade avverkningar 2019–2025: ursprunglig 25m EPSG:3006 `/tmp/harvest_2019_2025_private_239.tif`, full exakt gridmatchning.
- NMD2018 baslager från Naturvårdsverket: 10m EPSG:3006; skogskoder 111–117 och 121–127, hav 62, sjö/vattendrag 61. **Binär klassning sker på originalgridet före `WarpedVRT`-areamedelvärde av hela indikatorrastergridet till faktiskt 25m-grid**. Strikt skogsmark = >=99 % skog/known, <=0,1 % hav och <=0,1 % sjö/vattendrag.
- GSHHG high L1 marina kustlinjer: WGS84 EPSG:4326, full omprojektion av kustgeometri till EPSG:3006 via projektets redan verifierade #261-kod. Ingen inlandssjö räknas som hav.

## Kustavstånd och nord–syd
För att göra en **första skogstäckningsinventering över hela kommunen** i rimlig körtid rasteriseras den marina kustlinjen till ett **100m avståndsraster**, och dess euklidiska EDT-avstånd avläses vid var och en av de faktiska 25m-skogscellerna. Detta är **inte den exakta 25m-avståndsmetoden i #261**. Kustklasserna är 0–1km, 1–3km, 3–10km, 10–25km, >=25km, och celler nära avståndsgränser kan behöva ny beräkning på 25m eller från exakt geometri. Utanför Luleå-klippet läggs en **60km marginal** runt beräkningsdomänen så att gränseffekter från kustlinjer utanför kommunytan begränsas.

Redovisa:
1. Antal och areal **strikt NMD-klassade 2018-skogsceller** per havsavståndszon, nu även över 25km om data finns.
2. Andel skog med **inga registrerade** avverkningshändelser 2003–2025, där även odaterade händelser utesluts från denna delmängd. Inget registrerat ≠ ingen faktisk avverkning/gallring.
3. Antal skogsceller i **nord och syd** vid samma låsta northingdelning 7 300 000m, per havsavståndszon och separat geografiskt **20km-block**.
4. Massbalans: summa över alla kustzoner, nord/syd och block måste bli samma samtliga originalceller. Inga 2025-åldersvariabler väljer målpopulationen.

## Viktiga metodgränser och nästa steg
Den här körningen visar **faktisk geografisk NMD-skogstäckning i befintliga data**, inte jämförbarhet med fältobservationer, historiska biomassaårsramar, statistik om alla ägoslag i kommunen eller juridiskt verifierad landstatus. Ursprungsgränsen är den arbetsgeografi som används av befintligt 25m-tidslinjeraster; den betraktas inte som juridiskt certifierad kommungräns.

Om det nu finns tillräckligt med strikt skog i flera inlandsblock över 25km är nästa analys att ansluta **tidsmässigt och komponentmässigt jämförbara biomassaprodukter** till denna breda målpopulation och kontrollera datatäckning; först därefter kan man göra norr–syd- och kust–inlandstester med spatial blockvalidering och utan framtidsläckage.

**Ingen biologisk tillväxt, fysisk biomassaversion v2 eller M4/M5 uppskattas i #265.** Detta är en målpopulations-/datatäckningsgrind.

Den riktiga resultatfilen `docs/data/biomass_full_city_forest_inland_265.json` publiceras först av en grön GitHub Actions-körning.
