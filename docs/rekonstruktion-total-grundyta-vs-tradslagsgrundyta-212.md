# PR #212 – Räcker total grundyta i stället för trädslagsvis grundyta?

## Utgångspunkt: verifierad ablationsanalys #211

Det gemensamma testet på **6 519** Riksskogstaxeringsprovytor visar att tillägg av fem trädslagsvisa grundytevariabler gav lägre MAE (ton TS/ha) mot Marklund-beräknad biomassa ovan stubbskär:

| Modell | Traktvis test (MAE) | Separat 2018-test (MAE) |
|---|---:|---:|
| Bas: trädslagsvolym, medelhöjd och total Dgv | 7,5604 | 8,1481 |
| + Stamantal | 7,3894 | 8,0013 |
| + Trädslagsvis grundyta | **6,2228** | **6,8418** |
| + Ålder | 7,5629 | 8,0176 |
| + SI + trädslag för SI | 7,5250 | 8,0503 |
| + All struktur (utan ålder/SI) | **6,1201** | **6,8392** |
| Full modell | 6,1433 | 6,8582 |

Dessa siffror hämtas från faktiskt publicerade `docs/data/biomass_nfi_marklund_ablation_211.json`. **Ålder och SIS har litet tillskott vid prediktion av biomassaförråd när volym och höjd redan är kända. Det säger inte att de saknar effekt på biologisk tillväxt eller bakåträkning i tiden.**

### Kvarstående skillnad mot Luleås GIS-variabler

I Riksskogstaxeringens öppna provytedata finns `BaPine`, `BaSpruce`, `BaBirch`, `BaContorta`, `BaOtherDec`. I GIS-projektet finns Skogsstyrelsens **totala grundyta** från omdrev 2 men ännu inga källverifierade **trädslagsvisa grundyteraster** i den gemensamma skogspiloten. Översättning av trädslagsvis provytegrundyta till ett rasterbaserat beståndsvärde är alltså inte möjlig utan vidare.

## PR #212:s faktiska realdatatest

`scripts/pilot_nfi_total_vs_species_basal_212.py`:

1. Hämtar **samma originalfil** från SLU och kör exakt samma `read_arrays()` som #210–211; kräver originalkohorten **36 518** kompletta provyterader.
2. Beräknar total grundyta **per provyterad** som summan av de fem faktiska `Ba*`-kolumnerna. Ingen egen grundyta hittas på; enheterna är SLU-filens egna och deras sifferekvivalens med Skogsstyrelsens nedladdade omdrev2-raster är ännu inte oberoende verifierad.
3. Jämför fyra modeller på exakt samma träning/testprovytor, med samma valideringsalgoritm som #210:
   - Basmodell: fem trädslagsvolymer, MeanHeight, MeanDbhAll.
   - Basmodell + **total grundyta** (ett sammanlagt basytmått).
   - Basmodell + **trädslagsvis grundyta** (fem separata basytmått).
   - Basmodell + total grundyta, StandAge och SiteIndex/SISpecies (för att pröva om en möjlig GIS-tillgänglig modell gynnas av dessa variabler).
4. Samtliga fyra utvärderas med **TractID-gruppdelning**, och separat med **hela 2018** samt alla trakter som förekommer under 2018 uteslutna från träningen. Inte ett enda provyte-ID, koordinat eller enskild modellprediktion publiceras.
5. Resultatet blir faktisk aggregerad MAE, RMSE och R² mot `(DwStem+DwBranch)/1000` i ton TS/ha, samt förbättring relativt basmodellen och skillnad mot trädslagsvis grundyta.

## Tolkning och spärrar

- Att **total grundyta** förbättrar provytemodellen är en nödvändig men **inte tillräcklig** förutsättning för karttillämpning. Den officiella tjänsten anger grundyta i m²/ha, men sifferekvivalensen med nedladdad Norrbotten-ZIP-produkt behöver fortfarande källgranskas.
- **Marklund-beräknade torrviktskomponenter är målvariabel**, inte ett oberoende fältvägt biomassafacit. Ingen skattning av biologisk tillväxt genom 2003–2018 utförs.
- De öppna SLU-provytorna är utvalda för fjärranalysvalidering, inte ett designviktat urval för Luleås totalskattning. Träningens oberoende av original-GIS-raster är inte verifierad.
- **Inga modellvikter eller provyteposter exporteras**, och inget resultat appliceras på projektets 25m-raster i denna etapp. Rastertäckning för SIS och grundyta överlappar inte nödvändigtvis på exakt samma celler trots gemensam 183 407-cellers referenspopulation.
- Varken biologisk bakåträkning, ny v2 eller verkligt avverkade ton skapas.

Efter kontrollen väljer vi empiriskt om en total-grundytamodell ens är relevant. En eventuell GIS-pilot kräver sedan korrekt **EPSG:3006**, fysisk skala och enhetskontroll för samtliga originalraster, samtidig celltäckning, matchning mellan modellår och inventeringsår samt oberoende validering av geografisk överförbarhet.
