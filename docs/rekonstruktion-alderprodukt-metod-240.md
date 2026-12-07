# PR #240 – Metod- och produktidentitet för SLU:s skogsålder 2025: vetenskaplig spärr före bakåträkning

**Uppdatering 2026-12-07. Detta steg återanvänder verifierade originaldata, gör INGEN ny raster- eller tillväxtberäkning och återupptar inte 2010.**

## Varför detta är den faktiska luckan efter #239

[Arbetsregister #236](rekonstruktion-arbetsregister-236.md) och de verifierade publika rapporterna visar redan:
- [#199](data/biomass_age_si_readiness_199.json): två **skilda originalraster för SLU Skogsdatalabbets skogsålder 2025**, `PINE_AGE_2025.tif` och `SPRUCE_AGE_2025.tif`, med verifierat källhuvud EPSG:3006/10m. **2025 är källans angivna produktår**, inte bevisat år för alla bakomliggande observationer.
- [#237](data/biomass_fixed_joint_growth_sources_237.json): 130 623 gemensamma EPSG:3006/25m-skogsceller med giltiga 2015-/SGD2-ankare, 2015-trädslag, SIS tall/gran, grundyta och diameter, utan registrerad avverkning 2003–2018.
- [#238](data/biomass_age2025_fixed_cohort_238.json): **120 344** celler med båda 2025-åldersraster giltiga på denna population; ursprungliga råvärdeshistogram för tall och gran finns publicerade.
- [#239](data/biomass_post2018_harvest_age_239.json): av samma 120 344 celler har **109 651** ingen registrerad avverkning 2019–2025. Detta bevisar **inte** faktisk beståndskontinuitet eller ålder 2015/2018.

Det saknade steget är **produktspecifik åldersdefinition, observationstid, testfel och eventuell produktidentitet med nyare skogsålderskartor**, inte ännu ett GIS-överlägg.

## Hittade officiella SLU-källor – håll produkterna åtskilda

| Källa | Vad är verifierat | Vad får inte hävdas |
|---|---|---|
| [SLU: Betaversioner av data och kartor från Nationellt skogsdatalabb](https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/betaversioner-av-data-och-kartor-fran-nationellt-skogsdatalabb-vid-slu/) | SLU anger att filservern omfattar **betaversioner och ej kvalitetssäkrade data** och nämner `SLU skogsålder 2025` som ett dataset | Att denna beta-2025 redan har verifierad, allmänt användbar felmarginal i Luleå |
| [SLU GIS-server: Skogsålder 2025, data](https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/data/) | Originalfilerna `PINE_AGE_2025.tif` och `SPRUCE_AGE_2025.tif` är tillgängliga och användes faktiskt i #238 | Att en äldre SGD2-produkt, 2025 års beta och 2026 års produkt automatiskt är identiska |
| [SLU GIS-server: 2025-produktens särskilda metodbeskrivning](https://gis.slu.se/data/skogsdatalabbet/SLU_skogsalder_2025/dokument/) | Filen `SLU_skogsalder_2025_produktbeskrivning.docx` är listad, senast ändrad 2025-08-14 | **Dokumentets innehåll har INTE kunnat hämtas och läsas i aktuell granskning**; därför förblir definition, år och fel obekräftade |
| [SLU:s nyhet 2026-10-05: Nya kartor för skogens ålder och produktionsförmåga](https://www.slu.se/nyheter/2026/10/nya-kartor-ger-besked-om-skogens-alder-och-produktionsformaga/) | SLU presenterar **nya nationella kartor**, byggda på två laserskanningar och Riksskogstaxeringens provytor. För **den beskrivna ålderskartan** uppger SLU att skattningar fungerar väl för skog upp till omkring 80 år och att äldre skogs ålder underskattas allt mer | Att den äldre *Skogsdatalabbets beta-2025*-produktens faktiska fel för celler över 80 år eller dess ekvationer är identiska med 2026-kartan |

**Centralt beslut:** SLU:s metodvarning för en **annan/nationell 2026-produkt** kan motivera en försiktig valideringskontroll men får **inte** bli en siffermässig korrigering, en generell felmodell eller ett antaget bevis om produkternas likvärdighet. Måste verifieras genom att läsa **exakt rätt 2025-metoddokument** och jämföra produktnamn, version, källår och algoritm.

## Åldersråvärden – kontrollerat tidigare underlag

#238 har två verkliga histogram för hela den ursprungliga **130 623-cellskohorten** och giltiga åldersprodukter. #240 sammanställer uttryckligen antalet modellerade **råvärden 80+ och 160+** från **dessa redan verifierade histogram**, men betecknar inte dem som oberoende uppmätta trädbeståndsåldrar. Ingen interpolering eller omfördelning till de 109 651 kvarvarande cellerna är tillåten.

Det finns **ingen publicerad åldershistogramkorsning för exakt de 109 651 celler som saknar registrerad avverkning 2019–2025**. En sådan fördelning får inte härledas genom att anta att de exkluderade avverkningscellerna har samma ålder. #240:s maskinläsbara rapport sätter därför `age_distribution_on_no_registered_2019_2025_subset_measured:false`. En eventuell framtida verklig korsmask är en **annan** fråga än metodidentiteten.

## Implementerad källgrind

- `scripts/audit_age2025_product_identity_240.py` läser **bara** redan verifierade JSON-filer från #199, #238 och #239.
- Skriptet stoppar vid ändrade populationer, ogiltiga klassgränser eller avvikande originalheaders. Det redovisar båda produkternas **tidigare uppmätta** råvärden ≥80 och ≥160 separat, och dokumenterar exakta käll-URL:er.
- Inga nya original-GeoTIFF laddas ner; inga 2010-värden behandlas; koden lägger inte till v2 eller fysikaliska biomassaskattningar.
- `.github/workflows/audit-age2025-source-identity-240.yml` kör ett lätt käll- och konsistensjobb som publicerar `docs/data/biomass_age2025_beta_method_gate_240.json` på PR-grenen **endast om** de verkliga originalrapporternas förenlighet klarar QA.

## Fortsättning efter godkänd #240

1. **Läs och kontrollera texten i exakt** `SLU_skogsalder_2025_produktbeskrivning.docx` (via giltig anslutning eller manuellt inlagd fil), utan att anta att den nya 2026-produktens dokumentation beskriver 2025-beta.
2. Verifiera särskilt: **grundytevägd medelålder eller något annat åldersmått**, totalålder kontra brösthöjdsålder, tall-/granmodellernas giltiga åldersintervall, metodens observations-/referensår, rasternas `NoData` och enhet, samt felfördelning i boreal skog och äldre bestånd. **Inget av detta är slutligt verifierat för 2025-beta här.**
3. Kräv oberoende tidsdaterade ålders- eller beståndsuppgifter samt bedöm effekterna av ofullständigt registrerade avverkningar, storm och brand, framför allt 2019–2025, innan någon retrospektiv åldersmodell.
4. Pröva först därefter en **villkorad och explicit osäker** åldersbaserad tillväxtfunktion separat för SLU2015- och SGD2-ankarna. Den äldre v1 och #235:s hypotetiska indexserier förblir oförändrade.

**Vetenskaplig slutsats:** #239 har reducerat tidskonflikten för registrerade avverkningar men inte validerat historiska åldrar. #240 innebär en tydlig produkt- och källkontroll som skall **förhindra** felaktig modellöverföring. Inget underlag stöder ännu en fysiskt godkänd biomassamodell v2.
