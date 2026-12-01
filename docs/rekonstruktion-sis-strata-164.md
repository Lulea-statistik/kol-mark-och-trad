# PR #164 – Avgränsa vad SIS–trädslagsjämförelsen faktiskt visar

**Status 2026-12-01: metodkontroll med verkliga parvisa rasterdata från PR #163. Ingen historisk biomassa beräknas.**

## Kontrollerat resultat för PR #163

GitHub Actions https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46642733839 gav 35 541 identiska 25 m EPSG:3006-celler med giltiga SIS-värden för tall/gran och modellerade SLU-2015-volymer. Volymdominerande 2015-grupper:
- Tall: 29 843 celler, ca 84,0 % av pilotens par.
- Gran: 744 celler, ca 2,1 %.
- Övriga, inklusive lövdominans och tvetydiga likheter: 4 954 celler, ca 13,9 %.

Granskningen av GitHub Actions-loggarna bekräftar antalen, men **inte** korrelationerna/percentilerna i fullständiga artefakten. De får inte återges som empiriskt verifierade innan aggregerad QA-JSON öppnats.

## Ny kontrollerad kvalitetsrapport

`scripts/audit_sis_species_sample_balance.py` läser den riktiga `sis_2015_pairs_qa.json` från realdatakörningen och:
1. Säkrar totaler och identisk cellpopulation för tall-SIS respektive gran-SIS.
2. Beräknar volymdominansandelarna med explicita gränser: tall >75 %, gran <5 %, färre än 1 000 grandominerade celler.
3. Markerar hela studien som **icke-representativ**: urvalet består av deterministiskt valda arbetsfönster, är inte ett sannolikhetsurval och viktar inte efter Luleås skogsareal.
4. Tillåter **ingen historisk tillväxtparameter, enhet, orsakstolkning eller 2003/2010-biomassaskattning**.
5. Sparar en separat aggregerad rapport som arbetsflödesartefakt utan rågeodata.

## Vetenskaplig källkontroll för SIS

Skogsstyrelsens geodatabeskrivningar listar en särskild **produktbeskrivning för raster Skogliga grunddata Ståndortsindex 2025**. En identifierad officiell produktbeskrivningslänk är:

https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-skogligagrunddata-standortsindexsis---produktbeskrivning.pdf

Webbsidans länk och produktnamn har identifierats, men PDF:s faktiska innehåll och version har **inte kunnat öppnas och verifieras** i denna etapp. Därmed får vi inte tillskriva de två ZIP-rasterfilerna exakt enhet, H100-referensålder eller historiskt underlagsår utan fortsatt dokumentgranskning. SLU:s Riksskogstaxering beskriver generellt ståndortsindex SIS som **H100 i meter enligt ståndortsfaktorer**, men det är inte ett bevis för exakt pixelvärdeskala eller produktversion i ZIP:en:

https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/faltinstruktioner/ris_fin_2025.pdf

Det är dessutom principiell skillnad mellan **ståndortens produktionsförmåga** och **observerad eller modellerad årsvis tillväxt**. SI-värden för tall och gran kan vara två artvisa potentialskattningar för samma geografiska cell; de utgör inte två observerade bestånd eller två parallella tillväxtserier. En SI-karta skapad 2025 är inte automatiskt historisk ålder 2015 eller 2003.

## Beslut för nästa analys

- **Först verifiera SI-produktens metod och enheter** från original-PDF eller annan officiell entydig produktdokumentation.
- Gör därefter **stratifierat geografiskt urval**, så att också grandominerade skogsområden får tillräckligt antal oberoende provblock. Rapportera antal block, inte enbart antal korrelerade rasterceller.
- Jämför fysiska SIS-värden per art först om skala och årskoppling är dokumenterade.
- Grundyta från omdrev 1/2 samt tidsrelevant ålder måste verifieras separat för tillväxtmodellering.
- Aktuella 25 m-celler i den använda Luleåmasken bygger på **arbetsgeometri**, inte juridiskt fastställd kommungräns; ingen officiell kommunstatistik får skattas från denna pilot.

**Slutsats:** PR #163 bekräftar teknisk rasterparning men de 744 grandominerade cellerna gör generella slutsatser om granskog ogrundade. Därför är SI–volym ännu endast en diagnostisk kontroll, inte ett grundat tillväxt- eller biomassaresonemang.
