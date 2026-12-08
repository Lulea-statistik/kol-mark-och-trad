# #254 – Verkligt överlapp: SLU modellerad ålder 2010 på exakt samma skogsceller som M1–M3

## Leverans
Den redan arkiverade originalfilen `lulea_forest_age_2010_source_crs_clip.tif` från [GitHub Release forest-age-lulea-2010-v1](https://github.com/Lulea-statistik/kol-mark-och-trad/releases/tag/forest-age-lulea-2010-v1) laddas ner i den **befintliga realdatakörningen** #189. Kontroll med officiellt arkiverad SHA256SUMS sker före analys.

Källfilens rasterheader ska verifieras: **EPSG:3021, 25 m, ett band, explicit NoData, identisk numerisk skala**. `WarpedVRT` genomför faktiskt full rastergridreprojicering till det befintliga analysgridet **EPSG:3006/25 m**, med närmaste granne för kategorisk/årtalad ålder, inte bara transformerade hörn.

## Exakt målpopulation och analytisk avgränsning
Det nya `HistoricalAge254`-objektet anropas från **samma fönster, rastermasker och indata** som `Decision248.add`. De 75 423 cellerna bestäms av det tidigare gemensamma skogsurvalet, inga registrerade avverkningar 2003–2025, giltiga modellerade 2025-åldersraster, SGD3-värden och 2025-daterat officiellt skanningsindex. Åldern **2025 används här endast för att återge samma existerande #248-mask**, och inte som historiskt tillgänglig prediktor. Indexdateringen är inte verifierat pixeldatum för biomassarastret.

Detta steg räknar verkligt, från 2010 års ålderspixlar:
- Giltiga värden (>0 och <300) på M1–M3:s 75 423 celler;
- Separata noll-, negativa-, NoData/NaN- och extrema (>=300) värden;
- Åldersfördelning 0–19, 20–39, 40–59, 60–79, 80–99, 100–139, 140–199 och 200–299 år;
- Geografisk fördelning av täckning i verkliga 20 km-block;
- Samma population, exakt 25 m-grid, och summeringsinvarianter.

Resultatet lagras som `docs/data/biomass_real_age2010_overlap_254.json` först efter en **grön realdatakörning**, och publiceras även som Actions-artifact. Det är ingen på förhand påhittad överlappningsandel.

## Tolkning och nästa beslut
Även om täckningen blir hög visar det endast att historiskt modellerad 2010-ålder *kan* vara en kandidat för senare åldersberoende biomassatillväxt. Det bekräftar **inte** fältålder, biomassakomponenters jämförbarhet, 2015–2025 års fysiska nettotillväxt eller biologisk felmarginal.

En ytterligare viktig urvalsbegränsning är att #248-pilotmasken själv kräver att åldersprodukter **från 2025** är giltiga. Det ger ett retrospektivt analysurval. En prospektiv tillväxtmodell får därför i separat utvärdering definiera en ny **endast historiskt tillgänglig** cellmask. Vi ska inte anta att #248-masken är en framtidssäker populationsdefinition.

### Beslutsgrind
Ingen M4/M5 eller fysisk v2 antas. Efter verklig täckningskontroll granskas om 2010-åldersproduktens ålderssemantik, osäkerhet och tidsrelevans räcker för en oberoende modelleringsplan med SIS, trädslag och registrerade skogshändelser.

**Mergevillkor:** Github Actions syntetisk kontroll + originalfilens checksumma + verklig rasterkorsning + exakt 75 423 maskceller + publicerad rapport i PR.
