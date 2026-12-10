# #285 – Numeriskt beslutsunderlag för biomassankarna SLU2015 och SGD2

## Datagrund
Beslutet använder faktiska, redan publicerade källbaserade JSON-resultat från
#275 (låsta ankarbaserade scenarier), #277 (rumslig M1/M2-validering) och #279
(historiska TOTALVOL-data). Gemensamt arbetsgrid är **EPSG:3006, 25 m**.
Den förankrade populationen omfattar **1 286 044 celler / 80 377,75 ha**.
2015 och SGD2 är de enda biomassankarna. 2000/2005/2010 är volymkontroller.

## Strukturell prediktion av biomassakartans egna värden
De rumsliga testerna är leave-one-20km-block-out. Den användbara jämförelsen
är inom varje ankarprodukt; RMSE mellan produkter kan inte likställas med
förmågan att prediktera verklig biomassa.
- SLU2015: RMSE M1 (höjd) 16,5267; M2 (höjd+diameter) 16,5248.
  Förbättring cirka **0,011 %**: M1, mindre komplexitet.
- SGD2 (produktetikett 2018): RMSE M1 22,9626; M2 7,3311.
  Förbättring cirka **68,07 %**: M2.
- Stoppregel: M2 väljs endast vid minst **2 % lägre sammanvägd
  holdout-RMSE** och förbättring i majoriteten av geografiska 20km-block med
  minst 1 000 giltiga celler. Resultaten kontrolleras maskinellt.
- M3 (SIS/ålder) är **inte prövad här**; datakvalitet och tidsrelevans måste
  först verifieras. Varken M1 eller M2 är en biologisk tillväxtmodell.

## Numerisk bakåträkning – antagandescenarier, inte skattad biomassa
#275 innehåller låg/central/hög scenariobakåträkning från båda ankare.
#285 redovisar 2003, 2010 och 2015 på samma förankrade population,
inklusive osäkerhetsspann och numeriska differenser mellan ankarbaserade
**råproduktvärden**. Värdenas mittpunkter är endast visningshjälp,
inte sannolikhetsvägda skattningar. Redovisa de två ankarnas
produktnivåer var för sig; de olika biomassakomponenterna är
**inte harmoniserade** och SGD2:s pixelvisa skanningsdatum är inte
fullt verifierade. Att slå ihop ankarscenarierna till ett medelvärde
vore därför missvisande.

## Beslut
Behåll 2015/M1 och SGD2/M2 som interna förklaringsmodeller för
respektive modellprodukt. Fortsätt inte med fysisk rekonstruktion av
historisk biomassa förrän (a) biomassaenheter/komponenter är harmoniserade,
(b) relevanta observationstidpunkter verifierade, (c) tillväxtantaganden
kan valideras oberoende och (d) 20km-blockrobustheten består.
Detta är en **numerisk jämförelse och prioritering**, inte en ny fysisk modell.
