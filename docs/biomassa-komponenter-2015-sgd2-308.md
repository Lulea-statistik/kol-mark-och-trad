# #308 – Verifiera biomassakomponenterna bakom SLU2015 kontra SGD2

## Varför
PR #307 visade **+8,7252 %** mellan SLU2015 och SGD2/2018 **på samma 1 286 044 låsta skogsceller** i EPSG:3006/25 m, 80 377,75 ha. Detta är skillnaden mellan två modellerade produktvärden, **inte** en validerad tillväxt 2015–2018. Alla 15 av 15 geografiska block med minst 1 000 jämförbara celler hade högre 2018-produktvärde. En systematisk metodskillnad är en rimlig hypotes men ännu inte bevisad.

## Verifierad och ej verifierad komponentjämförbarhet
Befintliga granskningar #209, #231, #233, #251, #289 och dokumenterade källauditfiler används i stället för att härleda nya gissningar. SLU Skogskarta 2015:s exakt använda raster heter `Biomass_leaf.tif`; 2018-ankaret är Skogliga grunddata omdrev 2:s `SGD2_BIO.tif`, **inte SLU Skogskarta 2018:s trädslagsandelsprodukt**.

| Aspekt | SLU2015 Biomass_leaf | SGD2_BIO (nominellt 2018) | Status |
| --- | --- | --- | --- |
| Enhet | ton TS/ha | ton TS/ha | Gemensam dokumenterad enhet |
| Biomassa ovan stubbe | Stam, grenar och toppar | Stam, grenar och toppar | Gemensam dokumenterad övergripande definition |
| Stubbar och rötter | Inte inkluderade | Inte inkluderade | Gemensam dokumenterad exkludering |
| Barr inkluderade | Inte fastställt för exakt fil | Inte fastställt för exakt fil | **Okänd ekvivalens** |
| Löv inkluderade | Inte fastställt för exakt fil | Inte fastställt för exakt fil | **Okänd ekvivalens** |
| Nollregel vid beståndshöjd under 3 m | Dokumenterad på produktnivå | Dokumenterad på produktnivå | Exakt mask- och implementeringslikhet **inte bekräftad** |
| Modellgeneration och träningsdata | SLU Skogskarta 2015, kNN | SGD2 med laserskanningsunderlag | Inte samma verifierade estimator |
| Datum per exakt rasterpixel | Saknas | Saknas; metadata från 2,5 km index finns | Inte observationstidskalibrerad jämförelse |
| Upplösning och CRS | 12,5 m, EPSG:3006 | 10 m, EPSG:3006 | Harmoniserat genom full warp till 25 m vid jämförelse |

## Källor inom projektet
- `scripts/audit_biomass_units_and_mass_gate.py`: verifierade enheter och generella källbeskrivningar.
- `scripts/audit_biomass_component_comparability.py`: tri-state för barr- och lövinkludering, utan antagen korrigeringsfaktor.
- `scripts/audit_component_time_gate_289.py`: komponent- och observationstidsgrind.
- `docs/data/biomass_full_forest_locked_anchor_backcast_275.json`: låst cellpopulation, ursprungliga medelvärden.
- `docs/data/biomass_original_sgd2_lineage_231.json`: exakt SGD2 originalheader, 2,5 km tidsindex men saknad pixelspårning.
- `docs/rekonstruktion-slu-metodskillnader-2010-2015-2018-233.md`: produktfamiljerna får inte förväxlas.

## Vad beräkningen i #308 faktiskt gör
`scripts/audit_biomass_components_2015_sgd2_308.py` läser redan verifierade originalkällhärledda metadata och rapporterar kontrollerbara fakta samt fem kvarstående **konkreta producentfrågor**:
1. Ingår barr i exakt `Biomass_leaf.tif` och i exakt `SGD2_BIO.tif`?
2. Ingår löv eller finns en säsongsberoende uteslutning?
3. Är tröskeln på cirka 3 m samma slags skogshöjd, och används den i samma modelleringssteg?
4. Vilka referensprovytor, biomassafunktioner och källversioner ligger bakom respektive fil?
5. Finns faktisk tidpunktskoppling för det raster som analyseras, inte bara kartans nominella år?

**Obs:** Att dessa frågor står med i QA är inte ett bevis för att producenterna besvarat dem. En numerisk korrigeringsfaktor för blad/barr får **inte** baklänges anpassas till de observerade 8,73 procenten.

## Beslutsstyrning
Resultatet ger en verifierbar käll- och beslutskontroll, **inte** en ny mätning på rasterceller eller ett växande biomassaestimat. Efter #308 är den mest värdefulla uppgiften ett dokumenterat producentbesked om identiska komponenter och tidslinjer eller en verkligt oberoende biomassareferens på samma cellpopulation. Fram till dess **V2 som referens, V3 som känslighetsanalys; ingen V4**.
