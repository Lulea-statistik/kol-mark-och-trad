# PR #233 – SLU:s metoduppgifter: skillnader mellan Skogskarta 2010, 2015 och 2018

**Källtyp:** Direkt svar från Mats Nilsson vid SLU, återgivet av projektets användare 2026-12-07. Detta är **personlig primärkällkommunikation**, inte en länkad eller oberoende granskad publik produktbeskrivning. Återge innehållet sakligt och tillskriv det avsändaren. Publicera inte användarens fullständiga frågemejl/kontaktuppgifter här.

## 1. Vad SLU uttryckligen uppgav

Mats Nilsson besvarade frågan om dokumenterade metod- och indataskillnader som skulle kunna påverka äldre skog och grandominerade bestånd:

1. Samtliga **omtalade SLU Skogskarta-versioner** använder samma **klassningsmetod: k Nearest Neighbours (kNN)**.
2. Versionerna **till och med 2010** baseras endast på satellitbilder från **Landsat och SPOT**.
3. **2015** använder en kombination av **Sentinel-2** och **3D-data från Lantmäteriets ytmodeller**.
4. Från och med **2015** minskas rastercellstorleken från **25 m till 12,5 m**.
5. Den omtalade **SLU-versionen från 2018** innehåller **enbart trädslagsandelar**, och bygger på **samma underliggande data som SLU Skogskarta 2015**.
6. Det finns enligt svaret **ingen samlad beskrivning** av förändringarna; metoduppgifter återfinns i respektive versions produktbeskrivning.

**Vad svaret inte bekräftar:** Det innehåller inte en kvantifierad bias, ingen uppdelning av kNN:s antal grannar/träningsytor/referensinventeringar, ingen beskrivning av exakt komponentdefinition för de äldre biomassarastren, ingen faktagranskad uppgift om hur marktypen äldre grandominerad skog påverkas, och **ingen verifierad produktlinje mellan Skogsstyrelsens SGD2_BIO och SLU Skogskarta 2018:s trädslagsandelar**.

## 2. Separera produktfamiljerna – den viktigaste rättelsen

| Produkt och tidsetikett | Funktion i projektet | Slutsats från Mats svar | Käll-CRS och originalupplösning (verifierat i projektet) |
|---|---|---|---|
| **SLU Skogskarta 2010 – biomassa** | Äldre biomassareferens, inte facit | kNN; endast Landsat/SPOT som de fjärranalysindata Mats beskriver | EPSG:3021; 25 m |
| **SLU Skogskarta 2015 – biomassa/volym/trädslag** | 2015-ankare och referensprediktorer | kNN; Sentinel-2 + Lantmäteriets 3D-ytmodell; upplösning 12,5 m | EPSG:3006; 12,5 m |
| **SLU Skogskarta 2018 – trädslagsandelar** | Separat trädslagsprodukt, inte biomassamodell för 2018 | Endast trädslagsandelar; samma indata som SLU Skogskarta 2015 enligt Mats | **Källfilens rasterhuvud behöver verifieras om denna särskilda produkt läses** |
| **Skogsstyrelsen/SLU:s SGD2-biomassaprodukt, omdrev 2** | `SGD2_BIO.tif` som ett *annat* modellerat biomassaankare i projektet | **Inte beskriven eller metodbekräftad i Mats svar.** kNN-uppgiften får inte automatiskt appliceras här. | EPSG:3006; 10 m; enbandsraster från #231 |

**VIKTIGT:** En referens till "2018 års produkt" kan syfta på två olika saker. Mats menar här **SLU Skogskarta 2018 (enbart trädslagsandelar)**. Projektets tidigare jämförelse "2015 mot 2018 års biomassa" gäller i stället **SLU Skogskarta 2015 mot `SGD2_BIO.tif` för omdrev 2**. Att blanda ihop dessa skulle ge ett fundamentalt fel om vilken modell, indata och observationstid som analyseras.

## 3. Hur detta påverkar tolkningen av biomassa 2010–2015–SGD2

### Fakta från källan
Metodfamiljen **kNN** är enligt Mats densamma mellan de omtalade **SLU Skogskarta-generationerna**, men **fjärranalysindata och originalcellstorlek är annorlunda** från 2015.

### Analytisk slutsats – hypotes, inte känt biasutfall
Samma kNN-algoritm **garanterar inte** att skattningarna är direkt jämförbara över tiden. Sentinel-2/3D-inmatningen och ändrad spatial upplösning kan ge en **produktgenerationsskillnad** även om skogen inte förändras. Detta kan i princip ha olika betydelse för tät/sluten äldre skog, grandominerade bestånd, höjd-/volymfördelning och blandbestånd. Men **varken riktning, storlek eller vilka ålders-/trädslagsgrupper som faktiskt påverkas mest är verifierat av Mats svar**.

**Motargument som måste prövas:** 3D-indata kan förbättra skattningen, i synnerhet av strukturella variabler, snarare än att bara ge ett artificiellt trendbrott. Att observera en stor 2010–2015-skillnad räcker därför inte för att bestämma vad som är fel: skoglig tillväxt, avverkning, ändrad produktmodell, datatäckning och urvalsbias kan samverka.

**Skogsstyrelsens SGD2** har en **annan modell- och källproveniens** och måste analyseras separat från relationen mellan SLU:s 2010 och 2015 års Skogskartor. Ingen uppgift från Mats ger oss ett verifierat skanningsdatum eller en biomassadefinition för varje SGD2_BIO-pixel.

## 4. Tidigare kontroller ska återanvändas – inte göras om

- [Projektets kunskapsöversikt](PROJEKTOVERSIKT-KUNSKAPSLAGE.md) sammanfattar redan inhämtade skanningsdatum, olika metadataurval och käll-CRS.
- [#225 gemensamma skogspixlar](data/biomass_historical_common_pixels_225.json): 132 527 gemensamma 25 m-celler i den fullständiga strukturkohorten; **116 935** har giltig 2010-biomassa. Denna kohort är ett **systematiskt urval**, inte hela kommunen.
- [#226 bortfall 2010](data/biomass2010_missingness_226.json): urvalseffekter måste beaktas innan vi försöker tillskriva 2010–2015-skillnaden biologisk tillväxt.
- [#112–#115 samt trädslags-/åldersanalyser](nmd2018-marktacke-biomassa-metod.md): befintlig metod för samlokaliserade celler, senare NMD2018-klass och fördelning av skogstyp, avverkning och NoData.
- [#188 trädslag utan 2010-inmatning](rekonstruktion-tradslag-2015-oberoende-188.md): trädslagsandelar kan beräknas från 2015-produkterna; dessa får inte implicit antas oförändrade tillbaka till 2003.
- [#221 rumslig robusthet](data/biomass_balanced_blocks_221.json): kontroll av nio geografiska 20 km-block, men inga oberoende provytor.
- [#227 avverkad mark](data/biomass_postharvest_model_products_227.json): densitet i modellerad SGD2-biomassa på registrerade avverkningsplatser är inte verifierad fysisk restbiomassa.
- [#231 originalraster](data/biomass_original_sgd2_lineage_231.json): BIO, VOL, HGV är enbandsraster; ingen per-pixel-UnixDay i filen; den geografiskt matchade skanningsinformationen är **metadataindex**, inte styrkt modellinput för varje pixel.

## 5. Förslag till nästa kvantitativa analys – product-generation sensitivity

**Syfte:** Skilj i möjligaste mån den sannolika **produktgenerationskomponenten** (2010 Landsat/SPOT, 25 m kontra 2015 Sentinel-2/3D, 12,5 m) från verkliga skogliga förändringar, utan att uppfinna en enda omräkningsfaktor.

1. **Frys urvalet** till den redan verifierade gemensamma 25 m EPSG:3006-kohorten med **båda biomassarastren giltiga**. Pröva alternativt urval före/efter 2010-bortfall som känslighetsanalys; NoData aldrig noll. **Verifiera båda produkternas skala, enhet och biomassekomponenter först**. Om detta inte går: endast dimensionlösa inomproduktrankningar och fördelningar, inte skillnader uttryckta i ton TS/ha.
2. **Håll geografisk support konstant.** Källornas 2010/25m EPSG:3021 och 2015/12,5m EPSG:3006 måste reprojiceras över **hela rastergridet**, inte bara bounds, innan celljämförelse. Kontrollera 25m- och 50m-aggregat för att isolera del av upplösningseffekten; aggregering kan inte på egen hand återskapa samma ursprungliga bilddata.
3. **Stratifiera på skogsstruktur/trädslag** där data finns: 2015 års gran-/tallandel, höjd, diameter och volym; på verifierade historiska åldersvariabler endast om de är källmässigt tidsrelevanta. **2015-trädslag kan vara påverkat av avverkning sedan 2010**, alltså är strata en senare proxy, inte observerat 2010-trädslag.
4. **Dela efter registrerad avverkning 2011–2015**, och jämför celler med och utan registrerad händelse inom samma strukturstrata. Avsaknad av registrering = **inte** säker avsaknad av avverkning.
5. **Rapportera fördelning snarare än bara medelvärde:** p10/p50/p90, andel stora förändringar, NoData/förlust av överlapp, spatiala block, och på säkert jämförbar fysikaliskt definierad biomassaskala även parade differenser.
6. **Pröva yttre referens** där tillgängliga fristående provyteuppgifter har överlappande år och tydlig biomassadefinition. Marklund-beräknad biomassa får inte felaktigt kallas oberoende invägd fältmassa.
7. **Dela upp frågorna:** 2010–2015 är *SLU-generation mot SLU-generation*. 2015–SGD2 är *SLU Skogskarta mot annan källa/modelldomän*. Slå **inte** samman dem till en enda obruten biomassatidsserie eller betrakta SLU:s separata trädslagsprodukt 2018 som ett SGD2-biomassamått.

**Stoppvillkor:** Utan validerad gemensam fysikalisk enhet/biomassekomponent, eller utan stöd för produktgenerationers jämförbarhet, får ingen automatisk korrektion för äldre granskog eller generell restbiomassafaktor införas. Först om källan/produkten medger robusta jämförelser ska ett nytt quantitativt modellsteg godkännas.

## 6. Sakfrågor att eventuellt återkomma till SLU med
- Är referensinventering/träningsdata och antal kNN-grannar/avståndsmetrik densamma i 2010 respektive 2015, eller endast algoritmtypen kNN?
- Är ovanjordisk biomassadefinition, trädkomponenter och fysisk enhet exakt lika mellan 2010 och 2015, och finns någon versionsspecifik validering i äldre, granrika och produktiva skogar?
- Är det möjligt att få modell-/indata- och valideringsmetadata som skiljer faktisk skogsförändring från metodbrott mellan 2010 och 2015?
- Vilken namngiven producent och produktbeskrivning gäller specifikt för **`SGD2_BIO.tif`** (Skogliga grunddata omdrev 2), och finns identifierare som kopplar dess pixelvärden till omdrev2-laserskanningsindex (`Indexruta`, `Las_Namn`, `Datum`)?

De två sista frågorna ska inte tillskrivas Mats som besvarade; de är projektets **egna förslag till fortsatt verifiering**.
