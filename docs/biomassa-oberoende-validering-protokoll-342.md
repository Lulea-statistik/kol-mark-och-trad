# Oberoende biomassavalidering: prövningsprotokoll efter #341

**Status 2026-12-16: UNDERLAG SAKNAS FÖR OBEROENDE FÄLTVALIDERING.** Detta är ett arbets- och beslutsprotokoll, inte en ny rasteranalys, skattning av biologisk tillväxt eller uppdaterad A0–A2-ranking. Relaterat ärende: [#340](https://github.com/Lulea-statistik/kol-mark-och-trad/issues/340).

## Befintlig evidens som inte ska räknas en gång till

- [#341](data/biomass_source_robustness_341.json): 1 286 044 låsta skogsceller, 81 711 utan 2010-modellreferens; 2015 och SGD2 skiljer +8,73 % på samma celler. **Ingen produkt är oberoende facit**.
- [#334](data/heureka_nfi_independent_validation_gate_334.json): 241 ursprungliga offentliga NFI-rader, EPSG:3006. För 2015-fönstret 2013–2017 finns 29 nominellt kompletta referenscentra på särskild arbetsmask (21 utan toppkodad ålder); för 2018-fönstret 2016–2020 finns 15 (11 utan toppkodad ålder). Dessa är **inte certifierat oberoende valideringsprov**, representativ kommunskattning eller färdig biomassa-facit. Det striktaste fullcirkel- och årsvisa urvalet redovisas inte om celltalet underskrider 10.
- [#308](biomassa-komponenter-2015-sgd2-308.md): barr/löv och exakt 3m-nollregel är inte harmoniserade för de använda originalfilerna.
- [#231](data/biomass_original_sgd2_lineage_231.json): 2,5 km skanningstidindex är inte ett bevis för exakt pixelvis observationstid.

## Beslutsgrindar i nödvändig ordning

| Grind | Krav på observerbart underlag | Status vid upprättande | Följd om olöst |
|---|---|---|---|
| G1. Modelloberoende | Skriftligt intyg från respektive produktägare om vilka NFI-provytor/år som ingått i träning, kalibrering eller modellval; helst sekretessbevarande holdout-flagga för referensurvalet | EJ VERIFIERAT | Redovisa endast modell-till-modell-diagnostik; ingen oberoende MAE/RMSE |
| G2. Komponentekvivalens | Variabeldefinition för exakt `BIOMASS_XX_P_10.tif`, `Biomass_leaf.tif` och `SGD2_BIO.tif`: stam, bark, toppar, grenar, barr, löv, stubbe, rot, trädslag, 3m-regel och biomassaekvationer | DELVIS VERIFIERAT | Ingen multiplikativ komponentkorrigering |
| G3. Observationstid | Inventeringsdatum, bild-/laserdatum och produktgeneration/version per produkt och helst provyta eller analysruta | EJ FULLT VERIFIERAT | Ingen tillväxttolkning av differens 2015–2018 |
| G4. Läges- och rumsligt stöd | Historisk GNSS-osäkerhet 2013–2020, teoretiska/observerade koordinaters innebörd, 7m-provytans täckning mot 25m-raster och känslighet vid förskjutning | EJ VERIFIERAT | Ingen pixelvis fältfelkalibrering |
| G5. Urval och mätvariabel | Oberoende referens med definierad biomassabaserad mätning/ekvation, uppgifter om designvikter, skydd mot träningsläckage och tillräcklig storlek per stratum | EJ VERIFIERAT | Ingen kommunrepresentativ bias, RMSE eller osäkerhetsvikt |

**G1 och G2 är absoluta stoppspärrar** för en påstådd oberoende fysisk biomassavalidering. Övriga spärrar måste också vara uppfyllda för den nivå av slutsats som publiceras. Marklund-/Heureka-beräknad biomassa från samma NFI-variabler är en *härledd referens*, inte en direkt uppvägd biomassamätning; fel i dess ekvation måste hållas separat från kartans fel.

## Producentfrågor att skicka till SLU och Skogsstyrelsen

### SLU: Skogskarta 2010 och 2015 samt Riksskogstaxeringen

1. Ingick de temporära offentliga NFI-provytorna från inventeringsåren 2007–2025, eller deras relaterade trakt-/beståndsposter, i träning eller modellurval för Skogskarta 2010/2015? Kan en säker, aggregerad holdout-indikator eller verifierat oberoende referensurval tillhandahållas?
2. Kan de **exakta rasterfilerna** `BIOMASS_XX_P_10.tif` respektive `Biomass_leaf.tif` få fullständiga komponent-, år- och biomassafunktionsdefinitioner inklusive barr/löv och noll-/höjdregler?
3. Är offentliga koordinater teoretiska eller observerade provytecentrum? Vilken dokumenterad historisk GPS-lägesosäkerhet gäller temporära provytor inventerade 2013–2020, och finns skyddad lägesverifierad extraktion?
4. Vilka bilddatum och NFI-referensår användes inom Luleå för respektive produkt? Kan man skilja 2010-/2015-modellgenerationsskillnader från biologisk förändring?
5. Finns oberoende, daterade biomassareferenser med både provytans stöd och dokumenterad modelloberoende status, även om endast gruppaggregat kan lämnas?

### Skogsstyrelsen: Skogliga grunddata omdrev 2

1. Ange komponenter och biomassafunktioner för just originalfilen `SGD2_BIO.tif`; ingår barr och löv, och hur tillämpas 3m-regeln?
2. Bekräfta faktisk produktionsversion, referensprovytor, tränings- och valideringsurval samt hur oberoendet har kontrollerats.
3. Kan skanningsdatum knytas till exakt ursprunglig BIO-rastercell eller produktionsenhet? Specificera upplösning, giltighet och versionsskillnad från nuvarande ImageServer (som tidigare svarat HTTP 401).
4. Finns källpublicerad områdes-/skogstypsuppdelad validering i Norrbotten/Luleå och skattad bias/RMSE för den **exakta** produkten, samma biomassakomponent och tidsperiod?

## Plan om producentunderlag anländer

1. **Diarieför varje svar:** svarande organisation, datum, dokument/URL, exakt produktversion, källa, verifierad/okänd/avvikande per G1–G5. Spara inte provyte-ID eller precisa NFI-koordinater i publik JSON.
2. **Lås jämförelsepopulationen innan beräkning:** samma 1 286 044 25m-celler eller explicit dokumenterad separat valideringspopulation; uppge hur många som faller bort i varje krav och år/skogsklass. Ingen överföring av pilotens representativitet till hela kommunen.
3. **Kontrollera samtliga original-CRS och rastergrid:** 2010 EPSG:3021 25m, 2015 EPSG:3006 12,5m och SGD2 EPSG:3006 10m. Full rasterreprojicering till analysens EPSG:3006 25m före gemensam mask/join; aldrig bara transformerade bounds. Reproducera källfil-SHA256 och resampling.
4. **Stratifiera utan falskt facit:** trädslag tall/gran/löv, åldersklass, höjd/biomassaklass, 20km-block, avverkningsstatus, datatäckning och om möjligt observationsår. Jämför samma celler, rapportera antal, medel, median, p10/p90 och produktdifferens. Separera skillnad mellan produktmodeller från fältbaserad avvikelse.
5. **Om och endast om G1–G5 styrks:** gör känslighetsanalys för provytans stöd, GNSS-förskjutning, inventerings-/skanningsår och biomassaekvation; skatta fältavvikelse för varje källa separat, med redovisad design och beroendestruktur. Robusthetspröva resultatet på 20km-block och strata. Varna vid små grupper; publicera inga lokaliserbara fältposter.
6. **Modellbeslut först därefter:** pröva om A0/A1/A2:s ordning faktiskt håller mot oberoende biomassareferenser för matchade år och komponenter. Skilj produktosäkerhet, ankare, historisk rekonstruktion och fältekvationernas fel. V4 får inte införas på enbart 2010-MAE eller 2015/SGD2-nivåskillnad.

## Fortsättningsbeslut utan nya producentbesked

- **Tillåtet nu:** fördjupad produktmotprodukt-beskrivning på redan verifierade gemensamma celler, under tydlig rubrik *källskillnad, inte biologisk tillväxt*, förutsatt att rådata verkligen finns tillgängliga och samma CRS/grid används.
- **Inte tillåtet nu:** påstå lokalt fältvaliderad RMSE, bias, 95%-intervall, osäkerhetsvikt, kalibreringsfaktor eller 'mest korrekt' A0/A1/A2; interpolera bort 2010-NoData; tolka +8,73 % som verifierad tillväxt.
- **Beslut:** A0 referens, A1/A2 prövade alternativ, befintliga V2/V3 oförändrade, ingen V4. Ärende #340 hålls öppet tills de nödvändiga evidensgrindarna kan prövas med nytt underlag.

Detta dokument är avsett att kunna granskas och revideras när skriftlig källevidens anländer. Frågor i listan är **inte skickade** och innebär inga mottagna producentbesked.

## Kompletterande källinventering 2026-12-18

Se [källinventering #364](biomassa-oberoende-kallinventering-364.md) för kommunala originalinventeringar, historisk ÖSI och andra möjliga fältunderlag samt anskaffningsspecifikation. Inventeringen ändrar inte G1–G5 eller modellbeslutet; inga nya lokala fältdata har verifierats.
