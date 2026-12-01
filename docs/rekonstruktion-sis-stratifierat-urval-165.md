# PR #165 – Geografiskt spritt urval med särskilt fokus på grandominerad skog

**Status 2026-12-01: metod och verklig Actions-pilot, empiriska nya resultat inväntar godkänd körning.**

## Utgångsläge och avsikt

PR #164:s körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46643963561 verifierade att piloturvalet från PR #163 bestod av 35 541 parade 25 m EPSG:3006-celler, varav 29 843 (84,0 %) talldominerade och endast 744 (2,1 %) grandominerade. Detta begränsar jämförelser av ståndortsindex i skogstyper där gran dominerar.

## Ändrad urvalsdesign

Koden `scripts/pilot_sis_2015_species_volume_pairs.py` har nu ett nytt tillval `--sampling species-stratified`. Ursprungligt `uniform` finns kvar för reproducerbar tidigare diagnostik.

1. Skapa kandidatområden på ett 512 × 512-cellavstånd (12,8 km från ett kandidatområdes startpunkt till nästa på samma axel); använd 128 × 128 celler (3,2 km) för faktisk parning.
2. Gör en **separat screening** av högst 96 kandidatområden: 32 × 32-cellfönster kring mitten av varje kandidatområde, med endast 2015 års modellerade volymkomponenter tall, gran och löv.
3. Rangordna först områden med flest screeningceller där granvolymen överstiger tall och löv och välj upp till hälften av de högst 16 provområdena från dessa. Fyll därefter med talldominerade kandidatfönster och resterande geografiskt åtskilda kandidater.
4. Genomför först **därefter** en fullständig jämförelse av SIS Tall/Gran och SLU 2015 trädslagsvolym på identiska 25m EPSG:3006-celler för de valda fönstren.
5. Redovisa screeningantal, vilka kandidatområden som valdes, antal parade giltiga celler, antal fönster innehållande gran-/tall-/övrig volymdominans samt SIS-råvärden och modellerad volymandel per grupp.

**Viktigt:** detta är ett *avsiktligt snedfördelat, stratifierat diagnostiskt urval*, inte ett sannolikhetsurval och inte en ny skattning av skogsfördelningen i Luleå. För en kommunskattning skulle vi behöva arealvikta och utgå från en kvalitetssäkrad officiell kommungräns, NMD-skogsmask och en dokumenterad urvalsdesign.

## Kvalitetsspärrar

- Realkörningen ska hitta fler än 1 000 verkligt parade celler.
- Minst två **separata geografiska provfönster** måste innehålla grandominerade giltiga celler. Detta är en lägstanivå för att undvika att all gran kommer från en enda punkt; det bevisar **inte** statistisk oberoende mellan celler.
- Rå SIS-enhet och 2015-volymens fysisk skala verifieras inte genom korrelationer; inga SIS-värden görs om till H100-meter eller bonitet utan produktkontroll.
- 2025-års modellgeneration ger inte ett observerat 2015-/2003-SI. 2015 års volymandelar förutsätts inte oförändrade 2003.
- Den tillfälliga Luleågeometrin är en *arbetsgeometri*, ingen officiell kommungräns.
- Ingen historisk 2003-/2010-volym, biomassa eller kolförråd beräknas och 2010 års äldre biomassa används inte som facit.

## Nästa vetenskapliga steg

Parallellt med geografisk stratifiering måste originaldokumentation verifieras om SI-kartans enheter, beräkningsmodell, observationstid, trädslag och metodversion. Först därefter kan SI och verifierad grundyta prövas som indata i ett specifikt publicerat tillväxtmodellspår. Hela skillnaden mellan 2015 och SGD2 får inte användas som observerad tillväxt.
