# PR #160 – Granska Norrbottens SIS-ZIP på distans utan massnedladdning

## Senast verifierade fakta

- PR #159, realdatakörning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46637562018 , identifierade exakt båda länsfilerna `sks_SISTall25.zip` och `sks_SISGran25.zip` ur officiella Atom-flöden.
- HTTP HEAD besvarades för båda, men ZIP-innehåll, GeoTIFF-headers och dataenheter verifierades inte.
- Skogsstyrelsens Atom-visare anger EPSG:3006 för källpaketen men CRS och tillämpningsområde måste fortfarande verifieras i filerna.
- Båda Atom-visarna redovisar text om registrering och avtal för återdistribution/kommersiell användning. Innan återpublicering av raster eller utdrag bör gällande datavillkor kontrolleras för just datamängden. Inget raster återpubliceras här.

## Vad körningen gör

`scripts/audit_sis_norrbotten_zip_structure.py` hämtar ZIP-kataloginformation med verifierade byte-range-anrop och läser ZIP-katalogen via Pythons ZipFile. Per län och trädslag rapporteras:
- Om exakt en officiell ZIP-länk hittas.
- HTTP Content-Length och om servern faktiskt uppfyller `206 Partial Content` för begärda byte-intervall.
- Antal filposter, eventuella GeoTIFF/IMG/ASC-kandidater och deras filnamn, packad och uppackad storlek.
- Sammanlagt antal hämtade byte, högst 12 MB per arkiv.

Om servern inte stöder byte-range markeras `ZIP_RANGE_OR_METADATA_FAILURE` och inga dataresultat hittas på. **Arbetsflödet skiljer kodframgång från framgångsrik källverifiering.**

## Vad körningen inte gör

Ingen komplett ZIP laddas ned. Ingen GeoTIFF-raster öppnas. Inga pixelvärden, lagerskalor, NoData, ursprungs-CRS, tidsstämplar eller fysiska SI-enheter fastställs. Inga åldrar, tillväxttal eller historiska biomassavärden beräknas.

## Nästa verifieringssteg

Om arkiven är byte-range-läsbara: kontrollera en enskild GeoTIFF-header utan att ladda ned hela länet; identifiera datavärde, SI-definition och källdatum i officiell produktbeskrivning. Därefter samordna endast verifierade raster i 25 m EPSG:3006 med 2015 års trädslagsvolym och den registrerade avverkningshistoriken. SI får inte omtolkas till observerad årsvis tillväxt, och en årsmärkt produkt får inte automatiskt flyttas bakåt till 2010/2003.
