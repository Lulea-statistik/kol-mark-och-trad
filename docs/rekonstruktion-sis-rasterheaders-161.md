# PR #161 – Verifiera riktiga GeoTIFF-headers i SIS Norrbotten

**2026-12-01 – ännu ingen historisk biomassa- eller tillväxtmodell.**

## Underlag från PR #160

Realdatakörningen https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46638084000 verifierade ZIP-katalogerna i båda officiella Norrbottensarkiven:
- `sks_SISTall25.zip`: 1 katalogpost, 1 rasterkandidat.
- `sks_SISGran25.zip`: 1 katalogpost, 1 rasterkandidat.
- Endast 105 byte överfördes vid kataloginspektionen för respektive ZIP. **Detta är inte rasterfilernas storlek** och inga rasterpixlar lästes.

## Ny verklig metadatarevision

`scripts/audit_sis_norrbotten_raster_headers.py`:

1. Läser om Skogsstyrelsens Atom-flöden och tar fram den exakta URL:en till vartdera länsarkivet.
2. Verifierar att arkivet innehåller exakt ett GeoTIFF-raster och förkastar osäkra interna sökvägar.
3. Öppnar GeoTIFF-filen **direkt via GDAL /vsizip//vsicurl** och läser bara metadata: WKT/EPSG, cellstorlek, rasterstorlek, bandantal, NoData, skala, offset och bandbeskrivningar.
4. Redovisar öppningsfel som `GIS_HEADER_ACCESS_OR_VALIDATION_FAILURE` i stället för att tolka en lyckad katalogkontroll som en giltig rasterheader.

Om servern inte stöder de byteintervall GDAL behöver kan rastergranskningen misslyckas utan att själva datakällan är felaktig. Inga fullständiga arkiv laddas ned som reservlösning i denna PR.

## Fysiska enheter, observationstid och användning

En verifierad EPSG:3006-GeoTIFF är **inte automatiskt historiskt relevant**. För att använda SIS som indatavariabel i en tillväxtmodell måste vi separat kontrollera:

- Ståndortsindexets **referensträdslag, höjd-/åldersdefinition och enhet** i officiell produktdokumentation.
- Produktens **modellgeneration/underlagsdatum** och huruvida den kan användas för stationära ståndortsförhållanden vid 2003/2010.
- Om en tillämpad tillväxtmodell kräver SI för exempelvis H100, och i så fall att den faktiska produktdefinitionen matchar.
- Om nedladdningsvillkoren tillåter beräkning, intern användning och eventuell vidarepublicering av avledda cellvärden.

**Ingen SI-variabel används som observerad årlig tillväxt.** Ingen 2025-ålder bakåtdateras, och 2010 års äldre biomassa betraktas inte som facit.

## Fortsättning efter lyckad headerverifiering

Om båda GIS-headers fungerar fortsätter vi med ett strikt begränsat testuttag kring Luleå för att undersöka SI-värdenas faktiska fördelning, marktäckning och NoData innan eventuell harmonisering till ett gemensamt 25 m EPSG:3006-grid. Om något av lagren inte kan öppnas måste vi först pröva annan officiell åtkomstväg.

Särskilt grundyta för omdrev 1/2 är fortfarande inte verifierad på pixelnivå. Den behöver en egen källkontroll och dateringsanalys.
