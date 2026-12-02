# PR #195 – Modellerat förråd 2015 på platser med senare registrerade avverkningar

## Bakgrund och verifierat föregående steg

PR #194 är mergad och `docs/data/biomass_annual_harvest_eligibility_194.json` finns verifierad på `main`. Analysen följer **183 407** giltiga 25m-celler i ett icke-slumpmässigt piloturval. När 2003 är målår och 2018 är ankare blockeras **3 110 celler (194,375 hektar)** av registrerade mellanliggande avverkningar. De är inte uppmätta avverkade volymer.

## Ny avgränsad faktorkontroll

Den reviderade verkliga rasteranalysen läser, precis som i PR #189/#194:
- Originala modellerade SLU-biomassaraster 2015, SGD2-biomassa 2018 samt SLU:s 2015-artuppdelning;
- NMD2018:s ursprungliga 10m-klasser, binariserade **innan** fullständig omsampling till analysrutnätet;
- registrerade avverkningar 2003–2018 från Skogsstyrelsen, med det faktiska fältet `Avvdatum`.

Samtliga jämförs på exakt **EPSG:3006, 25m** efter kontroll av käll-CRS och full rasteromprojicering. För år **2016, 2017 och 2018** beräknas på celler med en registrerad avverkning det **modellerade stående förrådet 2015 på dessa platser** (ton TS/ha × 0,0625 ha/cell), tillsammans med antal celler, hektar och modellerad förrådsreferens 2018 på identiska celler.

För denna föravverkningsreferens utesluts celler med registrerad avverkning **2011–2015** och celler med odaterad avverkningspolygon. Celler med registrerade avverkningar under flera år **2016–2018** kan ingå i flera års staplar. Analysen räknar därför även antalet **unika celler** efter hur många skilda år de har registrerade avverkningar, och förbjuder att årsvis 2015-förråd summeras som om bestånden var olika.

### Viktig avgränsning: ingen skattning av faktiskt avverkad mängd

**Modellerat stående 2015-förråd är inte uppmätt eller skattad avverkad biomassa för 2016, 2017 eller 2018.** En avverkning kan vara partiell, tillväxt före avverkning kan vara stor eller liten och efterföljande förråd kan omfatta föryngring, kvarlämnade träd, lövuppslag och modellskillnader. Därför är inte ens 2015-förrådet ett säkert övre gränsvärde för verkligt avverkad mängd.

Arbetet gör **inte**:
- skattad avverkningsintensitet, verkliga uttagna ton TS, gallringsvolym, grot eller skador;
- ålders-/ståndortsindexbaserad beståndstillväxt;
- skattad återväxt eller biomassa historiska år 2003–2010;
- ny jämförbar v2 i versionshistoriken, fullständig kommunuppskalning eller publicering av källraster.

Statusen **Faktisk avverkad biomassa per år = Nej** i den publika faktormatrisen är avsiktligt oförändrad. PR #195 tillför **en mer relevant referens för kommande volym- och tillväxtmodell**, inte ett uppmätt volymuttag.

## Webbvisning och revisionssäker publicering

Ny separat sektion `#preharvest-standing-stock-reference` i `docs/biomass-trend.html` visar åren 2016–2018, antal celler, arealer och den verkligt beräknade modellreferensen för 2015. Diagrammet läser **bara** `docs/data/biomass_preharvest_reference_195.json` med strikta metodspärrar.

Workflow kör realdataanalysen på nytt, verifierar enhetstester, källstatus, att samtliga registrerade årsgrupper täcks och att summan av årshändelserna stämmer med cellernas multiplicitet. JSON-filen checkas därefter **in i samma PR-branch före merge**, så att den finns synlig i *Files changed*. Originala GeoTIFF:er och Skogsstyrelsens geometrier publiceras inte. Ett fel i fjärråtkomst eller ett saknat resultat stoppar testerna i stället för att tillåta påhittad data.

## Nästa etapp

För att kunna ändra faktisk avverkad biomassa från **Nej** till **Delvis** måste vi hitta och verifiera antingen:
1. verkligt daterade uppgifter om avverkat virkesuttag/areal och omräkning till biomassa, med skillnad på avverkat, uttaget och kvarlämnat; eller
2. kalibrerad modell för **före-avverkningsförråd vid verklig händelsetidpunkt** plus avverkningsintensitet och restförråd, med osäkerhet.

Det räcker inte med en historisk händelsepolygon och ett modellerat raster från 2015.
