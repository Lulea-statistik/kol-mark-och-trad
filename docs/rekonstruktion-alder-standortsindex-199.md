# PR #199 – Underlagsgrind för beståndsålder och ståndortsindex

## Vad vi har lärt oss från PR #197 och PR #198

PR #197 har mergats; tvådimensionell kontroll för modellerad granandel och modellerad volym 2015 ger en modellproduktdifferens för 2018 års avverkningsceller på omkring **−7 159 ton TS**. Detta är inte faktisk avverkad mängd.

PR #198 är fortfarande öppen men har klarat sitt realdatatest. Den verkligt incheckade temporala JSON-diagnosen i PR-branchen anger för samma **1 212 avverkningsceller**:

| Registrerat avverkningsår | Celler | Skanning före avverkning | Skanning efter avverkning | Inom ±30 d / flera tidsflaggor |
|---|---:|---:|---:|---:|
| 2016 | 17 | 0 | 17 | 0 |
| 2017 | 193 | 0 | 193 | 0 |
| 2018 | 1 002 | 0 | 22 | 980 |

**OBS:** Detta jämför `Avvdatum` med **SGD2 omdrev2:s 2,5 km laserskanningsmetadata** – inte säkert med det faktiska SGD2-biomassarastrets observationsdag. Den mycket höga osäkerheten för 2018 innebär att våra negativa modellproduktdifferenser **inte** får omräknas till avverkad biomassa eller kalibrerad avverkningsintensitet. Den geografiska kopplingen är utförd på samma 25m EPSG:3006-rutnät, men underlagens semantiska tidssamband är ännu inte oberoende bekräftade.

## Syftet med detta fristående steg

Nästa prioritet är beståndsålder och platsbunden bonitet. Tidigare arbete har identifierat men ännu inte tidsvaliderat flera historiska proxyvariabler:

1. Modellerad höjd och diameter **2015**.
2. Modellerad höjd och diameter i **SGD2** omdrev 2, med inte slutligt kopplat observationsdatum.
3. Två olika modellerade trädslagsvisa åldersprodukter för **2025**.
4. SGD2:s SIS-raster för **tall** och **gran**, där källans generationsår och fysiska indexdefinition/enhet inte är oberoende verifierade.

Dessa källor är inte utbytbara. Höjd och diameter är inte beståndsålder; **2025 års åldersprodukt är inte en observation av 2015 eller 2018**, och SIS är inte årligen realiserad nettoökning av biomassa.

## Konkret implementation

`scripts/audit_age_site_index_readiness_199.py` sammanför två redan oberoende metadatarevisioner:

- `scripts/audit_historical_age_covariate_sources.py`: åtta originalprodukter/proxykandidater.
- `scripts/audit_sgd2_2015_growth_inputs.py`: nio originalprodukter, inklusive två SIS-raster.

De riktiga GeoTIFF-källornas CRS, band, nodata och originalupplösning granskas med fjärr-GDAL range requests; HTTP-fel blir uttrycklig **ej verifierad åtkomst**, aldrig påhittad geodata och aldrig bevis på att produkten inte existerar.

Gemensam **verifierad readyness-tabell** med tio unika källor lagras i `docs/data/biomass_age_si_readiness_199.json` och visas på `docs/biomass-trend.html#age-site-readiness`. Den skiljer för varje källa:

- metadata kan läsas från verklig källfil eller inte,
- källans nominella år (2025 där detta faktiskt är känt),
- ursprungligt käll-CRS och rasterstorlek,
- **nej** till användning som kalibrerad historisk biomassatillväxt utan ålders- och SI-validering.

Resultatfilen checkas in **i samma PR-branch** efter ett godkänt realdatajobb; endast aggregerad revisionsmetadata publiceras, inga original-GeoTIFF.

## Fortfarande INTE färdigt

**Detta är en käll- och datumgrind, inte ett nytt biologiskt modellsteg.** Vi har ännu inte undersökt ålders-/SIS-pixelvärden på de **183 407** identiska 25m skogscellerna, och det vore ohederligt att redovisa cellvis ståndortsindex eller åldersbaserad biomassakurva nu. Fullständig rasterreprojicering för denna tänkta pixelanalys är därför uttryckligen ännu **inte utförd**.

Nästa beroende blir att:
1. säkerställa källversion, år och fysisk semantik för tall-/gran-SIS;
2. hitta beståndsålder daterad nära 2015/2018, alternativt oberoende fält-/provytedata för ålderskalibrering och kända föryngringsår;
3. först därefter lägga ålder och SI i samma geometri och modelleligibla urval, med native CRS verifierad, **fullständig rasterreprojektion till EPSG:3006 25m**, separat NoData och tidsmässigt korrekt avverkning;
4. testa tillväxt som funktion av **trädslag × ålder × bonitet × händelsehistorik**, och redovisa konfidens/osäkerhet innan faktorns status blir **Ja**.

Statusmatrisens **Beståndsålder och åldersberoende tillväxt = Nej** och **Cellernas verkliga ståndortsindex = Nej** är därför avsiktligt oförändrade. Ingen historisk v2 och ingen avverkad biomassa produceras.
