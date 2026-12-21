# ÖSI – riktad täckningsvinst i SLU 2000:s dataluckor (#368)

**Numeriskt prövat 2026-12-21 med faktiska arkiverade originaldata.** Fortsättning av #365–#367, utan ny generell V4. Inga imputerade cellvärden, areal- eller biomassaskattningar publiceras.

## Faktisk möjlig population och metod

Alla sex SLU ålders-/volymraster 2000/2005/2010 har verifierad EPSG:3021, 25m, samma native grid (transformtolerans 1e-7 m), original-SHA256 från #353. ÖSI EPSG:3006 och kommungräns EPSG:4326 transformeras till native RT90 före maskning/punktmatchning. Ingen webbkarta eller rasterresampling. 27 178 produktiva ÖSI-poster med kommunkod och spatial matchning, 25 580 unika punktlägen. Upprepade lägen får medel av råposternas egenskaper som huvudscenario; min-/maxålderspost är känslighet, inte validerat beståndsurval.

Kandidat = inom kommunmasken, ogiltig eller saknad ålders-/volymkombination i SLU 2000, men giltig ålder och positiv volym i minst ett av 2005/2010. Nollor i 2000 är inte generellt dataluckor. Senare skog är **inte** bevis för skog 2000. ÖSI-punkter representerar inte verifierade beståndspolygoner; areal nedan är unika nominella 25m-celler (0,0625 ha/cell), inte summerad rapporterad beståndsareal.

| Population | Unika celler/antal | Nominell areal |
|---|---:|---:|
| Samtliga native cellcentrum i kommunmask | 7 928 157 | — |
| Saknad giltig 2000-kombination (inkl vatten/annan mark) | 5 566 216 | — |
| Lucka med senare giltig ålders-/volymkombination | 119 797 | — |
| Lucka med senare positiv volym (kandidat) | **119 580** | **7 473,75 ha** |
| Positiv volym 2005 inom kandidat | 115 812 | 7 238,25 ha |
| Positiv volym 2010 inom kandidat | 117 916 | 7 369,75 ha |
| Positiv volym båda år | 114 148 | 7 134,25 ha |

## Geografiskt stöd utan dubbelräkning

- Direkt: samma native cell som historisk punkt.
- Strikt: närmaste ÖSI-punkt vars egen cell också saknar giltig SLU2000-kombination.
- Bred: närmaste ÖSI-punkt även om dess egen SLU2000-cell är giltig.
- Avstånd från kandidatcellens centrum till faktisk punkt i native CRS, inte antagen beståndsradie. Om flera punkter finns i en direkt cell väljs den närmast cellcentrum. Varje kandidatcell räknas maximalt en gång per scenario. Avståndsgränser är diagnostiska, kan överskrida verklig beståndsgräns.

| Stödscenario | Unika kandidater | Nominell ha | Andel av 119 580 |
|---|---:|---:|---:|
| Direkt | 620 | 38,75 | 0,52 % |
| Strikt ≤25 m | 2 017 | 126,06 | 1,69 % |
| Strikt ≤50 m | 5 160 | 322,50 | 4,32 % |
| Strikt ≤100 m | 13 987 | 874,19 | 11,70 % |
| Bred ≤25 m | 2 409 | 150,56 | 2,01 % |
| Bred ≤50 m | 7 186 | 449,13 | 6,01 % |
| Bred ≤100 m | 26 924 | 1 682,75 | 22,52 % |

Bred 100m innebär 26 924 celler men bara 2 370 unika källpunkter; 13 454 celler har tilldelad källa vars egen 2000-cell saknas. Övriga tilldelas punkter i giltig 2000-cell. Det är alltså en potentiell extrapolation, inte lika många oberoende observationer.

**Alternativkostnad även utanför kandidatpopulationen:** 2 457 historiskt produktiva punktlägen ligger med egen cell i 2000-lucka men saknar positiv senare referens. De representerar 2 455 unika native celler (153,44 nominella ha); 2 057 punktlägen/2 055 celler har positiv historisk råålder och råvolym vid medel av poster. Detta är extra historisk evidens som ska kvarstå separat, inte verifierad skogsareal eller grund för generell fyllning. Bortfallet får alltså inte döljas bara för att det inte kan valideras mot senare produkt.

## Numerisk jämförelse på samma geografiskt hållna testceller

Referens är SLU 2005/2010, inte faktisk ålder 2000. 20km-block i EPSG:3006, tilldelningar till en källa i annat block tas bort från validering så att samma punkt inte straddlar träning/test via gränsen. Enkel kalibrerad geografi-bas mot geografi + ÖSI ålder (hypotetisk 2000), råvolym, historiskt år, SIS, trädslag och rapporterad areal. Identisk testpopulation för modellerna inom varje scenario, separat likavikt per cell och per källa. Jämför inte fel mellan olika radier som om målpopulationen var identisk. Träning endast på kandidatceller med positiv målårsvolym. För 2010 prövas även bas med faktisk SLU2005-ålder och volym.

| Scenario | 2005 MAE bas → ÖSI | 2010 MAE bas → ÖSI | 2010 med SLU2005 bas → ÖSI |
|---|---:|---:|---:|
| Direkt | 25,85 → 22,78 | 25,23 → 23,26 | 15,52 → 15,61 |
| Strikt 25m | 25,49 → 22,96 | 24,79 → 23,09 | 15,47 → 15,47 |
| Strikt 50m | 25,72 → 23,44 | 24,81 → 23,15 | 14,92 → 14,90 |
| Strikt 100m | 26,03 → 24,36 | 25,34 → 24,05 | 15,27 → 15,26 |
| Bred 100m | 26,12 → 24,77 | 25,26 → 24,27 | 15,48 → 15,46 |

Direkt stöd förbättrar 2005-ålders-MAE i 15/16 block och 2010-ålder i 14/17; när verklig SLU2005 redan finns förbättras endast 6/16 block och totalfelet ökar marginellt. Råvolym förbättras direkt från 62,24→56,05 (2005) och 59,78→57,46 (2010), mot enkel geografi-bas. Vid 100m minskar den relativa marginalnyttan. Likavikt per unik källa och min-/maxpost ingår i JSON; absolut rumsligt beroende kan kvarstå vid blockkanterna.

## Storleksordning, inte imputerad volym

| Scenario | Medel hypotetisk ÖSI-ålder 2000 | Medel historisk råvolym | Råvolym × nominell cellareal (endast index) |
|---|---:|---:|---:|
| Direkt | 84,25 | 82,29 | 3 188,88 |
| Strikt 25m | 83,78 | 82,14 | 10 354,44 |
| Strikt 50m | 83,63 | 81,91 | 26 416,59 |
| Strikt 100m | 84,03 | 82,01 | 71 693,06 |
| Bred 100m | 84,38 | 80,54 | 135 525,09 |

Ålder är Alder + 2000 − Inventeringar villkorat på fortlevande bestånd, inte faktisk 2000-ålder. Råvolymen avser 1981–1993 och enhets-/tidsskillnad är inte undanröjd. Indexet är inte m3sk, ton TS eller tillägg till tidigare totalskattning. Det visar att mer tilldelad areal mekaniskt ger större proxy, inte större tillförlitlighet. Motsvarande min-/maxåldersmedel direkt 82,67/85,84 år; bred 100m 82,29/86,47. Inga upprepade punkter tillskrivs dubbel areal.

## Beslut och stoppregel

- **Behåll V3/F och samtliga tidigare publicerade huvudskattningar.** Ingen generell ÖSI-kalibrering eller geografisk utfyllnad; verifierad direkt stödarea liten, och nästan ingen inkrementell förbättring när faktisk SLU2005 finns.
- Behåll direkt ÖSI som explicit stöd för kvalitetsgranskning och ett separat historiskt känslighetsscenario. Strikt 25–50m får användas för diagnos; 100m/bred radie är en extrapolationskänslighet, inte ett beslut att fylla celler. Inget belägg för att ett viss avstånd representerar samma bestånd.
- 2 455 celler med historisk punkt men utan senare positiv referens bevaras som ett eget evidensstratum; säkra historiska beståndsgränser, skannade ÖSI-kartor eller originalinventeringar kan motivera en ny prövning, men inte mer modelliteration på samma raster.
- Avvägningen är inte att all osäker data måste uteslutas; ÖSI har dokumenterat informationsvärde mot senare SLU där data saknas, men omfattningen av direkt stöd och nästan obefintlig marginalnytta utöver senare ankare talar för stopp för generell modellutveckling. Nästa steg är samlad besluts- och publiceringsöversikt (#369), inte ännu en fysisk modellversion om inget nytt oberoende underlag tillkommer.

[Verifierade aggregat](data/osi_gap_support_368.json) · [skript](../scripts/audit_osi_gap_support_368.py) · [#367](biomassa-osi-historisk-alder-367.md). GitHub Actions reproducerar från befintliga Releases; inga nya stora filer.
