# #319 – Norrbottens åldersuppdelade volymtillväxt, direkt från SLU:s officiella PxWeb

## Bakgrund: #318 är mergad och godkänd

PR #318 använde verklig PR #317-analys av **1 286 044 identiska 25 m-skogsceller i EPSG:3006** med modellerad ålder 2010 och ursprungliga biomassaprodukter från 2015 respektive SGD2. Skillnaden **+8,032 ton TS/ha** mellan produkterna är **inte uppmätt biologisk tillväxt**. På de **1 144 460 celler** där den modellerade 2010-årsåldern finns ökade den externa regionreferensens tolkbarhet, men vi saknade då länsspecifik ålderstillväxt.

## Viktig källrättelse från ny granskning

**SLU Riksskogstaxeringen har faktiskt publicerat åldersspecifik tillväxt för Norrbottens län.** Officiell PxWeb-tabell 3.31c har dimensionerna `År (Medelvärde)`, `Län`, `Formellt skyddade områden` och `Åldersklass`. Tabellen uppdaterades **2026-05-27**.

- [SLU: Tabell 3.31c – åldersuppdelad årlig avsatt volymtillväxt](https://skogsstatistik.slu.se/pxweb/sv/OffStat/OffStat__ProduktivSkogsmark__Tillvaxt/PS_Tillvaxt_alder_tab.px/).
- [SLU: Officiell statistiks senaste tabeller](https://www.slu.se/skogsstatistik).
- Direkt maskinläsbart API, klassiska PxWeb-endpointen: `https://skogsstatistik.slu.se/api/v1/sv/OffStat/ProduktivSkogsmark/Tillvaxt/PS_Tillvaxt_alder_tab.px`.

**Datumförtydligande:** I SLU:s tabell betyder till exempel **medelår 2020** ett *nioårsmedelvärde* över **tillväxtåren 2016–2024** (inventeringsåren 2021–2025), inte tillväxten under ett enskilt år 2020. På samma sätt är Norrbottens **2,7 m³sk/ha/år med medelår 2019** från Skogsdata 2025 ett nioårsmedel för **2015–2023**. Tidigare formuleringen **”för tillväxtåret 2019”** är missvisande. Åldersreferensen i #318 från SOU 2025:21, avseende 2014–2022, har ett annat medelår och kan skilja sig från en senare uppdaterad PxWeb-version.

## Verifierade originalvärden från GitHub Actions #49266008665

GitHub Actions-hämtning av **officiell tabell 3.31c** från SLU:s verkliga PxWeb-API har godkänts. API:t gav **864 kombinationer av år, län/landsdel, skyddsstatus och åldersklass** från medelåren 2003–2020. Värden som saknas eller är undertryckta ligger kvar som `null`, inte 0. Sista faktiskt publicerade medelåret är **2020** (tillväxtåren **2016–2024**).

**Genomsnittlig avsatt volymtillväxt, produktiv skogsmark exklusive formellt skyddad skog, m³sk/ha och år:**

| Åldersklass | Norrbotten medelår 2018 (2014–2022) | Norrbotten medelår 2020 (2016–2024) | Norra Norrland medelår 2020 (2016–2024) |
|---|---:|---:|---:|
| 0–20 år | 0,6 | 0,7 | 0,8 |
| 21–40 år | 3,6 | 3,9 | 4,6 |
| 41–60 år | 3,6 | 4,0 | 4,8 |
| 61–80 år | 3,4 | 3,5 | 4,1 |
| 81–100 år | 2,9 | 3,1 | 3,6 |
| 101–120 år | 3,0 | 3,3 | 3,7 |
| 121+ år | 2,5 | 2,6 | 2,9 |
| **Samtliga åldrar** | **2,8** | **3,0** | **3,5** |

Det visar att **länets åldersuppdelade volymtillväxt är lägre än den större regionens referens i samtliga åldersklasser för det senaste medelåret**. Därför är det bättre att använda Norrbottens observerade åldersreferens när det går än ett odifferentierat genomsnitt för hela norra Norrland.

Värdena ger däremot **inte** ett åldersspecifikt facit för Luleå, och skillnader mellan närliggande nioårsmedelvärden är inte självständiga årsförändringar. Tabellen omfattar avsatt *volymtillväxt*, inklusive tillväxt av avverkade träd, och kan inte användas som årlig nettobio­massaförändring eller omräknas till ton TS utan en separat, verifierad allometrisk modell. Formellt skydd ändrar jämförelsepopulationen, varför resultaten i tabellen uttryckligen avser **exklusive** formellt skydd.

Nästa kontroll bör hämta SLU:s **medelfel per län och åldersklass** ur `OffStat_medelfel`, så att små länsskillnader inte övertolkas som statistiskt säkerställda.

## Ny verklig analys med officiella värden

`scripts/fetch_official_norrbotten_age_increment_319.py`:

1. Läser **live SLU:s officiella PxWeb-metadata** och använder de fältkoder och värdekoder som faktiskt publiceras (inte antagna kodnummer). Stopp om `Norrbotten`, `Västerbotten`, `N Norrland`, skyddskategorierna eller åldersklasser saknas.
2. Begär **alla tillgängliga medelår från 2003 och framåt**, alla sju 20-årsåldersklasser plus `Alla åldersklasser`, både med och utan formellt skyddad skog och var och en av de tre geografierna. Ingen konstruerad länssiffra från regionmedel, ingen viktning med oidentifierade kommunala hektar.
3. Bevarar alla PxWeb-värden i m³sk/ha och år i en liten JSON-artifact, med kodade **saknade/undertryckta** celler som `null`, inte 0 eller regionalt ersättningsvärde. Oväntad schemaändring eller ofullständig resultatuppsättning stoppar körningen.
4. Redovisar profiler för medelåren **2010, 2015, 2018, 2019 och det senaste faktiskt publicerade**, uppdelade efter Norrbotten, Västerbotten och N Norrland, och båda skyddsalternativen. Tabellen avser **produktiv skogsmark** och inkluderar tillväxten hos avverkade träd.
5. Läser **exakt den godkända GitHub Actions-artefakten från PR #318, körning #49238383040**. För varje modellåldersklass 2010 (0–39, 40–79, 80–119, 120+, okänd) beräknas vilka SLU-klasser som *kan* överlappa vid **en uttryckligen provisorisk +6-årig framskrivning till 2016**. Det tillgängliga länsintervallet bestäms av faktiskt publicerade regionala medel inom kompatibla åldersklasser, **inte** fiktiv uppdelning av modellåldrar per pixel.
6. Om någon av de kompatibla SLU-åldersklasserna saknar värde redovisas **ingen** kompletterad intervallskattning för den åldersgruppen. Tidigare SIS 2025/2026, modellen AGE2010 och biomassaprodukter hålls åtskilda: länsvärden ger en **extern rimlighetsreferens**, inte en uppmätt 2015–2018-biomassaförändring i Luleå.

## Numerisk förhandskontroll

De tidigare PR318-värdena från norra Norrland kan inte ersättas med länsvärden **förrän originaldata från tabell 3.31c verkligen har hämtats och validerats**. Inga nya länssiffror anges utan framgångsrik GitHub Actions-körning och källverifierad JSON.

Vi behåller regionen som kontroll och jämför lika geografiska, tidsmässiga och skyddsrelaterade definitioner. Det regionala genomsnittet är **inte** det oviktade medelvärdet av Norrbottens och Västerbottens publicerade tillväxt.

## Metodbegränsning och beslut

- SLU:s **m³sk/ha/år avsatt volymtillväxt** mäter en annan storhet än förändringen i **ton TS/ha** mellan två modellerade rasterprodukter. Ingen universell konvertering eller tillväxtparametrisering införs.
- SLU:s skyddsklassning och population av produktiv skog motsvarar inte nödvändigtvis projektets **NMD2018-skogmask**. Ingen kommunspecifik eller designbaserad tillväxtsumma räknas fram genom att multiplicera länsmedlet med Luleås skogsareal.
- Den årsvisa variationen i ett rullande nioårsmedel är starkt överlappande. Skillnaden mellan medelåren 2018 och 2019 är inte en oberoende ettårsförändring.
- Länets enskilda åldersklassvärden kan ha stor urvalsosäkerhet. **Nästa metodgrind är att hämta SLU:s tillhörande medelfel från `OffStat_medelfel` innan vi försöker tolka skillnader mellan närliggande ålders- och länsklasser statistiskt.**
- Vi accepterar inte en fysisk regressionsmodell, en historisk nettotillväxt, någon korrigeringsfaktor eller en **V4** utifrån denna kontroll. V2 är referens och V3 känslighetsanalys.

## Leveranser

GitHub Actions kör källan live, rapporterar samtliga Norrbottens faktiska åldersvärden och geografiska kontrollserier, stänger resultaten mot #318:s ålderspopulation och sparar en liten verifierbar JSON-artifact. Inga stora GIS-filer dupliceras.
