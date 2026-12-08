# #247 – Ålder, trädslag, ståndortsindex och geografisk stabilitet i gemensam 2015–SGD2–SGD3-jämförelse

## Syfte
#246 bekräftade att **6 830** av de tidigare 89 068 cellerna med giltig SGD3-biomassa och 2025 års laserskanningsindex hade registrerad avverkning mer än 30 dygn före skanningen och mycket stor negativ råskillnad SGD2–SGD3, medan de 75 423 cellerna med båda modellerade åldrarna och utan registrerad avverkning 2003–2025 hade SGD3 endast **+0,65 modellproduktvärdesenheter/ha** över SGD2. Det betyder **inte** att vi har uppmätt 0,65 ton biologisk tillväxt 2018–2025.

## Ny exakt cellvis kontroll
Samma källgrid **EPSG:3006/25m** och samma spatialt systematiska piloturval används. Befintliga `scripts/pilot_same_cells_2015_species_biomass_189.py` öppnar och reprojicerar **hela originalrastergriden** för källprodukterna, samt ålder, SIS och NMD. `scripts/audit_sgd3_nonharvest_age_sis_blocks_247.py` återanvänder exakt `base`, `joint`, registrerade årsbitmasker 2003–2018 och 2019–2025, 2025-års skanningsindex och arkiverat SGD3-raster.

Urvalet måste vara exakt **75 423 celler** och motsvara gamla #239/#244/#245/#246:
- Verkligt giltiga biomassaankare SLU2015, SGD2, SGD3 samt omdrev-3-skanningsindex daterat 2025.
- Giltiga båda modellerade åldrarna 2025 samt båda SIS-källorna (tall/gran) och 2015 års granandel.
- Inga **registrerade** avverkningar 2003–2025. Detta är inte bevis för orörd skog.
- Enbart redan verifierade originalmasker och rastervärden, ingen skattad tillväxtmodell.

På samma celler publiceras samtliga tre modellerade råbiomassamedelvärden och de parade produktdifferenserna:
1. Tallålder 2025: åldersklasser 0–20, 20–40, 40–60, 60–80, 80–100, 100–140, 140–300 år.
2. Granålder 2025: samma klasser.
3. Granandel från 2015 års SLU-volymprodukter: 0–20 %, 20–40 %, 40–60 %, 60–80 %, 80–100 %.
4. **Rå SIS tall** och **rå SIS gran**: [0–5), [5–10), [10–15), [15–20), [20–25), [25–30), [30–40), 40+. **Enheten och jämförbarheten mellan produktens skattningar är ännu inte oberoende validerad; behandlas som råklasser, inte fysisk årsvis tillväxt.**
5. **Rumsliga 20 km-block** i EPSG:3006 på faktiska cellkoordinater, med antal celler och parade råskillnader mellan biomassaprodukterna per block. För block med minst 100 matchade celler redovisas median, min/max och andel positiva/negativa block. Hela block används som jämförelseenheter; **ingen stokastisk oberoende observation per pixel**.

## Begränsningar
- Det tidigare publicerade #245-resultatet visade att SGD3–SGD2-skattningen för yngre modellerade tallåldersklasser var positiv och för äldre nära noll eller negativ. Denna nya analys kontrollerar om samma mönster finns i **rå SIS, trädslagsandelar och geografiska block**; den kan inte tillskriva skillnaderna biologisk tillväxt.
- SLU2025:s modellerade trädslagsålder är **inte ålder vid källankarna 2015/2018**, så dessa strata är senare års uppskattade beståndstillstånd.
- Produkternas biomassakomponenter, år, källmodeller och metodbrott är **inte harmoniserade**. Ett tvärankardifferens kan därför vara förändrad skog, metodskillnad, sample coverage eller samverkan.
- Skanningsdatum är från **2,5 km indexrutorna**, inte från en oberoende verifierad datumrasterband 8 per biomassapixel.
- Det spatialt systematiska 256x256-blockspiloturvalet är **inte en populationsstatistisk kommunskattning**. 20km-analysen redovisar stabilitet, inte oberoende fältvalidering eller blind framtidsprognos.
- **Ingen 2010-biomassareferens används som kalibreringsfacit**, ingen ny biomassamodell v2 byggs.

## Output och QA
Efter verifierad realdatakörning publiceras **`docs/data/biomass_sgd3_nonharvest_age_sis_blocks_247.json`** med kontroller att all strata exakt summerar till **75 423** celler, att geografiska block reproducerar lika många och att alla produkter använder identiska celler. Underlag med koordinater eller ursprungsraster behöver inte publiceras.

## Sedan: beslut om framåträkning
Om modellanalyser visar att det stora 2015–SGD2-lyftet och det nästan obefintliga SGD2–SGD3-lyftet består i äldre klasser och flera geografiska block bör vi först pröva om **modellkomponenter, källålder, digitala skanningsdatum och resamplingmetoder** är jämförbara. Först därefter kan en reell tillväxtmodell kalibreras och **blint** valideras rumsligt mot SGD3 i separata 20km-block. Årsvisa tillväxtsatser från biomassaråskillnaderna är inte vetenskapligt försvarliga före detta.
