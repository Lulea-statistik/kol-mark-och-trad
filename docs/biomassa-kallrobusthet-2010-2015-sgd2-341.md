# PR #341 – Källrobusthet innan något A0–A2-modellval

**Fråga:** Varför ska den biologiskt motiverade A1/A2-modellen underkännas för att den stämmer sämre med det äldre, också modellerade biomassalagret från 2010?

**Svar:** Det ska den **inte**. Enligt projektets redan dokumenterade metodspärr i #182, #233 och #308 kan SLU2010 *inte* fungera som oberoende facit för skogens verkliga biomassa. Den källverifierade experimentkörningen #339 är användbar för att beräkna olika modellbanor och en intern kontroll mot 2010, **men den kan inte rangordna fysisk träffsäkerhet**. PR #341 sammanför och kontrollerar faktiska käll- och felkällsfakta för 2010, 2015 och SGD2 innan vi väljer fortsättning. Den ändrar **inga** cellvisa A0/A1/A2-värden, kurvor, V2/V3-beslut eller fullständiga raster.

## 1. Källornas kvalitetsstatus – inte ett godtyckligt poängsystem

| Exakt produkt | Käll-CRS och originalpixel | Fysiskt och metodiskt verifierat | Kvarstående viktiga osäkerheter |
|---|---|---|---|
| **SLU Skogskarta 2010**: \`BIOMASS_XX_P_10.tif\` | **EPSG:3021, 25 m** | SLU har bekräftat **ton TS/ha** och trädbiomassa ovan stubbe inklusive stam, grenar och barr, men exklusive löv och rötter, för **denna exakta fil**. Skogskarta med kNN och Landsat/SPOT enligt producentkommunikation #233. | Kända vatten-/icke-skogsvärden, variation i datatäckning, äldre sensor- och modellsystem, okänd systematisk bias mot oberoende fältbiomassa. 2010 års modellerade **AGE** och **BIOMASS** kan dela modell- och träningsberoenden. |
| **SLU Skogskarta 2015**: \`Biomass_leaf.tif\` | **EPSG:3006, 12,5 m** | kNN med Sentinel-2 + Lantmäteriets 3D-ytmodell enligt SLU:s metodbesked. Enheten och övergripande ovanjordisk biomassadefinition dokumenterade. | Verklig lokal bias/RMSE mot oberoende fältbiomassa okänd. Exakt barr-/lövdefinition och 3m-regel inte fullständigt harmoniserade med SGD2/2010. NFI kan ha ingått i träningen. |
| **Skogliga grunddata omdrev 2**: \`SGD2_BIO.tif\` (nominellt 2018) | **EPSG:3006, 10 m** | Skanningsbaserad separat produktfamilj. Original-BIO är ett **enbandsraster**, med omdrev2-skanningsindex i **2,5 km-geografiska metadata**. | Ingen verifierad exakt skanningstid per rasterpixel eller komponentharmonisering mot SLU2015. REST ImageServer-band 8/9 kräver behörig åtkomst (#335/#336). Det är **inte** SLU:s särskilda 2018 års trädslagsandelsprodukt. |

Tabellen visar **olika kända risker**, inte att den ena produkten bevisligen har lägre fel än någon annan. **Inga tre numeriska tillförlitlighetsvikter får tilldelas**: verklig produktbias och felkovarians på samma typ av skog har inte skattats med tillräckligt oberoende mätningar. Mer högupplösta och nyare källor kan ge förbättrad skoglig information, men kan samtidigt innehålla egna produktbias och observationsårsproblem.

## 2. Verklig numerisk täckning och bortfall

Samma rastergrid över hela ursprungsgeometrin har redan reprojicerats och verifierats i #225, #275 och #339 till **EPSG:3006/25 m**. Denna PR läser enbart dessa **redan verifierade aggregat** och hävdar inte någon ny full rasterreprojicering.

**Populationer måste hållas isär:**

- **1 425 058 strikta skogsceller** enligt projektets NMD2018-baserade mask, inte ett mått på all historisk kommunskog. Av dessa hade 2015-biomassaprodukten giltigt värde på **1 298 054** (91,1 %), och SGD2 på **1 425 058** (100 % av *just denna mask och arbetsgeografi*). Det är **inte** nationell bildtäckning.
- Efter båda biomassaprodukternas gemensamma giltighet och avgränsningen **ingen registrerad avverkning 2003–2018** återstår **1 286 044 identiska 25m-celler, 80 377,75 ha**.
- På denna låsta population har den äldre **2010-produkten giltig modellsiffra på 1 204 333 celler**. **81 711, eller cirka 6,35 %, saknar 2010-referens.** Därför gör A0/A1/A2:s 2010-MAE inte ens jämförelsen på hela den låsta populationen.

Den äldre **systematiskt urvalda**, inte kommunrepresentativa, strukturkohorten #226 omfattade 132 527 celler. **15 592, cirka 11,77 %, saknade 2010-biomassa.** På samma pilottabell låg de senare modellernas medelbiomassa när 2010 saknades **16,40 ton TS/ha lägre enligt SLU2015**, och **17,40 ton TS/ha lägre enligt SGD2**, än där 2010 hade ett värde. Dessa är **deskriptiva modellproduktsskillnader i just ett systematiskt urval**, inte säkert kvantifierad selektionsbias för hela kommunen.

**Viktig slutsats:** 2010-bortfallet förefaller åtminstone i piloturvalet vara förenat med senare modellerad skogsstruktur. Därför kan vi inte anta att urvalet med giltig 2010-referens är slumpmässigt eller exakt representerar all skog, och vi får inte lägga in 2010-NoData som noll.

## 3. Två nyare biomassaankare är inte heller samma estimator

Originaldata #275 på samma 1 286 044 celler:

- SLU2015: **92,05982 ton TS/ha**.
- SGD2 (nominellt 2018): **100,09223 ton TS/ha**.
- **Skillnad +8,03241 ton TS/ha eller +8,73 %** till SGD2:s fördel i **produktnivå**.
- Alla **15 av 15** geografiska block med minst 1 000 skogsceller har högre SGD2-värden, med cirka **+4,93 % till +13,35 %** blockskillnad.

**Detta mäter inte verifierad fysisk tillväxt 2015–2018.** Produkten ändrar sensorunderlag, modellfamilj, upplösning, eventuell inklusion av barr/löv och faktisk tid; även en helt oförändrad skog hade kunnat få olika skattning. Att tolka +8,73 % som verklig tillväxt och sedan reglera 2010-modellen till detta tal skulle införa en påhittad korrektion.

## 4. Konsekvens för A0, A1 och A2

PR #339 använde samma **1 204 333** jämförbara celler mot 2010-modellen i båda ankarsystemen och samma 15 geografiska 20km-block. Källfilen visar MAE (ton TS/ha, **modellprodukt mot annan modellprodukt**, inte verkligt biomassafel):

| Modell | Utifrån SLU2015 | Utifrån SGD2/2018 |
|---|---:|---:|
| A0 – konstant årsprocent | **33,675** | **33,037** |
| A1 – ålder och virkesvolym | 34,314 | 34,237 |
| A2 – tall-SIS | 34,279 | 34,182 |
| A2 – gran-SIS | 34,257 | 34,176 |

A1/A2 ger högre 2010-produkt-MAE än A0. De förbättrar inte heller detta MAE i något av de 15 stora 20km-blocken. Det är en tydlig **intern diagnostik**: dessa kandidatparametrar reproducerar **inte** den äldre 2010-modellen bättre. Men det kan bero på att de bättre representerar en fysisk skillnad som 2010-kNN missat, att deras egna ålders- och SIS-proxyer är osäkra, eller båda. Vi vet inte vilket.

De två 2015- och SGD2-ankarnas förmodade historiska nivå skiljer sig också för **samma nominella år**. I #341 redovisar vi explicit skillnaden för 2003, 2010 och 2015, per A0/A1/A2. Det kvantifierar en modell- och *ankarkänslighet*, inte ytterligare historisk information från en oberoende källa.

### Beslutsgrind

1. **A0 ska förbli matematisk referens, inte en vald mest korrekt biomassamodell.**
2. **A1 och A2 ska förbli testade, icke-verifierade alternativ.** Deras högre 2010-MAE är inte bevis för sämre fysisk tillväxtbeskrivning.
3. **Ingen slutlig rangordning mellan de tre ursprungsprodukterna i en fiktiv felprocent**. De dokumenterade riskerna är olika, och lokal oberoende felstatistik saknas.
4. Redovisa 2010-resultat, källaankarskillnader, 20km-block, datatäckning och pilotens bortfall **separat**, utan att lägga ihop dem till ett konfidentsintervall.
5. Ingen korrektion av +8,73 %, ingen automatisk uppviktning av 2015/SGD2, ingen 'facit-kalibrering' mot 2010 och **ingen ny fysisk V4**.

## 5. Vad som verkligen kan avgöra kvalitet

Nästa starka evidenssteg måste ha flera **verkligt oberoende** och tidsmässigt relevanta provytor eller beståndsvisa referenser för produkternas **samma biomassakomponenter**, inklusive kontroll av 2010/2015 kNN-träningsöverlapp och 2018:s produktionstid. PR #334 visar att historiska GPS-punkters noggrannhet är osäker, att 7m provyteyta och 25m pixel inte är samma rumsliga stöd och att gammal NFI-data kan ha använts i SLU:s modeller. Det går därför inte att hävda att vi redan har underlag för tre lokalt kalibrerade felvikter.

**Skogsstyrelsens bandtjänst är ännu behörighetsblockerad (#335–#336).** Vi får inte anta att ett daterat 2,5km index är exakt faktisk SGD2-biomassapixelålder.

## 6. Reproducerbarhet

- \`scripts/audit_biomass_source_robustness_341.py\` läser **sex äkta redan publicerade källsammanställningar** från PR #225, #226, #231, #275, #334 och #339. Varje källfil får SHA256 i den genererade slutrapporten.
- \`scripts/test_biomass_source_robustness_341.py\` låser källornas population, samplets representativitetsvarning, dataurval, 2010-MAE och all avsaknad av empiriskt kvalitetsvikter och modellval.
- \`.github/workflows/audit-biomass-source-robustness-341.yml\` kör allt på riktiga publicerade originalaggregat, och lägger först efter lyckat test ut **enbart en liten aggregerad JSON**, aldrig rå-Raster/NFI-individposter.
- \`docs/data/biomass_source_robustness_341.json\` skapas endast efter godkänt automatiskt numeriskt test.
- Webbplatsens startsida får en **liten källkvalitetspanel** som läser samma källa och visar kända metodrisker samt diagnostiska mått. Den får inte använda 2010 MAE för att rekommendera A0.

**Teknisk sidoeffekt som åtgärdas separat i samma PR:** Äldre historikworkflow \`versioned-biomass-backcast-185.yml\` kördes även när *vilket som helst annat* \`scripts/**\`-skript uppdaterades; efter #339 försökte den skriva om historikregistret samtidigt som en annan CI-push och misslyckades med \`non-fast-forward\`. Vi begränsar den till **sina egna modellbyggar- och källscripts**. Det förhindrar att framtida separata kvalitetsgranskningar ofrivilligt skriver om det tidigare modellregistret.

**Beslut:** \`NO_PHYSICAL_MODEL_SELECTED_2010_IS_MODELED_CROSS_GENERATION_REFERENCE_WITH_NONRANDOM_PILOT_MISSINGNESS_AND_NO_INDEPENDENT_FIELD_TRUTH\`. Tidigare V2/V3 och de nytillkomna explorativa A0–A2 förblir oförändrade.
