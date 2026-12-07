# PR #237 – Exakt överlapp mellan avverkningsfri biomassakohort och redan lästa SIS-/strukturvariabler

## Vad denna PR gör och INTE gör
Projektets nya arbetsregister från [#236](rekonstruktion-arbetsregister-236.md) visade att vi redan har kontrollerat både biomassankarna och SIS, grundyta och diameter på samma EPSG:3006/25m-rutnät, men **inte maskernas exakta skärning** efter avverkningsvillkoret **2003–2018**. Denna PR utför **endast denna återstående cellvisa korsning** med redan öppnade och omsamplade originalraster. Varken SIS-raster, skanningsdatum eller originalmetadata inventeras på nytt. Ingen historisk fysisk biomassaserie eller ny biologisk v2 produceras.

## Tidigare faktiskt verifierade data
- [#235](data/biomass_cellwise_fixed_noharvest_backcast_235.json): **180 126** fasta skogsceller utan registrerade avverkningar **2003–2018**, inom 183 407 gemensamma 2015-/SGD2- och trädslagsceller.
- [#214](data/biomass_sis_basal_dgv_joint_214.json): **132 527** celler med giltiga **SIS tall, SIS gran, grundyta omdrev 2, DGV 2015 och DGV SGD2** i samma 183 407-cellspopulation. Av dessa saknar **131 723** registrerad avverkning **2011–2018**; detta är **inte samma tidsfönster** som #235.
- [#236](data/biomass_backcast_evidence_reconciliation_236.json): beräknat konservativt möjligt **128 442–131 723** för den nya skärningen, **inte** ett uppmätt antal.
- Ursprunglig skogmask från NMD2018 **EPSG:3006/10m** och ursprungliga biomassaraster SLU2015 **EPSG:3006/12,5m** samt SGD2 **EPSG:3006/10m** har redan fullständigt omräknats till faktisk EPSG:3006/25m-grid i `scripts/pilot_same_cells_2015_species_biomass_189.py`. SIS tall/gran är tidigare lästa från officiella länsarkiv i **EPSG:3006/10m**, omsamplade till samma grid. Denna PR återanvänder precis dessa rasterobjekt och maskningar.

## Exakt mätning
```text
U = giltig, identiskt matchad NMD2018-skog + biomassa 2015
    + SGD2-biomassa + 2015 trädslag (183 407 celler)
F = U OCH registrerat avverkningsbitfält 2003–2018 = 0
J = U OCH giltig SIS tall & SIS gran & grundyta omdrev2
    & DGV2015 & DGV_SGD2
K = F OCH J  (exakt ny pixelöverlagring)
```

Den nya `scripts/audit_fixed_joint_growth_sources_237.py` summerar:
- exakta mängder U, F, J, K och `F\J`, `J\F`, avverkningsklassad uteslutning,
- **den fasta mängden K** i hektar (1 cell = 0,0625 ha),
- fem fasta intervall för **2015 års modellerade granandel** inom K,
- antal celler per geografiskt 20 km-block, utan utgivning av koordinater,
- logiska kontrollsummor och jämförelse med rapporterna från #214, #235 och den tidigare matematisk gränsen från #236.

Därmed mäts det exakta K **från verkliga pixelmasker**. Om analysen inte kan nå originalraster eller kohorterna inte stämmer får inget påhittat resultat publiceras.

## Implementation och kvalitetskontroll
1. Nytt källnära maskräknarskript: `scripts/audit_fixed_joint_growth_sources_237.py`.
2. Ny flagga `--fixed-joint-237` i **befintliga** `scripts/pilot_same_cells_2015_species_biomass_189.py`, som redan läser de verifierade grunddata. Flaggan kräver även `--sis-basal-dgv-joint` och `--fixed-backcast-235`.
3. Nytt publiceringssteg `scripts/publish_fixed_joint_growth_sources_237.py` kontrollerar att de tidigare cellpopulationerna verkligen återfinns (183 407, 180 126, 132 527), att skärningen ryms inom det tidigare dokumenterade intervallet, att inga geometriska eller biologiska överdrifter görs och att grupperna summerar.
4. Redan existerande GitHub Actions `.github/workflows/pilot-same-cell-species-biomass-189.yml` kör ett minimalt **syntetiskt enhetstest** och därefter **verklig originalrasteranalys**. Efter godkänd `real`-körning publiceras [`data/biomass_fixed_joint_growth_sources_237.json`](data/biomass_fixed_joint_growth_sources_237.json) på PR-grenen före merge.

## Vad vi fortfarande INTE har verifierat
- Att skogen i alla celler **faktiskt var orörd 2003–2018**: ingen registrerad avverkning är inte bevis för detta.
- Att SIS-råvärdenas **fysiska enhet, definition och produktdatum** är fullständigt verifierade.
- Att modellerad beståndsålder 2025 kan bakdateras till 2015/2018 eller användas som observerad ålder.
- Att Marklund- eller andra modellerade biomassaresultat ger en oberoende verifierad årlig nettotillväxt.
- Att ankarnas biomassa uttrycker exakt samma trädbiomassakomponenter eller enheter.
- Att den nya kohorten är ett representativt kommunurval.

## Nästa STEG efter #237
Pröva **källmässig tidsrelevans för beståndsålder och SIS** och en extern, validerad ålders-/ståndortsberoende förändringsfunktion för dessa faktiska K-celler. Kontrollera enheten innan någon omvandling till ton TS/ha/år. Fortsätt med separata modellbanor från SLU2015 respektive SGD2; 2010-spåret lämnas pausat och v1/#235 bevaras som jämförelsebanor.
