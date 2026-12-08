# #249 – Frys modellvalet och redovisa faktiska värden 2003, 2015, 2018 och 2025

## Styrbeslut efter #248
Detta steg är **ingen fjärde regression och ingen påhittad fysisk rekonstruktion**. Användaren vill få ett tydligt svar på vilka modellversioner som faktiskt har beräknade värden för **2003, 2015, 2018 och 2025**, vilken kandidat som bör behållas, och om mer modellkomplexitet fortfarande är motiverad. Först måste existerande verkliga produkter och populationer hållas isär.

## Tre redan publicerade, men INTE utbytbara, modellfamiljer
- **Historisk v1 (#185)**: antagen *absolut* nettotillväxt och 2015-/2018-ankare, 2003–2018 på ålderskohorter. Den är en illustrativ tidsserie med `ton_ts` enligt antaganden, **inte fältkalibrerad fysisk biomassa**. 2025 finns inte.
- **Cellvis #235**: antagen *relativ* årsförändring inom ett fast, gemensamt urval om **180 126 celler** utan registrerad avverkning 2003–2018. Den ger **index där respektive källankare är 100**, inte verifierade ton TS/ha. Separata 2015- och SGD2/2018-ankare. 2025 saknas.
- **M1, M2, M3 (#248)**: **75 423 celler** på exakt samma skogsmask, med källmodellerad SLU2015 **90,275940...**, SGD2 **97,975504...** och SGD3 **98,626464... ton TS/ha**, men modellkandidaterna har bara en validerad egen **SGD3-produktprediktion 2025**. De har **inte** egna tillväxtbanor till 2003, 2015 eller 2018. M3 innehåller betaålder från 2025 och kan inte användas som ren 2018-prognos.

Den gamla v1 och #235 har **olika cellpopulationer och olika enheter**. Därför är det fel att koppla ett 2003-tal från v1/#235 till ett M2-tal 2025 och kalla kombinationen en enda historisk biomassaserie. `null` betyder **ej beräknat**, inte noll.

## Ny exakt leverans
- `scripts/build_biomass_physical_version_gate_249.py` läser **bara** de redan publicerade realdatafilerna `backcast_model_versions.json`, `biomass_cellwise_fixed_noharvest_backcast_235.json` och `biomass_model_decision_248.json` (ingen ny nedladdning eller GIS-analys). Den redovisar åren 2003/2015/2018/2025 för båda förankringarna av historisk v1, båda separata förankringarna #235, samt M1–M3 i ett tydligt **7-radigt beslutsregister**. Varje rad har enhet, antal celler, status och vilka år som saknar ett eget skattat värde.
- `docs/data/biomass_physical_version_gate_249.json` publiceras efter riktig källdatabaserad GitHub Actions-kontroll, med strikt JSON, kontroll av källversionernas faktiska status och oförändrade populationer.
- `docs/biomass-model-decision.html` visar tabellen separat från #248:s **gemensamma källankare** och diagnosdiagram. Ingen interpolation och ingen trendlinje över inkommensurabla kohorter.

## Rätta en konkret styrningskonflikt utan att skriva om #248:s mätresultat
#248:s kod ställde upp kriteriet att **M2 antas endast vid minst 5 % lägre utelämnat RMSE och minst 4 av 6 vunna geografiska block**. Resultat M2: bara **2,08 %** lägre RMSE än M1 (men 5 av 6 vunna block). M2 uppfyller alltså **inte** hela förhandsvillkoret. Samtidigt rapporterade #248:s automatik att ett **50/50-medel M1/M2** var rekommenderad kandidat (RMSE 22,81 mot M1 23,40). Det medelvärdet minskar alltså diagnostiskt felet men **bör inte automatiskt upphöjas till godkänd fysisk modell** när M2 själv inte klarar antagningsgrinden.

#249 förtydligar detta och redovisar **två olika beslut**:
1. **Explorativt bäst 2025-diagnostiskt resultat:** behåll #248:s 50/50-kandidat som just explorativ, inte fysisk eller tidsberoende modell.
2. **Formellt tillåten baslinje vid konsekvent antagningsordning:** **M1** tills en kandidat uppfyller hela det tidigare bestämda kravet eller den styrande regeln ändras öppet och förregistreras för nästa utvärdering. Den förhandsbestämda jämförelsen ändras inte retroaktivt för att få bättre utfall.

Detta steg döper inte om #185:s historiska v1, och det **skapar inte en fysisk v2**.

## Stoppregel och återstart
En ny M4/M5 ska **inte** skapas bara för att testa fler kombinationer av samma raster. Först krävs:
1. Bekräfta biomassa-komponenter, tidsdatum och hur SLU2015, SGD2 samt SGD3 är metodjämförbara.
2. Fastställa **historiskt giltiga** ålders-/SIS-indata eller redovisa exakt hur de föras bakåt utan 2025-läckage.
3. Bygg **en riktig årsvis modell med samma fasta celler, area och enhet** från 2003 fram till minst 2025; håll isär avverkade bestånd där historiska uppgifter saknas.
4. Redovisa varje verklig modellversions egen 2003/2015/2018/2025-skattning och geografiskt utelämnade 2025-test samt externa provytekontroller när tillgängliga.
5. Introducera en ytterligare version **endast** om den ger en förhandsbestämd, meningsfull och robust förbättring över flera geografiska block och samma oberoende utvärderingspopulation. En numeriskt stabil men systematiskt felaktig modell är inte bättre.

## Vetenskaplig begränsning
Det nuvarande valet är **en diagnostisk jämförelse mellan olika rastermodeller**, inte oberoende biologisk kalibrering. Om samma modellbias återkommer mellan 2015/SGD2/SGD3 kan även hög träffsäkerhet mot SGD3 skapa vilseledande biologiska slutsatser. Observationerna från 2010 är uttryckligen uteslutna som träningsfacit.
