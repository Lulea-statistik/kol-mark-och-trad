# #310 – Kontrollera höjd- och diametermönstrets geografiska robusthet

## Verifierat underlag
PR #309 är mergad, dess verkliga rasteranalys kördes framgångsrikt i GitHub Actions **48788459403** med exakt **1 286 044 låsta skogsceller** i EPSG:3006/25m. Den rapporterar 290 strata-grupper per strukturår, strukturvariabel, råvärdesklass och geografiskt 20km-block. Den **parade biomassaskillnaden** är SGD2/2018 minus SLU2015, aldrig observerad tillväxt.

2015 års höjdklasser i originalmodellens **råvärden**: under100: 171 988 celler, +9,92 ton TS/ha (+21,7%); 100–149: 683 925, +8,54 (+10,8%); 150–199: 406 569, +6,01 (+4,7%); 200+: 22 403, +11,59 (+6,4%). Höjdskalan är inte fältkalibrerad. Notera att råvariabeln kan vara skalad, så kalla inte under100 ”träd under 100 meter”.

Det större procenttalet i låga biomassaklasser kan delvis vara en **nämnareffekt**. Absoluta ton TS/ha och relativa procent måste därför jämföras separat; den översta höjdklassen har högre absolut differens än både 100–149 och 150–199 trots en lägre relativ procent.

## Ny verklig kontroll i #310
1. Hämta **exakt JSON-artefakten från godkänd #309** direkt via GitHub Actions, inga syntetiska cellvärden.
2. Behåll 2015 respektive 2018 års strukturkartor *separata*. Kontrollera sammanlagt antal celler i varje uppsättning strukturklasser mot deras tidigare giltighetsantal.
3. Beräkna för varje klass: råa biomassamedel i båda källorna, absolut differens ton TS/ha, relativ differens, cellantal och positiva/negativa geografiska block (minimum **1 000** celler per block/klass).
4. **Inom samma 20km-block**, jämför låga mot större höjder (under100 kontra 150–199, råvärde) samt mindre mot större diameter (10–14 kontra 20–29, råvärde), när **båda** har minst 1 000 celler. Redovisa om lågklassens differens verkligen är större i absoluta tal eller bara procent.
5. Ingen statistisk celloberoende osäkerhet antas, ingen källbias beräknas som empiriskt kalibrerad och ingen ny fysisk biomassamodell V4 skapas.

## Stoppregel och fortsättning
Observerade rasterproduktskillnader kan vara strukturberoende och ändå huvudsakligen algoritmiska; både biomassa och höjd/diameter skattas från modellunderlag. Vi har ännu inte försvarbart harmoniserade barr/löv-definitioner eller pixelvisa skanningsdatum.

Om mönstret återkommer i geografiska block kan nästa steg inriktas mot oberoende struktur-/beståndsdata och säkra råskalor, samt eventuellt samma population för virkesvolym och trädslag. **Behåll historiska V2/V3 utan korrigeringsfaktor.**
