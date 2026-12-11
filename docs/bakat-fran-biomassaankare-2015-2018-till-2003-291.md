# #291 – Två bakåträknade ankarlinjer, 2015 och SGD2/2018 till 2003

På `docs/biomass-model-decision.html` visas nu två separata linjer för
beräknade, **antagandestyrda** scenarioserier i #275:

- **SLU2015**: startpunkt vid källankare 2015, därefter bakåt till 2003.
- **SGD2**: startpunkt vid källankare med nominell årgång 2018, därefter bakåt till 2003.
- **Förvalt index = 100 vid respektive ankare**: jämför antagen procentuell
  bakåtförändring inom produkt utan att vilseleda med produkternas okända
  fysiska kompatibilitet. Det går också att välja separat råproduktnivå
  per cell, som då inte ska tolkas som harmoniserad jämförbar biomassa.
- Låg, central, hög tillväxt från #275 kan väljas i dropdown.
  Diagrammet visar varje scenarios mittpunkt (inte viktad skattning),
  och text redovisar 2003 års intervall som andel av eget ankare.
- Kurvor slutar **alltid vid det egna ankaråret**, utan ogrundad
  framskrivning till 2018 för SLU2015.

## Varför 2003 och inte 2000?
Skogsstyrelsens verifierade register för avverkningar i denna
sammanställning börjar 2003. 2000–2002 saknar verifierad fullständig
avverkningshistorik, och NMD2018-skogmask kan inte bevisa samma
skogspopulation år 2000. Originalprodukterna för virkesvolym
2000/2005/2010 får användas för metodkontroll, men inte som
biomassaankare eller tillväxtkalibrering.

## Viktiga metodgränser
#275:s scenarier bygger på **antagna tillväxttal** på fast
1 286 044-cellspopulation. Här ingår bara celler utan registrerad
avverkning 2003–2018 och utan odaterade eventpolygoner. Det innebär
inte att skogen bevisligen saknar oregistrerade avverkningar.
SGD2:s per-pixel-observationstid och källprodukternas komponentdefinitioner
är inte harmoniserade enligt #289. Kurvorna visar alltså inte faktisk
historisk tillväxt eller verklig årlig totalbiomassa i hela kommunen.

Förgranskning med GitHub Actions kontrollerar att data innehåller
alla år 2003–2015 respektive 2003–2018, ankarindex är 100,
att JavaScript är syntaktiskt giltig och att inget biomassapåstående
görs för 2000.
