# PR #203 – Grundyta och diameter på exakt samma biomassaceller

## Status efter #202

PR #202 är mergad. Marklund (1988) och Petersson (1999) är relevanta för en biologisk biomassamodell, men funktionerna beskriver i huvudsak **enskilda träd och avgränsade fraktioner**. En rastercells modellerade medeldiameter kan inte okritiskt användas som individuellt träd och multipliceras upp till hektar. Det föregående syntetiska icke-linearitetstestet är därför endast metodkontroll, inte en Luleåskattning.

PR #201 är vid skapandet av denna PR fortfarande **öppen**, även om dess första realdatatest lyckades. SI-resultatet ska inte antas publicerat på `main`.

## Ny verklig kontroll: samma 183 407 celler

Den befintliga verkliga 25-meterspiloten (SLU Skogskarta 2015 + SGD2 2018, trädslags-/totalvolym 2015, 2018 års NMD-skogsmask och Skogsstyrelsens riktiga `Avvdatum`-tidslinje) kompletteras med tre faktiska strukturprodukter:

1. **Grundyta omdrev 2** via officiella Skogsstyrelsen Atom-flödet `SGDGrundyta_omdrev2.xml` och Norrbottens länsarkiv `sks_Grundyta_omdrev2_25.zip`, med exakt verklig GeoTIFF-medlem.
2. **Modellerad DGV från 2015**: `https://gis.slu.se/data/slu_forest_map/2015/data/DGV_leaf.tif`.
3. **Modellerad DGV från SGD2**: `https://gis.slu.se/data/slu_skogliga_grunddata/SGD2/data/SGD2_DGV.tif`.

Inga nya ursprungsfiler publiceras. Raster läses från sina faktiska original, där källornas CRS, band, NoData, scaling och ursprunglig upplösning granskas. Samtliga numeriska rastervärden omsamplas **på den gemensamma EPSG:3006 25m-rutnätsgeometrin via riktig `WarpedVRT`**, inte genom att bara översätta bounds/hörn. NMD2018:s kategorier klassificeras i native 10m-grid **före** arealbaserad målgrid-omräkning.

På de exakt **183 407 ursprungligen giltiga biomassacellerna** summeras:
- antal celler med giltiga/ogiltiga rastervärden för respektive strukturvariabel,
- antal med giltiga grundyta och SGD2-DGV samtidigt samt med alla tre rasterprodukter,
- medel och standardavvikelse av de faktiskt lästa **råvärdena** per produkt,
- giltig rådatatäckning i samma fyra registrerade avverkningsgrupper som tidigare.

Alla strukturskikt är **tilläggsvariabler**. Saknad/ogiltig grundyta eller DGV får **inte** förändra nämnaren eller den tidigare analyserade biomassapopulationen. Det tredubbla gemensamma urvalet redovisas tydligt och separeras från de ursprungliga 183 407 cellerna.

## Den centrala matematiska metodgränsen: DGV är inte automatiskt Dq

Grundyta (G) och kvadratisk medeldiameter (Dq) kan under **korrekt fysisk definition** användas för en skattning av stamantal/ha genom:

`N = 4 G / (π × Dq²)`

med G i m²/ha och Dq i meter. **Men DGV är inte utan vidare lika med Dq**, och för projektets specifika rastervariabel är denna identitet **inte verifierad**. Inte heller är projektets källfiler ännu oberoende verifierade avseende korrekt grundyteskala, observationsdag och eventuell modellbias.

Därför räknar denna PR **inte** ut stamantal med `G/DGV²`. Inte ens ett välbestämt stamantal och en modellerad medeldiameter räcker för att återskapa individfördelningen i en icke-linjär biomassafunktion. Till detta behövs åtminstone trädslagsvis diameterspridning eller en självständigt kalibrerad beståndsmodell, plus tillväxt, mortalitet, gallring och återväxt.

## Automatiska spärrar och publicering

- `scripts/pilot_same_cells_2015_species_biomass_189.py --basal-diameter-same-cohort` läser ytterligare verkliga GIS-produkter på exakt samma 25m-biomassaceller och skapar en strikt avgränsad QA-del.
- `scripts/publish_basal_dgv_same_cohort_203.py` verifierar exakt 183 407 celler, års-/avverkningspartitioner, sammanfallande giltighet och käll-/tolkningsspärrar.
- Befintliga GitHub Actions `pilot-same-cell-species-biomass-189.yml` utökas med kontroller och checkar enbart `docs/data/biomass_basal_dgv_same_cohort_203.json` in i själva PR-branchen **efter lyckad realdatakörning**, inte en separat bot-push efter merge.
- Ny `docs/biomass-trend.html#basal-diameter-same-cohort` visar antal celler och råvärdesmedel i tabell. Alla värden hämtas från verifierad verklig JSON.

**Explicit uteslutet:** Beräknade stamantal/ha, trädens individuella diameterfördelning, åldersberoende tillväxt, faktisk avverkad mängd, nya tidsserier 2003–2010, v2 eller antagandet att 2010 är facit. Detta är ett strukturellt indata-/täckningstest för senare kalibrerad tillämpning av biomassafunktioner.

## Nästa metodsteg

Verifiera officiell DGV-definition och grundytans fysiska enhet samt datering. Undersök om bestånds- eller provytedata (t.ex. Riksskogstaxeringens urval, med dess representativitets- och sekretessbegränsningar) kan användas för en **trädslagsvis stamantal-/diameterfördelningsmodell** på relevanta ålders-/bonitetsklasser. Först därefter kan Marklunds/Peterssons ovanjordiska komponentfunktioner bli en meningsfull kandidat för historisk tillväxtberäkning.
