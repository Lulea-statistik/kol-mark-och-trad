# Modellval för rekonstruktion 2003–2010: indatakrav och beslutsspärrar

**Status 2026-12-01: metod- och indatagranskning, inte färdig beräkningsmodell.**

## Kontrollerad litteratur

- Fahlvik, Elfving & Wikström (2014), *Evaluation of growth models used in the Swedish Forest Planning System Heureka*, Silva Fennica 48(2):1013. DOI https://doi.org/10.14214/sf.1013 . Utvärderar modeller för grundytetillväxt och volym mot upprepade provytor. Att modellen fungerar på provytenivå är inte validering av historiska 25 m-pixelvärden.
- Aldea m.fl. (2023), *Evaluation of growth models for mixed forests used in Swedish and Finnish decision support systems*, Forest Ecology and Management 529:120721. DOI https://doi.org/10.1016/j.foreco.2022.120721 . Beskriver Heurekas beståndsmodell för femårs grundytetillväxt med **över 20 indata** från bestånd, klimat, ståndort, gallring och trädslagssammansättning. Endast jämförelser med relevanta skogstyper och korrekt indatasetupplägg är försvarbara.
- SLU Heureka https://www.slu.se/en/about-slu/organisation/departments/forest-resource-management/miljoanalys/sha/heurekasystemet/ . Flera delmodeller; det räcker inte att hänvisa till 'Heureka' utan att specificera modell/version och parametrar.
- Användarens PDF https://research.slu.se/ws/portalfiles/portal/19293962/fulltext.pdf : **inte tillgänglig för innehållsverifiering i denna etapp**. Ingen metod tillskrivs denna innan korrekt bibliografisk identitet och originaltext kontrollerats.

## Mätning, modeller och cellstorlek

Alla analyser i föregående PR #154 görs på samma 25 m grid i EPSG:3006 efter verifierad källa. Råa HGV/DGV/VOL är **modellerade beståndsbeskrivningar**, inte observerade individträdsvariabler. Därför kan man exempelvis **inte** beräkna grundyta som pi*(medeldiameter/2)^2 utan ett känt stamantal och korrekt definition av medeldiameter. Medelvärdet av trädens kvadrerade diametrar skiljer sig från kvadraten på medeldiametern.

## Faktisk tillgång kontra modellkrav

| Variabel | Befintligt eller granskat i repo | Status för historisk tillväxt |
| --- | --- | --- |
| Medelhöjd och medeldiameter | SLU 2015 + SGD2; parade i PR #154 | Finns som modellerade raster; källa/skalning och tidsanknytning måste verifieras |
| Totalvolym | SLU 2015 VolTot + SGD2 VOL, jämförda i PR #154 | Finns som modellvärden; ingen automatisk uppmätt årsökning |
| Tall/gran/löv-volym | SLU 2015 TallVol/GranVol/LovVol, kartlagda i PR #152 | Trädslagsproxy för 2015; inte fullständig historisk art- och dimensionsfördelning |
| Markklass | NMD2018, original 10 m => andelar på 25 m | År 2018; får inte etiketteras som markklass 2003/2010 |
| Registrerade avverkningar | SKS Avvdatum 2003–2018, årsgrid | Datum/händelseproxy, saknar gallringsintensitet och säker förevolym |
| Ålder | Produkter med namn 2025, PR #153 | INTE känd ålder 2015, 2010 eller 2003; kräver validerad tidskoppling |
| Bonitet/SI | SIS tall/gran har inventerats i PR #152 | Måste verifieras i dokumenterad skala, trädslag och geografiskt läge |
| Grundyta (m²/ha) | Ej visad som oberoende daterad källa i PR #152–154 | SAKNAS för de tillväxtmodeller som kräver grundyta |
| Stamantal per ha och diameterfördelning | Ej verifierade historiska raster | SAKNAS för individträdsfunktioner |
| Vegetationstyp, klimat, gallringshistorik | Ingen komplett historiskt verifierad uppsättning | SAKNAS eller OFULLSTÄNDIG för full Heureka-grundytetillväxt |
| Oberoende fältdata | Ingen daterad 25 m-cellsanningsdata dokumenterad | Krävs för kontroll av punktnivå; Riksskogstaxering kan stödja aggregat |

## Kandidatprövning

### Kandidat A: Full Heureka-/Elfving–Nyström-baserad grundytetillväxt

- Utfallsvariabel: grundytetillväxt per bestånd över specificerad period, inte direkt ton TS/ha.
- Kräver exakt implementeringsversion och kompletta obligatoriska indata inklusive tidsriktig grundyta, beståndsålder, trädslagsandelar, ståndort och gallringsbeskrivning.
- **Beslut: BLOCKERAD för 2003/2010 på 25 m-grid** tills föregående data finns. Att fylla luckor med 2015/2025-värden innebär obevisad bakåtskrivning.

### Kandidat B: Bonitets- och åldersvillkorad volymutveckling för bestånd utan registrerad avverkning

- Välj publicerade, art-/regionspecifika produktionsfunktioner först när deras ekvationer, källparametrar och ålderskrav verifierats.
- Kräver daterad ålder, kalibrerat SI, art-/volymdefinition, dokumenterad behandlingshistorik, felmått och oberoende hållpunkter.
- **Beslut: VILLKORAD**, först en retrospektiv testanalys på lämpliga bestånd (inte kommunskattning). Det finns ännu ingen bekräftad funktion eller numerisk tillväxtparameter att köra.

### Kandidat C: Händelsebaserad rekonstruktion av avverkade bestånd

- Särredovisa avverkningsår, återväxt och före-avverkningsbestånd. Ålder och volym efter avverkning är inte före-avverkningens ålder och volym.
- **Beslut: BLOCKERAD för punktvis historisk förevolym** utan föravverkningskälla eller empiriskt kalibrerat beståndsscenario. Märk oidentifierbara celler separat.

## Rekommenderad nästa datakontroll

1. Kontrollera exakt fysisk enhet, definition och dateringsperiod i SLU/SGD2-metadata, särskilt HGV, DGV, VOL.
2. Sök tidsdaterade historiska grundyta/stamantal/åldersuppgifter och granska proveniens; märk för varje variabel **verifierad**, **proxy**, **saknas**.
3. Verifiera SI tall/gran och 2015 års artuppdelade volymer på **samma 25 m EPSG:3006-grid**; skilj både NoData och mixad marktäckning.
4. Redovisa PR #154:s volym-, höjd- och diameterskillnader med spridning per trädbärande mark och avverkningshändelser; modellen mellan 2015 och SGD2 får inte användas som årlig tillväxt.
5. Först därefter välj **en specifik publicerad funktion** och testa med explicit antal tillåtna celler, matchningsgrad, rimlighetsgränser samt känslighet för art-/ålders-/SI-osäkerhet.

**Stoppregel:** Utan erforderliga ingångsvärden redovisas 'ej rekonstruerbar' – ingen tyst åldersimputation, universell biomassafaktor eller tillväxt från skillnaden mellan separata rasterprodukter. Ingen publicering av 2003/2010-förråd baserad på detta dokument.

## Biomassamål

Målet är ton torrsubstans/ha ovan stubbskär enligt projektets produktdefinition. Publicerade stam-/gren-/barrfunktioner måste matchas mot källa och komponenter; rotbiomassa exkluderas. Först efter en validerad historisk volym ska den konverteras via en styrkt artspecifik biomassaomräkning (inte universal faktor).
