# PR #339 – Beräkna A0, A1 och A2 på exakt samma skogsceller och pröva osäkerhet

## Varför vi gör om modelljämförelsen

Den nya översiktssidan (PR #337) visade bara de gamla bakåträkningarna från PR #275, där samma årsvisa, antagna nettoprocent användes för hela skogen. Det är **en berättigad invändning mot modellens biologiska realism**, eftersom projektet redan har verifierat regionala åldersberoende volymtillväxtdata (#319, #320), ursprunglig modellerad 2010-ålder, separata virkesvolymer för SLU2015/SGD2, verkliga SIS/H100-raster (#317), och faktiskt daterade avverkningar (#270–294).

Det är dock en minst lika viktig observation att **de många rastercellerna inte innebär miljontals oberoende fältmätningar** och att de 2010/2015/2018-årgångar vi jämför **inte har bevisat identiska komponentdefinitioner, observationsår eller modellbias**. Här prövar vi därför *på verkliga rasterceller* om ålder och ståndort ger en **stabilare, biologiskt mer motiverad hypotetisk historisk form**, inte om vi har verifierat verkligt årligt upptag av kol.

## 1. Inventerade original – aldrig uppfunna rådata

| Källa | Verkligt ursprung | Roll |
|---|---|---|
| Fast historisk skogspopulation | PR #275, 1 286 044 låsta 25m-celler, 80 377,75 ha EPSG:3006; strikt NMD2018-skog och **ingen registrerad avverkning 2003–2018** | Hela A0–A2-pixelpopulationen **identisk** varje år, båda ankare. |
| SLU2015 biomassa | Ursprunglig \`Biomass_leaf.tif\` -> verifierad GitHub Release \`biomass-source-clips-lulea-v1\`, native EPSG:3006 12,5m | Separat biomassankare år 2015 (modellprodukt, inte fältmätning). |
| SGD2 biomassa | Ursprunglig \`SGD2_BIO.tif\` -> samma SHA256-kontrollerade Release, native EPSG:3006 10m | Separat omdrev2-modellankare för nominellt 2018. |
| SLU2010 biomassa | Exakt SLU \`BIOMASS_XX_P_10.tif\`, EPSG:3021 25m, arkiverad med SHA256 | **Endast slutlig extern modellproduktdiagnostik**, aldrig kalibrering eller träningsmål. |
| SLU2010 AGE | Ursprunglig kNN \`AGE\` via \`forest-age-lulea-2010-v1\`, EPSG:3021 25m, SHA256 | Osäker historisk åldersproxy; **ej fältålder**, kan inte användas som årligen observerad ålder. |
| SLU2015 virkesvolym | \`https://gis.slu.se/data/slu_forest_map/2015/data/VolTot_leaf.tif\` | Samma källfamilj som 2015-biomassan, V(m³sk/ha) vid ankaret. |
| SGD2 virkesvolym | \`https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_VOL.tif\` | Samma källfamilj som SGD2-biomassan; separat från 2015-volymen. |
| Norrbottens regionala åldersvisa medeltillväxt | SLU tabell 3.31c, officiellt API, faktiskt nedladdad i PR #319 Actions #49266205906; SHA256 \`4c1ad6008ec5bf1d36310486416d222a118c5fe8fc54f95bebfb7c58ff760575\` | Källanknuten **form** för åldersberoende volymtillväxt. 2010-profilen är nioårsmedel 2006–2014, ej årsvärde eller nettoproduktion. |
| SIS tall resp. gran | Skogsstyrelsens riktiga läns-ZIP:er \`sks_SISTall25.zip\`, \`sks_SISGran25.zip\` via officiella geodataflöden, native EPSG:3006 10m | Två **separata**, alternativa H100-produktivitetssensitiviteter, inte en automatisk härledning av ståndortsvisande art. |
| Registrerade avverkningar | Skogsstyrelsen, faktisk \`Avvdatum\` 2003–2018, rasteriserad på 25m målgrid | **Exkluderas i hela A0–A2-kohorten**, men redovisas separat från verifierad PR #293 V0–V2. |

**GIS-regel:** Ingen \`geopandas\`. Verifiera originalens EPSG, pixelstorlek, rasterband, NoData, skala och arkivhash. NMD-klasserna görs till **10m-binära indikatorer före** avsiktlig arealmedelssamplad **fullständig rastergridsreprojicering** med \`WarpedVRT\` till **exakt EPSG:3006/25m** och den ursprungliga historiska \`Avvdatum\`-griddens transform. SIS/H100 använder nearest för kategorin/proxyn. Maskera NoData innan cellsummering. Tillåter aldrig bara reprojicerade koordinathörn eller bounding boxes som ersättning för rasterreprojicering.

## 2. Fyra jämförbara scenariofamiljer

| Kod | Modell | Uttrycklig begränsning |
|---|---|---|
| **A0** | Oförändrad tidigare antagen nettotillväxt från #235/#275; central **1,3 %/år**, låg **0,6 %/år**, hög **2,5 %/år** | **Inte** verklig tillväxt, utan låst referens utan struktur. |
| **A1** | Tillväxtfaktorn varierar med **2010-modellerad ålder**, ett hypotetiskt årsskift för kontinuerligt bestånd och den **ursprungliga ankarspecifika virkesvolymen**. Den åldersvisa profilen hämtas från **officiell Norrbottenstatistik** och normaliseras inom utelämnade 20km-block. | **Ingen omräkning m³sk→ton TS.** En volymprofil ändrar bara fördelningen av den *redan antagna* nettotillväxten, inte dess empiriskt observerade nivå. |
| **A2 – tall-SIS** | A1 plus försiktig H100-produktivitetseffekt från **Skogsstyrelsens tall-SIS**. | Om ståndortsvisande art inte är tall är scenariot eventuellt olämpligt; därför redovisas det separat. |
| **A2 – gran-SIS** | Samma som ovan fast för **gran-SIS**. | Skiljs från tall; någon kombination med okänd ståndortsvisande art *hittas inte på*. |

A1:s vikt för cell \`i\` i år \`t\` kommer från en regional **volymtillväxtform**:

\[
q_{i,t}=
\frac{I_{\mathrm{NB},\,klass(A_{2010,i}+t-2010)}}{
\max(V_{\mathrm{ankare},i},\,20)}.
\]

Detta **är inte en direkt formel för faktisk biomassatillväxt**. \(I\) är regional medeltillväxt i m³sk/ha/år medan den modellskattade ankarsvolymen är i m³sk/ha. Kvoten är en storleksordningsindikator i per år. Det individuella skenårsskiftet i \`A2010\` används enbart där den tidigare modellen visar positiv giltig ålder, och det är ett **antagande om oförändrat bestånd**.

- Inom varje verkligt 20km-block används normaliseraren **från alla övriga geografiska block**. Detta låser jämförelsen mot att en regions egen genomsnittliga modellstruktur bestämmer sin referens. Inga 2010-biomassavärden eller något 2025-lager används vid detta steg.
- Åldersfaktorn begränsas till **0,5–2,0 gånger** A0:s antagna årliga nettoprocent. Detta är en förhandsbestämd **känslighetsbegränsning**, inte en observation av skogens fysiska maximum. Andelen fall där det obegränsade värdet överskrider taket räknas öppet.
- **Saknad historisk ålder, volym eller en hypotetiskt före beståndsfödelsen daterad ålder får A0**, aldrig uppfunna åldrar eller fylld volym. Bortfallet redovisas.
- A2:s SIS-effekt följer \(\mathrm{klipp}_{[0.8,\,1.2]}\sqrt{\mathrm{Bonitet}_{SIS}/4.0}\), där bonitet är mittpunkten mellan publicerade Skogskunskap-tabellalternativ för det valda H100-värdet i PR #317. \`4.0\` är en uttrycklig **normalisering vid H100=20**, inte en mätning av faktisk kommunal tillväxt. Saknad eller otillåten H100 → **A1**. Vi redovisar inte två SIS-kartors areal som två olika skogspopulationer.
- Alla fyra körs på **identiska biomassa-ankarceller** och tre låsta tillväxtantaganden. De är *konkurrerande känslighetsmodeller*, inte en enda fysisk årsserie.

Bakåt i tiden räknas biomassan på cellnivå:

\[
B_{i,t-1}=\frac{B_{i,t}}{1+r_{\mathrm{scenario}}\cdot
\mathrm{åldersfaktor}_{i,t}\cdot\mathrm{SISfaktor}_{i}},
\]

där faktor 1 används för A0, SISfaktor 1 för A1. Detta skapar **icke-linjära populationskurvor** när olika bestånd passerar olika åldersklasser. Kurvorna står fortfarande **modellankare förankrat, villkorade antaganden** och inte observerad äldre biomassa.

## 3. Geografisk kvalitetsprövning (punkt 4 i arbetsplanen)

1. Välj exakt de **1 286 044 fasta 25m-cellerna** utan registrerad avverkning 2003–2018 från #275, inte ett nytt 2015/2018-urval. Säkra att båda ursprungliga biomassaankares råsummor och samtliga 17 geografiska 20km-block överensstämmer med #275. Ingen 2010-biomassa används för att välja celler.
2. Ta fram A0, A1 och **de två separata A2** vid låg/central/hög scenarioränta för **29 ankare×målår**. Kräv index 100 vid eget ankare och inga negativa eller icke-finita råvärden.
3. Redovisa också samma fullständiga kohort i fem **uttömmande, disjunkta grupper efter den modellerade 2010-åldern**: 0–39, 40–79, 80–119, 120+ och okänd. Års-, modell- och scenariesumman över grupperna **måste** sluta till motsvarande totalsumma för exakt samma 1 286 044 skogsceller. Detta visar där icke-linjär modellform faktiskt gör skillnad, utan att förväxla rasterproduktålder med fältmätt ålder.

4. **Blind per 20km-block:** normaliseringen av åldersforman använder övriga geografiska block. Vid målåret 2010 jämförs A0/A1/A2 med ursprungliga SLU2010-biomassaraster på **samma giltiga celler**. **Inga parametrar passas mot den 2010-produkten**, vilket undviker att vi själva förvandlar denna jämförelse till träning. Redovisa MAE, RMSE, bias och andel tillräckligt stora 20km-block där kandidaterna ger bättre modell-mot-modell-överensstämmelse än A0.
5. **Praktisk stoppregel (enbart diagnostik):** minst 5 % lägre MAE och förbättring i minst 60 % av geografiska 20km-block med minst 1 000 jämförbara celler. **Även om den passeras bevisas ingen minskad fältverklig felmarginal**, eftersom 2010 och 2015/2018 raster är olika skattade skogskarteprodukter och NFI-provyteoberoende är oklart.
6. Regionala åldersprofilens verkliga statistiska **relativa medelfel från #320** gäller bara den regionala SLU-skattningen. De får **inte** användas som ett konfidensintervall för Luleås historiska biomassa. A2-mellanrummet, scenarioräntorna och geografiska spridningen är var för sig **känslighet**, inte skattade standardfel.
7. Verklig avverkning: original PR #293:s 29 år visar **separat** utan registrerat senare avverkningsingrepp (V0) och **med imputationsproxy för senare registrerade avverkningar (V2)** inklusive verkligt registrerade cellantal och hektar. Det är en **annan, årsvis skiftande skogspopulation**. Därför **får detta V2-mått inte adderas eller direkt jämföras numeriskt med A0–A2:s fasta fullperiodskohort**. Detta är en uttrycklig felspärr, inte en utelämnad komponent.

## 4. Vad en ny version får innebära

**A2 är endast en kandidat och ska inte automatiskt väljas framför A1.** Om A1 inte vinner mot A0 på de förutbestämda geoblockskriterierna, stanna vid A0 för historisk nivå och visa A1 som biologiskt motiverad osäkerhetsprofil. Om A2 gör liten ytterligare skillnad eller ger svaga blockresultat, prioritera inte komplexitet. Vi ska också visa hur många celler som faller tillbaka till A0/A1 när ålder, ursprunglig ankarsvolym eller H100 inte kan användas.

**Inga av dessa jämförelser bevisar verkligt lokal tillväxt.** 2010 års produkttolkning är osäker, historiskt NMD2018-urval är ett efterhandsurval, avverkningsregistret kan sakna händelser och före-avverkningsbiomassa är inte oberoende verifierad. Modellen använder inte biomassa2010, 2025-årsåldrar, skattad 2015/2018-biomassadifferens eller NFI-provytepositioner för kalibrering.

**Inga M1–M3- eller V2/V3-beslut skrivs om; ingen fysisk V4 skapas.** Detta är en **ny separerad experimentfamilj A0–A2** och ger en faktisk beslutsjämförelse, inte ytterligare en opåverkad linjär illustration.

## 5. Maskinläsbara resultat

- \`scripts/audit_biomass_age_sis_a0_a2_339.py\`: full original GIS-körning.
- \`scripts/test_biomass_a0_a2_339.py\`: numerisk och beslutsmässig validering samt exakt SHA-förankring i original SLU #319.
- \`scripts/compile_biomass_a0_a2_event_reference_339.py\`: bevarar verifierad PR293-källa och årsvis avverkningsproxy **separat**.
- \`docs/data/biomass_official_norrbotten_age_increment_339.json\`: liten publikt granskbar faktisk SLU-2010-åldersprofil (2006–2014).
- \`.github/workflows/test-biomass-a0-a2-age-sis-339.yml\`: hämtar riktiga historiska raster, datum, SIS och åldersprofil, genomför båda originalrasterpass och skriver ett verifierat JSON-artefakt till PR. **Om ett original inte nås ska workflow misslyckas**, aldrig generera ersättningsvärden.
- \`docs/data/biomass_a0_a2_locked_experiment_339.json\`: skapas och inkluderas först efter godkänd verklig originalkörning.

Nästa förändring av webbplatsens huvudsida ska styras av **den verkliga rapportens numeriska resultat**, inte av vilken kandidat som teoretiskt ser mest tilltalande ut.
