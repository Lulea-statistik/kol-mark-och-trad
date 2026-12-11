# #295 – Faktisk historisk ålder och virkesvolym **före** registrerad avverkning

## Beslut efter #294
Ålder 65/80/100 år i #294 var en ren känslighetsparameter, med mycket liten effekt på den preliminära kommuntotalen. Det är däremot inte bevis för att 80 år beskriver verkliga slutavverkningar. Det finns en bättre kontroll: använda SLU:s redan arkiverade och verifierade **ålder och TOTALVOL för 2000, 2005 och 2010** på exakt de celler som faktiskt avverkades senare.

## Metod
Återanvänd verklig avverkningstidslinje från #270, byggd på Skogsstyrelsens `Avvdatum`, 25 m och EPSG:3006. Verifiera originalkällornas koordinatsystem innan operation:
- 2015 biomassa: EPSG:3006, 12,5 m.
- SGD2 original biomassa: EPSG:3006, 10 m.
- Ålders- och virkesvolymprodukter 2000/2005/2010: EPSG:3021, 25 m.
- NMD2018: EPSG:3006, 10 m.

Gör riktig rasteromprojektion av **hela griddet** från ålder och volym till analysens EPSG:3006/25m med WarpedVRT, och tillämpa därefter NMD2018:s strikta skogsmask och exakt de två källankarnas giltiga skogsceller.

För varje skogscell identifieras **första registrerade avverkningsår 2004–2015** respektive **2004–2018**. Därefter:
1. Välj närmaste *giltiga* historiska åldersprodukt som faktiskt föregår avverkningen (2010, 2005 eller 2000).
2. Beräkna en **modellprojekterad** ålder vid avverkning som källålder plus tidsavstånd; denna projektion är inte en observerad ålder.
3. Läs samtidig historisk virkesvolym från **samma originalproduktår** som vald ålder. Historisk volym är en diagnostisk kontroll, aldrig extra biomassankare.
4. Redovisa antalet verkligt avverkade celler som har sådana pre-event-källor, genomsnittlig beräknad ålder, åldersgrupper under 65 / 65–79 / 80–99 / 100+, avvikelse mot 65/80/100 års hypoteser och geografiska 20 km-block.
5. Celler utan giltiga tidigare åldersprodukter redovisas som saknade och får inte 80 års ålder påklistrad som om det vore en mätning.

### Avgränsningar
- SLU Skogskarta 2015 saknar eget åldersraster. **Ingen framtida eller efter-avverkning-ålder används.**
- 2000 är före den verifierade avverkningsregistreringens början 2003. En cell kan ha avverkats 2000–2002 utan att vara registrerad. Alla analyser med år 2000 måste märkas med denna reservation.
- Flera händelser efter samma första registrerade avverkning eller gallring kontra slutavverkning kan inte särskiljas säkert här.
- Åldersrastren 2000/2005/2010 är själva *modellerade produkter*, och tidigare #272 visade betydande produktmetodbrott. Kontrollens MAE mot 80 år är därför **inte en sann modellvalidering mot fältobservationer**.
- Fortfarande saknas oberoende biomassavalidering, vilket betyder att **varken V3 eller en senare V4 godkänns som en verifierad historisk totalbiomassaserie**.

## Stoppregel och fortsättning
Resultatet ska avgöra om det finns tillräckligt historiskt pre-event-data för att kalibrera ett alternativ till 80-årsantagandet. Om data är för fragmentariska eller åldersproduktens modellbrott för stora, behåll V3:s öppet antagna 65/80/100 års intervall och stoppa ytterligare numeriska förfiningar. Om källorna har rimlig täckning och konsistens, pröva då en versionsstyrd **V4 med verklig historisk ålder och volym som prediktorer** mot ett oberoende referensunderlag och geografiskt blockbaserad validering. Nya versioner ska jämföras på samma celler med dokumenterad marginalnytta.

Källor: `docs/data/biomass_full_forest_historical_harvest_270.json`,
`docs/data/biomass_full_forest_historic_age_272.json`,
`docs/data/biomass_full_forest_locked_historical_volume_279.json`,
`docs/data/biomass_full_forest_locked_anchor_backcast_275.json`.
