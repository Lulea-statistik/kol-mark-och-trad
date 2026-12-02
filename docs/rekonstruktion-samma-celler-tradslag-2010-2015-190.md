# PR #190 – Hur känslig är bakåträkningen för gran-/tallandelen 2010 respektive 2015?

## Föregående verifierade resultat

PR #189 är mergad och realdataanalysen [#46873743616](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46873743616) lyckades. Totalt **183 407** gemensamma 25m-celler med 2015-artuppdelning, 2015/2018-biomassa, NMD2018-skog och daterade avverkningsskikt matchades. **182 094** saknade registrerad avverkning 2011–2018 (utan att verklig orördhet därmed bevisats). Urvalet avser **18 geografiskt systematiskt valda pilotfönster**, inte en kommunrepresentativ skattning.

Den befintliga illustrativa biomassamodellen `v1` bygger fortfarande på 2010 års modellerade gran-/tallbalans och antagna tillväxt-/omräkningsfaktorer. Det är därför relevant att isolera effekten av att i *samma skogsceller* byta till **2015 års modellerade gran-/tallandel**.

## Faktisk känslighetsanalys utan nya fria parametrar

Ny `scripts/pilot_paired_2010_2015_species_sensitivity_190.py`:

1. Återanvänder exakt analyskedja och faktiska geografiska fönster från PR #189: NMD2018 originala kategorier (10m EPSG:3006) binariseras **före** full omsampling till analysgrid **25m EPSG:3006**; verifierad registrerad avverkning 2003–2018; giltig och positiv 2015 tall/granvolym; giltig 2015/2018 biomassa.
2. Tillför bara två historiska referenskällor: SLU Skogskarta 2010 `PINEVOL_XX_P_10.tif` och `SPRUCEVOL_XX_P_10.tif` i **verifierat EPSG:3021, 25m**. Källfilerna klipps i originalets faktiska CRS med kontrollerad arbetsgeometri och omsamplas därefter **fullständigt** till samma EPSG:3006-rutnät. Ingen 2010-biomassa eller 2010-ålder öppnas.
3. 2010-granandel och 2015-granandel beräknas **på exakt samma celler**. Celler utan giltiga data från endera år exkluderas från **båda** jämförelsealternativen och bortfallet redovisas. Analysen påstår inte att skillnaden är en uppmätt förändring i trädslag; två modellgenerationer jämförs.
4. Tillämpar samma **befintliga, uttryckligen antagna** koefficienter från `bonitet_backcast_scenarios.py` (låg/bas/hög): tall-/granbonitet, realiserad andel av bonitet och antagen ton TS per m³sk. Den enda tillåtna variationen är **trädslagsandelen**. Beräkningen per cell är:

   `antagen årsökning (ton TS/cell) = 0,0625 ha × [bonitet tall × (1 − granandel) + bonitet gran × granandel] × antagen realiserad andel × antagen TS/m³sk`

5. Med **identiska** modellerade biomassankare för 2015 och 2018 jämförs två algebraiska bakåträkningar till 2010 och 2003 med gammal respektive ny artandel:

   `B(y) = B(ankare) − (ankare−y) × antagen årlig nettobioökning`

   `Δ B(y) [2015-andel minus 2010-andel] = −(ankare−y) × Δ årlig antagen nettoökning`

6. Rapporterar celler, hektar, artandelar, antagna scenariotillväxter och **känslighetsdifferenser i ton TS** för 2003 och 2010, separat för avverkningsgrupper. För avverkade grupper är dessa siffror en **illustration av antagandets matematiska effekt, inte en giltig biologisk historisk rekonstruktion**.

## Vad detta ännu inte visar

- Även om två arter ger olika tillväxt enligt scenariokoefficienterna är **bonitet inte realiserad stående nettobiomassatillväxt**. Ålder, ståndort, gallring, mortalitet, skador och händelser kan dominera.
- Produkten för 2010 får vara en **osäker historisk referenspunkt** för att pröva vikterna, men den är inte facit för vare sig trädslag eller biomassa.
- Studien är fortfarande ett **icke-representativt piloturval**, och det exakta jämförelseurvalet kan bli mindre än PR #189:s 183 407 celler när 2010-artdata krävs. Resultaten får inte förväxlas med exakt hela v1-modellens ursprungliga 1 617 197 celler.
- Vi ändrar **inte** `docs/data/backcast_model_versions.json`, publicerar ingen *v2*, skriver inga nya biomassaraster och ersätter inga tidigare serienivåer. Detta är ett känslighetstest på **gemensamma celler inom den nya piloten**.
- De tidigare serieankarna gäller olika biomassaprodukter och saknar ännu verifierad biologisk modellharmonisering; direkt produktdifferens är inte uppmätt tillväxt.

## Verifiering

Snabbtestet använder tydligt **syntetiska små matriser** för att kontrollera artviktsalgebra, cellpassning och ogiltiga värden. Realjobbet hämtar de två verkliga 2010-artvolymerna, SLU:s verkliga 2015-artvolymer, officiell NMD2018, arkiverade riktiga 2015/2018-biomassaklipp samt riktiga avverkningspolygoner. Det kräver faktisk giltig gemensam support och numerisk slutenhet för förändringen från varje ankarsår.

Resultat exporteras som **aggregat i JSON** via Actions-artefakt utan råa GeoTIFF:er. Ingen tyst imputation eller användning av 2010-biomassan som facit tillåts.

## Efter denna etapp

För en jämförbar verklig `v2` behöver vi först producera en 2015-artbaserad kandidat på **exakt samma v1-cellpopulation**, inklusive v1:s ålders- och täckningskrav eller omkonstruera *båda* kandidaterna på en ny gemensam population och namnge dem som en separat jämförelsefamilj. Därefter behövs en oberoende daterad bestånds- och tillväxtkontroll före någon slutsats om faktisk historisk biomassa 2003–2010.
