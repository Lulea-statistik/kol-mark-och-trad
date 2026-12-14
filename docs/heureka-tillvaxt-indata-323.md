# #323 – Vilka indata har Luleå för Heureka-liknande ålders-/SIS-baserad skogstillväxt?

> **Metodrättelse från PR #325 (2026-12-14):** Heureka kräver enligt den officiella [beståndsregisterspecifikationen](https://www.heurekaslu.se/wiki/StandRegisterFileSpecification) för etablerade bestånd (medelhöjd minst 7 m) **minst två av DGV, DG, N och G**. Direkt mätt stamantal N är alltså **inte individuellt obligatoriskt** om G och DGV finns. DGV är fortfarande inte DG/Dq och får inte användas för att räkna fram påhittat stamantal. PR #324 visade verklig G-täckning, men full importbarhet och fysisk tillväxt är inte verifierade. Se [PR #325](heureka-g-datum-och-register-325.md).


## Bakgrund och avgränsning

PR #322 är **mergad**, och körning **49276643332** har lyckats publicera den tidigare saknade bonitets-/SIS-kartfilen. `docs/data/bonitet_growth_reference_321.json` finns i `main`, med **17 verkliga 20km-block och 1 286 044 låsta skogsceller**. Källraster har bearbetats på den verifierade EPSG:3006-griden med 25m-celler, innan 20km-blockens vektorgeometrier har omprojicerats till EPSG:4326 för Leaflet/EPSG:3857.

Nu behöver vi bedöma om en **fysisk tillväxtmodell** verkligen kan beräknas av de källvariabler vi redan har. **PR #323 gör ingen ny biomassatillväxtmodell.** Den läser den tidigare godkända *verkliga pixelintersektionen från PR #287* och den verkliga ålders-/trädslag-/SIS-stratifieringen från PR #317 och kopplar dem till de **exakta** geografiska blocken i den nu publicerade #321-kartan.

## Vilka vetenskapliga tillväxtmodeller är relevanta?

### Svenska Heureka

[SLU Heureka: Import stand register](https://www.heurekaslu.se/help/en/importera_bestandsregister.htm) anger som exempel på beståndsregistervariabler: **medelålder**, **grundyta**, **stamantal**, **trädslagsfördelning** och **ståndortsindex**. Ett beståndsregister kan användas för att simulera trädfördelning, men detta skapar en modellad trädfördelning och inte uppmätta individuella träddiametrar.

[Forskningsöversikt om Heureka (2023)](https://www.frontiersin.org/journals/forests-and-global-change/articles/10.3389/ffgc.2023.1163105/full) anger också lokalisering, altitud, fuktklass, fältskiktsvegetation och torv samt skogens tillstånd. Den etablerade skogens tillväxt simuleras i femårssteg, med särskild hantering av grundytetillväxt och trädvis fördelning. Detta kan inte ersättas genom att direkt kalla **bonitet H100 för årlig biomassatillväxt**.

[Fahlvik, Elfving & Wikström 2014](https://doi.org/10.14214/sf.1013) har utvärderat Heureka-modeller mot upprepade Riksskogstaxeringsprovytor. Metodjämförelsen förutsätter större struktur- och platsunderlag än enbart ålder och SIS; rapportens utvärderade prediktionsförmåga är **inte** en verifierad felmarginal för våra lokala 25m-celler.

### Kritisk distinktion: Dgv är inte Dq

Vår tidigare [PR #204](https://github.com/Lulea-statistik/kol-mark-och-trad/blob/main/scripts/test_dgv_vs_dq_stem_count_204.py) demonstrerar den matematiska skillnaden:

- **Dgv** = grundytevägd medeldiameter; den är beroende av förhållandet `sum(d^3) / sum(d^2)`.
- **Dq** = kvadratisk medeldiameter, `sqrt(sum(d^2) / N)`.
- Formeln `N/ha = 4 G / (pi Dq_m²)` kräver **Dq**, inte **Dgv**. Att använda Dgv i stället underskattar normalt verkligt stamantal i heterogena bestånd.

Det betyder att vi **inte kan fabricera stamantal** från tillgängliga grundyta-/Dgv-uppgifter och kalla detta faktiska Heureka-indata.

## Äkta same-cell-kontroll: redan genomförd PR #287 och #317

Ursprungliga rasterkörningar:
- [PR #287, Actions #48571956717](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/48571956717) – **verkliga, parvis maskerade pixelintersektioner** för ålder 2010, SIS-tall, SIS-gran och höjd/diameter 2015/SGD2.
- [PR #317, Actions #49233725641](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49233725641) – verklig SIS-, ålders- och trädslagsklassificering på exakt samma låsta skogspopulation.
- [PR #321/#322, Actions #49276643332](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49276643332) – de publicerade 20km-blocken och GIS-populationskontrollen.

| Variabelsituation i **1 286 044 gemensamma celler** | Celler | Andel |
|---|---:|---:|
| Modellerad ålder 2010 med giltigt positivt värde | **1 144 460** | **88,99 %** |
| Både tall- och gran-SIS med giltiga värden på samma pixel | **1 060 581** | **82,47 %** |
| HGV och DGV positiva för SLU2015 | **1 284 885** | **99,91 %** |
| HGV och DGV positiva för SGD2 | **1 285 784** | **99,98 %** |
| Ålder 2010 + båda SIS + HGV/DGV2015, **exakt samma celler** | **934 876** | **72,69 %** |
| Ålder 2010 + båda SIS + HGV/DGV från SGD2, **exakt samma celler** | **935 200** | **72,72 %** |

**Viktigt:** Gemensamma 934 876 respektive 935 200 celler är **inte färdiga Heureka-indata**. Ålder 2010 är en retrospektiv **modellprodukt**, SIS är inte tidssatt per cell, och SGD2/omdrev2 har **inte** ett gemensamt verkligt observationsår 2018. Höjd och Dgv är dessutom modellskattade rastervärden.

Inte heller är skärningen mellan de två **olika** ankarnas `M3`-urval beräknad av enbart tabellsummorna. Dess möjliga storlek kan endast begränsas av de matematiska gränserna **584 032–934 876 celler** tills samma gemensamma booleska mask analyseras i originalgriden. PR #323 anger uttryckligen detta som ett **intervall för oobserverad urvalsöverlapp**, inte som uppmätta celler.

### Verifierat numeriskt utfall och modellklasser från PR #323

**GitHub Actions #49277543804: godkänd.** PR #323 har läst de faktiskt publicerade originalartefakterna från #287/#317 samt den på `main` installerade kartfilen #321. Det finns **17 identiska 20km-block** i alla tre källorna; både total population och respektive ankars verkliga ålder/SIS/HGV/DGV-intersektion stänger numeriskt.

**Modellerad åldersklass 2010 på de låsta cellerna:**

| Modellerad klass 2010 | Antal celler | Andel |
|---|---:|---:|
| Okänd/ogiltig | 141 584 | 11,01 % |
| 0–39 år | 149 426 | 11,62 % |
| 40–79 år | 500 473 | 38,92 % |
| 80–119 år | 456 233 | 35,48 % |
| 120+ år | 38 328 | 2,98 % |

**Modellerat dominerande trädslag enligt den försiktiga 2010-proxyn:** Tall **349 908 (27,21 %)**; gran **21 001 (1,63 %)**; övrig/otydlig dominans **829 955 (64,54 %)**; ej klassificerbar **85 180 (6,62 %)**. Detta är **inte en fältbaserad skattning av hur stor andel skogen som faktiskt är tall-, gran- eller blandskog**. Regeln klassar bara tall eller gran som dominant om deras modellerade virkesvolym når minst 60 % av modellerad totalvolym, och gruppen *övrig/otydlig* omfattar även bestånd där inget av dessa trädslag når tröskeln. Proxyn beskriver 2010 års modell och är inte automatiskt relevant för 2015 eller SGD2.

Endast **matematiska mängdgränser** kan anges för hur många celler som skulle ingå samtidigt i båda ankarnas *olika* exakta ålder/SIS/HGV/DGV-masker: **584 032–934 876 celler**. Värdet inom intervallet **är inte mätt** i denna analys och får inte behandlas som faktiskt gemensamt modellurval.

### Källor och variabler som **inte** är tillräckligt verifierade

| Nödvändig eller relevant funktionell indata | Status |
|---|---|
| Grundyta (G, m²/ha) | Skogsstyrelsens omdrev1/2-källraster finns och har granskats separat i #168 och #177, men **inte verifierat fullt same-cell-överlapp med hela #275-kohorten**, eller full produktversions-/datumsjämförbarhet. |
| Stamantal (N, st/ha) | **Ingen direkt verifierad cellkarta på den låsta populationen**; Dgv får inte användas som Dq för att tillverka N. |
| Trädslag/proportioner vid relevanta tidpunkter | Modellerade trädslagsvolymer 2010 finns och bryts ned i #317. Det verifierar **inte** trädslagsfördelningen i ett faktiskt 2015-/SGD2-bestånd. |
| Fältinventerad beståndsålder 2015/SGD2 | Finns **inte verifierad** på hela låsta kohorten. Ålderskarta 2010 och 2025 är inte automatiskt observerad ålder vid omdrev 2. |
| Jordfuktighet, markvegetation, torv och altitud | Inga **samma-cell-mätta** källvariabler verifierade för Heurekas fulla uppsättning. Geografisk position går att härleda men ger inte automatiskt dessa platsegenskaper. |
| Gallrings- och annan skötselhistorik | Avverkningspolygoner 2003–2018 finns, men **ingen registrerad avverkning är inte bevis för ingen gallring**. Fullständiga åtgärdsdatum/-former är inte verifierade. |
| Trädvis brösthöjdsdiameter DBH och trädlista | Ingen verifierad trädvis inventering på rasterpopulationen. Heureka-beståndsregister kan modellera trädlistor med extra antaganden, men de är inte observationer. |

## #323: reproducerbarhetskrav och stoppregler

`scripts/audit_heureka_growth_input_readiness_323.py`:

1. Läser och versionsverifierar **de exakta godkända originalartefakterna** från #287/#317 samt den publicerade JSON-filen från #321/#322. Ingen syntetisk indata används för skogens geografi eller struktur.
2. Verifierar att hela populationen om **1 286 044** celler återfås inom varje tall-/gran-SIS-gruppering, inte dubbelräknas och stämmer med båda originalprodukterna.
3. Kontrollerar källans CRS: ursprunglig 2010-ålder i **EPSG:3021**; originalgriden har **fullständigt** transformerats till **EPSG:3006/25 m** före pixelberäkningar. Publicerade block i EPSG:4326 får inte användas som ersättning för rasterreprojicering.
4. Redovisar de **faktiska 17 geografiska blockens** uppmätta gemensamma masktäckning 2015/SGD2 och stämmer varje blocks skogsantal mot den publicerade #321-kartan. Blockens täckning är inte slumpmässig och inte lika med full modellprediktionsförmåga.
5. Sammanställer modellålder och dominerande modellträdslag från #317 **en SIS-karta i taget**. Inga korsandelar för till exempel grundyta + stamantal antas utan gemensam originalmask.
6. Markerar de indata som ännu saknas eller bara finns i **en separat pilot**. Alla modeller som förutsätter en icke tillgänglig variabel får status **ej beräkningsklar**, inte en fiktiv ersättningsparameter.
7. Bevarar alla tidsglidningar och begränsningar. **Ingen årsvis fysisk volymtillväxt, ingen nettobiomassa, ingen volym-till-TS-faktor och ingen V4** beräknas. V2 och V3 ändras inte.

## Rekommenderat nästa substantiella arbete efter #323

**PR #324 bör inte vara en färdig ”Heureka-modell”**. Det bör i första hand testa **verklig grundyta G i omdrev 2** på exakt samma 1 286 044 celler som ålder, SIS och HGV/DGV, verifiera produktspecifika enheter/NoData/observationsdatum och redovisa hur mycket den **sanna gemensamma målpopulationen** krymper. Stamantal och gallringshistoria kvarstår separat.

Efter detta beslutar vi om en enkel, litteraturbaserad beståndstillväxtmodell går att pröva med dokumenterade variabler i 5-årssteg, eller om ytterligare källor krävs. **Heurekas system kan inte ersättas med ett enda koefficientvärde från regional bonitet.**
