# #297 – Samma avverkade celler: ålder och virkesvolym 2000/2005/2010

## Syfte
PR #295 visade att modellberäknad genomsnittsålder vid registrerad avverkning
bland parade ålder+volym-celler var 65,94 år i 2015-urvalet och 84,48 i
SGD2-urvalet. PR #296 visade att perioden 2016–2018 (enbart SGD2)
hade en beräknad medelålder 92,88 år, baserat på 2010 års
modellerade åldersprodukt. Eftersom åldersprodukterna kan skilja sig
metodmässigt går det inte att anta att 2010 års nivå är fältobservation.

## Verklig samma-cells-kontroll
På **exakt samma 25m EPSG:3006-skogsgrid**, ursprungligen fullständigt
omprojicerad från verifierade käll-CRS:

- NMD2018: EPSG:3006, 10m, strikt skogspopulation.
- Biomassa SLU2015 EPSG:3006/12,5m och SGD2 EPSG:3006/10m
  används endast till avgränsning av respektive giltig anchorpopulation.
- Ålders- och totalvolymprodukterna för **2000, 2005, 2010** har
  verifierat original-CRS EPSG:3021/25m. Ålder läses på fullt
  omprojicerat grid med nearest, volym med average och kontrollerad NoData.
- Verkliga registrerade `Avvdatum` 2004–2018 avgör urvalet.
  Samma eventmask som #270 ger exakt 3 498 cut-celler för 2015
  och 11 752 för SGD2.

Dela upp på faktiska avverkningsperioder 2004–2009, 2010–2015,
2016–2018. En historisk produkt får **endast** ingå i paret om
dess år är tidigare än cellens första registrerade senare avverkningsår.
Det betyder exempelvis att ålder 2010 inte kan användas för en
avverkning 2008. För avverkningar 2016–2018 är alla tre källår
potentiellt före avverkningen.

För varje period, ankare och 20 km-block rapporteras:
- antalet celler med samma giltiga **ålder och volym** både 2000 och 2005,
  2005 och 2010 samt 2000 och 2010;
- antalet celler där **alla sex originalvärdena** finns (3 ålder +
  3 volym), utan att nämnaren förändras mellan åren;
- medelålder och medelvolym 2000, 2005 och 2010 på dessa **identiska** celler;
- hur åldersförändringen avviker från 5 respektive 10 kalenderår,
  andelen som får lägre ålder senare och volymprodukternas
  nivåkvot samt andel med lägre volym senare.

## Beslut
Den observerade **produktdifferensen** är inte lika med biologisk
volymtillväxt eller verkligt uppmätt åldersförändring. Äldre
oregistrerade avverkningar och gallring kan förekomma; även produktmetodiken
kan skilja sig. Bara om de tre historiska produkterna är
tillräckligt samstämmiga får data ge stöd för ny biologisk
modellkalibrering. Om osäkerhet kvarstår: behåll V3
65/80/100 år som ett transparent antagandescenario, ingen V4.

## Reproducerbarhet
Workflow laddar verifierade ursprungliga källraster från
versionsarkivet (GitHub Releases + SHA256 där tillgängligt),
hämtar samma verkliga Avvdatum-tidslinje och publicerar en liten
JSON som workflow-artifact. Inga stora raster i Git.
