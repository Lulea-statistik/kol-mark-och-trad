# PR #208 – Kontrollera SLU:s variabelbeskrivning för medeldiameter och beståndsstruktur

## Verifierade resultat efter mergad PR #207

Den verkliga öppna provytefilen `swe_nfi_plotdata2.xlsx` har 43 892 rader med giltiga inventeringsår under 2007–2025. De relevanta åren visar:

| Inventeringsår | Provyterader | Positiv MeanDbhAll | Positiv MeanDbhAll **och** MeanHeight |
|---|---:|---:|---:|
| 2010 | 1 904 | 1 797 | 1 766 |
| 2015 | 2 674 | 2 517 | 2 490 |
| 2018 | 2 348 | 2 214 | 2 194 |

Siffrorna betyder **verifierad tillgänglighet för provytemedelvariabler**, inte trädlistor, antalet stammar per hektar eller sannolikhetsurval för Luleå.

SLU:s källa: https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/swe_nfi_plotdata2.xlsx

## Den nya prövningen

`scripts/audit_slu_nfi_readme_schema_208.py` läser **den faktiska källfilen igen**, denna gång med fokus på den interna dokumentationsfliken `ReadMe` och **alla fältnamn (första raden)** i fliken `2007-2025`.

Skriptet granskar **högst 250 rader på ReadMe-fliken** efter dokumenterade ord om medeldiameter, höjd, ålder, inventeringsår, SI, mätstorhet, grundyta och stamantal. Det publicerar bara rubriker och begränsade textrader från ReadMe, **inte några datarader**, provytepositioner eller identifierare. Projektet har inte stöd för att förvandla en publicerad kolonnetikett till en självständigt bekräftad fysikalisk enhet eller ett visst slags diametermedel.

Granskningen måste hålla följande logiska distinktioner:

1. `MeanDbhAll` och `MeanDbhPine` m.fl. är **medelvärden för provytor**. Vare sig deras viktning eller relation till Dq/Dgv fastslås enbart av namnet.
2. En kolumn med `Year` är **inventeringsår**, inte en etablerad skanningsdag för en viss rastercell.
3. `SISpecies` är ett fältnamn som innehåller trädslagsinformation i ståndortsindexsammanhang; det ska **inte** ensam användas som bevis för en specifik ståndortsindexskala eller ett daterat SIS-raster.
4. Frånvaro av `StemCount` eller explicita diameterklassnamn i just denna XLSX-fils fältlista bevisar inte att SLU saknar mer detaljerade mikrodata.
5. Ingen säker skattning av trädens individuella diameterfördelning eller beståndets faktiska stamantal finns ännu.
6. Den öppna provytefilen är en **valideringsprodukt**, inte ett representativt designviktat urval för att skatta kommunens skogstotaler.

Verklig granskningsdata publiceras som `docs/data/biomass_nfi_readme_schema_208.json` efter ny GitHub Actions-kontroll, med uttryckliga flaggor som förhindrar att kolumnnamn misstas för verifierad fysisk enhet.

## Modellrelevans och fortsättning

Om SLU:s ReadMe faktiskt definierar medeldiameter, enhet, trädurval och viktning kan vi skilja mellan möjliga beståndsregressorer och de individuella trädvariabler som Marklund (1988)/Petersson (1999) kräver. Om ReadMe inte är tillräcklig behöver vi SLU:s formella variabelkodbok, fältinstruktioner eller lämpligt tillståndsenligt mikrodatauttag. För historisk biomassarekonstruktion behöver vi sedan dessutom artspecifik diameterfördelning, stamantal, höjd, ålder, SI, avverkning och oberoende validering. **Ingen v2 skapas i denna PR.**
