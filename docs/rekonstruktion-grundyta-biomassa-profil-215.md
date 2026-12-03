# PR #215 – Sambandet mellan grundyta och två biomassaraster på exakt samma skogsceller

## Verifierat efter mergad PR #214

Av de **183 407** biomassakällcellerna i EPSG:3006 (25m) har **132 527** samtidigt giltig SIS tall, SIS gran, total grundyta omdrev2, DGV2015 och SGD2-DGV. Det är **8 282,9375 ha** eller **72,26 %** av det ursprungliga, **icke-representativa systematiska piloturvalet**. Detta har mätts som en verklig cellvis intersektion, inte beräknats från delandelar.

De 132 527 cellerna är: **131 723** utan registrerad avverkning 2011–2018, **81** med registrerad 2011–2015, **723** med registrerad 2016–2018 och **0** med registrerad i båda perioderna. Avsaknad av registrering bevisar inte utebliven avverkning.

## Motivering

De verkliga Riksskogstaxeringsprovytestesterna i #210–213 visar att total grundyta fungerar som en robust regressionsvariabel när **Marklund-beräknad** biomassatäthet predikteras från beståndsegenskaper. Men en sådan provytemodell får inte transporteras till Luleås raster innan vi kontrollerat **vad samma grundyteraster faktiskt samvarierar med på de samma cellerna**. Vi har dessutom ännu inte definitivt verifierat att det nedladdade äldre omdrev2-ZIP:ets numeriska råvärden är exakt samma som officiella tjänstens grundyta i **m²/ha**.

## Verklig diagnostik i PR #215

`scripts/pilot_same_cells_2015_species_biomass_189.py` utökas med `--basal-biomass-same-cells`. Källinläsningen är oförändrad: **EPSG:3006**, 25m samma målgrid, full WarpedVRT-reprojicering från originalgrid, verifierad NMD2018-skogmask och exakt femvariabelmask från #214.

- Gruppera omdrev2-totalgrundytans **råvärde** (ingen ogrundad fysisk m²/ha-tolkning) i fasta intervall: `0–5, 5–10, 10–15, 15–20, 20–25, 25–30, 30–40, ≥40`.
- Inom **varje** intervall och registrerad avverkningsklass: beräkna cellantal/ha, medelråvärde för grundyta samt medelvärdet för **2015 års modellerade biomassatäthet** och **2018 års SGD2-modellerade biomassatäthet** på exakt samma celler.
- Skillnaden mellan 2018 års och 2015 års modellvärde redovisas som **skillnad mellan två GIS-modellprodukter**, inte som uppmätt treårig tillväxt eller orsakad avverkningsförlust.
- Validera att samtliga råvärdesintervall och avverkningsklasser **summeras exakt till 132 527** celler och att delklassernas antal stämmer med #214:s verkliga källräkning.
- Publicera endast **aggregerade binmedel** utan rastercellkoordinater eller provytelokaliseringar: `docs/data/biomass_basal_vs_biomass_same_cells_215.json`. GitHub Actions utför reell rasterkontroll och checkar in resultaten på PR-grenen **före merge**.

### Viktiga tolkningsgränser

1. Resultaten gäller en **geografiskt systematisk provpopulation**, inte all skog i Luleå.
2. Det är en **inom-raster-produktjämförelse**, inte en oberoende fältvalidering av biomassa, grundyta eller kolförråd.
3. 2015 och 2018 års biomassaprodukter kan skilja sig genom källa, modell, skanningsdatum eller indata. Deras differens får **inte** kallas tillväxt/avgång utan oberoende tids-/produktkontroll.
4. Tillgång till giltiga SIS- och DGV-råvärden bevisar inte att GIS-SIS har verifierad fysisk enhet/tidsanknytning, eller att DGV är den kvadratiska Dq. **Ingen stamantalsskattning från G/DGV** görs.
5. Ingen egentlig provytebaserad Marklundmodell appliceras på kartans 25m-celler; inga modellvikter, biomasstatistik för hela kommunen, historisk rekonstruktion 2003–2018 eller biomassav2 skapas.

**Nästa beslutssteg:** Pröva om grundytaråvärdets variation är rimlig mot de två biomassamodellernas värden på samma celler. Därefter verifiera fysisk skalning och geografisk/tidsmässig överförbarhet innan någon modell kan användas som fysisk biomassa.
