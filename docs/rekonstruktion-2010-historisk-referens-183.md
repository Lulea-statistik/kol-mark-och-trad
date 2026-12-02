# PR #183 – 2010 som historisk referenspunkt, inte facit

## Metodprincip

**SLU:s biomassaraster för 2010 får användas som en kompletterande historisk referenspunkt i den fortsatta bakåträkningen till 2003–2010. Det får inte behandlas som facit, tvingande kalibreringsmål eller självständig bekräftelse på biologisk tillväxt.**

Detta förtydligar gränsdragningen från PR #182, inte ett generellt förbud mot att alls använda 2010-data.

## Verifierat i blindtestet från PR #182

Godkänd verklig GitHub Actions-körning: https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46847803234

- **2 455 751** giltiga celler med jämförbara modellvärden från 2010, 2015 och 2018 efter exkludering av odaterad avverkningsinformation.
- **2 349 641** av dessa saknar registrerad avverkning 2011–2018 (vilket inte bevisar verklig avverkningsfrihet).
- MAE jämfört med 2010-modellens *råvärden* i den senare gruppen: oförändrat 2015 = **29,3339**, oförändrat 2018 = **30,0364**, linjär 2015–2018-extrapolation = **40,4488**.

Det är en diagnostisk jämförelse mellan produkter, inte en fältbaserad utvärdering. De tidigare verifierade problemen för 2010-rastret innefattar bland annat hög biomassa på vatten/icke-skog och jämförbarhet i täckning och metod.

## Tillåtna användningar av 2010-referensen

1. **Geografisk jämförelse:** efter att en oberoende bakåträkning skapats kan 2010-produktens utbredning och mönster jämföras, med tydliga flaggor för kända orimligheter och olik täckning.
2. **Storleksordningskontroll:** registrera var den nya modellen ligger långt över eller under äldre 2010-data. Det är en signal att granska, inte bevis för fel i den nya modellen.
3. **Metodisk förklaring:** analysera hur skillnader beror på vattenmask, NMD2018-klass (med rätt 2018-tidsstämpel), NoData, ursprunglig cellstorlek, modellmetod och registrerade avverkningar.
4. **Prioritering av verifiering:** använd platser med stora avvikelser som urval för oberoende daterad inventering, fältdata, alternativt biologiskt kalibrerad modell eller närmare källgranskning.
5. **Känslighetsanalys:** redovisa skillnader mot 2010-rastret för olika oberoende motiverade tillväxtantaganden, utan att välja parametrar enbart för att de bäst träffar 2010.

## Användningar som inte är tillåtna

- **Tvinga** rekonstruerad biomassa att matcha 2010-rastrets pixelvärden eller totalsumma.
- Välja bakåträkningsfunktion eller modellparametrar **enbart** genom att minimera felet mot det avvikande 2010-rastret.
- Behandla modellerade 2010-celler som **fältuppmätt facit**.
- Använda 2010-värden för att ersätta saknade uppgifter om avverkning, beståndsålder, trädslag eller ståndortsindex, utan separat stöd.

## Beroenden för biologisk rekonstruktion

Den framtida huvudmodellen ska byggas från bättre daterade källor, verifierad bestånds- och artinformation, registrerade avverkningar, relevanta tillväxtsamband och tydlig osäkerhet. Skanningsår 2009/2018 gäller 2,5-km-metadata och är inte automatiskt pixelvisa uppmätningsdatum. Grundyterasternas fysiska enhet och modelljämförbarhet kvarstår som särskild osäkerhet.

**Stegordning:**
1. Konstruera bakåträkning utan att använda 2010-modellvärdet som träningsmål eller tvång.
2. Jämför resultatet med 2010 som **osäker historisk referens**.
3. Förklara stora avvikelser med oberoende underlag; behandla kvarstående skillnader som osäkerhet och rapportera dem.
4. Godkänn historisk publicering först när oberoende biologiska och enhetsmässiga kontroller bär slutsatserna.

Ingen ny biomassa för 2003 eller 2010 räknas fram eller publiceras av denna PR.
