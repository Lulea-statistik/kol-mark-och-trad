# PR #197 – Gemensamma kontrollceller efter trädslag **och** modellerad volym 2015

## Verifierat efter PR #196

PR #196 är mergad och JSON-filen `docs/data/biomass_harvest_model_discrepancy_196.json` finns på `main`.

Resultat i de verkliga datamodellerna (ton TS, **inte avverkad mängd**):

| Registrerat avverkningsår | Celler | Verkligt modellerat värde 2018 | Artgruppsjusterad modellreferens 2018 | Skillnad mellan produkter |
|---|---:|---:|---:|---:|
| 2016 | 17 | 52,49 | 99,79 | −47,29 |
| 2017 | 193 | 924,95 | 1 099,20 | −174,25 |
| 2018 | 1 002 | 885,47 | 8 322,25 | −7 436,78 |

Denna differens bygger på kontrollkvoter från modellerade biomassaraster 2015/2018 och kan **inte** tolkas kausalt som utplockad biomassa eller kalibrerad avverkningsintensitet. Kontrollgruppen omfattade 182 094 celler utan registrerad avverkning 2011–2018, men kan innehålla oregistrerade ingrepp.

## Vad PR #197 tillför

Föregående kontroll höll bara 2015 års modellerade granandel någorlunda lika. Vi använder nu två variabler från **samma originalraster för SLU Skogskarta 2015**:

- Granandel i modellerad tall+granvolym, med **10 intervall om 10 procentenheter**.
- **Modellerad totalvolym 2015**, indelad i 5 explicit fasta intervall av ursprungliga råvärden: `[0,50), [50,100), [100,200), [200,300), [300,+∞)`.

Det ger högst 50 gemensamma art-/volymklasser. För varje klass hämtas referensgruppens **2018/2015-kvot av modellerad biomassa**. En klass kräver minst 30 giltiga kontrollceller och en positiv biomassasumma 2015. Avverkningsceller utan referensstöd redovisas som **omatchade** och får inte tyst extrapoleras.

**Avgörande jämförbarhetstest:** Den artbaserade gamla metoden från PR #196 **räknas om på exakt samma stödjande händelseceller som den nya tvåfaktorsmodellen**. Det betyder att skillnaden mellan deras kontrolljusterade referenser endast beror på ytterligare kontroll för 2015 års modellerade totalvolym, inte på att en metod fått fler/färre avverkningsceller.

`D_modell = Biomassa2018-modell på händelseceller − kontrolljusterad 2018-modellreferens`

Det är fortfarande en **modellproduktdifferens**, inte en observation av skogstillväxt, avverkat virkesuttag eller biologisk effekt av avverkning.

## Datakällor och CRS

Den reala rasteranalysen bygger oförändrat på:
- SLU Skogskarta 2015, modellerad totalvolym, gran/tall/lövandel och biomassa: **källraster EPSG:3006, 12,5m**.
- Skogliga grunddata SGD2 biomassa från omdrev2: **källraster EPSG:3006, 10m**.
- NMD2018 Norrbotten: **EPSG:3006, 10m**, klassmarkörer skapas i originalupplösning innan arealviktad omsampling.
- Daterade verkliga avverkningspolygoner `Avvdatum` 2003–2018 samt projektets tidslinje: **EPSG:3006, 25m**.

Samtliga värden jämförs på exakt **samma 25m EPSG:3006-cellgrid** efter fullständig rasterreprojicering. NoData blandas inte med noll. Populationen är fortfarande ett **icke-representativt systematiskt piloturval**, inte en kommunskattning och inte samma population som v1.

## Kvarstående viktiga antaganden

Vi har matchat artandel och startvolym, men **inte** följande:
- Beståndsålder och åldersberoende tillväxt.
- Faktiskt cellvis ståndortsindex/bonitet.
- Närliggande markförhållanden, geografisk plats, gallringshistoria eller mortalitet.
- Skanningsdatum för det SGD2-raster som använts i jämförelsen mot verkligt datum för respektive `Avvdatum`.
- Källprodukternas eventuella metodskillnader, biomassakomponenter och modellfel.

För 2018 års avverkningar kan skanningen ha gjorts **före** avverkningen. För dessa celler skulle man inte förvänta sig att modellen 2018 nödvändigtvis ska avspegla en efter-avverkning-situation. Detta måste kontrolleras med datumuppgifter innan negativ modellproduktdifferens ens får övervägas som underlag för faktisk avverkad mängd.

## Implementering och publicering

Ny modellkontroll `scripts/audit_two_factor_harvest_controls_197.py` och nytt separat diagram i `docs/biomass-trend.html#two-factor-harvest-control`. Realdatatestet omberäknar de verkliga art-/volym-/biomassarastren och avverkningsurvalen, reviderar exakta gruppantal och ser till att gamla och nya metoden jämför **samma händelseceller**.

**Verifierad JSON checkas in i PR-branchen före merge** som `docs/data/biomass_two_factor_harvest_controls_197.json`. Inga nya historiska biomassaraster publiceras, ingen v2 tas fram och statusen *Faktisk avverkad biomassa per år* är alltjämt **Nej**.

## Nästa etapp

Verifiera geografiskt kopplad **Skogsstyrelsen omdrev2-skanningsdag** relativt avverkningsdatum `Avvdatum` på samma matchade cellpopulation, med särskild hantering av datumosäkerhet. Därefter pröva daterad beståndsålder och platsbundna ståndortsindex. Endast när dessa faktorer och den verkliga volym-/biomassakomponenten harmoniserats kan någon faktiska avverkade ton torrsubstans skattas på ett vetenskapligt försvarbart sätt.
