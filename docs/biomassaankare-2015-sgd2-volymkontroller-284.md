# #284 – Rättad metodstyrning: biomassaankare 2015/SGD2, historisk volym enbart kontroll

## Beslut
**De enda biomassankarna är SLU2015 och SGD2 (produktetikett 2018).**
SGD2:s faktiska pixelvisa laserskanningsår är inte fullständigt verifierade.
**Virkesvolym 2000, 2005 och 2010 är inte biomassankare** och ska inte
förvandlas till biomassa med en godtycklig koefficient. Att ett separat
original för biomassa 2005 inte återfunnits blockerar inte fortsatt
ankarförankrad modellutvärdering.

## Faktiskt underlag från mergade #275, #277, #279, #280
- Förankrad fast population: 1 286 044 skogsceller, 80 377,75 ha, EPSG:3006/25m.
  NMD2018-mask och kända avverkningar kan inte garantera skogstillståndet år 2000.
- Äldre TOTALVOL, original EPSG:3021/25m, reprojicerat som hela rastergrid till
  det faktiska analysgridet EPSG:3006/25m: 1 161 208 celler med alla tre årgångar.
- Modellproduktens råsummor 2000/2005/2010 på den gemensamma volympopulationen:
  131,585 / 129,532 / 165,501 miljoner (produktens råenheter, inte biomassa).
- Förändring i dessa separata volymprodukter: −1,56 % 2000–2005,
  +27,77 % 2005–2010. Andra periodens ökning återfinns i 14/14 större
  20km-block. Den kan bero på verklig beståndsutveckling **och/eller**
  skillnader i produktmetodik. Den är inte observerad biologisk tillväxt.

## Etappens verifierbara leverans
Ny maskinläsbar beslutsrapport och GitHub Action kontrollerar att alla
fyra befintliga källresultat har samma CRS, grid och ankarpopulation,
och att de tre historiska volymåren endast används som metoddiagnostik.
Ingen ny biomassamodell kalibreras och inga skenbara 2000-/2005-värden
för biomassa framställs.

## Nästa numeriska modellsteg
Jämför 2015- respektive SGD2-förankrade historiska scenarier på
**samma låsta 1 286 044 celler**, med tydligt angivna tillväxtantaganden
och geografisk 20km-blockrobusthet. Utvärdera metoder M1 (höjd),
M2 (höjd+diameter), M3 (först efter verifierad SIS/ålder) utan att
blanda prediktion av biomassakartans produktvärden med fysisk
trädtillväxt. Kontrollera skillnaden mellan respektive ankares
biomassakomponenter och produkternas observationstid först.
Beslut om fysisk bakåträkning kräver oberoende stöd; mera komplexitet
införs endast om den tillför mätbar nytta.
