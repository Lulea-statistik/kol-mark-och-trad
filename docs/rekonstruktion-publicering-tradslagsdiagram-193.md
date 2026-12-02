# PR #193 – Checka in den verifierade JSON-filen innan merge

## Observerat publiceringsproblem

**PR #192 har mergats**, men `docs/data/biomass_species_weight_sensitivity_190.json` saknades fortfarande i `main` vid uppföljning. PR #192:s tester verifierade att den ursprungliga riktiga rasterkörningens artefakt **går att läsa och validera** – inte att den efterföljande publiceringen på `main` faktiskt var klar. Diagramsektionen i `docs/biomass-trend.html#species-weight-sensitivity` kan inte visa några värden utan denna exakta JSON.

## Ny lösning: publicera redan i PR-branch

Workflow `.github/workflows/checkin-verified-species-193.yml` körs när denna PR skapas:

1. Checkar ut **det faktiska PR-huvudet** i samma repo, inte GitHubs tillfälliga merge-commit.
2. Verifierar att verkliga GitHub Actions-körningen **#46876440500** är **completed/success**.
3. Hämtar **endast** dess artefakt `real-same-cell-historical-species-sensitivity-190`, utan nya nätverksberoende NMD-, SLU- eller Skogsstyrelsen-nedladdningar.
4. Kör tidigare granskade `scripts/publish_real_species_sensitivity_192.py` som kontrollerar dataformat, geometri/CRS, **164 281** matchade 25m-celler, **163 101** utan registrerad avverkning 2011–2018, scenarier och att **2010 inte använts som facit**.
5. Checkar in **bara** aggregerat `docs/data/biomass_species_weight_sensitivity_190.json` i **samma PR-branch**, så att den finns synlig i *Files changed* och följer med vid normal merge. Ingen separat, tidskritisk bot-push till `main` krävs.
6. Verifierar efter commit med `git show HEAD:docs/data/biomass_species_weight_sensitivity_190.json` att filen verkligen finns med i det faktiska PR-committrädet. Om behörighet att pusha till PR-branch saknas **misslyckas Action**, i stället för att rapportera en falsk publicering.

## Datatolkning

De nya diagrammen visar fortfarande bara **illustrativ känslighet** för val av modellerad gran/tall-andel på en begränsad gemensam pilotpopulation. Årligt netto och omräkning till ton TS är **antaganden**. Äldre 2010-modellens artandel är osäker historisk referens och **inte verkliga provytors trädslag eller faktisk biomassa**. Cellerna är **inte samma geografiska kohort som v1**; någon numerisk `v2` eller ny historisk biomassaskattning skapas inte.

## Godkännandekriterium före merge

- Workflow-success inklusive `PASS_PR_BRANCH_CONTAINS_VERIFIED_REAL_DATA_FOR_WEB`.
- Exakt JSON-fil synlig i pull requestens ändrade filer med rätt proveniens.
- Efter merge: samma JSON verifierad i `main`. Publicerad webbkarta bör testas separat, eftersom ett lyckat GitHub-jobb inte i sig bekräftar GitHub Pages cache och frontendrendering.
