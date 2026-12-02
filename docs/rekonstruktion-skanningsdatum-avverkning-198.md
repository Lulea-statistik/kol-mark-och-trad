# PR #198 – Verkliga SKS-avverkningsdatum och SGD2 omdrev2-skanningsmetadata på samma biomassaceller

## Utgångspunkt: resultat från PR #197

PR #197 är mergad och filen `docs/data/biomass_two_factor_harvest_controls_197.json` finns verifierad på `main`.

Resultaten av tvådimensionell kontroll (modellgranandel och modellerad volym 2015) var:

| Registrerat avverkningsår | Antal celler | Endast granandel, modellproduktdifferens ton TS | Granandel + 2015-volym, modellproduktdifferens ton TS |
|---|---:|---:|---:|
| 2016 | 17 | −47,29 | −43,47 |
| 2017 | 193 | −174,25 | −140,66 |
| 2018 | 1 002 | −7 436,78 | −7 158,57 |

Alla 1 212 avverkningsceller kunde jämföras efter båda kontrollfaktorerna. Kontrollgruppen omfattade 182 094 celler. **Inget av talen är uppmätt eller skattad faktisk avverkad biomassa.** 2015/2018 är olika rastermodeller och kontrollen är inte matchad efter ålder eller platsbundet ståndortsindex.

## Etapp 5 – explicit daterad tidsordning

Det finns redan en oberoende daterad datakälla i projektet:
- **Skogsstyrelsens utförda avverkningar**, fält `Avvdatum` (inte `Arendear`).
- **Skogsstyrelsens omdrev 2 laserskanning** via källdaterade geografiska **2,5 km metadataindexpolygoner**, inkl. `Datum`, `Omdrev` och `Indexruta`.
- **Den faktiska gemensamma EPSG:3006 25m-cellpopulationen** som används för 2015 års artvolymer, biomassaprodukterna 2015/2018 och NMD2018-skogmask.

Vi bygger skanningsdatumindexet från **verkliga geometrier**, där överlappande indexpolygoner får **okänt datum**. Vi rasteriserar även verkliga avverkningspolygoner och skapar en **tillfällig tvåbands flaggraster** på exakt samma CRS, affine transform, storlek och pixelstruktur som den befintliga avverknings-/biomassa-tidslinjen. Ingen enbart transformerad bounding box används som substitut för rasterbearbetning. Inget geopandas används.

För **exakt samma** skogsceller med giltig biomassaprodukt 2015/2018, 2015 års trädslagsraster, utan odaterad registrerad avverkning och med en enbart registrerad avverkning **2016, 2017 respektive 2018** delar vi upp varje årsgrupp i:

1. **Laserskanning före registrerat avverkningsdatum**, utanför ±30-dagarsgränsen.
2. **Laserskanning efter registrerat avverkningsdatum**, utanför samma gräns.
3. **Datum nära varandra (±30 dagar), flera eventklassningar eller odaterad avverkningsuppgift**.
4. **Giltigt metadata-datum men ingen klassificerbar händelseflagga** (kontrollfall för osäkerhet).
5. **Saknat eller tvetydigt datum för omdrev 2-skanning**.

Samtliga grupper måste summera exakt till de verifierade **17 + 193 + 1 002 = 1 212** cellerna. Vidare måste varje tidsklass återskapa **samma modellerade biomassasumma 2015 och 2018** som den befintliga PR #195-källan, utan omdefinierade celler eller imputation.

## Viktig skillnad mellan skanningsdatum och modellens observationsdatum

**Metadataindexets `Datum` är ett datum för laserskanning, inte bevis för den faktiska SGD2-biomassamodellens ingående rastercell och inte datum för SLU Skogskarta 2015.** Metadataindexet har 2,5 km geografiska ytor och kan innehålla flera överlappande datumspår.

Till dess att det kan verifieras att den faktiskt använda modellen bygger på detta skanningstillfälle får resultatet endast heta:
**`SKS Avvdatum i förhållande till SGD2 omdrev2 laserskanningsmetadata`**.

Även där avverkning enligt metadata sker före skanning är en stor negativ modellproduktdifferens **inte lika med faktisk avverkad biomassa**, eftersom tillväxt, gallring, föryngring, intensiv avverkning, kvarvarande biomassa, datumfel, modellskillnader och faktisk observationstidpunkt är okända.

## Filer och automatisk verifiering

- `scripts/analyze_real_harvest_vs_sgd2_scan_dates.py` kompletteras med **valfri tillfällig flaggrasterutgång**, strikt märkt som 2,5 km metadata och **inte** modellens observationstid.
- `scripts/pilot_same_cells_2015_species_biomass_189.py` kan ta en valfri `--scan-flags` och stratifiera exakt samma giltiga biomassaceller och årsvisa avverkningshändelser.
- `scripts/audit_biomass_harvest_scan_timing_198.py` kräver de faktiska per-årscellerna, fullständigt klassupplägg, numerisk cell-/massavstämning och uttryckliga säkerhetsflaggor.
- `docs/biomass-trend.html#harvest-scan-timing` visar datumklassernas antal celler i ett staplat diagram och en tabell, inte biomassaförändring eller avverkat virkesuttag.
- Realdatakörningen hämtar officiell scanmetadata och riktiga SKS-avverkningspolygoner, verifierar identisk **25m EPSG:3006-grid** och publicerar endast aggregerad `docs/data/biomass_harvest_scan_timing_198.json` **i PR-branchen före merge**. Originala rastrar och avverkningspolygoner publiceras inte. Fel i fjärrdataåtkomst får inte ersättas med syntetiska slutsiffror.

## Faktormatris och nästa steg

Daterad avverkningshändelse är fortfarande **Delvis**: själva kalenderårskontrollen och metadata-datering har nu fler kontroller, men ingen biomassa avverkad i ton TS eller kvantifierad föryngrings-/mortalitetsprocess har modellerats. Beståndsålder och platsbunden bonitet återstår.

**Faktisk avverkad biomassa per år = Nej**, och ingen **v2** skapas. Nästa steg är att pröva samma-cell-support för beståndsålder och ståndortsindex, med explicit respekt för de historiska produkternas dateringsosäkerhet. Nya årskurvor ska inte skapas utan verifierad ålder och tillväxtfunktion.
