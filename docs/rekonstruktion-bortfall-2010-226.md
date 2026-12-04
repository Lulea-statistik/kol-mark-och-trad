# PR #226 – Är 2010 års saknade biomassaceller systematiskt annorlunda?

## Faktiskt undersökt population
PR #225 visade **132 527** gemensamma skogsceller i pilotens 25m EPSG:3006-grid. Av dessa hade **116 935** ett giltigt rastervärde från det modellerade SLU-originalet 2010, medan **15 592** saknade giltigt rastervärde. Frånvaro av 2010-värde betyder **inte** att beståndet saknade skog eller biomassa år 2010. Alla celler utgår från en senare **NMD2018-skogmask**.

PR #226 testar på exakt denna fasta population om de två grupperna skiljer sig. Den använder inga fysikaliska biomassavärden från 2010, endast en korrekt mask för giltighet/NoData efter faktisk reprojicering av originalets **EPSG:3021** till 25m **EPSG:3006**.

## Faktiska variabler på samma celler
- SLU:s modellerade 2015 **totalvolym**, **granandel**, **DGV**, **HGV** och biomassaprodukt.
- SGD2:s modellerade **totalvolym, DGV, HGV, rågrundyta** och biomassaprodukt; omdrev2 har **inte** verifierats som en enhetligt daterad 2018-observation.
- **SIS tall och gran** från tidigare verifierade officiella läns-ZIP:er.
- Registrerade avverkningar **2011–2015**, **2016–2018**, båda eller ingen registrerad händelse. Ingen registrerad händelse är **inte** bevis för orörd skog.
- För vardera 2010-giltighetgruppen räknas genomsnitt, standardavvikelse, giltigt antal samt separata fasta rådataklasser för volym, höjd, rågrundyta och granandel. Inga råvärdens oklara enheter beskrivs som certifierade m³sk/ha eller m²/ha.
- Beskrivande antal av skilda 20 km-block som innehåller minst en cell i respektive grupp. Det är en **geografisk kontroll**, inte ny korsvalidering eller analys av orsaker till bortfall.

Alla mått beräknas på **samma 132 527 celler** och redovisas med verifiering att 116 935 + 15 592 = 132 527; att avverkningsgrupperna summerar och att histogrambin och faktiska giltiga pixelvärden stämmer. Ingen koordinat eller pixel exporteras.

## Vad resultaten kan – och inte kan – visa
Om cellerna utan 2010-värde visar lägre eller högre senare volym, diameter, höjd eller grundyta finns ett **observationsbart mönster av urvalsbias i den tillgängliga pixelpopulationen**. Det är inte en skattning av 2010 års faktiska beståndsegenskaper, och kan inte användas till att fylla i biomassan 2010 med en okalibrerad regressionsmodell. Det går inte heller att särskilja effekt av geografisk rasterkant, 2010 års modellmask, verklig avverkning och efterföljande föryngring utan ytterligare käll- och geometrikontroller.

**Skeptisk kontroll:** Om 2010 saknar värden på grund av produktens förutsättningar/utbredning och inte skogens tillstånd kan markanta senare gruppskillnader ändå uppstå. Den testade korrelationen ger inte kausal attribution.

## Arbetsflöde och kvalitet
`scripts/audit_biomass2010_missingness_226.py` ackumulerar bara aggregat i 2010-giltig respektive 2010-saknad grupp under den verkliga tidigare pilotkörningen #189–225. För handtest används ett litet **syntetiskt** 2×3-grid enbart som kodtest. `scripts/publish_biomass2010_missingness_226.py` vägrar publicera om räkningarna inte matchar exakt #225:s verifierade verkliga populationsstorlekar.

Först när `quick` och `real` är godkända och rapporten `docs/data/biomass2010_missingness_226.json` faktiskt finns på PR-grenen kan resultaten kommenteras. Fram till dess är endast datatäckningen från #225 verifierad.

## Nästa steg
Om ett tydligt bortfallsmönster syns: testa separat geografisk gränseffekt, avverkning och lokala skogsstrukturer, och avgör om framtida historisk modell ska ha separata prediktorer eller striktare urval. Därefter verifiera historiska källenheter/tidpunkter och separat extern provytebaserad validering. **Ingen biomassamodell-v2, fysisk kolförrådskorrigering eller ny tidsserie 2003–2018 skapas här.**
