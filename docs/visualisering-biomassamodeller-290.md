# #290 – Visa aktuellt biomassamodellval och källgrind på webbsidan

## Diagram som publiceras
På `docs/biomass-model-decision.html` visas nu överst:
1. **RMSE för M1/M2/M3**, separat för SLU2015 respektive SGD2.
   Värden kommer från godkänd Actions-körning #288 (48575088081).
   På exakt samma celler per ankare: 934 876 för 2015, 935 200 för SGD2.
   M1/M2/M3 betyder här *höjd*, *höjd+diameter*, respektive
   *höjd+diameter+ålder2010+SIS*. Det är en annan modellfamilj än
   äldre M1/M2/M3 för 2025 som visas längre ner på sidan.
2. **Interaktivt låg-/central-/högscenario från #275** med år 2003–2018,
   separat för de två ankarprodukterna och låsta 1 286 044 skogscellerna.
   För varje år och antagandescenario visas mittpunkten mellan scenariots
   beräknade lägre/övre *råproduktmedelvärde per cell*; det är **inte ett
   statistiskt väntevärde** eller fysisk biomassaskattning.
   De två linjerna har olika nominella ankare och är inte
   harmoniserade till en fysisk tidsserie.

## Fastställt modellbeslut
- SLU2015: M1 höjd.
- SGD2: M2 höjd + diameter.
- M3: marginell förbättring, klarar inte hela blockrobusta beslutsregeln.
- Inga biomassankare 2000 eller 2005.
- Ingen M4 eller ny fysisk rekonstruktion utan källbevis.

## Producentstyrkta luckor (#289)
Fortsätt kontrollera exakt blad-/barrdefinition och biomassaallometri
för SLU2015 Biomass_leaf samt SGD2_BIO; för SGD2 krävs koppling från
originalraster till relevanta Omdrev2-indexrutor/observationsdatum.
Det befintliga indexet har 614 daterade 2018-rutor i Luleå men ingen
styrkt pixelvis relation till original SGD2_BIO. Alla osäkra
komponenter hålls som **okända**, ingen automatisk omräkningsfaktor
uppfinns. Producentbekräftelse och separat oberoende biomassavalidering
krävs före fysisk tillväxttolkning.

## Kvalitetssäkring
GitHub Actions kontrollerar scriptets syntax, exakt ankarpopulation
och faktiskt scenarioinnehåll från #275, samt att synliga diagram och
begränsningstexter finns. Kontrollens utfall är inte ett nytt
fältbaserat valideringsbevis.
