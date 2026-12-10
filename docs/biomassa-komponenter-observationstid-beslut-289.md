# #289 – Beslutsgrind för biomassakomponenter och observationstid

## Slutsats
**Behåll SLU2015 som M1 (höjd) och SGD2 som M2 (höjd + diameter)** för
intern prediktion av biomassakartornas respektive modellvärden. #288 gav
inte tillräcklig marginalnytta för M3. Ingen M4 föreslås.

## Källunderlaget
Den befintliga källgranskningen `audit_biomass_component_comparability.py`
anger för 2015 och SGD2 ton TS/ha samt ovanmarksbiomassa som inkluderar
ved, grenar och toppar men exkluderar rötter och stubbar. För **exakt
de använda rasterversionerna** är däremot barr/löv-inkludering, identisk
höjdrelaterad nollregel och metodskillnader inte tillräckligt verifierade.
Lika enheter ger alltså inte automatiskt jämförbara biomassaskattningar.

#231 visar att originalet SGD2_BIO har EPSG:3006, 10 m och ett band;
det innehåller ingen verifierad tidsstämpel per biomassapixel.
I officiell indexdiagnostik finns 614 daterade Omdrev2-rutor som berör
Luleå, samtliga indexdaterade under 2018 med datum från 12 juli till
1 september. Dessa 2,5 km-rutor **är inte en verifierad pixelvis koppling
till SLU:s specifika SGD2_BIO-original**. SLU2015:s pixelvisa
observationstid är också olöst.

## Tillåtna resultat och stoppregel
- Fortsätt visa ursprungliga källprodukters nivåer med tydlig märkning
  och M1/M2:s internvalidering för respektive ankare.
- Tolka **inte** skillnaden mellan 2015 och SGD2 som faktisk biologisk
  tillväxt eller en verifierat harmoniserad förändring i ton TS/ha.
- Skapa ingen fysisk tillväxtkoefficient, ingen korrigeringsfaktor för
  barr/löv och ingen ny fysisk biomassaserie 2003–2018 ur dessa skillnader.
- Virkesvolym 2000, 2005, 2010 är fortfarande endast historiska
  kontrollprodukter – aldrig biomassankare.
- Tidigare hypotetiska scenarier ska fortsatt benämnas antaganden.

## Vad skulle ändra beslutet?
Begär källproducenternas bekräftelse på exakta komponenter och
modellfunktioner för SLU2015 Biomass_leaf respektive original SGD2_BIO,
samt original SGDs modell-/skanningskoppling per pixel eller annan styrkt
observationstid. För fysisk historisk rekonstruktion krävs dessutom
oberoende fältvalidering på jämförbar biomassadefinition.

PR #289 bygger en maskinläsbar beslutsrapport från redan granskade
verkliga källresultat. Inga nya stora geodata behövs i Releases.
