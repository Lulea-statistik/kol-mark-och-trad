# ÖSI:s inkrementella marginalnytta utöver SLU 2000/2005 och registrerade avverkningar (#367)

**Verkliga data, lokalt numeriskt verifierat 2026-12-21.** #366:s Actions är godkänd. Ingen ändring av V3, V4, areal- eller biomassaskattningar. Detta test jämför med senare SLU-produkter, inte faktiskt uppmätt skogsålder eller biomassa.

## Metod

27 178 produktiva ÖSI-poster med kommunkod och spatial matchning. Samtliga sex originalraster (SLU 2000, 2005, 2010 ålder och virkesvolym) hämtade från tidigare Releases och jämförda med #353:s SHA-256. Faktisk EPSG:3021 och samma 25m-grid (2010:s flyttalsavrundning i transform under 1e-7 m). Punkter EPSG:3006 och kommunpolygon EPSG:4326 transformeras till native grid. Både ålder och volym måste vara giltiga och icke-negativa inom respektive år. Två stöd: 1×1 cell (25m) eller 3×3 celler (75m), minst 5/9 giltiga celler, inom kommunmask. I 75m-stödet kan giltiga grannceller skilja sig mellan vintager. 25m huvudresultat.

Geografiskt blockhållna prediktioner (20km EPSG:3006, 18–19 block i större urval); samma testposter, lika vikt per punktläge (1/m). M0 = hypotetisk åldersprogression från senaste tillgängliga tidigare SLU-ankare; M1 = kalibrerad linjär regression på geografi, inventeringsår, tidigare SLU-ålder och volym; M2 = M1 + ÖSI ålder, volym, SIS, trädslag och rapporterad areal; M3 = lika blandning av M1 och M2. ÖSI-baserad modell utan tidigare SLU redovisas också. Inventeringsår i basen är kontext för ÖSI-populationen, inte känd för hela kommunen. Ingen valideringsårsdata eller avverkningsstatus används som prediktor. Geografisk blockhållning minskar men eliminerar inte rumsligt beroende. Ingen påstådd oberoende fältvalidering.

## Resultat: SLU finns redan

| Mål / tidigare ankare | Samma testposter | M0 | M1 utan ÖSI | M2 med ÖSI | M3 lika blandning |
|---|---:|---:|---:|---:|---:|
| 2005 från 2000 | 23 966 | 25,45 | 19,17 | 18,85 | 18,92 |
| 2010 från 2000 | 24 048 | 23,70 | 20,76 | 20,38 | 20,43 |
| 2010 från 2005 | 24 599 | 21,53 | 17,22 | 17,18 | 17,14 |
| 2010 från båda | 23 966 | 21,53 | 17,06 | 16,93 | 16,91 |

MAE mot modellerad SLU-ålder i år. ÖSI:s inkrementella förbättring över M1 är cirka 1,7 % (2005), 1,9 % (2010 från 2000) och under 1 % när även 2005-ankaret används. 75m ger samma huvudsakliga slutsats (M1→M2: 11,22→10,79, 15,57→15,10, 11,46→11,40, 11,54→11,40); lägre fel vid större stöd kan dock bero på utjämnad referens. Inom samma stöd kvarstår liten men ofta positiv effekt på SLU-råvolym (t.ex. 40,83→39,86 vid 2005 från 2000).

## Resultat: SLU 2000 saknas men senare raster finns

| Mål | Poster 25m | Geografi + inventeringsår | Med ÖSI | Relativ MAE-minskning |
|---|---:|---:|---:|---:|
| 2005 | 633 | 26,01 | 22,92 | 11,9 % |
| 2010 | 637 | 25,75 | 23,84 | 7,4 % |

Korsvalidering separat inom just bortfallspopulationen (16 respektive 17 block; 13 respektive 14 förbättrade). 75m: 666/670 poster, MAE 17,82→15,25 respektive 19,13→17,45. Detta är identifierad möjlig täckningsvinst på historiska punkter, inte bevis för korrekt ålder/biomassa i alla saknade 25m-celler. Testet validerar mot senare produkt, inte en observerad saknad 2000-ålder.

## Registrerad avverkning 2003–2018

Officiell [Skogsstyrelsens utförd avverkning](https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=UtfordAvverk.xml). Faktiskt REST-uttag med geografisk bbox och Avvdatum 2003–2018 eller null; 12 516 ID:n, samtliga verifierade i hämtade sidor, 3 679 daterade och 6 odaterade polygonposter överlappar Luleås projektgräns. GeoJSON begärs i EPSG:4326, geometrier verifieras och transformeras till EPSG:3006, rasteriseras på tidigare 25m-grid. Avvdatum används aldrig Arendear. 236 775 unika rasterceller med registrerad avverkning, 659 odaterade celler. 2 431 ÖSI-poster i daterad avverkningscell någon gång 2003–2018, 2 odaterade överlapp, 1 punkt vars eventcellcentrum ligger utanför masken. Råpolygoner och tidsraster är temporära; publicerar endast aggregat. Avverkning är inte fullständig census och samma kalenderår kan inte ordnas relativt skanning.

| Mål, tidigare SLU 2000 | Stratum | Poster | MAE utan ÖSI | MAE med ÖSI |
|---|---|---:|---:|---:|
| 2005 | Ingen registrerad tidigare/samma år | 23 574 | 18,64 | 18,34 |
| 2005 | Registrerad strikt före målår | 275 | 50,23 | 48,53 |
| 2005 | Registrerad samma år | 115 | 47,39 | 46,49 |
| 2010 | Ingen registrerad tidigare/samma år | 22 861 | 18,51 | 18,27 |
| 2010 | Registrerad strikt före målår | 1 024 | 61,37 | 58,26 |
| 2010 | Registrerad samma år | 161 | 61,70 | 59,31 |

Inga registrerade händelser är inte detsamma som oavverkad skog. ÖSI förbättrar modellöverensstämmelsen något i händelsestrata men felen är mycket stora, så en explicit föryngrings-/avverkningsmodell behövs fortsatt. Ingen användning av efterföljande avverkningar i träning.

### 2006 års avvikelse kvarstår

179 ÖSI-poster med första registrerade händelse 2006 och matchning till både 2000 och 2005, lika vikt per punktläge:

| Hypotetisk ålder vid 2006 års registrerade avverkning | Medel, år |
|---|---:|
| SLU 2000 + 6 | 98,44 |
| SLU 2005 + 1 (referensprodukt, inte fältålder) | 48,51 |
| OOF kalibrerad 2000 → 2005 utan ÖSI + 1 | 68,48 |
| OOF kalibrerad 2000 → 2005 med ÖSI + 1 | 67,25 |
| Lika blandning | 67,87 |

75m-stöd ger liknande konflikt (97,32 mot 46,91, M1 68,16, M2 66,84). Ingen av metoderna bevisar verklig avverkningsålder. Kalibrering mot SLU 2005 kan regressionsmässigt dra mogna avverkningsbestånd mot medelvärdet. 2011–2018, första registrerade händelser på matchade punkter, ger M2 baserat på 2000 faktiskt **högre** MAE än M1 mot SLU 2010:s före-händelseproxy varje år (t.ex. 2011 16,63→18,53; 2018 15,58→17,11). Detta är motargument mot generell ÖSI-kalibrering av avverkningsålder. Före-2000 och 2000–2002-händelser är inte observerade här.

## Beslut och stoppregel

- Behåll V3 och den tidigare F-metoden; ersätt inte SLU-ålder med ÖSI eller kalibrering på hela skogspopulationen. Den allmänna marginalnyttan är liten när flera SLU-ankare finns, och flera senare avverkningsstrata försämras.
- **Riktad ÖSI-användning** är motiverad som separat kandidatscenario för punkter/lägen där 2000 saknas eller där historiska ankare är osäkra. En eventuell nästkommande prövning (#368) bör vara strikt avgränsad till verkligt stöd-/bortfall: hur många luckor kan fyllas med rimligt geografiskt stöd, faktisk ändring i ålders-/volymproxy och risk för extrapolation. Redovisa alternativkostnad, hög/låg känslighet, nollor, upprepade punkter och endast matchade mål. Inför ingen ny generell version om marginaleffekten för V3 är oväsentlig eller osäker.
- Ingen fysisk biomassakalibrering tills oberoende referens finns. Ingen skattning av unik historisk areal från ÖSI-punkter.

[Fullständigt resultat, modeller](data/osi_historical_age_367.json) · [Avverkningsstrata och år](data/osi_historical_harvest_367.json) · [#366](biomassa-osi-slu2000-366.md). Reproducerbara skript och verifieringsworkflow ingår. Live-avverkningsuttag kan ändras över tid; tidsrasterhash och källantal redovisas för varje körning.
