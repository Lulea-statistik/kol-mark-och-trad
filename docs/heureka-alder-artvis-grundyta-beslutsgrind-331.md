# PR #331 – Beslutsgrind för tidsrelevant beståndsålder och artvisa grundyteandelar i Heureka

## Utgångsläge: godkända originalkällor och låsta skogsceller

PR #330 är mergad 2026-12-15 och dess resultat finns i \`docs/data/heureka_species_conflict_decision_330.json\`. PR #329 har godkänt det faktiska SLU2015-volymunderlaget, PR #327 den faktiska NMD2018-/SLU2010-sammasken och PR #325–326 grundyta respektive geografiska skanningsdatum.

Sammasken består av **932 539 faktiska 25-metersceller (58 283,6875 ha)** från en ursprunglig **1 286 044-cells population** på **EPSG:3006**. Alla underliggande originalraster har redan omprojicerats/omsamplats som kompletta grid till rätt faktisk EPSG:3006/25m-grid före pixeljoin i PR #327–329. De 17 geografiska 20km-blocken inkluderar **två utan kandidater**. Ingen GIS-reprojektion eller ny cellmask görs i PR #331.

Syftet är **inte att genomföra ytterligare en tillväxtregression utan att avgöra om verkliga, tidsrelevanta och artvisa Heureka-indata finns** och vad som behöver undersökas innan ett nytt beräkningssteg.

## 1. Verkliga ålders- och trädslagssammasker på samma 932 539 celler

| Ursprungligt modellunderlag, samma celler | Antal celler | Andel av 932 539 |
|---|---:|---:|
| SLU2010 modellerad ålder 0–39 år | 133 822 | 14,3 % |
| SLU2010 modellerad ålder 40–79 år | 406 285 | 43,6 % |
| SLU2010 modellerad ålder 80–119 år | 369 157 | 39,6 % |
| SLU2010 modellerad ålder ≥120 år | 23 275 | 2,5 % |
| **SLU2010 modellerad ålder ≥80 år** | **392 432** | **42,1 %** |
| Samma äldre grupp + SLU2015 **ingen volymart ≥60 %** | **174 502** | **18,7 % av alla kandidater** |
| Samma äldre grupp + NMD2018 granskog | 124 913 | 13,4 % |
| Därav NMD2018 granskog men **inte** SLU2015 grandominans | **111 238** | **89,1 % av den äldre NMD-grangruppen** |

Dessa siffror hämtas ur **PR #329:s faktiska fyrvägssammask**, inte marginalfördelningar som multiplicerats. Alla tillhör den tidigare låsta skogspopulationen. Det är relevant att skillnader mellan äldre och yngre skog ökar med den modellerade åldern, men resultatet visar **inte** att äldre bestånd har fel ålder eller att gran saknas i skogen. Vi jämför **olika referensår, mått och modellgenerationer**.

### 1.1 Varför vi inte kan lägga till åtta år till SLU2010

SLU2010 är **modellerad rasterålder**, inte en fältmätt grundytevägd \`MeanAge\` för varje skogsbestånd. Även vid utebliven registrerad föryngringsavverkning kan blandade åldrar, gallring, röjning, naturlig avgång och modellfel förändra vilken medelålder ett nytt beståndsregister beskriver.

Det finns tidigare verkliga **men separata** ålderskontroller, **inte samma 932 539-cellspopulation**:

| Ålderskontroll | Verkligt provunderlag | Resultat |
|---|---:|---|
| PR #272, modellerad ålder 2005 kontra 2010, 2018-ankare utan registrerade 2003–2018-avverkningar | 1 247 309 ålderspar | Medelabsolut avvikelse från +5 år: **21,31 år** |
| PR #255, SLU2010 kontra 2025-beta tall | 61 721 parade celler från särskilt 75 423-cellsurval | Medelabsolut avvikelse från +15 år: **32,24 år** |
| PR #255, SLU2010 kontra 2025-beta gran | Samma 61 721 parade celler | Medelabsolut avvikelse från +15 år: **28,88 år** |

Det är **skillnader mellan modellerade åldersprodukter**, **inte fel mot oberoende fältbestämd ålder**. De får **inte** användas för att multiplicera eller korrigera åldersosäkerheten hos de 932 539 kandidaterna. Det finns heller ingen verifierad koppling som säger att de oberoende 2025-betaåldrarna är numeriskt identiska med Skogsstyrelsens/SLU:s senare nationella 2026-åldersprodukt (PR #240).

Detta ger en konkret stoppregel: **varken SLU2010 +5/+8 eller beta2025 −10/−7 får behandlas som observerad medelålder 2015/2018**. Den enkla framskrivningen kan användas som tydligt märkt *aritmetiskt känslighetsscenario*, men inte som accepterat beståndsregistervärde utan oberoende validering.

## 2. Den faktiska Heureka-specifikationen – vad återstår?

Primärkälla: [Heureka Wiki, StandRegisterFileSpecification](https://www.heurekaslu.se/wiki/StandRegisterFileSpecification).

För att bygga en trädlista från beståndsregister finns bland annat följande **krävda** fält:

| Heureka-fält | Läget efter PR #330 | Beslutsgrind |
|---|---|---|
| **Date / InventoryDate** | Verkligt skanningsindex finns geografiskt på alla kandidater, men inte verifierat individ-/beståndsinventeringsdatum för alla modellvärden | Fastställ en konsekvent källtidpunkt per bestånd |
| **MeanAge** | Endast modellerad ålder 2010 + separata betaåldrar 2025 | **Kräver basalytevägd totalålder med rätt referensdatum**, helst daterad beståndsinventering |
| **SiteIndexSpecies, SIS** | SIS-tall och SIS-gran finns, men valt ståndortsvisande art är inte fältverifierat | Verifiera platsens trädslag/bonitet och källår |
| **G, DGV** | Verifierat geografiskt sammanfall; 2018-G dokumenterad m²/ha, DGV cm enligt produkt | **G + DGV är en tillåten strukturell kombination** för bestånd med H ≥7 m. N behöver inte hittas på. Samtida råenheter och versioner kvarstår |
| **PropPine, PropSpruce, övriga Prop…** | SLU2015 har **modellerade volymandelar**, NMD2018 har **marktäckesklasser** | **Heureka använder grundyteandelar** vid H >7 m. Inget av dessa mått får obemärkt ersätta grundyteandelen |
| **TotalArea, ProdArea** | Varje GIS-cell har 625 m² gridarea | Källsäker beståndsindelning och produktiv areal saknas; 25m-cell ≠ självklart skogsbestånd |

Specifikationen anger \`MeanAge\` som **grundytevägd totalålder**. Fältet ska inte blandas ihop med den äldre generella rasteråldern eller skogens medelålder inom någon annan population. Artvis grundyteandel är även skild från SLU:s modellerade 2015-*volymandel*, vars medel över kandidaterna visade tall 50,8 %, gran 25,0 % och löv 24,1 %.

Att \`G + DGV\` uppfyller **två-av-fyra-variabelkravet** för etablerade bestånd är **en korrigering av ett tidigare alltför strikt N-krav**, men ersätter inte övriga obligatoriska fält, beståndsindelning eller verifiering av fysisk tillväxt.

## 3. Prioriterad väg framåt – inget slentrianmässigt V4

1. **Försök först få beståndsdata med källsäker datum, medelålder och artvisa grundyteandelar**, exempelvis ett daterat skogsbruksplaneregister eller inventerings-/provytedata, plus verifierat koordinatsystem (EPSG-kod), beståndsgränser, produktiv areal och platsvariabler. Begär fältdefinitionerna \`MeanAge\`, \`G\`, \`PropPine\`, \`PropSpruce\`, \`SiteIndexSpecies\`, \`SIS\`, \`Date\`, samt eventuellt tidigare gallring och markfukt/vegetation. Verifiera om materialet är oberoende av originalmodellernas träningsdata.
2. **Verifiera på ett begränsat verkligt och representativt urval** att de daterade uppgifterna överlappar faktiska 25m-celler i EPSG:3006 och rätt observationstid. Beräkna ålders- och artsammansättningsavvikelse mot modellerade källor innan eventuell modellkörning; kontrollera avverkning och gallring 2019–2025.
3. **Endast om faktisk fält-/beståndsdata finns:** gör en *separat märkt* Heureka-känslighetsanalys för trädslag/ålder/SIS med dokumenterade datatäcknings- och stoppregler. Validera mot oberoende ålders-/tillväxtobservationer och kräv minst ett meningsfullt förbättrat resultat före fler modellversioner.

**Alternativ om dessa underlag inte finns:** stanna vid redovisning av **modellerade biomassaprodukter 2015/SGD2/2025 och scenarier med tydliga antaganden**, utan påstående att en fysisk årlig biomassaförändring är verifierad. Det är bättre än en till synes exakt V4 som bygger på osäkra åldrar och ersätter artvis grundyta med volymandel.

## 4. Leverans och källsäker QA

\`scripts/audit_heureka_age_species_basal_gate_331.py\` tar endast originalhärledda och redan publicerade, **verifierade** JSON-filer:

- \`heureka_slu2015_species_volume_candidates_328.json\` och \`heureka_species_conflict_decision_330.json\` (faktiska samma-cell-, 17-block- och trädslagsjämförelser).
- \`biomass_paired_age2010_2025_diagnostic_255.json\` och \`biomass_full_forest_historic_age_272.json\` (åldersprodukternas **separata**, ej utbytbara kohorter).
- \`biomass_age2025_beta_method_gate_240.json\` (källa, produktidentitet och tidsgrind).
- \`heureka_g_unit_scan_readiness_325.json\` (grundyta och två-av-fyra-kravet från officiell Heureka-specifikation).

Skriptet granskar den **verkliga fyrvägssammasken** ålder×NMD×SLU2015×SLU2010 på 932 539 celler, delar upp de 17 blocken, verifierar olika ålderspopulationers egna nämnare och förhindrar att modellfel från ett mindre urval generaliseras till hela Luleå. Inga nya rastergenereringar, syntetiska skogsceller, påhittade stamantal eller bakåträknade åldrar produceras.

**Bara liten aggregerad verifierad JSON** \`docs/data/heureka_age_species_basal_gate_331.json\` ska efter godkänd Actions-körning och merge publiceras permanent på \`main\` med säker retry mot samtidiga pushar.

**Statusbeslut:** Tidsrelevant basalytevägd \`MeanAge\` och artvisa grundyteandelar är ännu **inte verifierade på den låsta skogspopulationen**. Ingen fysisk Heureka-/biomassa-V4 är därför godkänd. V2 och V3 är oförändrade.
