# PR #216 – Förhindra falskt fel när realdatajobb publicerar resultat parallellt

## Vad hände i #215?

Källa: GitHub Actions-körning **47123936419**, `quick` slutfördes med **success**. `real` beräknade verkligen resultatet för **132 527** celler och passerade kontrollen av resultatfilen. Efter detta avbröts det sista steget **"Commit only audited five-product basal and biomass aggregate"** med:

```text
! [rejected] HEAD -> analysis/basal-biomass-same-cells-215 (fetch first)
error: failed to push some refs to 'https://github.com/Lulea-statistik/kol-mark-och-trad'
```

En annan uppdatering till samma PR-gren skedde under det långa realdatajobbet. Resultatcommit från den äldre lokala checkouten kunde då inte fast-forward-pushas. **Detta var ett Git-synkroniseringsfel, inte ett misslyckat rastertest.** Den fullständiga, riktiga `docs/data/biomass_basal_vs_biomass_same_cells_215.json` finns verifierat på `main` efter mergad PR #215.

## Den faktiska åtgärden

Tidigare hade nio successivt framtagna aggregerade resultatfiler varsitt `git push origin HEAD:refs/heads/$HEAD_REF` i den stora realdata-workflowen `.github/workflows/pilot-same-cell-species-biomass-189.yml`.

#216 introducerar ett enda återanvändbart hjälpskript `scripts/push_pr_result_with_rebase_216.sh` och låter **samtliga nio** publiceringssteg använda det:

1. Försök vanlig fast-forward `git push`.
2. Om en annan uppdatering finns: `git fetch` för den **faktiska** PR-grenen och `git rebase` av egna granskningscommits på den nya HEAD-punkten.
3. Försök på nytt, **maximalt fyra försök**, med tydlig diagnostik.
4. Vid konflikter avbryts `rebase`; arbetsflödet får ett riktigt fel. **Ingen force-push**, inga automatiska konfliktlösningar som skriver över andras analys, och ingen tyst förlust av resultatfil.
5. Resultaten kontrolleras fortfarande med `git show HEAD:<fil>` efter push och publiceras endast efter godkänt rastertest.

Detta hanterar synkroniseringskollisioner vid normal parallell redigering utan att ändra källmodell, data, analysmasker eller metod.

## Vetenskapligt resultat påverkas inte

#215:s faktiska GIS-analys visade exempelvis för celler utan registrerad avverkning 2011–2018:

- I grundyteråvärde **0–5**: 2 940 celler, modellerad biomassatäthet 2015 **29,28** och 2018 **19,15**.
- I **20–25**: 26 307 celler, 2015 **87,80** och 2018 **94,25**.
- I **≥40**: 1 026 celler, 2015 **193,05** och 2018 **225,55**.

Biomassorna är **modellproduktvärden, inte oberoende fältvägd biomassa eller verifierad tillväxt**. Grundytans *råvärde* är inte källverifierat som numeriskt likvärdigt med officiell fysisk m²/ha i den specifika nedladdade omdrev2-filen. Inga ändringar av gränser, EPSG:3006-målgrid, NMD2018-skogmask, SIS, grundyta, diameter eller biomassa ingår i denna PR.

## Test

`bash -n` verifierar skriptets syntax i befintligt `quick`-jobb. Arbetsflödets `real`-jobb kör den existerande fullständiga källdatavalideringen. En lyckad realdatakörning efter uppdateringen ska visa både faktiskt resultat och verifierad publicering, även när en annan PR-commit hinner före. Vid verklig Git-konflikt ska arbetsflödet däremot markera fel, inte dölja det.
