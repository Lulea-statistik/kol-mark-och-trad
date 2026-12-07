# PR #229 – Återställ fullständig kvalitetsgranskning efter PR #228

## Verifierade fakta
- PR #228 mergades, men `quick`-jobbet i GitHub Actions #47775818255 var **failure**, eftersom det importerade nya skriptet kräver `fiona` utan att detta installerades i snabbtestet.
- Samma körnings `real`-jobb var **success** och publicerade en aggregatrapport till PR-grenen, men **inte till main före merge**. PR #229 checkar därför in den verkliga, tidigare publicerade rapporten så att även main återger utfallet.
- Resultatet är **23 testade punkter med entydigt registrerat Avvdatum och 23 fel** från ImageServer, således **0 verifierade UnixDay-svar**. Uppdelning: 2016 8/8 fel, 2017 8/8, 2018 7/7.
- **Ingen observationsdag** för motsvarande SLU SGD2_BIO-raster kan fastställas från dessa fel; biologisk restbiomassa, avverkad mängd och eventuell tillväxt är inte beräknade.

## Åtgärder
1. Installera `fiona` även i `quick`-jobbet.
2. Förbättra felklassning från realtidsförfrågningarna med enbart aggregerade signaturer (403, 404, 429, 5xx, timeout, saknat värdefält, ogiltigt år med flera). Ingen koordinat, identifierande avverkningspolygon eller opålitligt komplett svar publiceras.
3. Bevara den **redan existerande** #228-rapporten med samtliga 23 fel i `main` genom att checka in den på denna PR-gren. Vid ny riktig realdatakörning ersätts rapporten av nytt källutfall och kontrolleras åter.
4. Både `quick` och `real` krävs för ett tillförlitligt grönt CI-resultat.

## Tolkning och nästa steg
Skogsstyrelsens tekniska beskrivning för tjänst 3.1 anger UnixDay som **band 8** (nollindex 7), och visar uttryckligt mosaicRule-urval av Omdrev=2. En tjänst som avvisar alla frågor säger inget om faktisk historisk skanningsdag, och även lyckade datumvärden skulle behöva bindas käll- och versionsmässigt till just originalprodukten `SGD2_BIO.tif` innan vi skattar restbiomassa.

**Ingen okänd observation ersätts med ett antaget datum. Inget värde för fysisk biomassa efter avverkning godkänns genom PR #229.**
