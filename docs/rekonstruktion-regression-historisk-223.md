# PR #223 – Beslutsunderlag för historisk biomassaregression 2003–2018

## Syfte
Ta nästa steg från regressionsdiagnostik till ett tydligt **modellförslag med kvalitets- och tillgänglighetskrav** för eventuell historisk rekonstruktion 2003–2018, utan att förväxla modellen med verkliga observationer eller automatiskt godkänna den för fysisk tillämpning.

## Faktiskt underlag
Alla numeriska felmått hämtas ur redan verkligt genomförda analyser: #210, #219, #221 och proveniensgranskningen #222. På **132 527 gemensamma skogsceller** i verklig 25-meters **EPSG:3006**-grid testades modellen mot två **olika modellerade biomassa-utfall**, SLU 2015 och SGD2 2018. De balanserade 20-km-blocken omfattar totalt **nio block**; de räcker för en pilot men är för få för att anses kommunrepresentativa eller oberoende provytor.

## Kandidatmodeller att pröva vidare

| Kandidat | Förklaringsvariabler | Målvariabel i befintliga tester | Avsedd roll |
|---|---|---|---|
| A1 | Total volym 2015, granandel 2015, DGV2015 | Modellerad SLU-biomassa 2015 | Enklare GIS-produktreferens utan senare omdrevsgrundyta |
| A2 | Volym, granandel, diameter, SIS tall/gran, grundyta omdrev2 | Modellerad SLU-biomassa 2015 | Fullständig referens för effekter av modellberoende, **inte** årsren 2015-kalibrering |
| B1 | Enbart grundyta omdrev2 | Modellerad SGD2-biomassa 2018 | Enkel reproduktion av SGD2-produkten och test av källa/metodberoende |
| B2 | Samtliga sex prediktorer ovan, även 2015-årsvariabler | Modellerad SGD2-biomassa 2018 | Fullständig produktjämförelse, **inte** tidsmässigt samdaterad 2018-modell |

De tidigare linjära modellerna använder `log1p(volym)`, `log1p(DGV)`, granandel och råvärden av SIS och grundyta, med numeriska skalningsfaktorer från #218. Dessa faktorer är **inte verifiering av fysisk enhet**. Inga regressionskoefficienter exporteras eller appliceras på raster här. Den minsta RMSE väljer inte automatiskt slutmodell.

## Variablernas kvalitet för en historisk modell

| Variabel | Vad vi vet | Historisk begränsning |
|---|---|---|
| Volym | Modellerad volym 2015 använd på samma celler | Ingen verifierad, homogent daterad komplett årsserie 2003–2018 |
| Trädslag | Granandel härledd ur modellvolymer 2015 | Trädslagsfördelning kan ändras efter gallring, röjning och föryngring; inte automatiskt konstant |
| DGV | Modellerad diameter 2015 i gemensam pilot | Äldre års källjämförbarhet saknas; DGV är inte automatiskt Dq |
| Grundyta | Omdrev2-råvärde på gemensamma celler | Omdrev2 är inte en likformigt 2018-daterad årsserie; ZIP-råvärdets överensstämmelse med officiell m²/ha-tjänst är inte slutverifierad |
| SIS | Tall-/granunderlag samtidigt täckta i piloten | Fysisk skala, datum och korrekt ståndortstolkning behöver verifieras |
| Beståndsålder | Kan vara biologiskt viktig | **Saknas** som verifierad, samdaterad variabel för den gemensamma analysen |
| Registrerad avverkning | Kan användas för stratifiering och historisk händelseanalys | Utebliven registrering är inte bevis för orörd skog; biomassa före/efter avverkning är inte därigenom känd |

## Bedömning för åren 2003, 2010, 2015 och 2018
- **2003:** historiskt komplett, samdaterat och jämförbart prediktorunderlag är inte verifierat.
- **2010:** det finns äldre kart- och skogsunderlag inom projektet, men samma uppsättning variabler med verifierad skalning, täckning och samdatering har inte belagts på de gemensamma cellerna.
- **2015:** flera modellerade prediktorer finns i pilotområdet och kan testas mot 2015-produktens utfall. Det ger fortfarande ingen oberoende fältbiomassakalibrering.
- **2018:** SGD2-grundyta och biomassa finns i pilotjämförelsen, men flera andra variabler hör till **2015**, och skanningsdatum eller rasterversioner kan skilja sig.

**Slutsatsen är uttryckligen en brist i verifieringen, inte ett påstående att relevanta historiska filer inte existerar.** Innan historisk tillväxt eller biomassa beräknas måste faktisk källa, datum, definition och celltäckning per år verifieras.

## Hårda stoppvillkor för fysisk modell 2003–2018
1. Samma biomassaavgränsning, torrsubstansenhet och beståndsdefinition i mål- och referensprodukt.
2. Exakt käll-CRS och harmoniserad 25-metersgeometri; all rastermaskning och rasteroperation görs i verifierat raster-CRS innan full rasterreprojektion till visnings-CRS. Denna analys gör ingen webbrasterkarta.
3. Verifierad enhet och produktversion för grundyta och SIS; 401-blockerad tjänst är fortsatt **okänd** och inte godkänd.
4. Tillräckligt samdaterade historiska volym-, diameter-, trädslags-, grundyta- och åldersunderlag på samma fysiska bestånd. Registrerade avverkningar behöver tidsmässig kontroll.
5. Dokumenterat beroende/oberoende mellan Riksskogstaxeringens provyteunderlag och GIS-modellträning. Marklund-biomassan är **beräknad från trädvariabler**, inte invägd oberoende biomassa.
6. Oberoende och ekologiskt relevant validering mot provytor innan eventuell kolförrådskorrigering eller externt rapporterad modell-precision. Nio 20-km-block räcker inte ensamma.

## Kod och publicering
`scripts/audit_historical_regression_readiness_223.py` bygger en maskinläsbar granskning av fyra modellfamiljer och deras testfel från **verkliga tidigare resultat** och markerar variabler med saknad historisk verifiering. Automatiskt test kontrollerar att underlagen kommer från #210, #219, #221 och #222 och stoppar om centrala status-/populations-/kvalitetsflaggor ändras. Endast `docs/data/biomass_historical_regression_readiness_223.json` skapas efter godkänd körning.

**Ingen modell-v2, fysisk regressionsmodell, årsvis kolförrådsserie eller biomassaförändring skapas i #223.**

## Rekommenderad #224
Verifiera år för år (2003, 2010, 2015, 2018) **faktiska källrastrens trädslag, volym, diameter, ålder, grundyta och skanningsår** på en gemensam skogspopulation, inklusive datatäckning, NoData, original-CRS och enhetsproveniens. Först därefter kan tidsmässigt jämförbara variabler väljas för ett första verkligt regressions- och backcast-experiment.
