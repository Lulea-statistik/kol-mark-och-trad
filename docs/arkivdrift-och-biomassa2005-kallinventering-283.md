# #283 – Driftskontroll av strukturarkiv och källinventering 2005

## Syfte
Säkerställ att GitHub Release från #282 faktiskt återanvänds av samma loader som
de historiska arbetsflödena #276 och #277. Inventera samtidigt officiella SLU:s
2005-katalog utan att förväxla filnamn eller virkesvolym med verklig biomassa.

## Kontroller
- Stoppa om release-taggen saknas. Ingen källfallback är tillåten i denna
  driftskontroll; ett missat arkiv får inte döljas av originalhämtning.
- Hämta alla fyra GeoTIFF genom produktionsloadern, kontrollera metadata, manifest
  och SHA-256 via befintlig verifierare.
- Verifiera att båda ursprungliga historiska workflows använder samma loader.
- Läs kataloglistningar från SLU:s officiella 2005-träd med begränsad nätverkstrafik.
  Rapportera kandidatnamn, HTTP-fel och otillgängliga index som JSON i Actions-artifact.
  Ingen biomassakandidat godkänns automatiskt.

## Tolkning
**Godkänt arkivtest** visar att samma källfiler kan användas reproducerbart;
det verifierar inte biomassamodellens biologiska giltighet.
**Kandidat på SLU:s server** visar endast en möjlig sökväg. Verifiering kräver
själva originalrastret, observationstid/produktår, käll-CRS och rastergrid,
NoData, biomassadefinition inklusive ovan/under mark, enheter och proveniens.
Saknas filen kvarstår källbrist. Vi använder aldrig volymkonvertering eller
biomassa 2010 som falsk officiell 2005-källa.

## Fortsättning
Efter grön audit och granskad JSON: om genuint biomassaoriginal lokaliseras,
arkivera ett eget käll-CRS Luleåklipp med ny Release, SHA-256 och manifest.
Därefter jämförs direkta 2005/2010-skattningar endast på en dokumenterad
gemensam skogspopulation och i rumsliga 20 km-block. Håll produkt- och
observationsår isär; redovisa täckning samt metodbrott innan modellval.
