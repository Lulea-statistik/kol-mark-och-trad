# PR #220 – Stabilitetsprovning för två regressionsspår

## Utgångsläge från PR #219
På 132 527 gemensamma skogsceller i **EPSG:3006 (25 m)** gav 2015-modellproduktionen följande geografiska test-RMSE: full modell 11,293; utan volym 16,961; utan diameter 13,275; utan grundyta 11,480. För SGD2 2018: full modell 8,204; enbart grundyta 8,424; utan grundyta 20,546. Det avser **modellprodukter**, inte oberoende vägd eller fältkalibrerad torr biomassa.

## Två spår som inte ska sammanblandas
- **Spår A: SLU biomassa 2015.** Pröva om 2015 års volym och diameter fortfarande bidrar vid grövre geografisk generalisering.
- **Spår B: SGD2 biomassa 2018.** Pröva om omdrev2-totalgrundytans dominans kvarstår utanför de geografiska block där regres­sionen skattats. Detta kan vara ett återgivande av samma skogliga modelleringsfamilj.

Vi utser inte den fullständiga modellen till fysisk slutmodell utan en **geografisk robusthetskontroll**.

## Vad körningen gör
Återanvänder #219:s 18 linjära kandidatmodeller med samma transformationer och **identiska valideringsceller för varje kandidat**. För varje utfallsprodukt och varje populationsvariant görs nu ytterligare blockvis femdelad korsvalidering med **10 respektive 20 km-block**, utöver tidigare 5 km. Indelningen görs direkt från cellernas **verifierade EPSG:3006-koordinater** och har inga buffertzoner. Detta är ett känslighetstest av geografisk delning, inte en oberoende extern testpopulation. Foldandelarna kan skilja sig mycket; rapporten visar dessa och modellkondition. Skulle underlaget inte räcka för numeriskt stabil regressionsanpassning måste testet markera fel, inte fabricera siffror.

Analyseras för exakt samma 132 527 celler och separat de 131 723 utan registrerad avverkning 2011–2018. Avsaknad av registrering bevisar inte utebliven avverkning. Full källreprojicering mot 25m EPSG:3006, skogsmask och NOData-kontroll återanvänds från #214–219. Varken rastervärden, cellkoordinater eller provyteidentiteter publiceras.

## Beslutsunderlag efter realdatajobb
För varje spår och blockstorlek jämförs fullmodell, relevanta borttagningsmodeller och enkla modeller. En kandidat betraktas som **preliminärt robust** om den behåller ungefär samma rangordning och måttligt testfel även vid större block. Även då är modellproduktberoendet obesvarat; lågt testfel i SGD2 är **inte** ett oberoende bevis på verklig biomassa. Tidsmässig överföring till 2003–2018, höjd-/ålder-/stamantalstillgång, basala enheter, SIS-skala, samt regional representativitet återstår.

**Fortsatt spärr:** ingen regressionsmodell exporteras som färdig modell, ingen modell-v2, inga kolförrådstal och ingen årlig förändring 2003–2018 beräknas i PR #220. Realdataresultatet sparas först efter godkänd GitHub Actions-kontroll i `docs/data/biomass_spatial_stability_220.json`. Om realjobbet inte kan verifiera både population och stabilitet får PR inte mergas som godkänd beräkning.
