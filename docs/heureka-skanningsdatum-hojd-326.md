# PR #326 – Verkliga laserskanningsdatum och höjdgränsen 7 m på samma låsta skogsceller

## Syfte och utgångsläge

PR #325 är mergad. De faktiska resultatfilerna från #324 och #325 är permanent publicerade på main: **docs/data/basal_locked_full_source_324.json** och **docs/data/heureka_g_unit_scan_readiness_325.json**.

PR #324 verifierade **1 286 044 låsta skogsceller** i EPSG:3006/25 m, varav **1 259 873** G-giltiga och **1 259 534** G-positiva. På **934 864** exakta celler finns positiv G och både 2015-/SGD2-ankarnas ålder/SIS/HGV/DGV.

PR #326 gör en **ny reell cellvis GIS-beräkning** av omdrev 2:s verkliga laserskanningsindex och **villkorad HGV ≥7 m** på den låsta skogspopulationen. Det är ingen årlig tillväxtmodell.

## Källor och höjddefinition

1. **Skogsstyrelsens riktiga 2,5 km laserskanningspolygoner**, via myndighetens MapServer/0/query med fälten Datum, Omdrev, Indexruta och Las_Namn. Indexet filtreras uttryckligen till Omdrev 2. Den tidigare kontrollen hade **614 indexrutor med 13 skanningsdatum under 2018** inom den bredare arbetsgeometrin i Luleå. För #326 hämtas geometrierna igen och indexet rastreras på samma ursprungliga målgrid.
2. **Skogsstyrelsens [produktbeskrivning Skogliga grunddata](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-skogliga-grunddata---produktbeskrivning.pdf)**, reviderad **2026-09-23**, s. 3–4. Grundyta anges i **m²/ha**, grundytevägd diameter i **cm** och grundytevägd medelhöjd i **dm**. Rastervärdena är statistiska skattningar från laserskanning och SLU:s Riksskogstaxering, inte uppmätta trädvisa beståndsdata.
3. **[Heurekas officiella beståndsregisterschema](https://www.heurekaslu.se/wiki/StandRegisterFileSpecification)**. För etablerade bestånd med medelhöjd minst **7 m** krävs minst **två av** G, DGV, DG och N. G + DGV är alltså en möjlig strukturkombination, men inte bevis för kompletta registerindata.

Eftersom källans dokumenterade HGV är i **decimeter** jämförs HGV-råvärdet med **70** för motsvarande ≥7 m. Gränsen betecknas konsekvent som **villkorad**, eftersom just de nedladdade historiska originalklippens exakta skala inte har verifierats oberoende med ett pixeltest. Även SLU2015 och SGD2 prövas **separat** och ska inte förväxlas med samtidiga fältmätningar.

## Exakt GIS-kedja och testade sammasker

- Återskapa originalets NMD2018-skogsmask, verkliga registrerade avverkningsmask 2003–2018 och de två verkliga biomassaprodukterna 2015/SGD2. **Hela ursprungspopulationen 1 286 044 celler måste återskapas**, utan förändringar i avverknings- eller skogskriterier.
- 2010 års modellerade åldersraster har ursprungligt **EPSG:3021**; SIS och grundyta har **EPSG:3006**. Samtliga numeriska raster transformeras **som kompletta grid** till faktisk **EPSG:3006/25 m** före pixeljoin. Originalets daterade skanningspolygoner rastreras till exakt samma målgrid med identisk transform, cellstorlek och rasterform. Ingen bounds-transform ersätter en rasteromprojektion.
- Samtliga **17 riktiga geografiska 20km-block** samt originalets ålder/SIS/HGV/DGV-masker måste stänga numeriskt mot #287 och #324; särskilt **934 876** i båda ankarnas M3-sammask och **934 864** av dessa med positiv G.
- För de **faktiska låsta 25m-cellerna** beräknas antal som geografiskt får ett entydigt skanningsdatum respektive saknar det. Särredovisa G-positiva celler och G-positiva med båda ankarnas indata.
- Redovisa **HGV2015 ≥70 dm** respektive **HGV SGD2 ≥70 dm** och faktisk kombinerad mask: positiv G + båda M3-ankarna + HGV SGD2≥70 + skanningsindexdatum, plus känslighet där **båda** strukturankarnas höjd överstiger gränsen.
- Publicera aggregerade resultat per skanningsdatum och 20km-block. Summorna ska sluta till samma antal faktiska celler. **Raster-NoData och nollvärden** hålls åtskilda. Inga syntetiska ursprungsceller eller påhittade skanningsdatum tillåts.

## Viktig skillnad: metadata för skanning är inte direkt rasterobservation

Den nya analysen ger ett exakt geografiskt tilldelat datum för en 25m-cell utifrån det riktiga **2,5km-indexet**. Detta är **inte samma sak** som att den enskilda grundyte- eller höjdrasterpixelns originala bildtjänstband 8 (UnixDay) lästs och jämförts. Det nedladdade grundyte-ZIP:et innehåller inget motsvarande datumraster.

Det går därför inte att påstå att grundyta G, HGV/DGV och modellerad ålder beskriver **samma biologiska bestånd vid exakt samma tillfälle** bara för att deras GIS-celler sammanfaller.

En 25m-rastercell är inte heller nödvändigtvis ett bestånd. Verifierad artfördelning efter **grundyta**, aktuell ståndortsvisande art, tidsrelevant medelålder, fuktklass/vegetation och skötselhistorik saknas på den fulla sammasken.

## Reproducerbara leveranser

- **scripts/audit_locked_scan_height_326.py** – reell rasterkontroll på original 25m-grid med datum- och 20km-uppdelning.
- **.github/workflows/audit-locked-scan-height-326.yml** – originalkällor och Releases → full raster-QA → liten JSON-artifact.
- **docs/data/heureka_locked_scan_height_326.json** – planerad permanent publicering **efter godkänt realjobb och merge**, med säker retry mot samtidiga GitHub-pushar.
- Inga stora GIS-raster eller källpolygoner dupliceras i repositoryt.

**Stoppregler:** Ingen fysisk tillväxt, ingen årstakt från skillnader mellan modellprodukter, inget N härlett från DGV som om DGV vore DG, ingen ny biomassa-V4 och oförändrade V2/V3.

**Nästa beslutsgrind:** Läs #326:s faktiska cellantal. Därefter verifiera ZIP↔ImageServer-numerisk likvärdighet och bygg ett uttryckligt urval med samtida trädslagsgrundyteandelar och tidsrelevant beståndsålder före eventuell Heureka-baserad scenarioanalys.
