# PR #176 – Är de 71 avverkningscellerna rumsligt oberoende?

## Verifierat utgångsläge

PR #175:s verkliga GitHub Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46671331460 lyckades efter rättning av Fiona-installationen.

Skogsstyrelsens hämtning gav **6 411** geografiskt relevanta avverkningspolygoner, varav **sex utan giltigt Avvdatum**. I den gemensamma daterade grundytepiloten fanns **31 250** celler med positiv grundyta i både omdrev 1 och 2 och skogstäcke enligt NMD2018.

- **31 179** av dessa saknade registrerad polygon i urvalet. Deras median för parvis grundyteråvärdesskillnad (omdrev 2 minus omdrev 1) var **+1,65**.
- **71** celler låg inom registrerad avverkning 2010–2017. Deras median var **−7,40 råenheter**.
- Inga celler i just denna grupp klassades som enbart registrerad gränsårsavverkning 2009/2018, odaterat eller blandade registreringar.

**71 celler är inte 71 oberoende avverkningar.** Enskilda avverkningspolygoner kan innehålla många 25-metersceller. En grupp på 71 celler kan också helt domineras av ett enda geografiskt fönster.

## Vad utökningen gör

`scripts/pilot_matched_basal_area_scan_years.py`:

1. Återanvänder Skogsstyrelsens faktiskt hämtade Avvdatum-polygoner. `Arendear` betraktas aldrig som avverkningsdatum.
2. För varje fönster med riktiga tidsmatchade grundyteceller och NMD2018 skog räknas hur många celler som har registrerad mellanliggande avverkning **2010–2017**.
3. Rasteriserar respektive verklig, datumgiltig avverkningspolygon mot **samma 25-meters EPSG:3006-grid** och kontrollerar att den träffar minst en av just de skogsceller som har positiv grundyta i båda omdreven och enbart mellanliggande avverkning.
4. Redovisar **antal distinkta Skogsstyrelsen OBJECTID** som berör dessa celler, utan att publicera själva identifierarna, geografiska koordinater eller källpolygonerna. Ett identifierat polygon-ID är inte samma sak som en vetenskapligt oberoende avverkningshändelse.
5. Redovisar antal provfönster med registrerad avverkning och median för de berörda råa grundyteskillnaderna **per fönster**, tillsammans med antal trädtäckta skogsceller utan registrerad polygon i samma fönster.
6. Den verkliga GitHub Actions-körningen verifierar att fönstrens cellantal summerar exakt till det ursprungliga antalet och att unika polygon-ID:n verkligen träffar positiva skogsceller. Saknade eller tvetydiga ID:n ger inte godkänt resultat.

## Begränsningar

- Alla slutsatser avser diagnostiska fönster inom den **icke-officiella arbetsgeometrin** och är inte kommunstatistik.
- Att 2018 års NMD säger skog innebär inte att samma cell hade samma marktäcke 2009.
- Skogsstyrelsens registrerade polygoner är ett **ofullständigt observationsregister**, inte en komplett beskrivning av alla utförda gallringar och slutavverkningar. Ingen träff betyder inte att skogen inte avverkats.
- 2009/2018 är kalenderår för 2,5 km laserskanningsmetadata, inte exakta skanningsdagar för varje 25-meterscell.
- Båda grundyterastrens fysisk enhet, skala och metodjämförbarhet måste fortfarande verifieras. **Ingen** direkt differens kallas tillväxt eller divideras med nio år.
- **Ingen** biomassa eller kolförråd för 2003/2010 rekonstrueras.

## Beslut för fortsättningen

Om de 71 cellerna bara täcker ett eller ett fåtal unika avverkningsobjekt måste vi behandla −7,40 som **fallbaserad observation**, inte stabil generell effekt av registrerade avverkningar. Nästa steg är ett större, geografiskt balanserat urval av skogsceller samt kontroll av grundyterastrens fysiska enhet och produktversion.
