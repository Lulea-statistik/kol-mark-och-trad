# PR #227 – Modellerad biomassa på avverkade skogsceller, efter skanningsklass och trädslag

## Frågan
Kan vi uppskatta **hur stor biomassa per hektar som finns kvar efter en registrerad avverkning**, och hur den varierar med granandel/tallandel, volym, diameter och grundyta?

Ja, detta är en biologiskt och modellmässigt relevant fråga – men det kräver att **biomassarastrets källobservation faktiskt ligger efter avverkningen**. En efterföljande skanning är inte samma sak som en faktisk kontroll av SGD2-rastrets produktions-/laserskanningsdag, och skillnaden mellan två olika modellerade källprodukter är **inte avverkad mängd**.

## Redan verifierade första aggregerade data från #198
NMD2018-skogmask, modellbiomassa SLU 2015 samt SGD2, 25m EPSG:3006, rumsligt systematiskt urval. Registrerade avverkningar under **2016–2018** utan 2011–2015-registrerad avverkning:

| Registrerat år | Celler | Areal ha | 2015-modellens medelvärde, tTS/ha | SGD2-modellens medelvärde, tTS/ha |
|---|---:|---:|---:|---:|
| 2016 | 17 | 1,0625 | 88,9 | 49,4 |
| 2017 | 193 | 12,0625 | 85,4 | 76,7 |
| 2018 | 1 002 | 62,625 | 120,0 | 14,1 |

**Beräkning:** rapporterad modellerad produktmassa på urvalsceller / urvalscellernas faktiska area (n × 0,0625 ha). 2015 och SGD2 är modellprodukter, inte två direkt samdaterade fältobservationer.

I #198:s **2,5 km-skanningsmetadata** för 2018 klassificerades **22 celler** som *skanning nominellt efter registrerad avverkning* och **980** som *inom ±30 dagar/blandade uppgifter*. För 2016 och 2017 var 17 respektive 193 celler nominellt efter, men samma källa saknar fortfarande verifiering av den **faktiska SGD2-biomassapixelns** förvärvsdatum.

## Ny verklig analys i #227
Skriptet `scripts/audit_postharvest_biomass_model_products_227.py` aggregerar **verkliga gemensamma rasterpixlar** i befintliga #189–226-workflowet och publicerar:
- 2015-modellens respektive SGD2-modellens **medelbiomassatäthet per 25m-cell** på platser med registrerad avverkning 2016, 2017 eller 2018.
- Strikt åtskilda **skanningsklasser**: nominellt före, nominellt efter, blandat/±30 dagar, saknad metadata och oklassificerat.
- Gruppering på **granandel 2015** (0–20, 20–40, 40–60, 60–80, 80–100 %), **totalvolym 2015** (råvärdesklasser 0–50, 50–100, 100–200, 200–300, 300+), **SGD2-rågrundyta** (0–10, 10–20, 20–30, 30+) samt **DGV2015** (0–10, 10–15, 15–20, 20–25, 25+). Tallandel = inte automatiskt 100 minus granandel, eftersom även löv och andra trädslag förekommer.
- Antal celler, hektar, gruppens medelvärden och 2018-/2015-produktkvoten som **icke-fysisk modellproduktkvot, aldrig en verifierad biologisk restfraktion**.
- Grupper med **färre än 20 celler** får endast antal och inte instabila medelvärden. Hela gruppens medelvärde och alla giltiga stratumantal har kontrollerade nämnare.

## Metod och kvalitetskrav
- Faktiska geografiska raster från SLU och Skogsstyrelsen, GIS-maskning i original-CRS och full reprojektion till **EPSG:3006/25m** enligt tidigare pipeline.
- Endast verkliga registrerade avverkningsceller från avverkningsdatabasen `Avvdatum`, 2016–2018 efter 2015-ankaret. Celler utan registrerad avverkning utgör **inte automatiskt ett bestånd där avverkning saknats**.
- Jämför samma celler med 2015 års trädslags-/volymprodukter och SGD2. **Källornas biomassakomponenter och fysikaliska enheter har inte oberoende harmoniserats.**
- Vi beräknar inte **fysiskt verifierad kvarvarande biomassa** ännu. Även klassen *nominell skanning efter* måste senare kopplas direkt till pixelens faktiska laser-/modellunderlag; avverkning kan ha skett före eller efter laserinventeringen och restbiomassa i beståndet beror på stubbar, fällda grenar, kvarstående träd, metod och tidsförlopp.
- Testar rapportens årsantal mot de redan verkliga **17, 193, 1 002** avverkningscellerna från #198 och grupperna för skanning 2018 **22 respektive 980**.
- Syntetiska rutnät används endast i **kodtest**; ingen syntetisk observation redovisas som verkligt resultat.

## Vad skulle ge ett tillförlitligt användbart medelvärde efter avverkning?
1. För varje avverkningspolygon: avverkningsdag och om det avser kalavverkning eller annat ingrepp, med källproveniens.
2. För SGD2:s faktiska pixelunderlag: en verifierad observationsdag **efter** avverkningsdagen, lämplig tidsmarginal, inte bara 2,5 km-metadata.
3. Verifierad fysiskt jämförbar definition **ton torrsubstans/ha ovan stubbskär** och en extern provytekontroll av postavverkningstillstånd. Kvarstående trädstammar och liggande avverkningsrester är **inte samma biomassakomponent**.
4. Tillräckligt antal oberoende bestånd och kontroller för trädslag, volym/ålder och avverkningstyp. 20 rasterceller är inte 20 oberoende avverkningar.
5. Därefter kan man använda en försiktigt validerad **medelbiomassa per hektar på faktiskt eftermätta avverkningar** i historiska scenarier, med osäkerhet och kontroll av återväxt.

## Nästa steg efter verifierad PR
Granska om **SGD2-rastertjänstens band med UnixDay eller annan källmetadata** kan koppla faktisk pixelvis modellobservationsdag till avverkningsdag, annars separera rapporten som **produktbaserad proxy** och inte restbiomassakalibrering.

**Ingen ny fysisk biomassa för 2003–2018 eller modell-v2 skapas i #227.**
