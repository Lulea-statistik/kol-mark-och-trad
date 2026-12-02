# PR #189 – Verkliga 2015-trädslag och biomassankare 2015/2018 på identiska skogsceller

## Verifierat efter PR #188

PR #188 är mergad och realkodtestet https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46872870795 lyckades. Två skilda **icke-slumpmässiga** urval av verklig SLU Skogskarta 2015 gav:

| Piloturval | Giltiga 25m-celler | Median granandel i tall+gran |
|---|---:|---:|
| Geografiskt utspritt, 16 fönster | 84 051 | 0,2692 |
| Artbalanserat, 16 fönster | 200 985 | 0,2730 |

De två pilotmedelvärdena är inte Luleås officiella trädslagsfördelning och kan **inte** direkt sättas in i v1-biomassamodellen, som använder en **annan cellpopulation och historiska 2010-modellklasser**.

## Vad PR #189 prövar

Den nya analysen använder följande faktiska, verifierade källor:
- SLU Skogskarta 2015, tall-, gran-, löv- och totalvolym från fyra separata originalraster **EPSG:3006, 12,5m**.
- 2015 års arkiverade ursprungliga biomassaraster **EPSG:3006, 12,5m**.
- SGD2-biomassa för 2018 års produkt/omdrev2, **EPSG:3006, 10m**.
- NMD2018 Norrbotten BD, **EPSG:3006, 10m**, ursprungliga klasskoder.
- Skogsstyrelsens riktiga registrerade avverkningspolygoner med `Avvdatum` 2003–2018 och en verifierad, rasteriserad händelsetidslinje.

Allt förs till **samma faktiska 25m EPSG:3006-grid** som tidslinjen genom rasterreprojicering i `rasterio.WarpedVRT`, aldrig enbart genom transformerade gränser. NMD2018-kategorier binariseras **i originalraster** innan deras arealfraktioner omsamplas till 25m, så att genomsnittliga klasskoder inte feltolkas som vegetation.

Urvalet kräver samtidigt:
1. Position inom den verifierade tidslinjens **arbetsgeometri** (fortfarande inte juridiskt fastställd kommungräns).
2. **Minst 99 % giltig NMD2018-klass**, varav minst 50 % trädtäckt skog enligt 2018 års markklasser.
3. **Giltiga 2015 års gran-, tall-, löv- och totalvolymskikt**, inklusive kontrollerad artsumma med tolerans `max(1 råvolymenhet, 5 % totalvolym)` och positiv volym tall+gran.
4. **Giltiga biomassaskattningar för både 2015 och 2018 på exakt samma celler**. NoData blandas aldrig ihop med biologisk biomassa 0.
5. Ingen oläsbar/odaterad avverkningspolygon i aktuell cell. Verkligt årskodade polygoner under 2011–2018 särredovisas i fyra disjunkta avverkningsklasser. Avsaknad av registrerad avverkning är **inte** bevis för orörd skog.
6. Ett geografiskt systematiskt icke-sannolikhetsurval av faktiska rasterfönster, inte ett representativt kommunurval.

## Redovisning

För var och en av de fyra avverkningsklasserna och tio intervall av **modellerad granandel 2015** redovisas:

- Samma antal giltiga 25m-celler och deras motsvarande hektar i piloturvalet.
- Modellerad biomassasumma i ton torrsubstans år **2015 och 2018 över samma cellpositioner** (originaldensitet × 0,0625 ha/cell). De två produkternas biomassakomponenters fulla metodjämförbarhet är fortfarande **inte verifierad**.
- Medelgranandel i 2015 års tall+gran-volym; samt skillnad mellan de två modellprodukternas genomsnittliga biomassatätheter uttryckt som **råvärde**, inte uppmätt årlig nettotillväxt.
- Slutkontroll att alla tio granandelsintervall summerar till respektive avverkningsklass exakta cellantal och modellvärdessumma.

2010 års biomassa, äldre modellerade åldrar eller trädslagsvikter läses **inte**; alltså kan datakontrollen stödja en mer oberoende framtida modellansats.

## Varför detta ännu inte är ny biomassamodell v2

Trots identiska celler **inom denna PR** återstår ett centralt jämförbarhetsvillkor: v1:s illustrativa tidsserier bygger på cellgrupper definierade av **2010 års modellerade ålder och artbalans**. PR #189:s 2015-artbaserade NMD- och avverkningsurval är **inte identiskt med v1:s kohort**.

Att helt enkelt dra ifrån v1:s totalsumma skulle blanda **modellförändring och förändrad population** och ge ett missvisande *diminishing returns*-mått. Den aktuella PR:en skapar därför **inte** en ny backcastversion, biologisk tillväxt, historisk 2003- eller 2010-biomassa, eller ett korrigerat publicerat raster.

## Nästa etapp

Fastställ en **gemensam geografisk cellpopulation** för både befintlig v1- och ny artbaserad kandidat. Först därefter kan man isolera effekten av att byta **2010-gran/tall-klasser till verkligt modellerade 2015-gran/tall-volymandelar**, medan övriga antaganden och ankarsummor hålls lika. Därtill krävs en biologiskt kalibrerad relation mellan produktionsförmåga, ålder, art, avverkning och år innan historisk biomassa får publiceras som rekonstruktion.

## Verifiering

Snabbtestet använder markerat **syntetiska värden** endast för att testa beräkningslogiken. Realdatatestet hämtar original NMD2018 och verifierade källklipp från befintlig GitHub Release, bygger riktig avverkningstidslinje och öppnar trädslagsraster från SLU. Behörighets- eller källhämtfel är **testfel**, inte ett godkänt resultat med låtsasvärden. Endast aggregerad QA i JSON får lämna körmiljön.
