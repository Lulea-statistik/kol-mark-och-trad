# PR #171 – Matcha skanningsår geografiskt mot 25-metersceller i Luleå

## Verifierat resultat från PR #170

GitHub Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46657549230 hämtade från Skogsstyrelsens officiella metadata-API:

- **Omdrev 1:** 1 512 metadata­rutor med datum under **2009**, inga saknade datum.
- **Omdrev 2:** 1 508 metadata­rutor med datum under **2018**, inga saknade datum.

Det här avsåg rastermetadata inom **arbetsgeometrins bounding box**. Därför är det **inte ännu bevis** för att varje enskild cell med positiv grundyta i PR #169 har både ett daterat omdrev 1- och omdrev 2-underlag.

## Ny geografisk kontroll

`scripts/audit_lulea_spatial_scan_year_join.py`:

1. Bygger samma diagnostiska 25 m EPSG:3006-arbetsmask utan avverknings-API som tidigare källpiloter.
2. Hämtar **verkliga geometrier**, attributet `Datum` och `Omdrev` för Skogsstyrelsens officiella 2,5-km-rutor via paginerad REST-sökning med `outSR=3006`. Den deklarerade geografiska referensen kontrolleras; ingen geopandas används.
3. Rasteriserar verkliga daterade polygoner till **de faktiska 25-meterscellerna** i åtta spridda fönster, inte bara deras koordinatgränser.
4. Redovisar celler med exakt en daterad ruta per omdrev, celler utan datumtäckning och celler med överlappande flera datumrutor. Överlapp utesluts från entydiga datumpar även om de råkar ha samma angivna årtal.
5. Beräknar endast för celler med entydig matchning i båda omdreven **kalenderårsintervallet** `skanningsår omdrev 2 minus skanningsår omdrev 1`. Resultatet sparas som aggregerat antal per intervall, inte som en tillväxthastighet.
6. Realdatatestet kräver minst 1 000 verkliga entydiga datumpar från minst två geografiskt separerade provfönster. Källfel eller tvetydig täckning får inte utges för att vara godkänt resultat.

## Vad skanningsår **inte** betyder

- Officiellt `Datum` avser en ruta på cirka 2,5 km, och en sådan ruta kan ha flera skanningsdatum. Ett entydigt rasteriserat **metadata-år** är fortfarande inte ett fastställt exakt observationsdatum för varje grundytecell.
- Att två rasterceller kan associeras till 2009 respektive 2018 betyder inte att grundyteförändringen var jämnt fördelad över nio år. Skog kan ha gallrats, avverkats eller planterats mellan tillfällena.
- Denna PR **läser inte grundyterastren i samma körning**, och klassificerar därför ännu inte datumintervall just för de 53 779 celler som i PR #169 hade **positiv grundyta i båda omdreven**.
- Källrastrens numeriska omräkningsfaktorer, fysiska enhet och jämförbarhet återstår att verifiera. Inte heller den använda Luleåarbetsgeometrin är en officiell kommungräns.
- Ingen biomassa, volym eller biologisk tillväxt för 2003 eller 2010 beräknas.

## Nästa etapp

När datumrutor är geografiskt verifierade kopplas deras entydiga årtal till **exakt de parade giltiga grundytecellerna** från omdrev 1 och 2, med kategorier för noll/positiv, eventuella avverkningar och NMD2018-skogsmask. Grundytans produktmetadata och skanningarnas tidsrelevans måste också verifieras innan årlig tillväxt eller bakåträkning diskuteras.
