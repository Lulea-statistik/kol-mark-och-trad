# Historisk kvalitet: källinventering och första empiriska klassning (#371)

## Slutsats

**2015 och SGD2 (nominellt 2018) har relativt nära aggregerade nivåer på samma låsta skogsceller, men betydligt större lokal skillnad.** Klassning av överensstämmelse är nu möjlig med faktiskt befintliga aggregat; en kalibrerad fysisk felmarginal är ännu inte möjlig. Detta är etapp 1 av kvalitetsarbetet, inte en ny biomassamodell eller ersättning av den publicerade serien.

### Två kompletterande mått mot 2018

- Nivådifferens (%) = 100 × (medel äldre källa − medel SGD2) / medel SGD2.
- Lokal normaliserad absolut produktdifferens (%) = 100 × medel av absolut cellvis differens / medel SGD2. Detta är **inte** medel av individuella procentfel, oberoende MAE eller ett konfidensintervall. Referensens medel måste vara positivt. För klassning i geografiska och skogliga strata krävs preliminärt minst 1 000 celler; små strata kvarstår oklassade, inte borttagna.
- A: ≤10 %, B: >10–20 %, C: >20–35 %, D: >35 %. Gränser är preliminära analytiska kategorier, ej kalibrerade felgränser. E betyder **ej verifierbar fysisk noggrannhet** och redovisas separat. Ingen källa, inte heller SGD2, tilldelas A som fysisk felklass bara för att den är referens.

| Population | Nivådiff. | Klass | Normaliserad lokal differens | Klass |
|---|---:|:---:|---:|:---:|
| 2015–2018, låst skog | −8,03 % | A | 15,54 % | B |
| Höjd 2015–SGD2, råvärden (villkorad skala) | −3,91 % | A | 11,11 % | B |

Biomassa: 1 286 044 celler, 80 377,75 ha, 92,06 respektive 100,09 ton TS/ha. Absolut cellvis medeldifferens 15,55 ton TS/ha; kvadratisk produktdifferens 20,18 ton TS/ha. 17 block, varav 15 har minst 1 000 celler; blockklass A för nivåskillnad täcker 72 644,88 ha, B 7 721,5 ha, oklassat 11,38 ha. För lokal differens blir samtliga klassade block B. Arealen avser blockklasser, **inte** andel enskilda celler inom en felgräns. #341:s +8,73 % hade 2015 som nämnare; här är 2018 nämnare (−8,03 %), vilket förklarar skillnaden.

Källor: [#344](data/paired_biomass_product_strata_344.json), [#341](data/biomass_source_robustness_341.json), [#353](data/slu_vintage_common_grid_353.json). Höjddiagnostiken använder annan population, 2 316 804 gemensamma celler, och är villkorad på likartad råvärdesskala; höjd 2000 har misstänkt skalbrott och klassas inte mot 2018.

### Differentiering inom låst skog (biomassa 2015–SGD2)

| Ålder enligt SLU2010 (modellproxy) | Celler | Nivåskillnad / klass | Lokal differens / klass |
|---|---:|---:|---:|
| 0–39 (2010 proxy) | 149 426 | −12,87 % / B | 18,46 % / B |
| 40–79 (2010 proxy) | 500 473 | −9,92 % / A | 16,14 % / B |
| 80–119 (2010 proxy) | 456 233 | −5 % / A | 14,17 % / B |
| 120+ (2010 proxy) | 38 328 | −0,64 % / A | 12,73 % / B |
| Okänd | 141 584 | −9,47 % / A | 16,2 % / B |

| Biomassa enligt 2015 (ton TS/ha) | Celler | Nivåskillnad / klass | Lokal differens / klass |
|---|---:|---:|---:|
| 0–<25 | 7 455 | −60,82 % / D | 62,57 % / D |
| 25–<50 | 134 175 | −16,82 % / B | 19,88 % / B |
| 50–<100 | 662 148 | −11,19 % / B | 16,62 % / B |
| 100–<150 | 381 740 | −5,31 % / A | 14,27 % / B |
| 150–<200 | 91 291 | −2,01 % / A | 13,22 % / B |
| 200+ | 9 235 | 3,32 % / A | 13,85 % / B |

Notera klass D i lägsta biomassaklassen. Indelning på 2015-värdet skapar matematisk koppling till differensen; detta visar var källorna skiljer sig men inte att den ena är felaktig. Alla 17 block och korsningen block/ålder finns i JSON; inga exakta fältpositioner publiceras.

### Äldre biomassa, annan jämförelsepopulation

Samma celler med giltiga värden för **alla tre produkter** enligt NMD2018-klass från tidigare täckningsanalys. Här finns bara aggregerad nivåskillnad, inte cellvis absolut differens eller säker avverkningskontroll.

| NMD2018-klass | Celler | 2010 mot 2018 / klass | 2015 mot 2018 / klass |
|---|---:|---:|---:|
| Skog på våtmark | 106 822 | −12,57 % / B | −6,61 % / A |
| Skog utanför våtmark | 1 598 680 | 1,08 % / A | −7,58 % / A |
| Temporärt ej skog | 469 240 | 87,31 % / D | 1,17 % / A |

**Temporärt ej skog skiljer kraftigt 2010–2018.** Det är ett prioriterat avverknings- och metodtest, inte uppskattat mätfel. Markklass 2018 är inte skogsmask 2010. Källa: [täckningsanalys](data/biomass_coverage_nmd2018_2010_2018.json).

## Inventering av egenskaper

| Egenskap | Empiriskt material | Vad som återstår före klassning av fysisk felmarginal |
|---|---|---|
| Biomassa 2005 | Direkt raster ej åtkomligt vid #281 (HTTP 404 på den prövade filen) | Hitta original eller markera som härledd rekonstruktion, inte direkt källa. |
| Biomassa 2010/2015/SGD2 | #341, #344 och täckningsanalysen; 81 711 av 1 286 044 låsta celler saknar 2010 | Exakta komponenter, tid, oberoende referens och selektionsanalys. |
| Virkesvolym 2000/2005/2010 | #353, #360: 2 316 804 gemensamma celler för de 15 ingående produkterna. Råvolymdifferenser och täckningskänslighet redovisas i JSON. | Matcha faktiska 2018-volymceller med äldre källor, verifiera skala, avverkning och observationsperiod. |
| Ålder 2000/2005/2010 | #353, #362, historisk ÖSI #365–368; rååldersdifferens 2000–2010 i medel endast +2,08 trots tio nominella år; absolut differens 22,30 råår. | Avverknings-/åldersomslag och oberoende, daterade beståndsåldrar. |
| Höjd 2000/2015/SGD2 | #353; 2000 har misstänkt faktor ca 10,67 jämfört med 2015 råmedel | Originalenheter för alla band och lokal observationstid. Villkorad råvärdesklass 2015–2018, inte fysisk höjdnoggrannhet. |
| Trädslag | #72/#370, 2005–2010: 66,98 % samma dominansklass på ålderskonsistent urval (444 829 klassificeringsbara celler) | Trädslagsjämförelse på samma celler mot SGD2; andelsskillnad och klassmatris, separata definitioner. |
| Grundyta | #324: 1 259 873 av 1 286 044 celler giltiga (97,96 %), SGD2 | Äldre grundyta, enheter och samma stöd; täckning är inte precision. |
| Skogsareal | #350/#358/#359, fasta och dynamiska historiska maskscenarier | Historisk oberoende skogsmask, bortfall och överlapp; kvantifiera arealklass osäkerhet separat. |

[Original 2005 biomassa](data/biomass_2005_source_access_281.json) · [Volymtäckning](data/historical_volume_coverage_360.json) · [Trädslag](data/species_stability_2005_2010.json) · [Grundyta](data/basal_locked_full_source_324.json) · [Historisk skogsareal](data/historical_forest_scenarios_359.json) · [ÖSI-granskning](biomassa-osi-dataluckor-368.md) · [Oberoende valideringsprotokoll](biomassa-oberoende-validering-protokoll-342.md).

## Avverkningar: viktig begränsning och nästa PR

Den låsta 2015–2018-jämförelsen exkluderar registrerade utförda avverkningar 2003–2018 samt odaterad flagga. #349 separerar 1 286 044 sådana celler, 11 976 gemensamt giltiga celler med senare registrerad avverkning och 34 odaterade celler. **Detta är inte hela kommunens avverkningsareal.** I 2003-scenariot beräknas ett antagandebaserat tillägg om 17 353 ton TS (2015-ankare) eller 61 825 ton TS (2018-ankare), respektive 0,27 %/0,86 % av illustrativ total. Betydelse på kommunnivå kan underskattas av historisk mask, källbortfall och ankartid. Det är inte observerad bortförd biomassa.

#363 behåller V3; #349 innehåller avverkningsproxy men ingen verifierad kommunal historisk total. #372 ska följa **faktisk publicerad beräknings- och datalinje**, testa att avverkningslagret påverkar de värden användaren ser, särredovisa registrerade avverkningar kontra övriga, jämföra samma population med och utan justering och dokumentera gallring, saknade år och återväxt. Det är inte tillåtet att tolka frånvaro av registerpolygon som säker oavverkad skog.

## Avgränsning och kontroll

Inga nya rasteruppgifter påstås ha körts. Befintliga källaggregat kommer från arbetsgrid EPSG:3006/25 m med tidigare dokumenterad full rasterreprojicering där jämförelse krävde det. Ingen karta eller ny interpolering. Ingen V4 eller ändring av V2/V3, ingen fysisk felklass A–D, inget 95 %-intervall. Fältklass är E tills grindarna i #342 uppfylls; ett lågt aggregerat tal kan dölja stora lokala fel. ÖSI- och producentunderlag kan ge fortsatt diagnostik utan att ensamma vara facit.

[Maskinläsbara resultat](data/historical_quality_inventory_371.json). Reproducera med `node scripts/build_historical_quality_inventory_371.mjs --check`. 
