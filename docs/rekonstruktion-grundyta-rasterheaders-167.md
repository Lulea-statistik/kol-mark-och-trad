# PR #167 – Läs riktiga GeoTIFF-headers i Norrbottens grundytearkiv

**Status: verktyg och QA-flöde publicerat i PR, resultat kräver faktisk godkänd Actions-körning.**

## Underlag

PR #166:s reella Actions-körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46646779094 identifierade två officiella och HEAD-åtkomliga länsfiler:
- `sks_Grundyta_omdrev1_25.zip`
- `sks_Grundyta_omdrev2_25.zip`

Det är **inte** ännu bevis för innehåll eller tidsmässig relevans.

## Vad revideringen gör

`scripts/audit_basal_area_norrbotten_raster_headers.py`:
1. Läser om Skogsstyrelsens officiella Atom-flöden och matchar exakt källfil för omdrev 1 respektive 2.
2. Inspekterar verklig ZIP-katalog med HTTP Range utan att ladda ned hela länsarkiven.
3. Identifierar upp till tolv GeoTIFF-filer per arkiv och rapporterar filnamn och antal.
4. Öppnar varje GeoTIFF via GDAL `/vsizip//vsicurl/`; läser bara rasterheaders (EPSG/WKT, faktisk cellstorlek, antal band, datatyp, NoData, skala, offset, enhetsfält, georefererade bounds och taggar).
5. Underkänner realdatakörningen om ett arkiv inte kan öppnas eller något raster saknar verifierbar EPSG:3006-header. Alla källfel skrivs till separat QA-JSON.

Koden läser **inte pixelvärden**, grundytans fysiska enhet eller skanningsdatum. Ett raster som rapporterar enhetsfältet `m²/ha` är fortfarande något annat än en officiellt verifierad produktbeskrivning.

## Vetenskapliga begränsningar

- Grundyta avser ofta stående bestånds tvärsnittsarea per ha, men verklig enhet och eventuell faktor i de här Norrbottensfilerna måste granskas separat.
- Omdrev 1 respektive 2 ger skilda skanningstillfällen; tidpunkt och metod kan variera inom länet. Produktår får aldrig förväxlas med faktiskt skanningsdatum per cell.
- Ingen beståndsförändring eller tillväxt beräknas genom en direkt skillnad mellan två grundyteraster innan tids- och metodfel analyserats.
- 2015 års trädslagsvolym och SIS-data ska först prövas på exakt gemensamma EPSG:3006 25-metersceller, med korrekt kontroll av rastervärdenas enheter och NoData.
- Enbart grundyta + SIS + volym räcker inte nödvändigtvis för en vald publicerad tillväxtfunktion: tidsrelevant beståndsålder, gallring, trädslag och eventuellt stamantal behövs också.
- Ingen historisk biomassa 2003/2010 och ingen direkt modellering utförs i denna PR.

## Fortsättning

När båda rasterheaders verifierats ska nästa test läsa ett **begränsat antal verkliga grundyteceller** inom Luleå, gärna för omdrev 1 och 2 på samma grid, och redovisa täckning/NoData. Behåll m²/ha som preliminär enhet tills arkivens faktiska databegrepp och produktspecifikation verifierats.
