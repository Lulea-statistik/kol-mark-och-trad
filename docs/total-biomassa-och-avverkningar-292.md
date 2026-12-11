# #292 – Prioritera total biomassamängd och verkliga avverkningar

## Varför ändringen behövs
Den tidigare låsta tidsserien (#275/#291) omfattar **enbart**
1 286 044 skogsceller utan registrerade avverkningar 2003–2018.
Den är inte en historisk kommuntotal. Att bara lägga på
osäkerhetsintervall runt denna delpopulation vore missvisande.

## Befintliga riktiga källberäkningar
Återanvänder #270 (registrerade Avvdatum-händelser), #271 (ursprungliga
ankarrastrens numeriska täthetssummor per avverkningsklass) och #274
(historiska scenarier på celler utan registrerad avverkning **mellan
målåret och ankaret**). Alla analyser har verifierat faktisk
EPSG:3006/25m-rasterbearbetning. NMD2018:s strikta skogsmask omfattar
1 425 058 celler = 89 066,125 ha.

- **SLU2015**: 1 298 054 celler med giltig källbiomassa, summerad
  råprodukttäthet 119 625 190,25. Multiplicerat med 25m-cellens
  0,0625 ha = cirka **7,477 miljoner ton TS**, under förutsättning att
  källans enhetsdefinition kan tillämpas så som dokumenterats.
- **SGD2**: 1 425 058 giltiga celler, summerad råprodukttäthet
  138 695 394,69. Omräknat med 0,0625 ha = cirka **8,668 miljoner ton TS**.
- Dessa olika ankarsummor **får inte subtraheras som biologisk tillväxt**:
  komponenter, täckning och observationstid är inte harmoniserade.

## Ny webbredovisning
På `docs/biomass-model-decision.html` visas separat:
1. **Summan i ton TS** av de verkliga biomassa-källprodukterna vid sina
   respektive ankarår (punkter).
2. **Historisk beräkningsbar biomassa** för cellerna utan registrerad
   *senare* avverkning enligt #274, som linjer för låg/central/hög
   antagen tillväxt. Populationen är olika för varje målår;
   historiska punkter är inte totala kommunförråd.
3. **Verkliga avverkningar** i form av kumulativ areal med registrerad
   avverkning *efter målåret fram till ankaret*, från #270:
   t.ex. 2003→2018 omfattar 11 752 berörda 25m-celler =
   **734,5 ha** i NMD2018-skogsmasken. Inte årsvis avverkning
   och inte avverkad mängd biomassa.
4. En tabell som visar målårets beräkningsbara areal, avverkad senare
   areal, delsumma och ankarsumma. Inga saknade före-avverkning-värden
   ersätts med noll eller dagens biomassamängd.

## Återstående begränsning som måste synas
De verkligt avverkade beståndens **biomassa före avverkning**
samt eventuell återväxt före ankaret är inte tillförlitligt skattade.
Följaktligen har projektet ännu **ingen verifierad historisk total
biomassaserie 2003–2018**, trots att de två ankarens källraster
kan summeras. Avverkningspolygoner är inte mått på avverkad ton TS.
Även ursprunglig skog år 2003/2000 kan skilja sig från NMD2018-masken.
Observationstid, produktdefinition och oberoende fältvalidering måste
utredas innan totalsiffror ges officiell fysisk status.

## Nästa numeriska modellsteg
Rekonstruera *före avverkning* med verkligt avverkningsår, historiskt
tidsrelevanta struktur-/volymindikatorer och etablerings-/återväxtmodell
på berörda celler, som separat osäker komponent. Verifiera att
denna inte återanvänder efter-avverkning-biomassa som före-avverkning-
biomassa. Först därefter kan en kommunal totalseriescenario byggas.
