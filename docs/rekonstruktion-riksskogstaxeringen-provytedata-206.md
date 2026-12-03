# PR #206 – Undersök oberoende provytedata för diameterfördelning och stamantal

## Läget efter PR #205

PR #205 är mergad med godkänt realdatatest och både SIS/grundyta är publicerade. Den ursprungliga PR #201 har stängts som ersatt av #205. Samma 183 407 verkliga skogsceller i EPSG:3006 (25m) är referenspopulation. SIS tall/gran har 132 527 gemensamt giltiga celler; grundyta plus DGV 2015/SGD2 har 173 902 gemensamt giltiga. **Ingen faktisk samtidig femvägsöverlappning är ännu uppmätt.**

PR #204 har visat att modellvariabeln DGV är **grundytevägd medeldiameter**, inte grundytemedelstammens diameter Dq. Marklunds/Peterssons individträdsfunktioner kan därför inte användas med ett uppdiktat trädantal från grundyta/DGV.

## Oberoende fältkälla – Riksskogstaxeringens ytdata

SLU publicerar en öppen fil med provyteuppgifter (ytdata 2007–2025) från tillfälliga Riksskogstaxeringsytor. Dessa är utvalda som **valideringsdata för fjärranalys**, innehåller ståndorts-/beståndsegenskaper som ålder, höjd, täthet och volym, och SLU avråder uttryckligen från att använda dem för områdestotaler eller områdesmedel: gränsytor saknas. Läs:

- Officiell katalog: https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/riksskogstaxeringens-ytdata/
- SLU:s verkliga nedladdningssida: https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/
- Den fil som länkas därifrån: https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/swe_nfi_plotdata2.xlsx
- SLU:s fältinstruktioner per år: https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/om-riksskogstaxeringen2/faltinstruktioner/

### Vad den nya källkontrollen gör

`scripts/audit_slu_nfi_plot_columns_206.py`:

1. Hämtar **enbart den exakta öppna XLSX-källan från SLU** (max 125 MiB, inga andra domäner eller extra filer).
2. Öppnar XLSX med `openpyxl` i läsläge och granskar endast **kolumnrubrikerna i de inledande 18 raderna** per blad; den genomläser inte fältobservationer, publicerar inte koordinater och inte enskilda mätningar eller provyte-ID.
3. Matchar igenkännbara kolumnrubriker mot **möjliga** variabler: stamantal, diameter, diameterklasser, grundyta, beståndsålder, trädslag, tid och höjd. Eventuella rubrikträffar bevisar inte att variablerna har den observerade definition eller upplösning som framtida allometrisk modell kräver.
4. Redovisar datakällans faktiska åtkomststatus och bladsammanfattning i en liten offentlig JSON. Om nedladdning inte lyckas rapporteras **ACCESS_OR_FORMAT_NOT_VERIFIED**, inga data hittas på eller ersätts.
5. Ingen fältbaserad stamantalsskattning, inga individuella träddiametrar, historiska kolstockar eller biomassaserier beräknas.

**Viktigt:** detta är källinventering, inte analys av Excelraders innehåll och inte en representativ provytestudie. SLU:s öppna ytdata kan användas för viss modellvalidering om exakta fältdefinitioner och mätår/positioner är tillåtna och lämpliga, men de måste särskiljas från Riksskogstaxeringens designbaserade statistik för län.

### Nästa beslut efter resultatet

- Om riktiga individuella diameterklasser eller stamantal faktiskt finns med och metoden tillåter användning: planera en **oberoende provytebaserad approximation** för trädslagsvisa diameterfördelningar och lämpliga ålders-/bonitetsstrata, med uppdelning mellan tränings- och valideringsdata. Koordinater och känslig information ska hållas utanför offentlig JSON.
- Om enbart beståndsmedelvärden finns: be SLU om relevant mikrodatauttag eller undersök publicerade provträd-/klavdata med korrekta åtkomst- och representativitetsvillkor; **hitta inte på stamantal eller diameterfördelningar**.
- Under båda fallen: kontrollera att SLU:s provytor inte ingick i träningen av samma rasterskattningar, samt tidsmatcha 2015 och 2018 med faktiska provytors mätår.
- **Ingen v2** förrän verkliga beståndsstrukturer, fysiska enheter, åldrar, tillväxt och biomassafunktionernas trädfraktioner är verifierade.
