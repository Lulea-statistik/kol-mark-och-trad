# #260 – Kust–inlandshypotes om biomassans utveckling i Luleå

## Hypotes
Det kan finnas en **icke-linjär kust–inlandsgradient**: kallare förutsättningar i nordliga/inre delar, mer gynnsamma temperaturer närmare havet och potentiellt svagare höjdtillväxt där skogen exponeras för starka kustvindar. Detta är *hypoteser*, inte ännu verifierade lokala tillväxtsamband. Andra drivkrafter är markfuktighet, jordart, bonitet, skogsbrukshistoria, trädslag, ålder och beståndstäthet. Kustklimat kan också försena uppvärmning på våren.

## Faktiskt geografiskt underlag redan i #247
På exakt 75 423 celler i EPSG:3006/25m, utan registrerad avverkning 2003–2025, varierar modellprodukternas **SGD3 minus SGD2**-skillnad mellan sex 20km-block från **−8,50 till +11,29 ton TS/ha**. Fem? Nej: **tre av sex block är positiva**; medelvärdet över alla 75 423 celler är **+0,650960 ton TS/ha**. Det är produktkontraster, inte observerad biologisk tillväxt. 20km-block är **inte avståndszoner till kusten**, och de sex blockens olika ålders- och ståndortssammansättning är inte kontrollerad.

`scripts/audit_biomass_geographic_coast_260.py` reproducerar riktiga resultat från #247 och #248 inklusive viktad medelnivå, extrema block och antal positiva block; `audit-biomass-geographic-coast-260.yml` kör detta och publicerar en kontrollerad JSON som artifact.

## Konkret nästkommande kustavståndsanalys (kräver rätt geodata)
Lämplig geodata är ett verkligt **havsområdes-/marinvattenpolygonlager** som fångar fastland och öar i skärgården, inte generellt NMD-vatten där insjöar och vattendrag kan sammanblandas med havet. SMHI:s `Havsomraden_2016.zip` (SVAR2016) är en konkret kandidat: https://www.smhi.se/data/sok-oppna-data-i-utforskaren/havsomraden-svar2016 . SMHI:s källbeskrivning anger särskilda användningsvillkor som kan förutsätta avtal med Lantmäteriet. **Ingen vidare användning eller distribution av denna fil ska antas tillåten förrän villkoren har verifierats.** Även käll-CRS och komponenternas upplösning måste verifieras från faktisk filheader.

När rätt geodata finns:
1. Verifiera käll-CRS, licens, geometri och upplösning; reprojicera **hela havspolygonen** till faktisk EPSG:3006. Använd aldrig transformerade bounds som ersättning för geometritransformation.
2. För varje identisk skogscell beräkna **kortaste horisontella avståndet till havsstrand**, inklusive skärgårdens öar. Redovisa 0–1, 1–3, 3–10, 10–25 samt >=25 km. Kontrollera havs-/sjöavgränsning.
3. Separera 2015–2018 och 2018–2025, alltid på samma celler. Beräkna produktvärden, kontraster, trädslag, SIS och åldersstruktur per avståndszon; cellantal och separata geografiska 20km-block.
4. Pröva *icke-linjärt samband* (t.ex. maximum i mellanzon) mot linjärt och inget samband, med blockvalidering och utan att efterhandsvälja avståndsklasser efter resultatet. Kontrollera trädslag, SIS, befintlig biomassa, avverkning och åldersfördelning. Modellerad ålder 2025 får endast vara retrospektiv diagnostik.
5. Kustvindspåverkan kräver egen proxy/mätning för exponering (öppen sektor, fetch, vindklimat och skogens topografi). Kort havsavstånd ensamt är **inte bevis på vindexponering**.
6. Faktisk biologisk biomassaförändring förutsätter tidsmässigt och komponentmässigt jämförbara produkter eller oberoende fält- och tillväxtdata. Skilj den bedömningen från råa modellproduktdifferenser.

## Vetenskapligt beslut
**GÅ VIDARE med geodata och kusttest; STOPPA påståenden om högre/lägre faktisk skogstillväxt enbart från SGD2–SGD3-produkter.** Första resultatet är redan verkligt och visar geografisk heterogenitet, men den egentliga kusthypotesen är ännu oprövad. Begränsat piloturval; inga kommuntotaler.
