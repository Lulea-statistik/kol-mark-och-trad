# #278 – Robust, beslutsstyrt val av strukturella variabler efter #277

## Verifierade originalresultat från mergad PR #277
På exakt låsta skogsceller (EPSG:3006/25 m), där biomassa från båda produkterna är giltig och inga registrerade avverkningar 2003–2018 finns, genomfördes leave-one-20km-block-out-regression av den **egna modellproduktens** biomassavärden från samtidiga HGV-/DGV-variabler.

| Mätetal | SLU2015 | SGD2 |
|---|---:|---:|
| Testade gemensamma celler med höjd + diameter | 1 284 885 | 1 285 784 |
| Antal held-out 20km-block | 17 | 17 |
| Baslinjens RMSE (rå produkt) | 37,385 | 39,841 |
| Höjdens RMSE | 16,52667 | 22,96259 |
| Diameterns RMSE | 17,96331 | 28,19843 |
| Höjd + diameters RMSE | 16,52479 | 7,33114 |
| Förbättring mot enbart höjd | **0,0114 %** | **68,07 %** |
| Andel av modellerad källproduktvarians jämfört med träningsmedlets testfel (approx. R²) | 0,8046 | 0,9661 |

SLU2015:s högre modellkomplexitet ger alltså praktiskt taget noll förbättring, medan SGD2 visar en mycket stor förbättring.

## Blockrobusthet och valda stoppregler
`scripts/decide_spatial_structure_278.py` läser endast den **verifierade, publicerade #277-resultatfilen**. Den återberäknar med **varje geografisk testblocks egna RMSE** vilka block som förbättras av höjd + diameter jämfört med enbart höjd. Block med **färre än 1 000** celler utesluts från robusthetsandelen men behålls i det kompletta viktade testfelet och redovisas tydligt.

**Öppet valda ingenjörsmässiga beslutskriterier** (inte statistiska signifikanstester eller konfidensgränser):

1. Den andra variabeln kräver **minst 1 % förbättring av den samlade geografiskt utelämnade RMSE**.
2. Förbättringen ska gälla **minst 75 % av de tillräckligt stora 20km-blocken** (>=1 000 matchade celler).

Varje testblock var tidigare helt utelämnat från den linjära modellens skattning i #277. Detta är bättre än en slumpmässig pixeluppdelning men **garantera inte oberoende** vid rumslig korrelation över blockgränser eller om mål och kovariater kommer från samma produktfamilj.

**Förväntat beslut baserat på de redan publicerade RMSE-resultaten:**
- **SLU2015:** välj *enbart höjd* som enklare basmodell (diametern förbättrar sammanlagd RMSE med endast 0,0114 %).
- **SGD2:** behåll *höjd + diameter* som basmodell för att prediktera SGD2:s egen biomassaprodukt (68,07 % minskning av RMSE).

Ingen ingående uppgift ger stöd för att tolka dessa samband som **uppmätt biologisk tillväxt** eller som en ny fysisk modell för biomassa år 2000.

## Vad som ska prövas härnäst
Den fortsatta historiska biomassamodellen M1 ska inte väljas enbart efter denna interna produktpassning. Nästa riktiga M1 behöver **tidsrelevant och verifierad beståndsutveckling** (ålders-/höjd-/diameterfunktion med tidsangiven källa, samt grundyta, trädslag och möjligt SIS) och helst **oberoende fältprovytor**. Ska en variabel öka komplexiteten ska den ge substantiell förbättring i geografiskt blind validering, inte bara intern regression.

Skilj på (a) datum för publicerad rasterprodukt och (b) faktiskt laser- eller satellitobservationsår. SGD2:s verkliga skanningsår per cell är ännu inte verifierat. Åldersprodukterna 2000/2005/2010 är tidmässigt inkonsistenta på hela den låsta eller avverkningsscreenade kohorten och får inte interpoleras som årsvis uppmätt tillväxt. 2000–2002 har fortfarande ofullständig avverkningshistorik. Inga 2025-produkter används.

**Resultat:** `docs/data/biomass_structure_model_decision_278.json`, publiceras först av grön Actions-QA. Endast strukturellt prediktorval; ingen M1-biologisk tillväxtkalibrering och ingen fysisk biomassaversion 2.
