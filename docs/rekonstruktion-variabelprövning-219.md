# PR #219 – Kandidatmodeller och datakvalitet för regressionsbaserad biomassa

## Syfte
Detta är ett steg mot ett empiriskt val av variabler för en framtida biomassamodell. **Det är inte ännu en fysisk biomassakalibrering.** Utfallsvariablerna är SLU:s modellerade 2015-biomassa respektive SGD2:s modellerade 2018-biomassa. Olika källprodukter kan dela modellindata och därigenom skapa strukturella samband.

## Verklig modelljämförelse
Samma källcellspopulation som #214, #215 och #218: **132 527** celler i 25 m **EPSG:3006**, och separat **131 723** celler utan registrerad avverkning 2011–2018. Alla raster reprojiceras med källrutnätets georeferens till exakt samma målgrid. På redan ackumulerade fullständiga geografiska momentsummor från #218 prövas 18 fördefinierade linjära kandidatmodeller med identisk femdelad **5 km-geografisk korsvalidering**. Ingen modell får fler eller färre celler än den andra. Variablerna är 2015-modellvolym, granandel 2015, DGV2015, SIS tall/gran och omdrev2-totalgrundyta råvärde. Modellerna omfattar enkla baslinjer, kombinationer och borttagning av variabler ur full modell. En instabil/singulär modell markeras som sådan och väljs inte i tysthet.

För varje modell och de två utfallen redovisas test-RMSE, test-RMSE per geografisk grupp och skillnad mot full modell. **Det lägsta testfelet väljer ännu inte den färdiga modellen**: samma folds används för att jämföra många modeller och ytterligare geografiskt oberoende sluttutvärdering krävs för en ärlig skattning av generalisering. 5 km-blocken saknar buffert mot grannblock. Linjära transformationer som log(1+volym) är ett prövat modellval, inte bevis på en fysikalisk funktion.

## Kvalitetsbedömning per kandidatvariabel

| Variabel | Kvalitetsläge | Huvudrisk | Princip |
|---|---|---|---|
| Totalvolym 2015 | Modellerad SLU-produkt | Delad metod/indata med 2015-biomassa, fel i 2018-tidsmatchning | Basreferens, inte oberoende volymfältdata |
| Granandel 2015 | Beräknad ur trädslagsvolymer | Gemensamma modellfel, förenklar blandbestånd | Utvärdera artvis i nästa steg |
| Diameter DGV2015 | Modellerad diameterprodukt | Inte verifierad som Dq, avser annan tid än SGD2 | Ingen härledning av stamantal |
| SIS tall/gran | Officiella rastrens råvärden | Fysisk skala och källa/år inte slutverifierade | Endast explorativ modellkontroll |
| Grundyta omdrev2 | Skogsstyrelsens modellraster, råvärden | m²/ha-ekvivalens mot tjänst inte slutverifierad; möjlig gemensam modellinformation med SGD2 | Hög prediktionssignal för SGD2 är inte oberoende biomassa |
| Ålder | Saknas som verifierad gemensam variabel | Kan förväxlas med diameter/volym/grundyta | Ej tillåten som kontroll i detta steg |
| Avverkning | Registerbaserad uppdelning | Saknad registrering garanterar inte oförändrad skog | Separat känslighetsurval, inte automatiskt regressionstillägg |

## Beslutsregler
1. Publicera **bara verklig rasterbaserad** källberäkning till `docs/data/biomass_variable_screen_219.json` efter full Actions-gate med samma 132 527/131 723 celler. Syntetiskt snabbtest är inte empiriskt resultat.
2. Jämför förbättrad geografisk prediktion och stabilitet mellan folds, inte bara tränings-R².
3. En variabel med högt prediktionsvärde men delad modellproveniens kan vara ett värdefullt sätt att **reproducera en befintlig GIS-produkt**, men inte validera fysisk skogsbiomassa.
4. Nästa steg är oberoende eller källmässigt mer separata provytor, ålder med rätt datum, fysiska enheter, skanningsdatum, provyterepresentation och skogstyp/geografisk extrapolation.
5. **Ingen färdig regressionsmodell, koefficientfil, historisk rekonstruktion 2003–2018, kolförrådskorrigering eller modell-v2 skapas.**

## Kritisk observation från #218
För modellprodukten SGD2 2018 minskade geografiskt test-RMSE med 60,1 % när grundytan lades till kontrollmodellen, mot 1,6 % för 2015 års biomassaprodukt. Detta är inte ett bevis att grundytan beskriver verklig biologisk biomassa 60 % bättre. Hypotesen om gemensam produktmodell, tid och indata måste hållas öppen och jämföras mot metadata och fristående observationer.
