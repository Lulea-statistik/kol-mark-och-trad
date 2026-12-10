# #275 – Historisk biomassakänslighet 2003–2018 på en HELT låst skogspopulation

## Verifierat efter mergad #274
PR #274 beräknade verkliga numeriska produktbaserade känslighetsvärden för 2003–2018 från SLU2015 respektive SGD2 2018 på det strikta NMD2018-urvalet: **1 425 058** celler, 89 066,125 ha, EPSG:3006/25m. Bakåträkningsformeln är `P_t=P_A/(1+r)^(A-t)`, där `r` från #235 är **antagen, inte fältkalibrerad** relativ nettoförändring. 2015 och 2018:s produktbiomassakomponenter är inte slutligt harmoniserade.

**Metodproblemet i #274:** varje målår har ett annorlunda, avverkningsscreenat urval. Därför kan ändrad totalnivå delvis bero på att urvalet bytts, inte på tillväxt. Det bör rättas innan modelljämförelser och validering.

## Ny verklig analys i #275
`scripts/audit_locked_full_forest_backcast_275.py` tar bara ett enhetligt och oföränderligt skogsurval på **samma 25m-celler under alla år**:

1. Strikt NMD2018-skogmask, från samma native EPSG:3006/10m NMD-klassning som PR265, fullständigt omprojicerad/omsamplad till analysens verkliga EPSG:3006/25m-grid.
2. **Båda ursprungliga biomassaankarna måste vara giltiga**, 2015 (native 12,5m) och SGD2 2018 (native 10m), med full gridresampling till samma 25m-celler.
3. **Inga registrerade avverkningar under hela perioden 2003–2018**, och inga polygoner med okänt avverkningsdatum. Detta är striktare än #274:s målårsspecifika avverkningsscreening. Det *bevisar inte* att beståndet var ostört.
4. Redovisa **de verkliga separata ankarprodukternas summor och medelvärden**, en 2015/2018-parvis **råproduktsskillnad på exakt samma pixlar** och motsvarande 20km-geografiska block. Skillnaden är **inte påvisad biologisk tillväxt** eller en verifierad jämförelse av fysiska ton TS.
5. Tilldela de redan dokumenterade **antagna** årliga nettoförändringarna från #235, med tall-/granantagandets min-/maxvärde per scenario, utan att uppfinna trädslagandelar. För varje ankare och målår **2003–ankaret** beräknas ett numeriskt indexintervall, med **konstant cellantal, konstant originalankarsumma och samma population hela vägen**.
6. Resultatet innehåller antal celler, areal, fullständiga råsummor, normaliserade index och årlig alternativ numerisk modellnivå. Det är en **numerisk känslighetskurva**, inte empirisk tillväxtmodell.

## Exakta stoppregler och kvalitetskontroll
En egen realdata-Action `.github/workflows/full-city-locked-backcast-275.yml` laddar endast de äldre ursprungliga NMD-, avverknings- och 2015-/2018-biomassakällorna; inga 2025- eller kustdata. Den måste verifiera:

- Samma ursprungliga **1 425 058** skogsceller, samma giltiga produktvärden som i #270, och exakt jämförbar cellpopulation på alla års-/ankarrader.
- Varje 20km-block måste summera mot hela populationsantalet och summorna för **båda** råbiomassaankarna; parvisa skillnaden måste matematiskt sluta mot de två separata summorna.
- Ankarindex **100** vid 2015 respektive 2018; inga negativa värden.
- Åren **2000–2002** markeras okända eftersom avverkningsregistret börjar 2003, och de får **ingen** falsk avverkningskontrollerad biomassaskattning.
- Ingen fysisk version 2, biologisk tillväxtslutsats eller ton TS-beräkning tillåts. En källa med samma produktvärde men annan biomassa-/systemgräns kan ännu ge olika rastervärden.

Vid grön verklig QA publiceras `docs/data/biomass_full_forest_locked_anchor_backcast_275.json`, med årsvisa känslighetskurvor och per-20km-blocksredovisning.

## Konkreta framtida beslut
Nu finns en **verklig låst jämförelsepopulation** för att testa M1 mot en tydlig M0+-referens. Nästa riktiga modell behöver verifierad historiskt tidsrelevant **höjd, diameter, grundyta, SIS, trädslag och åldersproxy där tillgängliga**, en daterad biologisk tillväxt-/strukturmodell och blind 20km-blockkontroll. **Varje kandidatvariabel måste ha känd produktvintage och enhet.** Det får inte bli en regression som tränas på skillnaden mellan inkompatibla SLU2015/SGD2- eller 2000/2005/2010-produkter som om denna skillnad vore oberoende uppmätt tillväxt.
