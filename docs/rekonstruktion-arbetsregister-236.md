# Rekonstruktion 2003–2018 – arbetsregister och kontroll mot dubbelarbete (#236)

**Uppdaterat 2026-12-07. Detta dokument ska läsas före ett nytt kodsteg för cellvis biomassa.** Det kompletterar [projektöversikten](PROJEKTOVERSIKT-KUNSKAPSLAGE.md). 2010-spåret har pausats av användaren; modellen ska utgå från **2015 och SGD2 omdrev 2** som **skilda ankare**.

## Vad vi har gjort – använd först befintliga resultat

| Tidigare steg | Vad som faktiskt finns | Evidens, kod och vidare användning |
|---|---|---|
| #141–142, #194 | Registrerade avverkningar `Avvdatum` 2003–2018 rasteriserade i faktisk **EPSG:3006/25m-grid**. Årsvisa spärrar för registrerad avverkning | [#194](data/biomass_annual_harvest_eligibility_194.json); `scripts/pilot_same_cells_2015_species_biomass_189.py`. Avvdatum ger **inte** avverkad mängd |
| #148, #151–154, #156–157 | Käll- och geometriverifiering för 2015 respektive SGD2 samt skogsmask; äldre 2010-referens prövad separat | Återuppta **inte** 2010-analyser i denna modellkedja |
| #158–181, #200–201 | **SIS tall och gran finns redan** i officiella läns-ZIP:er, rasterhuvuden kontrollerade, ursprunglig **EPSG:3006/10 m** reprojicerad till exakt 25m-grid; källvärden lästa | [#200](data/biomass_sis_source_reconciliation_200.json), [#201](data/biomass_sis_same_cohort_201.json). **Inget behov att läsa om källfiler bara för att bevisa deras existens** |
| #167–181, #203–214 | Grundyta, diameter och två SIS-lager har testats på **samma skogsceller** och i geografiska urval | [#214](data/biomass_sis_basal_dgv_joint_214.json): **132 527 gemensamt giltiga celler**. Detta är inte identiskt med #235:s fasta avverkningsfria urval |
| #185–187 | Årliga **v1-scenarier** 2003–2018 baserade på antagen *absolut* nettotillväxt och historiska källkohorter | [Versionshistorik](data/backcast_model_versions.json). **V1 är inte biologiskt kalibrerad och ska inte raderas eller döpas om till v2** |
| #188–198 | 2015-trädslagsandel från egna källraster, gemensamma celler, avverkningsjämförelser, officiell skanningsmetadata (2018) | [#198](data/biomass_harvest_scan_timing_198.json). Skanningsdatum från 2,5 km metadata är **inte** bevis för exakt observationsdag i varje `SGD2_BIO`-pixel |
| #199, #202 | Verifiering av kandidatunderlag för ålder och SIS; 2025-års ålderslager har påträffats, men 2015/2018-års verkliga beståndsålder **inte fastställd** | [#199](data/biomass_age_si_readiness_199.json). 2025 års ålder får inte bakdateras till 2018 utan dokumenterad källa och händelsehistorik |
| #206–213 | Riksskogstaxeringens provyterader och Marklund-**beräknad** biomassa har använts i grupp-/traktoberoende prognostiska jämförelser | [#210](data/biomass_nfi_marklund_grouped_benchmark_210.json). Det är **inte en verifierad biologisk årlig tillväxtfunktion** och inte oberoende uppvägd fysisk biomassa |
| #218–223 | Variabelprövningar, 20 km-block, modellberoenden, regressionsdiagnostik och historisk beräkningsbarhet | [#223](data/biomass_historical_regression_readiness_223.json). Regressionssamband mellan modellerade raster får inte beskrivas som realiserad skogstillväxt |
| #225–234 | Historiskt bortfall, produktjämförelser, original-SGD2-header, källkoppling, metodbrott mellan SLU 2010/2015 och kNN | Källfakta och produktproveniens finns i [huvudöversikten](PROJEKTOVERSIKT-KUNSKAPSLAGE.md). **2010-analyser är pausade** |
| **#235** | **Första cellvisa känslighetsbanan från 2015 och SGD2**, fast urval utan registrerad avverkning **2003–2018**; två separata ankare, tre **antagna** årliga relativa nettotakter | [#235](data/biomass_cellwise_fixed_noharvest_backcast_235.json), [metod](rekonstruktion-cellvis-bakatrakning-235.md). **180 126 celler / 11 257,875 ha**, **3 281 exkluderade**. Index 100 vid ankaret; ingen fysisk v2 eller verifierad tillväxt |

## Varför den nya SIS-/ålderskontrollen är ett annat steg

`#235` är baserad på **183 407** giltiga skogsceller för båda biomassankarna och trädslag; därifrån exkluderas **3 281** celler med registrerad avverkning **2003–2018**, så den fasta populationen blir **180 126**.

`#214` har på samma ursprungliga 183 407-cellspopulation **132 527** celler med samtidiga giltiga SIS tall/gran, grundyta och diameter. **131 723** av dessa saknar registrerad avverkning **2011–2018**. Denna senare klass är INTE identisk med `#235` (som exkluderar även **2003–2010**). Publicerade aggregerade rapporter innehåller inte full **cellvis korsklassning** av dessa två populationer.

Därför får ingen dra slutsatsen att vi redan har **131 723** SIS-/grundyteklarlagda celler **inom #235**. Enbart baserat på att båda populationerna ingår i samma 183 407-cellsuniversum kan storleken för skärningen begränsas till minst **128 442** och högst **131 723**: mängdteoretisk gräns, **inte ett uppmätt antal**. En framtida real rasterkörning behöver endast beräkna **den saknade korsmasken**, inte kontrollera om SIS-raster finns igen.

## Exakt saknad överlagring – pågående #237

I [#237](rekonstruktion-exakt-sis-overlapp-237.md) genomförs den tidigare **inte gjorda** mätningen av den exakta korsmasken: **#235:s fasta 180 126 celler utan registrerad avverkning 2003–2018** mot **#214:s 132 527 gemensamt giltiga SIS-/grundyta-/diameterceller**. Analysen återanvänder de faktiska rastermaskerna i befintliga #189-flödet och skall publicera det **uppmätta** antalet i `data/biomass_fixed_joint_growth_sources_237.json` först efter godkända realdatatester. De tidigare **128 442–131 723** cellerna är enbart en mängdteoretisk gräns och får inte förväxlas med utfallet i #237. SIS-tillväxt och 2025-års ålder är fortsatt *inte* kalibrerad historisk nettoförändring; ingen ny v2.

## Pågående åldersanalys #238 – ingen omanalys av gamla källor

[PR #238:s dokumentation](rekonstruktion-alder-2025-pa-fast-kohort-238.md) avser **endast** verkliga pixelvärden i de två **redan #199-headerverifierade SLU skogsålder 2025-produkterna** på exakt den **130 623-cellskohort som #237 har mätt**. Ingen ny SIS-/grundyte-/diameterinventering. Ingen bakdatering av 2025-års modellvärden till 2015 eller SGD2.

**Ny tidsmässig spärr:** projektets tidigare registrerade avverkningsmask täcker **2003–2018**, så den kan **inte** utesluta avverkningar och föryngring **2019–2025**. Dessa händelser och åldersproduktens metod/datum måste verifieras **innan** ålder används i historisk tillväxt. Det finns inte ännu någon empiriskt kalibrerad biomassafunktion eller fysisk v2.

## Pågående utökning av registrerad avverkningshistorik 2019–2025 – #239

[PR #239](rekonstruktion-avverkning-2019-2025-alder-239.md) återanvänder den **samma temporära Skogsstyrelsen-GPKG** som hämtats i #189, men kompletterar med ett **separat registrerat Avvdatum-årsraster för 2019–2025**. Detta är den saknade tidskontrollen **efter 2018** för #238:s **120 344** celler med båda modellerade SLU-2025-åldrarna inom #237:s **130 623** avverkningsfria 2003–2018-kohort. Ingen ny geodatakälla behöver laddas ner, inga gamla 2003–2018-masker skrivs om. Originalprodukternas observationsdatum, åldersdefinition och registreringarnas fullständighet är fortfarande **inte** bevisade. Ingen ålder bakdateras, ingen faktisk biomassaförändring eller v2 beräknas.

## Käll- och metodspärr för åldersprodukt 2025 – #240

[PR #240](rekonstruktion-alderprodukt-metod-240.md) skiljer explicit på **SLU Skogsdatalabbets beta-`SLU_skogsalder_2025`**, vars verkliga `PINE_AGE_2025.tif` och `SPRUCE_AGE_2025.tif` användes i #238–239, och den **nya nationella åldersprodukt som SLU presenterade i oktober 2026**. SLU:s kända varning om underskattning av äldre skog i 2026 års produkt får **inte** användas som kalibreringsfaktor för vår 2025-beta utan verifierad produktidentitet. Den specifika `SLU_skogsalder_2025_produktbeskrivning.docx` är lokaliserad på SLU:s server men **dess innehåll har ännu inte direkt granskats**. Inga påståenden om 2025-beta-produktens exakta åldersdefinition, metodfel eller observationsdatum görs.

`scripts/audit_age2025_product_identity_240.py` återanvänder endast de publicerade originalrapporterna #199, #238 och #239 för att redovisa redan mätta råvärdesintervall och förhindra felaktig åldersbakdatering. Nästa vetenskapligt nödvändiga beroende är **direkt läsning av rätt 2025-produktbeskrivning**, därefter oberoende daterad ålders-/tillväxtvalidering. **2010-analysen förblir pausad.**

## #244 – Faktiska omdrev 3-biomassaceller och 2025-skanningsindex på #237/#239-maskerna

Det verifierade SGD3-originalutklippet från [GitHub Release #242](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/biomass-sgd3-omdrev3-lulea-v1) och den offentliga officiella indexkällan från [#243](data/sgd3_lulea_scan_index_dates_243.json) integreras **i samma befintliga verkliga #189-pipeline och cellmasker** via `scripts/audit_sgd3_same_cohort_244.py`. Populationerna **130 623** (#237) och **109 651** (#239) är fasta och skall reproduceras utan nya masker eller statistiskt konstlade urval. Ny fil efter godkänd riktig realdatakörning: `data/biomass_sgd3_same_cohort_scan_244.json`. [Metod och begränsningar](rekonstruktion-sgd3-samma-celler-244.md).

**Viktigt:** skanningstid 2025 kommer från **2,5 km-vektorindex**, inte verifierad band-8-tidpunkt per faktisk SGD3-pixel. Jämförelse av de tre modellerade biomassaprodukternas råvärden på identiska celler är **inte uppmätt eller biologiskt kalibrerad nettotillväxt**. Inget v2 och fortsatt ingen SLU2010-kalibrering.

## Status per faktor för fysisk bakåträkning

| Faktor | Status nu | Vad återstår – inte dubbelarbete |
|---|---|---|
| Gemensam 25m-geometri, skogsmask och ankare | **Ja, verifierat** | Ingenting om samma källversion och population återanvänds |
| Registrerad avverkning 2003–2018 | **Ja, tidsklassad** | Uttagen biomassa, avverkningstyp och datumosäkerhet inte identifierade |
| Trädslag/volym/diameter 2015 | **Ja, raster samlokaliserade** | Historisk trädslags- och beståndsutveckling, fysisk jämförbarhet |
| SIS tall och gran, samt grundyta, samma celler | **Ja, #214-kohorten** | Exakt skärning mot #235 och SIS-definition, enhet, tidssamband |
| Beståndsålder nära 2015 eller SGD2:s observationstid | **Nej, inte samdaterat verifierad** | Åldersdata med dokumenterad tid och föryngrings-/avverkningshistorik |
| Ålders- och ståndortsberoende nettoökning av stående trädbiomassa | **Nej** | Vetenskaplig tillväxtfunktion, parametrar, käll- och komponentenheter samt oberoende validering |
| Restbiomassa efter avverkning | **Nej** | Separat daterad producent-/observationsevidens och fysisk kalibrering |
| Biologiskt validerad årsserie 2003–2018 | **Nej** | Skilj antagna scenarier från skattad verklig utveckling |

## Förhindrad upprepning – bindande arbetsordning

1. **Börja med befintliga JSON och kod från #194, #199–201, #210, #214, #223 och #235**, inte nya hämtningar av samma ZIP-raster, nya skanningsdatumkontroller eller nya jämförelser mot 2010.
2. **Kör först en ren rapportavstämning**: verifiera samma 183 407-cellsuniversum, olika avverkningsperioder, dokumentera överlappsgränser, felaktiga antaganden och vad som faktiskt kräver en ny pixeloperation.
3. **Nästa nya reala pixeloperation** är *endast* skärningsmasken mellan #235:s 2003–2018-avverkningsfria celler och #214:s redan verifierade SIS-/grundyta-/diameterceller. Lägg till exakt års-/tids-/produktproveniens och utfall med oförändrad analysgrid; läs inte åter källmetadata utan behov.
4. **Åldersspärren måste lösas självständigt**. Sammanblanda inte höjd/diameter med beståndsålder och subtrahera inte mekaniskt 7 eller 10 år från 2025:s modellerade ålder.
5. **Tillväxtfunktion efteråt**, inte före: validerade biologiska funktioner får först därefter ersätta #235:s antagna procenttal i en särskild modellversion. V1 och #235 behålls som jämförelsebanor.
6. **Inga tTS/ha-korrigeringar eller v2** utan verifierad produktkomponent, fysiskt kalibrerad funktion och oberoende kontroll.

**Spärr mot feltolkning:** En godkänd automatiserad kvalitetskontroll visar att beräkningar och källkonsistens har verifierats enligt testerna, inte att 2003 års historiska biomassa är oberoende observerad.
