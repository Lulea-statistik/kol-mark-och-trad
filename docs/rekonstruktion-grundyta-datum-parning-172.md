# PR #172 – Matcha samma grundyteceller med båda faktiska metadataåren

## Verifierat före denna PR

- I PR #169, Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46650611091 , gav grundyterastren **88 942** giltiga parade celler: **53 779** positiva i båda omdreven, **32 249** noll i båda. För positiva par var median råvärdesskillnad +0,64.
- I PR #170, Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46657549230 , daterades **1 512 metadata­rutor till 2009** (omdrev 1) och **1 508 till 2018** (omdrev 2) inom Luleå-arbetsgeometrins bounding box.
- I PR #171, Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46665126038 , fick **88 142** celler geografiskt entydiga datum från båda omdreven; intervallet var **nio kalenderår** och inga överlappande datumrutor i de sex fönster med giltiga datumpar.

Dessa kontroller avser hittills **två olika cellpopulationer**. Att subtrahera eller kombinera deras totaler är inte en giltig direkt join.

## Exakt vad den nya realdatapiloten gör

`scripts/pilot_matched_basal_area_scan_years.py`:

1. Bygger samma diagnostiska 25-metersmask i EPSG:3006 från den uttryckligt deklarerade EPSG:4326-arbetsgeometrin (inte juridiskt fastställd kommungräns).
2. Öppnar Skogsstyrelsens riktiga grundyteraster för omdrev 1/2 ur två officiella Norrbottens-ZIP. Källornas CRS verifieras och deras kompletta **rastergrid** läses genom WarpedVRT mot exakt samma 25-metersrutnät; ursprungsrasterdata återpubliceras inte.
3. Hämtar riktiga daterade 2,5-km-polygoner från officiell ArcGIS REST-tjänst, rasteriserar deras geometrier till **samma fönster och pixeltransform** och skiljer entydig datering från överlapp eller datumluckor.
4. Tillåter endast celler med **giltig grundyta i båda omdreven** och **ett enda daterat rasteriserat metadataår per omdrev**, där omdrev 2 är senare än omdrev 1.
5. Räknar på just denna gemensamma population antal och andel noll/positiva grupper, kalendariska skanningsårsintervall samt råa grundytefördelningar och parade skillnader. Dessa avser **exakt samma celler** och inte två tidigare oberoende populationer.
6. Realdatatestet kräver minst 1 000 verkliga parade celler och flera geografiska provfönster. Metodutdata är enbart aggregerad QA i JSON.

## Tolkningsspärrar

- Skogsstyrelsens `Datum` är en metadataangivelse per 2,5-km-ruta. En sådan ruta kan ha flera skanningstillfällen. Därför är det **inte säkert** att varje 25-meterscell verkligen observerades på exakt den dag som anges.
- Skillnaden mellan 2009 och 2018 får i detta steg **inte** divideras med nio och kallas årlig skoglig tillväxt. Olika modellversioner, kalibreringar, gallring, slutavverkning och förändrad marktäckning kan ge stora skillnader.
- Råvärdenas fysiska enhet är inte slutligt verifierad; ingen enhetsomräkning till m²/ha görs i piloten.
- NMD2018-skogsmasken och verklig avverkningshistorik är **inte inkopplade** i denna analys. De måste granskas på samma datumparade population innan biologiska slutsatser.
- Urvalet av åtta geografiskt spridda fönster är inte ett sannolikhetsurval och kommunmasken är en preliminär arbetsgeometri. Utfallet är inte officiell Luleåstatistik.
- **Ingen** biologisk årsvis tillväxt, historisk volym eller biomassa för 2003 och 2010 beräknas.

## Beslut för nästa steg

Efter en godkänd realdatakörning ska vi först granska antal och fördelning av **verkligt samtidigt daterade och parade grundyteceller**. Därefter verifiera de bägge grundyterastrens fysiska enhet och produktversion, samt koppla faktisk avverkning och NMD2018-skogsmask på dessa celler. Först därefter kan vi överväga en forskningsbaserad tillväxtmodell med tidsrelevant ålder, artandelar och ståndortsindex.
