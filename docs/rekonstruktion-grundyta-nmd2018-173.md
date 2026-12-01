# PR #173 – NMD2018-marktäcke för datumparade grundyteceller

## Verifierad utgångspunkt

GitHub Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46666238508 (PR #172) var godkänd. Den kombinerade Skogsstyrelsens grundyteraster från omdrev 1 och 2 med officiella skanningsrutor, i **samma EPSG:3006 25-metersceller**.

Antal gemensamt giltiga och entydigt daterade celler: **88 142**. Fördelning: **53 779** positiv grundyta i båda omdreven, **656** positiv enbart i omdrev 1, **2 258** positiv enbart i omdrev 2 och **31 449** noll i båda. Inga negativa grundyteråvärden. För de 53 779 celler med positiva värden i båda omdreven var median av parvisa råvärdesdifferenser **+0,64**. Alla daterade par hade metadataåret 2009 i omdrev 1 och 2018 i omdrev 2.

Detta fastställer inte verklig biologisk tillväxt eller verkligt pixelvis skanningsdatum.

## Utökning med riktiga NMD2018-klasser

PR #173 utökar `scripts/pilot_matched_basal_area_scan_years.py`:

1. Hämtar **Naturvårdsverkets NMD2018, basskikt ogeneraliserat, Norrbottens län, version 1.1** via projektets befintliga källfunktion. Endast en GeoTIFF accepteras i det faktiska ZIP-arkivet.
2. **Verifierar ursprungsraster EPSG:3006 och 10 meters upplösning.** Återanvänder `make_indicators()` i `join_nmd2018_to_2010_2003_eligibility.py`: kategoriserar originalets 10 m-pixlar till fyra binära rasterband (skog med trädtäckning, tillfälligt trädlös skogsmark, övrig mark, validerad känd klass). Först därefter görs fullständig **arealmedelvärdesomgridning av rastergridet** till exakt 25 m EPSG:3006 via WarpedVRT. Kategoriska klassnummer får aldrig medelvärdesbildas.
3. Endast på samma celler med båda grundyteråvärden och båda metadataåren: fördela antal enligt `LAND_CLASSES` från den äldre källgranskade NMD-funktionen. Spara separat antal **positiva par i båda grundyteomdreven** per 2018 års marktäckeklass och fördelning av deras **råa grundytedifferenser**.
4. Redovisa kategorier med osäkra blandklasser och otillräcklig NMD-täckning separat, aldrig tvinga dem till 'skog'. Verifiera att summa för alla NMD-klasser exakt motsvarar cellpopulationen och att positiva par också summerar korrekt.
5. Exportera **endast aggregerad QA**, aldrig originalraster eller kompletta polygoner.

Realdatatestet underkänner körningen om någon originalkälla inte går att läsa eller om summeringsvillkoren inte uppfylls.

## Metodbegränsningar

- **NMD2018 är markstatus för 2018**, inte ett sanningslager för 2009. Om en cell klassas som skog 2018 är det **inte** ett bevis för att den var skog 2009; avverkning och återväxt kan ha skett.
- Även om båda grundyteråvärdena är positiva kan cellen ha gallrats, avverkats eller påverkats av skogsskador. Positiv–positiv betyder inte oförändrat bestånd.
- 2,5-km-rutans datum i Skogsstyrelsens metadata är ett dokumenterat skanningsår, inte entydigt exakt skanningsdag för varje enskild 25-meterscell.
- Grundyterastrens fysiska enhet, numeriska faktor och metodjämförbarhet är inte slutligt verifierade. Differenser visas enbart i **råenheter**, inte tillväxtenheter.
- Luleåmasken är fortfarande en icke-officiell arbetsgeometri och stickprovet icke-representativt. Arealer för hela kommunen eller generaliserade utvecklingstal får inte skattas här.
- **Verkliga avverkningar under 2009–2018 är ännu inte kopplade till grundyteparen**; källhämtningen från Skogsstyrelsens avverknings-API har tidigare varit instabil. En misslyckad avverkningshämtning får aldrig ersättas med antagandet att inga avverkningar skett.
- Ingen historisk biomassa 2003/2010 och ingen annualiserad beståndstillväxt beräknas.

## Nästa steg

Efter verifierad NMD2018-korsklassning, analysera förändringsfördelningen särskilt för celler med NMD2018 skog respektive tillfälligt trädlös skogsmark, och koppla verkliga registrerade avverkningar från tidsperioden till **exakt samma celler**. Fortsatt produktgranskning av grundytans m²/ha-faktor och daterad beståndsålder krävs innan en publicerad tillväxtfunktion kan användas.
