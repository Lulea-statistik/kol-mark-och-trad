# PR #166 – Verifiera Norrbottens grundyta för omdrev 1 och 2

**Metodstatus 2026-12-01: källupptäckt, inga basytor eller tillväxttal är ännu beräknade.**

## Lägesbild från PR #165

Realdatakörningen https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46645036122 godkändes:
- 128 157 giltiga parade SIS–SLU2015-celler på gemensamt 25 m EPSG:3006-rutnät.
- 85 869 talldominerade (67,0 %), 7 870 grandominerade (6,1 %), 34 418 övriga (26,9 %).
- **Detta är medvetet stratifierade diagnostiska fönster, inte ett representativt kommunurval eller bevis för skogstypens fördelning.**
- SIS råvärdens enhet och tillämpningsperiod är inte verifierade.

## Ny primärkälla för grundyta

Skogsstyrelsens nedladdningssida anger två separata grundyteprodukter:
- **Omdrev 1: 2008–2016**
- **Omdrev 2: 2018–2025**

Officiella Atom-källor (länkade från Skogsstyrelsens nedladdningssida):
- https://geodpags.skogsstyrelsen.se/geodataport/feeds/SGDGrundyta_omdrev1.xml
- https://geodpags.skogsstyrelsen.se/geodataport/feeds/SGDGrundyta_omdrev2.xml

Teknisk beskrivning (Skogsstyrelsen, version 2026-05-07): https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf

Dokumentationen specificerar grundyta i **band 3 med enhet m²/ha i den publicerade 10-bands ImageServer-tjänsten**. Enhetsbeskrivningen för tjänstens band är inte i sig ett oberoende bevis för att separata ZIP-raster lagrar samma råskala. Dessa måste kontrolleras för sig.

## Vad PR #166 gör

`scripts/audit_basal_area_norrbotten_atom.py`:

1. Läser de verkliga officiella Atom-flödena.
2. Kräver exakt en nedladdningslänk med både Norrbotten i postens text och länskod **25** i filnamnet.
3. Provar HTTP HEAD och redovisar svarsstatus och Content-Length utan att ladda ned GIS-data.
4. Redovisar öppet om ett flöde saknas, en post är tvetydig eller servern inte stöder HEAD.

GitHub Actions lagrar bara källrapport i JSON. Om ingen av de officiella källfilerna identifieras ska körningen underkännas.

## Nästa steg och spärrar

- Inspektera ZIP-katalogerna och de verkliga GeoTIFF-headerfälten (CRS, upplösning, NoData, skala, datum).
- Verifiera bandets faktiska fysiska enhet och skanningstid per produkt i Luleå. Omdrev 1–2:s skanningstid varierar geografiskt och kräver källspecifik datering.
- Bara därefter: pröva grundyta och volym på **samma faktiska 25 m EPSG:3006-rastergrid**, med korrekt NoData, giltiga celler och avverkningsklass.
- Slå inte samman omdrev 1/2 till en tidsserie över tillväxt utan att förklara möjliga metodskillnader, rumsliga skanningsdatum och förändrad beståndsstruktur.
- Ålder och fysisk SIS-definition måste fortfarande verifieras innan en litteraturbaserad beståndstillväxtmodell kan köras.
- Inga historiska volymer/biomassamängder för 2003/2010 produceras och 2010 års äldre biomassa används inte som facit.
