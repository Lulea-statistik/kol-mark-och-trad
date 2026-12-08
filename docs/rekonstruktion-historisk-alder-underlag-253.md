# #253 – Välj tidsmässigt giltiga indata innan nästa biomassamodell

## Faktiskt beslutsunderlag
Efter #252 har vi redan dokumenterade potentiella biologiska rimlighetskontroller och 2025-modelltester. **Nästa konkreta framsteg är att skapa ett verifierat historiskt åldersunderlag på samma celler, inte nya SGD3-regressioner.**

Detta steg räknar de redan verifierade analysurvalen utan GIS-omkörning:

- **130 623** celler: #237:s fasta gemensamma 2015-/SGD2-/SIS-/struktururval, utan registrerad avverkning 2003–2018.
- **120 344** av dessa: båda SLU:s modellerade 2025-åldersraster giltiga (#238).
- **109 651** av dessa: inga registrerade avverkningar 2019–2025 (#239). Det är ingen garanti för orört bestånd.
- **75 423** celler: separat exakt M1–M3/SGD3-benchmark enligt #248. Detta steg får inte anta ny maskrelation till 109 651 utan explicit cellvis korsning.

## Första historiskt möjliga ålderskälla
Originalet **SLU Skogskarta 2010 – beståndsålder**, `AGE_XX_P_10.tif`, finns i källregistret `metadata/forest_growth_age_site_index_sources.json` som ett *kandidatunderlag*. Förväntad ursprungs-CRS är **EPSG:3021**, källgrid 25 m. Historiska pixelvärden, definition och datum måste verifieras. Den redan publicerade kontrollen av **116 935 giltiga 2010-biomassaceller** (#225) är **inte** en kontroll av antalet giltiga åldersceller.

### Nästa verkliga GIS-test
1. Kontrollera originalfilens rasterhuvud, NoData, skala, åldersdefinition och käll-CRS. Stanna om **EPSG:3021** inte kan verifieras.
2. Klipp/maska 2010-åldersraster i dess ursprungs-CRS och reprojectera sedan **hela relevanta rastergridet**, inte bara bounds, till det befintliga **EPSG:3006/25m**-analysgridet.
3. Gör **exakt cellvis** maskjoin mot #237, #239 och #248. Publicera räknade celler med giltig ålder, separata NoData-/0-tal, age-bin per kohort och täckning per 20 km-block.
4. Redovisa 2010-åldern som tidigare *modellerad produkt*, inte fältobserverad ålder. Testa om historisk ålder + 2015/SIS kan möjliggöra en tidsrelevant prediktion, utan att 2025-ålder används som prediktor.
5. Ingen funktion fit:as mot SGD3 innan tillväxtmodell, biomassakomponenter, verkliga observationstidpunkter och oberoende valideringsdata har beslutats.

## Vad detta PR faktiskt gör
`scripts/audit_biomass_historical_age_eligibility_253.py` reproducerar **endast verifierade populationsantal och proveniensflaggor** från #199, #200, #225, #237–#239, #248–#249. Den skapar ett maskinläsbart, källbelagt experimentprotokoll via GitHub Action som artifact. **Ingen ny GIS-analys, åldersberäkning eller fysisk tillväxtmodell skapas i #253.** Detta är ett avgränsat förstadium till en faktisk åldersrasterkorsning.

## Beslut
**GÅ VIDARE med 2010-ålderskontrollen; STOPPA fortsatt regression och fysisk v2** tills historiskt giltiga modellindata och oberoende biologisk kalibrering finns. Låt 2010-biomassa vara separat kontroll, inte automatisk träningssignal.
