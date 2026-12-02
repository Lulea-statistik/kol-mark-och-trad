# PR #192 – Åtgärda publicering av källfil till trädslagsdiagrammen

## Verifierat problem

PR #191 är **mergad**. Själva PR-körningen https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46879655733 är **godkänd**, men filen `docs/data/biomass_species_weight_sensitivity_190.json` saknades på `main` vid kontroll 2026-12-02. Webbsidans två nya diagram i `docs/biomass-trend.html#species-weight-sensitivity` behöver just denna fil, och kan inte visa data så länge den saknas.

Att ett PR-test är godkänt bekräftar inte att en separat push-publicering på `main` har lyckats.

## Reparerad verifierings- och publiceringskedja

`scripts/publish_real_species_sensitivity_192.py` och `.github/workflows/publish-species-sensitivity-192.yml` utgör en **fristående, explicit publiceringsväg**. Den:

1. Hämtar **endast artefakten `real-same-cell-historical-species-sensitivity-190` från den redan godkända verkliga rasterkörningen #46876440500**. Dessa data kommer från verkliga originalprodukter och tillhör samma jämförelsepopulation i PR #190.
2. Kontrollerar källstatus, geografiska referenssystem (**2010 trädslag EPSG:3021, analys EPSG:3006, 25 m**), NMD-hantering, faktisk cellpopulation och avverkningsstratifiering. Den kontrollerar alla antagna scenarier och att båda ankarsåren har algebraiskt konsistenta årsvärden för 2003 och 2010.
3. Kräver att arkiverad äldre 2010-biomassa **inte** användes som facit, att inga v2-serier eller historiska korrigerade raster skapades och att 2010/2015 trädslag är **olika modellerade referensprodukter**, inte observerad fältmässig trädslagsförändring.
4. Skapar ett separat publicerbart JSON-aggregat med explicit **länk till den verifierade källkörningen** och flaggor som visar att populationen inte är identisk med v1.
5. För PR-förhandsgranskning tillgängliggörs JSON som Actions-artefakt men **ingen** automatisk push till `main` görs.
6. **Efter merge till `main`** publiceras endast `docs/data/biomass_species_weight_sensitivity_190.json` genom en botcommit med `[skip ci]`. Inga ursprungliga rasterfiler eller detaljerade avverkningsgeometrier läggs ut.

## Urvalets faktiska storlek

Den godkända PR #190-körningen omfattade **164 281** matchade celler, varav **163 101** utan registrerad avverkning 2011–2018. I denna grupp var medelgranandelen 2010/2015 i respektive modellprodukt **33,8125 % / 33,9670 %**. Dessa är **deskriptiva modellvärden från ett begränsat geografiskt urval**, inte en representativ total för Luleå.

Publiceringskontrollen kräver dessa redan verifierade cellantal exakt för att undvika att fel eller ny artefakt förväxlas med den godkända analysen. Ingen ny biomassa- eller tillväxtmodell skapas.

## Skillnad mellan visning och vetenskaplig slutsats

Efter att publiceringen lyckats ska användaren kunna öppna:
https://lulea-statistik.github.io/kol-mark-och-trad/docs/biomass-trend.html#species-weight-sensitivity

De två diagrammen ska då visa **hur byte av modellbaserad gran-/tallandel påverkar redan befintliga illustrativa tillväxtscenarier**, inte faktisk verifierad biomassatillväxt och inte v2 i versionshistoriken. Den algebraiska lutningen bygger fortfarande på antagna bonitets- och omräkningsfaktorer.

**Viktigt:** PR:n och dess tester får inte beskrivas som lyckad *publicering* innan en verifierad JSON-fil faktiskt finns på `main` och webbplatsen kan läsa den.
