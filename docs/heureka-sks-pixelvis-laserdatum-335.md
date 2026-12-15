# PR #335 – Verifiera Skogsstyrelsens faktiska 10-bandstjänst för skanningsdatum och lövstatus

## Ny källmöjlighet efter PR #334

PR #334 är mergad med godkänd källspärr för oberoende NFI-fältvalidering. Enligt Skogsstyrelsens **aktuella tekniska specifikation daterad 2026-05-07** finns det dock en möjlighet att avsevärt förbättra *tidsrelevansen* för rasterunderlaget innan Heureka-scenarierna fortsätter:

[Skogliga grunddata samt datum för laserskanning, teknisk specifikation (2026-05-07)](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf).

Den officiella ArcGIS 3.1-bildtjänsten:

\`https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/SkogligaGrunddata_3_1/ImageServer\`

har enligt dokumentationen **10 databand**, inklusive följande. Notera att det finns en skillnad mellan dokumentationens **bandnummer 1–10** och ArcGIS rasterfunktion \`Urval\` som använder **0-baserade BandIds**.

| Band nr, dokument | 0-baserat BandIds | Ursprunglig variabel | Dokumenterad enhet/kodning 2026 |
|---|---:|---|---|
| 3 | 2 | Grundyta | m²/ha |
| 4 | 3 | Grundytevägd medeldiameter | cm |
| 5 | 4 | Biomassa | ton TS/ha |
| **8** | **7** | **UnixDay** | Antal dagar sedan 1970-01-01: laserskanningsdatum |
| **9** | **8** | **LovAvLov** | **1 = med löv, 2 = utan löv enligt 2026 års produktbeskrivning** |
| 10 | 9 | NMDproduktivitet | 0 = övrig, 1 = produktiv, 2 = improduktiv |

**Produktversionsvarning:** Den äldre tekniska specifikationen från 2024-01-29 anger \`LovAvLov = 1 med löv, 0 utan löv\`. **2026 års version säger 1 och 2.** Därför får tidigare schemabeskrivning **inte** användas okritiskt på den nuvarande bildtjänsten. #335 läser **råkoder** och identifierar dem som sådana, utan att förväxla nya och gamla kategoridefinitioner.

**Andra versionsvarningen:** Skogsstyrelsen använder numera också **omdrev 3 (2025–)**. Ett standardanrop till bildtjänsten kan returnera det *senaste* omdrevet. Vi måste därför använda ArcGIS **\`mosaicRule={"where":"Omdrev=2"}\`** för att faktiskt undersöka **omdrev 2 (2018–2025)**, det vill säga det rasterunderlag som vår nuvarande SGD2-analys avser.

## Varför detta inte är samma sak som #326:s 100-procentiga datumtäckning

Den godkända riktiga PR #326-körningen verifierade att **1 286 044 låsta skogsceller** och de **932 539 kandidaterna** i faktisk **EPSG:3006/25m** ligger inom daterade **2,5 km-skanningsrutor** från Skogsstyrelsens metadataindex. Därav **2018 juli–september** för den låsta geografiska täckningen.

**Men #326 verifierade uttryckligen inte:**

1. att det nedladdade ursprungliga omdrev2-rastret för **grundyta G** avser *samma individuella rasterprodukt/produktversion* som den nuvarande ArcGIS-bildtjänsten;
2. att datumet i bildtjänstens **band 8** varierar med större precision än det tidigare **2,5 km-geografiska metadataindexet**; även om datumet går att läsa från varje bildpixel kan det fortfarande vara metadata som rasteriserats från samma skanningsruta;
3. att medellövstatus i originalraster och Laserskanningens lövstatus är densamma som i bildtjänstens aktuella **band 9**;
4. att data från G/SGD2, SLU2015 biomassa och de 2015–2018 NFI-provytorna är **oberoende samtidiga observationer**.

Därför får vi **inte** rapportera ett verifierat pixelvis observationsdatum eller förbättrad fysisk tillväxtprecision bara för att ett rasterband heter \`UnixDay\`.

## Faktisk blockerande realdatakörning den 15 december 2026

**[GitHub Actions #49545059554](https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/49545059554) misslyckades på `HTTP 401 Unauthorized` vid första anropet till den officiellt dokumenterade `SkogligaGrunddata_3_1/ImageServer?f=json`.** Originalkontrollerna mot PR #326 och bandindex 7/8 hade passerat.

Det betyder **inte** att `UnixDay` eller lövkoden saknas hos Skogsstyrelsen, och inte heller att bildtjänsten är otillgänglig för behöriga användare. Det betyder att **vår GitHub Actions-runner inte hade auktoriserad åtkomst till just denna tjänst**. Inga verkliga bandvärden från tjänsten har tagits emot. Ingen 25m-rasterjoin har gjorts och inga nya observationstider har fastställts.

Skogsstyrelsens [geodatasida](https://skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/) anger att användarkonto krävs för att kunna använda rasterdata i egna system. Deras [REST-dokumentation](https://skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/rest/) anger detta som en separat tjänstfamilj från Skogsstyrelsens annat **OAuth2-baserade statistik-API**. Vi får därför **inte** anta att den andra API-produktens OAuth2-uppgifter är rätt autentiseringssätt för ArcGIS ImageServer, och vi får inte lägga in kontouppgifter i öppna script eller Actions-loggar.

### CI-rättning: åtkomstdiagnos är inte datumverifiering

Arbetsflödet skiljer nu strikt på **två olika utfall**. Vid **verkligt mottagna och validerade originalbandvärden** kan analysen få status `REAL_SKOGSSTYRELSEN_...` och endast då sparas en källa-verifierad resultatfil och tillåts publiceringssteget efter merge. Vid **enbart HTTP 401/403** skrivs istället `SKS_ARCGIS_IMAGESERVER_ACCESS_BLOCKED_HTTP_401_OR_403_335_NOT_SOURCE_VERIFICATION` i en **separat diagnostisk artefakt**.

I det blockerade fallet kräver CI uttryckligen `authenticated_image_service_access_confirmed=false`, `real_unixday_values_verified=false`, `real_leaf_state_values_verified=false`, **tomma datum- och lövkodslistor**, och `publish_as_original_source_results_allowed=false`. Ett godkänt CI-jobb betyder då endast att **behörighetshindret hanteras korrekt utan fabricerade data**, inte att den vetenskapliga analysen är genomförd. Käll- och datumgrinden förblir **BLOCKERAD**, PR är fortsatt **draft** och eventuellt huvudgrens-arkivsteg körs **endast** efter riktig, behörig verifikation.

**Andra fel**, exempelvis ändrad datakälla, ogiltig EPSG-kod, oförenlig originalkohort, HTTP 404 eller trasig schema-/datumtolkning, ska fortfarande **ge misslyckad CI** i stället för att döljas som åtkomsthinder.

**Nästa faktiska beroende:** Skicka en fråga via Skogsstyrelsens officiella [REST-support / kontaktformulär](https://skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/rest/) eller geodatakontakten `kartor@skogsstyrelsen.se` (publicerad på [Skogsstyrelsens FTPS- och geodatasida](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/)):

> Vi använder originala Skogliga grunddata för Luleå i EPSG:3006 och behöver läsa `Omdrev=2`, band 8 (`UnixDay`) och band 9 (`LovAvLov`) från `SkogligaGrunddata_3_1/ImageServer` enligt den tekniska specifikationen daterad 2026-05-07. Vår autentiseringsfria GitHub Actions-körning får HTTP 401 redan vid tjänstmetadata. Vilket **officiellt och auktoriserat åtkomstsätt** ska användas till ArcGIS REST/ImageServer för automatiserade analyser, vilka rättigheter krävs och kan tjänsten användas för en begränsad kontroll av vår Luleå-studiegeografi? Vi vill även verifiera om `UnixDay` är **rasteriserat 2,5 km-metadatadatum** eller innehåller annan faktisk detaljnivå, samt vilken kodning av `LovAvLov` (1/2 eller 0/1) som gäller för aktuell källa och om den är samma produktversion som de nedladdningsbara originala omdrev2-rastret för grundyta.

Detta är en **förberedd text**, inte ett skickat meddelande. Ingen registrerad behörighet eller svar har verifierats. **PR #335 ska förbli utkast och källkörningen får fortsätta misslyckas avsiktligt tills verkligt behörig åtkomst eller en officiellt belagd alternativ dataleverans finns.** Vi lägger inte in påhittade `UnixDay`-värden som ersättning.

## Steg 1 i denna PR: mät den verkliga källtillgängligheten

\`scripts/audit_sks_imagery_scan_unixday_335.py\` gör följande mot **Skogsstyrelsens egen levande ArcGIS-tjänst**:

1. Läser verklig bildtjänstmetadata och kräver **10 band i EPSG:3006**. Stoppar vid ändrat eller otillgängligt källschema.
2. Gör en riktig \`query\` mot rasterkatalogen och kräver att **\`Omdrev=2\`** har objektposter. Dessa \`OBJECTID\` kan bytas av serverns uppdateringar och hårdkodas **inte**.
3. Gör ett begränsat antal **offentligt bestämda kontrollanrop** inom samma **17 20 km-block** som original PR #326 verifierade. Provytepositioner från Riksskogstaxeringen används **inte**. Kontrollpunkterna är fasta punkter inne i dessa redan offentligt aggregerade block och får **inte** kallas matchade 25m-Heureka-kandidatceller.
4. Frågar samma punkt efter **band 8/UnixDay**, konverterar giltiga heltal till kalenderdatum och efter **band 9/LovAvLov**, sparar bara kodade sammanställningar och års-/datumfördelning. En **tvingande \`mosaicRule\` för omdrev2** används även när omdrev3 är nyare.
5. Sparar endast en **liten aggregerad källkontrollfil** och alla öppna begränsningar; inga fulla myndighetsraster, provyterader, GPS-koordinater eller konfidentiell information publiceras.

Analysen måste **misslyckas** om inte minst två giltiga datum och minst en kategorikod för lövstatus hämtats ur den verkliga tjänsten. Det finns ingen automatisk ersättning med 2018-07/09 från #326 om bildtjänsten inte fungerar.

## Steg 2 (endast om steg 1 är godkänt)

En senare separat etapp kan pröva att faktiskt ta ut **hela** band 8 och 9 från *rätt omdrev* på en kontrollerad geografi, kontrollera **källrastergridets koordinatsystem, upplösning, NoData, bandidentitet och datatäckning**, och därefter göra fullständig rasterreprojicering/omsampling till exakt samma låsta **EPSG:3006/25m-grid** som kandidatmasken.

Det kan då vara relevant att jämföra **samma-cell-unixdatum mot indexdatumen** och även testa om dateringen är annorlunda än 2,5 km-rutor. Först när **de 932 539 exakta kandidatcellerna** har kunnat reproduceras och datumen verkligen går att knyta till *samma* källversion som de nedladdade G/SGD2-värdena kan vi tala om förbättrad tidskvalitet.

**Denna PR gör bara begränsad service- och bandinventering, inte den fullständiga same-cell-analysen.** Den ska alltså inte påstå några nya dateringsandelar för den låsta skogen innan ett nytt originalrastertest faktiskt lyckas.

## Begränsningar för Heureka och fysisk tillväxt

Även ett verifierat 10-band-raster skulle **inte** lösa vår största vetenskapliga kvarstående fråga: NFI-provytornas **oberoende från modellens träningsdata**, den äldre Garmin-GPS-positionens verkliga precision samt **tidsrelevant grundytevägd MeanAge och artvis grundyteandel för faktiska bestånd**.

- De godkända PR #332–334 har endast **21** respektive **11** nominella fältmatchningar kring 2015/2018 med samtliga fält och **ej toppkodad ålder**.
- NFI-provytor är 7m-cirklar, inte 25m-bildpixlar och inte automatiskt skogsbestånd.
- Omdrev 2:s skanningstidspunkt är **inte automatisk observationstidpunkt för SLU2015:s modellerade 12,5m-biomassaprodukt**.
- Vi får inte göra om **grundyteandel** till **volymandel**, eller ta flera sensordatum som bevis för årsvis biomassaförändring.
- **Ingen fysisk årlig tillväxt skattas, ingen V4 införs och V2/V3 är oförändrade.**

## Reproducerbara filer

- \`scripts/audit_sks_imagery_scan_unixday_335.py\` – källsäkrad dynamisk ArcGIS-query, omdrev2, UnixDay/lövkod;
- \`.github/workflows/audit-sks-real-unixday-335.yml\` – obligatorisk faktisk originaldatakörning, syntax, CRS och källstoppregler;
- \`scripts/publish_sks_unixday_probe_335.sh\` – arkiverar endast liten verifierad JSON efter merge, robust vid samtidiga huvudgren-pushar;
- \`docs/data/heureka_sks_unixday_leaf_source_probe_335.json\` – skapas **först efter att fullständig live-källkontroll har godkänts**.

**Beslutsgrind:** Skapa inte nästa regression, rått dataklipp eller modellversion baserat på ett ej verifierat bildtjänstband. Kontrollera först att UnixDay och LovAvLov faktiskt fungerar i den aktuella originaltjänsten, att omdrev 2 väljs korrekt och att källversionerna är jämförbara.
