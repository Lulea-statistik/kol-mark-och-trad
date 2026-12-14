# #318 – Åldersberoende regional tillväxt som extern rimlighetskontroll av biomassa

## Bekräftat resultat från PR #317

Mergad PR #317 har godkänd numerisk körning #49233725641 och en faktisk pixelbaserad kontroll av **1 286 044 identiska 25m EPSG:3006-celler**. SIS och bonitetstabellerna kan matchas för cirka **82,3–82,4 %** av dessa celler; ungefär 18 % saknar användbar tabellkoppling. SLU2015 kontra SGD2/2018 har samma celler med **+8,032409 ton TS/ha** (+8,725 %) i originalproduktskillnad. Detta är inte observerad tillväxt.

Tall-SIS H100 15–19 har **481 184 celler** och **+6,931 ton TS/ha**, H100 20–24 **570 332 celler** och **+8,712 ton TS/ha**. Högre klasser visar andra tecken men har betydligt färre celler och kan inte användas som bevis för fysisk ståndortstillväxt. 2010-modellernas ålder och trädslag är inte fältobserverade.

## Verifierat numeriskt utfall från PR #318 (GitHub Actions #49238254907)

Den faktiska JSON-artefakten från **#317** har avlästs och analyserats i godkänd Actions-körning **49238254907**. Allt avser **exakt den låsta 1 286 044-cellspopulationen i EPSG:3006/25m**; de två SIS-kartorna får **inte** summeras till dubbelt antal celler.

| Modellerad ålder i ursprungsraster 2010 | Låsta celler | SGD2 minus SLU2015, ton TS/ha |
|---|---:|---:|
| 0–39 år | 149 426 | +12,073 |
| 40–79 år | 500 473 | +9,429 |
| 80–119 år | 456 233 | +5,453 |
| 120+ år | 38 328 | +0,621 |
| Okänd eller ogiltig modellålder | 141 584 | +9,150 |
| **Samtliga** | **1 286 044** | **+8,032** |

**1 144 460 celler (89,0 %)** har användbar ålder i 2010 års modellprodukt. **141 584 (11,0 %)** har inte det. Resultaten är identiska för tall-/gran-SIS när de summeras per modellålder eftersom det är samma biomassaceller.

För de celler där modellålder finns ger den externregionala åldersprofilens möjliga överlapp efter **provisorisk +6-års åldersförskjutning till 2016** en **referensvariation 2,832–3,911 m³sk/ha/år**. Den parvisa biomassaproduktskillnaden på **samma ålderskända celler** är **+7,894 ton TS/ha**, inte uppmätt tillväxt. Dessa olika enheter får inte subtraheras eller likställas.

**Tolkningskontroll:** Skillnaden mellan 2015-/SGD2-produkterna avtar starkt mot högre modellerad ålder. Regional faktisk volymtillväxt har en annorlunda åldersprofil; detta är en motivering för att granska produkternas modellering och observationstid, **inte** bevis för någon viss orsak. I 0–39-årsgruppen ingår flera officiella 20-årsklasser, varför ett enda regionalt ålderstillväxttal vore ogrundat.

Den numeriskt beräknade hypotetiska kvoten under antagandet att **hela produktskillnaden exakt skulle representera tre års biologisk bruttotillväxt** blir cirka **0,673–0,929 ton TS/m³sk**. Den är **endast ett antagandebaserat stresstest**, **inte** en uppmätt, kalibrerad eller godkänd omräkningsfaktor och får inte användas som modellparameter.

## Ny oberoende referens: åldersberoende avsatt volymtillväxt

I **SOU 2025:21**, avsnitt 8.1.1, **tabell 8.1**, sid 189, återges SLU Skogsdata 2024 tabell 3.31c. Detta är en faktisk regional, **åldersuppdelad genomsnittlig avsatt volymtillväxt 2014–2022** för produktiv skogsmark utanför formellt skyddade områden och med tillväxt för avverkade träd inkluderad.

[Statens offentliga utredningar SOU 2025:21, tabell 8.1](https://lagen.nu/sou/2025:21) · [SLU: tabell 3.31c](https://skogsstatistik.slu.se/pxweb/sv/OffStat/OffStat__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tab.px/).

| Beståndsålder, år | Norra Norrland, m³sk/ha/år |
|---|---:|
| 0–20 | 0,7 |
| 21–40 | 4,2 |
| 41–60 | 4,2 |
| 61–80 | 4,0 |
| 81–100 | 3,6 |
| 101–120 | 3,4 |
| 121+ | 2,7 |
| **Alla åldrar (regionalt medel)** | **3,2** |

Detta är en **observerad regional åldersprofil i virkesvolym**, inte en tillväxtfunktion kalibrerad för Luleå, inte ett H100-specifikt årsutfall och **inte ton TS/ha/år**. Norra Norrland omfattar Norrbottens och Västerbottens län. Siffran **2,7 m³sk/ha/år för Norrbotten 2019** från Skogsdata 2025 är en *annan* geografisk/temporal referens än det regionala medelvärdet **3,2** för 2014–2022.

## Exakt källförankrad numerisk jämförelse

`scripts/audit_norrland_age_increment_reference_318.py` hämtar **direkt den faktiska JSON-artefakten från PR #317**, som producerades genom läsning av original-SIS, biomassa, NMD och daterad avverkning på identiska 25m-celler. Ingen syntetisk indata och ingen ytterligare oerhört stor nedladdning.

Den verkliga åldersprodukten 2010 i PR #317 grupperades i 0–39, 40–79, 80–119 och 120+ (samt okänd). Dessa klasser **sammanfaller inte** med SLU:s 20-åriga åldersklasser ovan.

- För referens runt **2016** antas i en **uttalad och känslig tidstransformation** att den **modellerade** 2010-årsåldern har ökat med 6 år, utan störning. Det är *inte* uppmätt ålder och inte känt skanningsdatum på pixelnivå.
- **Ingen fördelning av celler inom en bred 40-årsklass hittas på**. I stället identifieras vilka av de sju externa 20-årsklasserna som kan överlappa varje bred modellerad åldersklass. Minsta och största publicerade volymtillväxt används som **strikta min–max över just dessa regionala referensklasser**. Det är **inte ett statistiskt konfidensintervall eller en fysikalisk gräns**.
- För varje separat tall-/gran-SIS-grupp, ålder, 2010-modellerat trädslag och 20km-geografiskt block redovisas samma cellers ursprungliga 2015-/SGD2-biomassadifferens **bredvid** det regionala åldersberoende volymreferensintervallet. Tall- och gran-SIS är **två klassificeringar av samma skogsceller** och får inte dubbelräknas.
- Population, båda biomassamedlen, resultat för alla åldersklasser och 20km-block måste numeriskt sluta till PR #317 och PR #275, annars stoppas körningen. Okänd modellålder ger **ingen tilldelad regional tillväxt**.
- En matematiskt möjlig `ton TS per m³sk`-kvot beräknas **enbart som ett villkorat stresstest**: vad *skulle krävas om* hela skillnaden mellan två icke-harmoniserade biomassaprodukter vore precis tre års faktisk bruttoökning? Resultatet är *inte* en dokumenterad biomassafaktor, **inte** en rekommenderad faktor, och får inte användas till att korrigera någon årsmodell.

## Nödvändiga begränsningar och stoppbeslut

1. **Norra Norrland är inte Luleå**: virkesproduktion och åldersfördelning kan skilja sig, och SLU-statistikens markpopulation (produktiv skog utan formellt skydd) är inte säkert identisk med projektets **NMD2018-skogmask**.
2. **Tillväxt är inte nettolagerförändring**: även tillväxt för avverkade träd ingår i regional statistik, medan död ved, gallring, störning och biomassakomponenter inte finns i samma tidsmässigt identifierade data för jämförelsen.
3. **M³sk är inte ton TS**: en fysisk jämförelse kräver artspecifik omräkning och inkluderade komponenter samt styrkt observationsår för båda biomassaprodukterna.
4. **2010-ålder är en modell** med historiska metodbrott. Att förskjuta med sex år gör den inte till en fältålder. Bonitet är fortfarande långsiktig möjlig produktion, inte åldersspecifik momentan tillväxt.
5. Resultatet visar var strukturberoende produktskillnader **kan vara värda validering**, men **ingen fysisk historisk biomassafunktion för 2003–2018** eller ny V4 byggs. V2 referens och V3 känslighetsanalys lämnas oförändrade.

### Nästa beslut efter #318
Om den verkliga, åldersuppdelade regionala volymreferensen ger sammanhängande mönster över de låsta biomassacellerna bör nästa steg inte vara fler fria tillväxtantaganden, utan (a) komplettera med **Norrbottens läns exakta tabell 3.31c från SLU:s PxWeb-API** när det går att verifiera, och (b) pröva **publicerad artspecifik H100- och åldersberoende volymfunktion** med tydliga ståndorts-/åldersvillkor. Först efter källsäkrad torrsubstansomräkning går det att bedöma absolut biomassakonsistens.

**Status:** #318 är en källbaserad, maskinellt kontrollerad referens jämfört med faktisk #317 GIS-analys, inte ett regressions- eller tillväxtkalibreringssteg.
