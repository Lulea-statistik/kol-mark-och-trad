# #296 – Åldersfördelning för verkliga avverkningar och källårsberoende

## Frågan
Efter #295 är beräknad genomsnittsålder på ålder+volym-parade
avverkningsceller 65,94 år (3 407 av 3 498 cut-celler för
SLU2015) och 84,48 år (11 040 av 11 752 för SGD2).
Detta är **inte två oberoende skattningar av faktisk slutavverkningsålder**.
SGD2 täcker fler celler och avverkningsår, och vissa tidigare
bestånd/avverkningar ingår i båda kohorterna.

## Genomförande
Läs **verklig originalrapport** från GitHub Actions #295,
körning 48751367146 (artifact från real rasteranalys, inte fabricerade
testdata). Samma faktiska `Avvdatum`-underlag och tidigare giltiga
ålders-/virkesvolymraster 2000, 2005 och 2010 som i #295.

Dela upp per ankarår och avverkningsperiod 2004–2009, 2010–2015,
2016–2018. Redovisa:
- Antal cut-celler, ålders- och volymtäckning.
- Vilket historiskt rasterår 2000, 2005 eller 2010 som faktiskt
  används före avverkningen.
- Åldersgrupper under 65, 65–79, 80–99 och minst 100 år.
- Beräknad medelålder för **samma parade celler** och andel med
  ålder inom intervallet 65–95 år.
- Skillnader mellan ankarnas urval för samma avverkningsår,
  utan att påstå att de avser identiska celler.

## Beslutsregel
Ålder 80 år används tills vidare som *centralt känslighetsantagande*,
65 och 100 som alternativ. Åldersraster är modellerade källprodukter
med dokumenterade metodbrott; källåret 2000 har dessutom risk för
oregistrerade avverkningar 2000–2002.

Åldersfördelning från #295 kan motivera mer riktade kontroller, men
**inte** i sig en fysisk V4 eller ett bevis för träffsäkerhet. Utan
tidsrelevant och oberoende före-avverkningsvalidering gäller stoppregel.
Marginalnyttan för en eventuell V4 måste visa bättre utelämnade
geografiska block på **identiska valideringsceller**, inte bara
nya totalsiffror eller bättre överensstämmelse mellan två
icke-harmoniserade modellprodukter.

Originalartefakt från #295 lämnas oförändrad. Den här analysen
producerar en separat rapport som GitHub Actions-artifact, utan
att lägga stora geodata i Git.
