# #320 – Medelfel för Norrbottens åldersuppdelade volymtillväxt från SLU

## Utgångspunkt: PR #319, uppmätt åldersprofil på länsnivå

PR #319 har hämtat **864 verkliga PxWeb-värden** från SLU:s officiella tabell 3.31c, medelår **2003–2020**, varav till exempel Norrbotten exklusive formellt skydd år 2020 har genomsnittlig avsatt volymtillväxt (m³sk/ha/år) efter ålder **0–20: 0,7; 21–40: 3,9; 41–60: 4,0; 61–80: 3,5; 81–100: 3,1; 101–120: 3,3; 121+: 2,6; samtliga: 3,0**. För norra Norrland (en större, delvis överlappande region) är motsvarande värden **0,8; 4,6; 4,8; 4,1; 3,6; 3,7; 2,9; samtliga: 3,5**.

**Tidsavgränsning:** Medelår 2020 avser **tillväxtåren 2016–2024**, inte enbart 2020. Medelår 2018 avser **2014–2022**. Nioårsserierna överlappar starkt och får inte behandlas som oberoende ettårsvärden. Dessa m³sk/ha/år är **inte ton TS/ha/år** och har inte använts för att kalibrera skogstillväxt i Luleå.

Godkänd källkörning **GitHub Actions #49266205906** med en JSON-artifact `real-SLU-Norrbotten-age-increment-PxWeb-319`, sparad för kontroll i denna PR.

## Ny primärkälla – faktisk osäkerhet för samma tabell

SLU publicerar en **separat tabell för medelfel** till 3.31c: `PS_Tillvaxt_alder_tabmf.px` i katalogen `OffStat_medelfel`, **inte** ett eget osäkerhetsmått beräknat från Luleås rasterceller.

- [SLU: Officiell statistik – medelfel, tabell 3.31c](https://skogsstatistik.slu.se/pxweb/sv/OffStat_medelfel/OffStat_medelfel__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tabmf.px/).
- [SLU: Ursprunglig medeltillväxt, tabell 3.31c](https://skogsstatistik.slu.se/pxweb/sv/OffStat/OffStat__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tab.px/).
- **Teknisk källgräns:** SLU:s publika PxWeb v1-API listar endast databasen `OffStat` och avvisar `OffStat_medelfel` med HTTP 400. Medelfelen finns däremot på **samma officiella webbplats och kan exporteras via dess egen ASP.NET-formulärfunktion** som tabbavgränsad CSV. PR #320 använder GET av variabelsidan, POST av valda originalvariabelvärden och GET av SLU:s servergenererade CSV-export i en och samma session.

Den separata medelfelstabellen anger **relativt medelfel i procent (%)** för *medeltillväxt per ha*. Det är **inte** ett medelfel i m³sk/ha och år innan det multiplicerats med den matchande punktskattningen.

### Reproducerbar analys med ursprungliga data

`scripts/audit_slu_norrbotten_age_increment_rse_320.py`:

1. Läser **den faktiskt godkända PR #319-artefakten** (inte ett avskrivet eller syntetiskt exemplar).
2. Läser **originalwebbformulärets faktiska alternativ och kodvärden** för `År (Medelvärde)`, `Län`, `Åldersklass`, `Tabellinnehåll` och `Formellt skyddade områden`. Kräver uttryckligen `Relativt medelfel för medeltillväxt per ha (%)` och postar endast motsvarande kodade val till SLU:s egna formulär.
3. Exporterar samtliga **18 gemensamma medelår 2003–2020**, exakt Norrbotten, Västerbotten och norra Norrland, båda skyddsgrupperna och alla åtta åldersklasser. Den officiella exporten innehåller totalt **864 dataceller**, som kodar relativa medelfel. Om SLU ändrar indelning, kolumnrubriker eller värdekodning stoppas analysen. Samma koder för län ska även finnas i #319:s källmetadata.
4. Ansluter enbart på **identiskt medelår, län/region, skydd och åldersklass** till PR #319:s originalmedel. Saknade eller sekretessundertryckta `..`-värden förblir `null`. Ingen medelfelskopia eller regional ersättning skapas.
5. Härleder, för **varje faktiskt matchat medel och relativt medelfel**, `SE ≈ medel × relativt medelfel / 100` i m³sk/ha/år. Som en frivillig *beskrivande marginal* beräknas `medel ± 1,96 × SE`, tydligt märkt **normalapproximation** till den redan avrundade punktskattningen och **inte** ett av SLU publicerat konfidensintervall eller ett formellt test.
6. Redovisar aggregerat antal lyckade kopplingar och bortfall samt aktuella resultat för **2018, 2019 och 2020**, utan att presentera statistiska hypotesprövningar som saknar nödvändig kovariansinformation. Kontrollera samtidigt den tidigare ursprungspopulationen **1 286 044 skogsceller EPSG:3006/25m** men koppla aldrig länets urvalsmedelfel till rastercellernas felstruktur.

## Varför ingen signifikanstest mellan Norrbotten och norra Norrland?

**Norrbottens län ingår i norra Norrland.** Läns- och regionskattningen använder därför överlappande provmaterial. De två medelfelen räcker **inte** för att få medelfelet för **skillnaden** utan kovarians mellan skattningarna. Det är inte giltigt att sätta

`SE(skillnad) = sqrt(SE_Norrbotten² + SE_NNorrland²)`

för två oberoende urval, eftersom urvalen **inte** är oberoende. På samma sätt kan man inte använda överlapp mellan två separata 95-procentsintervall som ett formellt test av skillnader. Jämförelsen blir beskrivande och anger källmedelfel för **varje enskild punktskattning**.

### Metodkritik

- **SLU-medelfelet beskriver urvalsosäkerhet i officiell tillväxtstatistik**, inte modellfel i vår historiska biomassarekonstruktion.
- Officiella statistikens referenspopulation är **produktiv skog** med definierade skyddskategorier; projektets NMD2018-skogmask är annorlunda.
- Norra Norrlands statistik kan inte delas jämnt på två län och är inte automatiskt en bättre referens för Luleå.
- Skillnader mellan medelår 2018–2020 är **överlappande nioårsmedelvärden**, inte enskilda årsförändringar. Deras förändringsmedelfel kan inte fås ur de marginala medelfelen utan uppgift om samvariation.
- Om en läns-/åldersklass har högt relativt medelfel bör dess nivå tolkas mer försiktigt. Det betyder inte att den fysiska tillväxten i Luleås 25m-celler behöver ha samma osäkerhet.
- Inga nyttjandefaktorer, ton TS/m³sk-omvandlingar, fysiska tillväxtfunktioner eller modellerade nettolager införs.

## Beslut och nästa steg

Efter verifierad #320: bedöm vilka **Norrbottens läns åldersklasser** som har godtagbara relativa medelfel och vilka som är för osäkra för att motivera en lokal överföring. Nästa substantiella modellsteg kräver fortfarande publicerad **artspecifik, ålders-/H100-beroende tillväxtfunktion** och en dokumenterad **biomassaallometri** eller separata direkta biomassamätningar. Fram till dess **V2 referens, V3 känslighetsanalys; ingen V4**.
