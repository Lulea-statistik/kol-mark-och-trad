# #262 – Standardisera kustskillnaderna inom samma geografiska block och skogsprofil

## Beslut efter verklig #261
På exakt 75 423 celler varierar modellprodukternas **SGD3−SGD2**-skillnad mellan +6,25 ton TS/ha inom 1 km från havet och −0,64/−1,08 i zonerna 1–3/3–10 km. Längre inåt land (10–25 km) finns bara ett av sex 20km-block, och över 25 km finns **inga celler**. Därför kan det ursprungliga piloturvalet inte testa om norra/inre Luleås skog har lägre biologisk tillväxt.

Produktnivån redan 2015 är dessutom **99,24 ton TS/ha** närmast kusten men bara 85,62 och 86,19 ton TS/ha 1–3 respektive 3–10 km bort. Det betyder att obearbetade zonjämförelser riskerar att blanda skoglig sammansättning, modellgeneration och kustläge.

## Genomförd cellvis, förregistrerad jämförelse
Den befintliga GitHub Action-kedjan #189/#261 använder samma raster, korrekt EPSG:3006/25 m, samma GSHHG high L1 marina strandlinje och samma 75 423 celler. **Inget återanvänt offentligt gruppmedel approximeras som individdata.**

`scripts/audit_coastal_common_support_262.py` tar del av den verkliga per-cell-kustklassificeringen direkt i `MarineCoast261.add()` och grupperar varje cell efter:
- Befintligt 20km-block (verklig geografisk jämförelse, inte antaget havsavstånd).
- Biomassa enligt **SLU2015**: under 75, 75–125, minst 125 ton TS/ha.
- Andel gran enligt 2015 års produkt: under en tredjedel, 1/3–2/3, minst 2/3.
- Rått SIS för tall: under 18, 18–24, minst 24. **SIS-enhet och dateringen är ännu inte fullständigt producentcertifierade**, så SIS är bara en observerad kartkovariat.

Inom *exakt samma* fyra strata jämförs **0–1 km mot 1–3 km** och **0–1 km mot 3–10 km** för två separata produktkontraster: SGD2−SLU2015 och SGD3−SGD2. Båda jämförelsearmarna måste omfatta **minst 20 celler i varje gemensamt stratum**. Varje stratum viktas med `min(antal kustnära, antal jämförelse)`, vilket undviker att stor numerär i bara ena zonen ensamt bestämmer kontrasten. Beräkningen redovisar verkliga cellantal, antal jämförbara strata och geografiska block samt skillnaden mellan deras produktkontraster. Om mindre än **tre geografiska block** bidrar klassas resultatet som otillräckligt för geografisk generalisering.

## Vad detta inte är
- Ingen direkt växtfysiologisk tillväxt; SLU2015/SGD2/SGD3 är **olika modellerade produkter** med ännu inte harmoniserad komponent- och observationstid.
- Ingen kausal kustklimateffekt; SIS och biomassa kan själva påverkas av klimat och återstår att tolka.
- Ingen verifierad vindexponering och ingen skattning av kommunens norra inlandsbestånd.
- Ålder 2025 används för befintligt retrospektivt #248-urval, **men inte som justeringsvariabel** eller historiskt tillgänglig prediktor.

## Tydlig nästa etapp
Om justerad kustgradient kvarstår i minst tre 20km-block är det grund för vidare biologisk hypotesprövning, **inte** ett tillväxtbevis. Om jämförelsen faller på dålig geografisk överlappning ska det redovisas som stoppsignal, inte ersättas med extrapolering. För att pröva den *ursprungliga* inlandshypotesen behövs en **annan geografiskt bredare målpopulation och en ny insamling/validering för inlandet**, helst utan krav på framtida 2025-variabler.

Rapport: `docs/data/biomass_coastal_common_support_262.json` publiceras först av en grön verklig GitHub Action med maskinella cell- och tolkningskontroller.
