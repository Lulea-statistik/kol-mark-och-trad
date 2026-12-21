# ÖSI jämfört med SLU 2000 – gemensamma lägen och marginalnytta (#366)

**Numeriskt prövat 2026-12-21 på originaldata.** #365:s verifierade ÖSI-arkiv och #353/#359:s redan arkiverade SLU2000-raster återanvänds. Detta är produktöverensstämmelse och prediktivt stöd, inte verifierad fysisk biomassanoggrannhet. Ingen ändring av V3/V4, historiska totalskattningar eller produktvikter.

## Metod

- ÖSI: kod 25+80, produktiv skogsmark, även innanför samma projektkommungräns. 27 178 poster, 25 580 punktlägen. Ingen exakt position i resultatfilen.
- Verifierad GPKG EPSG:3006; kommungräns EPSG:4326. Samtliga nio SLU-raster har verifierad EPSG:3021, exakt samma ursprungliga 25m-grid och SHA-256 enligt #353. Transformera ÖSI-punkter och kommunpolygon till **rasterts käll-CRS** före matchning/maskning. Ingen resampling eller webbkarta.
- Stöd: cellen vid punkten (25×25 m), 3×3 celler (75×75 m), 7×7 celler (175×175 m). Minst hälften av cellerna ska ha samtliga nio rastervärden giltiga (noll tillåten) och cellcentrum innanför kommungränsen. Medel över exakt gemensamma celler. Punkter är inte beståndsgränser; stöd är diagnostiskt. Större stöd jämnar ut den referens som ska förutsägas, så lägre fel mellan olika stöd är **inte** automatiskt bättre punktprecision.
- ÖSI:s historiska ålder plus 2000 minus inventeringsår är hypotetisk ålder i ett oavbrutet bestånd. Varken tidiga avverkningar före 2000 eller skillnader i produktmetod kan säkert särskiljas. Råvolymen jämförs utan otillåten tillväxtframräkning eller omvandling till biomassa.
- Huvudvikt 1/m per punktläge (m = antal poster på punkten), så upprepade punkter inte får större totalvikt. Oviktade poster, en lägsta/högsta ålderspost per punkt, enstaka lägen, nollor, extrema åldrar och upprepade lägen redovisas också.
- Trädslagsdominans: ÖSI tall/gran/löv inklusive bok och ädellöv, endast råandelar som sluter till 10; SLU tall+contorta, gran, löv inklusive björk/övrigt/ek. Summa SLU-trädslag måste sluta inom max(1,5 % av totalvolym). Endast entydig största grupp i båda.
- Prediktiv marginalnytta: 20km-block i EPSG:3006, ett block helt undanhållet per körning, 19 block. Linjär regression (träningsnormalisering, intercept, icke-negativ prediktion). Bas = geografi (x,y) och inventeringsår; kärna = bas + ÖSI:s hypotetiska ålder och råvolym; utökad = därutöver SIS-kod, SIS-nivå, saknadsmarkör, tall/granandel med slutningsmarkör och rapporterad areal. Träningsalternativ utan upprepade lägen respektive utan nollålder/nollvolym/ålder över 250 jämförs med hela träningsurvalet på **samma testposter**. Samma punktläge ligger alltid i samma block; grannpunkter vid blockkant kan dock vara beroende. Ingen modellrangordning mot faktisk fältbiomassa.

## Täckning och källskillnad

| Stöd | Matchade poster | Unika lägen | Återvunna poster utan giltig centrumcell | SLU ålder medel | Hypotetisk ÖSI 2000 medel | SLU råvolym medel | ÖSI historisk råvolym medel |
|---|---:|---:|---:|---:|---:|---:|---:|
| 25 m | 24 048 | 22 503 | 0 | 62,13 | 79,43 | 104,47 | 70,02 |
| 75 m | 24 145 | 22 597 | 238 | 61,93 | 79,40 | 103,84 | 69,98 |
| 175 m | 24 362 | 22 803 | 919 | 61,40 | 79,06 | 102,09 | 69,48 |

23 420 poster matchas vid alla tre stöd. Viktning per punktläge. Åldersskillnaden är 17–18 år; vid 25m är SLU-åldern mer än 20 år lägre än den hypotetiska åldern för 9 547 poster. Detta är **inte** antal verifierade avverkningar. Råvolymen avser olika inventeringsår, och ÖSI:s exakta volymdefinition är inte fullt verifierad. Skillnaden är inte säkerställd fysisk tillväxt.

## Geografiskt undanhållen prediktion – samma testpopulation

MAE mot SLU:s modellerade 2000-värden, lägre är bättre. Råvolymen återges i källans enhetskonvention.

| Stöd | Mått | Bas | Kärna | Utökad | Utökad bättre i block |
|---|---|---:|---:|---:|---:|
| 25 m | Ålder | 29,48 | 26,69 | 25,40 | 18/19 |
| 25 m | Volym | 61,48 | 55,93 | 53,08 | 18/19 |
| 75 m | Ålder | 26,11 | 23,40 | 22,21 | 18/19 |
| 75 m | Volym | 53,73 | 48,64 | 46,21 | 18/19 |
| 175 m | Ålder | 21,35 | 19,45 | 18,70 | 19/19 |
| 175 m | Volym | 43,64 | 40,12 | 38,59 | 18/19 |

Även på de 23 420 gemensamma posterna kvarstår förbättringen vid varje stöd. 25m ger cirka 14 % lägre MAE för både ålder och volym med utökad ÖSI än basen; förklarad variation är fortfarande förhållandevis låg (R² ca 0,17/0,18). Det är stöd för informationsvärde, **inte** bevis för bättre historisk biomassa. Basen saknar andra oberoende källor och är avsiktligt enkel; styrkan jämfört med V3 har inte prövats.

## Alternativkostnad: behålla nollor och upprepade punktlägen

25m, kärnmodell, exakt samma testposter:

| Träningsurval | MAE ålder | MAE volym |
|---|---:|---:|
| Alla, viktat per läge | 26,69 | 55,93 |
| Endast ensamma punktlägen | 26,74 | 56,12 |
| Endast positiv ålder/volym och ålder högst 250 | 27,29 | 57,42 |

För testposterna med nollålder eller nollvolym ökar MAE från 22,86 till 27,12 (ålder) och från 47,23 till 58,97 (volym) om träningsurvalet rensar bort nollor/extremåldrar. På upprepade testlägen ökar åldersfelet 24,59→25,79 och volymfelet 48,79→51,11 när enbart ensamma lägen tränar modellen. Behåll därför informationen med kontroll av dubblettvikter och separat osäkerhet, i stället för schablonmässigt bortfall. För totalsummor är rapporterad beståndsareal fortsatt inte verifierad unik areal.

## Trädslag – måttlig signal, inte stabil beståndsklassning

| Stöd | Entydig dominans båda produkter | Viktad överensstämmelse | Största SLU-klassens viktade andel |
|---|---:|---:|---:|
| 25 m | 19 805 | 56,6 % | 54,4 % |
| 75 m | 20 387 | 60,6 % | 58,3 % |
| 175 m | 20 572 | 62,6 % | 63,8 % |

Majoritetsandel är en deskriptiv jämförelse, inte korsvaliderad klassificerare. Överensstämmelsen vid större stöd stiger samtidigt som majoritetsandelen stiger; det räcker inte att motivera en generell dominansklass eller ersätta senare trädslagsdata.

## Beslut

Gå vidare till en **avgränsad marginalnytteprövning #367**, inte ny generell V4: matcha ÖSI med SLU 2000/2005/2010 och registrerad avverkning från 2003; testa om ÖSI förbättrar historisk ålder på samma valideringspopulation och kompletterar områden där 2000 saknas. Skilj faktisk täckningsvinst från förbättrad prediktion, och avverkningsindikation från verifierad händelse. Pröva utan ÖSI, med ÖSI och viktad kombination med identisk geografisk blockhållning. Välj inte åldern från ÖSI framför befintlig SLU 2000 enbart på detta test. Fysisk biomassakalibrering kräver fortfarande oberoende referens.

[Verifierad aggregat-JSON](data/osi_slu2000_matched_366.json) · [reproducerbart skript](../scripts/audit_osi_slu2000_366.py) · [ÖSI källverifiering #365](biomassa-osi-lulea-365.md)

Originaldata: [ÖSI](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/osi-points-sweden-2024-v1) · [SLU ålder](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/forest-age-lulea-2000-2005-v1) · [SLU volym](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/total-wood-volume-lulea-2000-2010-v1) · [SLU trädslag/höjd](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/slu-forest-map-2000-lulea-v1).
