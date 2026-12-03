# PR #202 – Biomassafunktioner för bakåträkning: källkrav, cellaggregering och modellgrind

## Utgångsläge

Det numeriska bakåträkningsalternativet `scripts/bonitet_backcast_scenarios.py` använder fortfarande en **konstant antagen årlig nettoökning** med antagna produktiviteter och omräkningsfaktorer. Det är ingen åldersberoende skogstillväxtmodell. Den separata same-cell-piloten #189–201 använder verkliga 2015/2018 biomassaraster men har inte fältmätta trädlistor eller historiskt kalibrerad funktionstillväxt.

PR #201 är ännu **öppen** när denna PR skapades, och dess verkliga SIS-pixelkörning behöver verifieras separat. PR #202 berör inga rastervärden och är därför säker att granska parallellt.

## Faktiska referenser som redan finns i projektet

Projektets källrevision `docs/marklund-1988-petersson-1999-biomassafunktioner-kallgranskning.md` anger:
- **Marklund (1988)**: *Biomassafunktioner för tall, gran och björk i Sverige* (rapport 45). Används som referens för källans **2010 års biomassa** enligt det av projektägaren förmedlade SLU-svaret 2026-11-25. Att Marklund nämnts betyder inte att alla GIS-år använder exakt samma delkomponenter.
- **Petersson (1999)**: *Biomassafunktioner för trädfaktorer av tall, gran och björk i Sverige*, arbetsrapport 59. SLU:s officiella sammanfattning https://research.slu.se/sv/publications/biomassafunktioner-f%C3%B6r-tr%C3%A4dfaktorer-av-tall-gran-och-bj%C3%B6rk-i-sver/ beskriver **22 funktioner** för olika trädfraktioner och variabler relaterade till diameter, ålder, radietillväxt, ståndortsindex, marktyp och geografiskt läge. Både volym- och **densitetskomponent** uppmärksammas.
- **Petersson & Ståhl (2006)**: *Functions for below-ground biomass of Pinus sylvestris, Picea abies, Betula pendula and Betula pubescens in Sweden*, DOI 10.1080/14004080500486864. Dessa funktioner gäller **underjordiska komponenter**, inte det ovan-stubbskär-förråd som vår jämförelse avser. De får **inte** läggas ovanpå eller ersätta våra kartlagda ovanjordiska biomassaestimat utan ändrad systemgräns.
- Biologiska biomassafunktioner beskriver vanligtvis **enskilda träd** och valda fraktioner; ett raster för modellerad **medeldiameter, medelhöjd och totalvolym** innehåller inte nödvändigtvis fördelningen av enskilda träd eller stamantal per hektar.

### Komponenter och vad som måste matchas

| Funktion/komponent | Databehov | Status i nuvarande rasterunderlag |
|---|---|---|
| Marklund tall/gran/björk stam inklusive bark | Trädslag och **individuell** brösthöjdsdiameter; vissa varianter kräver höjd | Raster har modellerad diameter, **inte** enskild trädlista eller stamantal |
| Levande grenar, barr och döda grenar | Exakt art- och komponentspecifik funktion, individuell träddiameter och ofta höjd | Oklar harmonisering av barr/löv mellan 2010/2015/2018 |
| Petersson 1999 ovan stubbhöjd | Exakt verifierad funktion, relevanta träd- och ståndortsvariabler | Endast publikation/sammanfattning och produktankare; **ingen källverifierad GIS-formel** |
| Stam-/trädutveckling över tid | Daterad ålder, tillväxt i diameter/höjd, stamantal, avgång och inväxning | Ingen giltig tidsserie för enskilda träds diameter/höjd/ålder |
| Avverkning och återväxt | Daterade verkliga åtgärder plus biomassauttag/restförråd och föryngring | Händelser finns men inga verifierade uttagna ton TS |
| Petersson & Ståhl 2006 under jord | DBH och övriga modellvariabler, **annan systemgräns** | Ska inte ingå i ovan-stubbskär-biomasstrenden |

Vårt tidigare komponentregister `scripts/audit_biomass_component_comparability.py` har redan markerat löv-/barrdefinition samt faktisk produktmetod för 2015 och SGD2 som **ännu inte verifierat jämförbara**. Produktidentiteten för funktionerna i 2015 och 2018 års GIS-raster kan därför inte antas.

## Konkret test: varför medeldiameter inte räcker

`scripts/audit_biomass_function_aggregation_202.py` genomför ett strikt separat **syntetiskt enhetstest**, inte en skogsberäkning för Luleå.

Som pedagogiskt avgränsat exempel används en publicerad **Marklund T1-funktion för tallens stam inklusive bark**:

`T1(d) = exp(-2,3388 + 11,3264 × d / (d + 13))`

där `d` är **ett träds brösthöjdsdiameter i centimeter**, och resultatet **kilogram torrsubstans per träd för just stam inklusive bark**. Denna funktionsvariant är inte hela trädet, saknar andra trädfraktioner och ger inte i sig skoglig tillväxt.

Två **syntetiska** trädpar testas: diameter [10, 30] cm respektive [20, 20] cm. Båda har två stammar och samma medeldiameter 20 cm, men `T1(10)+T1(30)` är generellt inte samma som `2×T1(20)`. Alltså räcker inte ens känd medeldiameter och känt antal träd för att återskapa summerad torrvikt exakt när biomassafunktionen är olinjär. Ett 25-metersraster har dessutom vanligen **inte** ett direkt observerat stamantal eller individuell diameterfördelning.

Detta motiverar antingen:
1. verkligt daterad **provytedata eller trädstruktur** med antal stammar, diameterfördelning, åldrar och trädslag, tillsammans med lämpliga specifika biomassafunktioner; eller
2. en **oberoende kalibrerad bestånds- eller rasterbaserad biomassafunktion** som uttryckligen klarar aggregatens ekologiska stöd och kan valideras för Luleå.

Att helt enkelt använda `Marklund(medel-DBH) × antaget antal träd` är **inte** en verifierad metod för historisk ton TS/ha.

### Specifika verifieringskriterier innan en v2

- **Systemgräns:** ovan stubbskär inklusive stam, bark, grenar och barr enligt respektive källa; inte underjordiska rot-/stubbfraktioner; särskild granskning av löv.
- **Enhet:** kg TS per träd → ton TS/ha kräver **trädtäthet/stamantal och korrekt areal**, inte bara rastercellens medeldiameter.
- **Tid:** diameter/höjd/antal stammar måste utvecklas över tid genom separat validerad träd-/beståndstillväxtfunktion, **inte** genom att biomassafunktionen används baklänges ensam.
- **Ståndort:** SIS och ålder påverkar utvecklingen men deras råvärden får inte utan validering omräknas till biomassatillväxt.
- **Händelser:** åtgärder, dödlighet, gallring och återväxt hanteras i händelsebaserad tillståndsutveckling.
- **Täckning:** verkliga databärande provytor eller validerat beståndsaggregat måste matchas till pilotpopulationens EPSG:3006 25m-celler; förändrade geografiska populationer redovisas separat.
- **Dokumentation:** verifiera exakt funktionsvariant och trädfraktionsdefinition i SLU Skogskarta 2015 och SGD2-biomassa 2018 genom källinformation innan någon rasterprodukt justeras.

## Vad PR #202 ändrar

- Ny metodsektion på `docs/biomass-trend.html#biomass-function-readiness` med tabell över modelleringskrav, källor och felaktiga genvägar.
- Körbar matematisk enhetstestfunktion för ett **enda specifikt** tallstam-exempel med strikta spärrar mot tolkning som uppskattad total biomassa eller v2.
- Nytt GitHub Actions-test som verifierar att demonstrationens icke-linjära effekter är synliga och att källvariabel, trädfraktion, enhet, observationer och versionsstatus är rätt.
- **Inga verkliga biomassavärden eller årsserier ändras**, och inga nya trädmängder hittas på.

## Nästa faktiska beräkningssteg

Efter att PR #201:s SIS-pixeldata är verifierade ska vi utreda om SLU:s och Skogsstyrelsens riktiga **grundyta, stamantal, medeldiameter och medelhöjd** kan matchas på samma celler med samma daterade skanningsunderlag. Då kan vi testa en **empiriskt validerad beståndsapproximation av biomassa** snarare än att felaktigt summera individträdsfunktioner på pixelmedelvärden. Ålder och SI måste fortfarande prövas tidsmässigt och biologiskt. Den befintliga versionen v1 och 2010-källan förblir referens, inte facit.
