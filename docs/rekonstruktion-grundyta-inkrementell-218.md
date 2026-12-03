# PR #218 – Grundytans extra prediktiva signal i två biomassaprodukter

## Fråga
Förbättras prediktionen av **2015 års modellerade biomassaprodukt** respektive **SGD2 2018 års modellerade biomassaprodukt** när omdrev2-totalgrundytans råvärde läggs till en modell som redan använder totalvolym 2015, granandel 2015, DGV2015 och SIS tall/gran? Detta är **inte** ett test mot fältobserverad sann biomassa och inte en beräkning av tillväxt.

## Exakt population
Återanvänd samma **132 527** femproduktceller som i #214 och #215, på fullt reprojicerat 25 m **EPSG:3006**-grid med NMD2018-skogmask. Separat kontroll för **131 723** celler utan registrerad avverkning 2011–2018. Avsaknad av registrering bevisar inte utebliven avverkning. De övriga avverkade grupperna är för små för att tolkas isolerat i denna etapp. Populationen är en geografisk systematisk pilot, inte kommunrepresentativ.

## Basmodell kontra utökad modell
För varje utfall (2015 respektive 2018) används samma observationer, samma geografiska uppdelning och enkel linjär regression. Basmodellen innehåller intercept, log(1+total modellvolym 2015)/6, granandel 2015, log(1+DGV2015), SIS tall rå/20 och SIS gran rå/20. Utökad modell lägger till omdrev2-totalgrundyta rå/20. Skaldivisioner är **numeriska normaliseringar**, inte verifikationer av fysiska enheter. SIS och grundyta är modellraster med oklar fysisk skala/tidsanknytning. DGV är inte verifierat lika med kvadratisk medeldiameter Dq.

De två utfallen jämförs **var för sig**, inte som observerad historisk förändring. 2015 års kontrollvariabler hålls desamma i båda jämförelserna, med reservation för tidsmässig mismatch mot SGD2. Ingen 2018-årsdiameter används för 2015-utfallet. Inga stamantal beräknas. **Ålder ingår inte** därför att ett samdaterat, fullständigt, verifierat åldersraster inte har etablerats för denna population; analysen kan inte isolera grundytans effekt från oobserverad ålder.

## Geografisk kontroll och numeriska spärrar
25 m-celler tilldelas deterministiskt fem valideringsgrupper via 5 km-gridblock i EPSG:3006. Alla celler i ett block tillhör samma grupp; när en grupp utvärderas tränas modellen på övriga grupper. Intilliggande block buffras **inte**, så rumsligt beroende kan kvarstå och felen kan vara optimistiska. Rapporten innehåller antalet celler i varje grupp, test-RMSE per grupp och vägd total RMSE, samt förbättringen när grundytan läggs till. Positiv förbättring är bättre prediktion av en **modellprodukt**, inte belägg för kausal effekt eller fysisk kolförrådskorrigering.

Rapporten beräknas med ackumulerade momentsummor (X'X, X'y, y'y) per geografisk grupp. Vid för låg populationsstorlek, ofullständiga grupper, singulär/instabil kovariansmatris eller negativt testfel utöver numerisk tolerans: avbryt i stället för att publicera en statistiskt osäker siffra. Alla 132 527 respektive 131 723 celler måste räknas exakt enligt #214.

## Publicering och nästa steg
Endast det verkliga resultatet från GitHub Actions rasterkörning får publiceras till `docs/data/biomass_basal_incremental_218.json`, via säker PR-grensynk från #216, och bara efter källkontroller. Syntetiska data används **enbart i snabbtestet**, aldrig som resultat. Ingen modell-v2, kommunal totalbiomassa, kolförråd eller tillväxtserie skapas.

Nästa vetenskapliga steg, oavsett resultat, är kontroll mot samdaterat åldersunderlag samt oberoende provytedata och officiellt verifierad m²/ha-skala för grundyta innan fysisk modellvalidering kan göras.
