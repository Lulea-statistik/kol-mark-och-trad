# #304 – SIS på samma avverkningsceller som ålder och trädslag #299–#301

## Syfte
SIS ska prövas som en **ståndortsegenskap**, inte som uppmätt tillväxt eller uppmätt slutavverkningsålder. PR #303 verifierade produktbeskrivningens H100 i meter och relativt stabil ståndortsstatus, men **inte** att Norrbottens faktiska länsraster har samma filversion, underlagsår eller identisk skalning som beskrivningen.

## Verkliga data, tidslogik och koordinatsystem
- Återanvänd exakt registrerad `Avvdatum` 2015–2025, NMD2018-skogmask, historisk ålder 2010 och historisk artvis virkesvolym 2010 från #299–301. Ursprungliga ålder och artvolym har EPSG:3021/25m, analysgriddet EPSG:3006/25m; källrastren är fullt omprojicerade.
- Läs Skogsstyrelsens officiella Norrbottensarkiv `sks_SISTall25.zip` och `sks_SISGran25.zip` direkt från publicerade atomflöden. Verifiera faktiskt EPSG:3006/10m, enbandsraster, NoData, skala och offset. Omsampla **hela källgridet** till det faktiska 25m EPSG:3006-griddet med nearest, inte genom transformerad bounding box.
- Klassificera **båda SIS-rastren på varje cell**, oavsett dominerande art: `under 15`, `15–19`, `20–24`, `25–29`, `30–59` meter H100; saknad/utanför klass separat. H100 är artberoende, så likadana tal i SIS-tall och SIS-gran är inte samma biologiska mått och får inte jämföras direkt som en enda gemensam skala.
- Kontrollera att varje GIS-fälld cell med giltig historisk ålder (#299 = **98 398 celler**) hamnar i exakt en SIS-klass eller saknad-klass i **vardera** kartan. Redovisa täckning i tall-/gran-/bland- och okändskogsgrupper.
- Jämför tall och gran **inom samma avverkningsår, 20 km-block, H100-karta och H100-intervall**, endast om vardera trädslagsgruppen har minst 30 giltiga celler. Detta är inte ett konfidensintervall eller oberoende orsaksskattning.

## Vetenskapliga begränsningar och stoppregler
- H100:s dokumenterade fysik betyder inte att länsarkivens **produktidentitet/observationstid och eventuell uppdateringshistorik** är verifierad. Dessa förhållanden redovisas fortsatt som osäkra.
- Skogstyp byggd på modellering av 2010 års PINEVOL/SPRUCEVOL. Det är inte ett fältobserverat ståndortsvisande trädslag, och varken ståndortsindex eller avverkningsregistret identifierar säkert föryngringsavverkningar.
- Saknad SIS eller negativa NoData-värden är **inte låg ståndortsklass**.
- Att SIS är relativt stabilt innebär inte att aktuell produkt är kausalt oberoende av beståndstillstånd efter avverkning. En skillnad som kvarstår i H100-strata får inte beskrivas som en oberoende biologisk effekt.
- Om SIS-källa inte kan öppnas/valideras ska workflow avbrytas med synligt fel, inte ersättas med syntetiska värden.
- **Ingen separat granspecifik V3/V4-parameter och ingen ny fysisk biomassarekonstruktion** utan upprepning över flera geografiska områden och fältbaserad ålders-/ståndortsvalidering.

Alla stora originalraster förblir på officiella servrar eller versionsarkiv; endast programkod och rapport-artifact lagras i GitHub.
