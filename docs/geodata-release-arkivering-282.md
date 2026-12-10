# #282 – Gemensam princip: stora geodata i verifierade GitHub Releases

Från och med #282 använder projektet följande arbetsregel för **alla nya stora geodata**:

1. **Källnedladdning bara en gång per verifierad källversion.** Begränsa geodata till projektets Luleå-arbetsgeografi i källans CRS, om licens och datakälla tillåter det. Behåll källuppgift, produktårgång, koordinatsystem (EPSG), rasterupplösning, NoData, enheter och observationstid/skanningstid (eller markera okänd).
2. **Lagra stora, återanvändbara GeoTIFF-/GPKG-/ZIP-klipp i versionsmärkta GitHub Releases**, inte som stora filer i Git-historiken. Release-taggar är immutabla; ersätt inte innehåll tyst. Ändringar i data eller metod kräver en ny versionsetikett.
3. **Kryptografisk kontroll och källverifiering.** Spara SHA-256 per fil och en maskinläsbar manifestfil. Kontrollera alltid arkivbytes mot manifest och förväntat CRS, cellstorlek, bandschema, skala och NoData innan analys. Ett lokalt derived Luleåklipp får aldrig förväxlas med nationellt original.
4. **Analyser hämtar från Releases först**. Om ett arkiv ännu inte finns får originaldata hämtas via fastställd källhämtare, men **inte** ersättas med ett raster från annat år eller syntetiska värden om källan inte är tillgänglig. Arkivering är en separat, validerad process som ska köras innan arkivet används som obligatorisk produktionskälla.
5. Små kontroller, metadata, kvalitetsrapporter, beräknade JSON-resultat, webbinnehåll och kod ligger kvar i Git-repot. GitHub Actions är beräknings- och publiceringsmiljö; dess artifacts är temporära och ska inte ersätta ett varaktigt Release-arkiv.

## Genomförd första tillämpning: höjd och diameter

Releasen `lulea-forest-structure-2015-sgd2-v1` ska innehålla **fyra käll-CRS-klipp** från SLU:
- `height2015.tif` – 2015 HGV, native EPSG:3006/12,5m
- `diameter2015.tif` – 2015 DGV, native EPSG:3006/12,5m
- `height2018.tif` – SGD2 Omdrev2 HGV, native EPSG:3006/10m
- `diameter2018.tif` – SGD2 Omdrev2 DGV, native EPSG:3006/10m
- `structure_release_manifest_282.json` – SHA-256, band/CRS/resolution/NoData, filstorlek och ursprungsbeskrivning.

**Observera:** `2018` är produktetikett för SGD2, inte verifierat skanningsdatum för varje pixel.

`scripts/verify_structure_release_282.py` gör byte- och rastermetadata-verifieringen. En ny **manuellt startad** `.github/workflows/archive-structure-release-282.yml` hämtar originala källfiler, skapar manifest, publicerar en **ny** GitHub Release och laddar därefter ned filerna på nytt för verklig efterkontroll. Om taggen redan finns sker endast en ny verifiering, aldrig tyst uppladdning över befintlig tagg. Ett avbrutet Release-arkiv kan behöva administrativ åtgärd eller en ny versionsetikett, inte ignorerad checksumma.

De redan befintliga verkliga workflows `full-city-locked-structure-276.yml` och `full-city-structure-block-validation-277.yml` har uppdaterats så att `scripts/load_structure_release_282.sh` **föredrar den verifierade releasen**. Om ingen release finns används tidigare verifierade SLU-originalhämtaren. Detta ändrar **inte** deras skogsmask, biomassankare, 20km-block eller modeller.

## Separat källbrist: kNN-biomassa 2005
Den mergade #281 har verifierat att kandidaten `https://gis.slu.se/data/slu_forest_map/2005/Data/Raster/Rt90/BIOMASS_XX_P_05.tif` ger HTTP 404. SLU anger att den äldre kNN-produkten uppskattade biomassa, men just den rasterfilens nuvarande nedladdningsplats är okänd. En **gissad** fil, omvandlad volym eller 2010-biomassa får **inte** arkiveras som verifierad biomassa 2005. Först när SLU:s verkliga fil eller en officiell bekräftad alternativa källa finns genomför vi en genuin 2005/2010-jämförelse, med separat analys av biomassakomponenterna.

## Avgränsning och verifieringsstatus
Att mergea #282 **skapar inte i sig** den nya Release-filen; den särskilda arkiverings-Action behöver köras och kontrolleras. Dessförinnan fungerar den bakåtkompatibla hämtningen från SLU. Befintliga biomass-/virkesvolym-/åldersarkiv i GitHub Releases ändras inte. Ingen modell för biologisk tillväxt eller biomassa 2000/2005 uppfinns.
