## Åtkomstkontroll efter PR #178-körning #1

Den första verkliga körningen https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46831264801 misslyckades vid `ImageServer?f=pjson` med **HTTP 401 Unauthorized**. Detta är inte ett bevis för att tjänsten saknar band 3 eller 8. Skogsstyrelsens webbplats uppger att **raster-REST/WMS kräver ett särskilt användarkonto**, medan myndighetens fristående beräknings-API använder OAuth och därför **inte** får sammanblandas med ImageServer-inloggning.

Korrigeringen registrerar `BLOCKED_RASTER_SERVICE_AUTHENTICATION_401_NOT_VERIFIED` när och endast när servern returnerar en faktisk 401. I det läget måste:

- `official_service_reachable=false`, `service_band_count=null`, `available_rounds={}` och `live_service_supports_bands_3_and_8=false`. Detta avser **inte verifierat, åtkomstblockerat**, inte att banden saknas.
- `zip_to_service_value_equivalence_tested=false`, `zip_original_units_certified=false` och `per_pixel_scan_dates_read=false` kvarstå.
- Andra fel (inklusive nätverksfel, felaktig tjänstesvarskod eller bristande bandantal i ett auktoriserat svar) fortsatt stoppa realjobbet.

Om ett behörigt rastertjänstkonto finns kan GitHub Actions-konfigurationen använda repository secrets `SKS_RASTER_USERNAME` och `SKS_RASTER_PASSWORD` för HTTP Basic-authentication-försök. **Autentiseringsmetoden måste bekräftas av Skogsstyrelsen** om Basic inte accepteras; detta är en möjlig integration, inte ett påstående att tjänsten accepterar just Basic. Inga autentiseringsuppgifter skrivs i logg eller QA. Behörighet och rätt att använda åtkomsten är en förutsättning.

**En grön körning med status BLOCKED är endast en godkänd rapportering av begränsad åtkomst. Den är inte en godkänd granskning av rastertjänstens faktiska bandmetadata eller enheten hos ZIP-raster.**

# PR #178 – Officiell måttenhet i tjänsten jämfört med ZIP-rastrens osäkra enhet

## Verifierat i PR #177

Godkänd realdatakörning: https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46830794635 .

De faktiskt nedladdade Norrbotten-arkiven för Skogsstyrelsens grundyta har:

| Ursprunglig egenskap | Omdrev 1 | Omdrev 2 |
|---|---|---|
| Verklig GeoTIFF-cellstorlek | 12,5 × 12,5 m | 10 × 10 m |
| Raster-scale | 1,0 | 1,0 |
| Raster-offset | 0,0 | 0,0 |
| Band-unit tag | Saknas | Saknas |
| ZIP-sidofil | .tfw | .tfw |

**Den ursprungliga upplösningen är alltså olika** trots att båda ZIP-filnamnen slutar på `_25.zip`. Äldre grundyteanalyser har korrekt använt en gemensam 25m EPSG:3006-jämförelsegrid, men medelvärdena är omsamplade från olika ursprungliga rutnät.

## Ny relevant officiell specifikation

Skogsstyrelsens tekniska beskrivning, daterad **2026-05-07**, s. 2–3:

https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf

Specifikationen anger:

- Band 3: **Grundyta, enhet m²/ha**.
- Band 8: **UnixDay**, antal dagar sedan 1970-01-01. Det är en mycket mer specifik tidsuppgift än metadataåren 2009/2018 från de tidigare 2,5-km-rutorna.
- Band 10: **NMDproduktivitet**, separat informationsslag.
- Funktionen **Tillväxt** beräknar höjdtillväxt per tillväxtsäsong, inte nödvändigtvis grundytetillväxt.

Skogsstyrelsens bakgrundssida påminner om att grundytan beräknas ur laserskanning och Riksskogstaxeringens referensytor; det är modellskattningar och kan lokalt avvika från verkligheten:

https://www.skogsstyrelsen.se/skogligagrunddata

## Vad denna PR genomför

`scripts/audit_sks_image_service_units_178.py`:

1. Läser **live** metadata från den officiella v3.1 ImageServer-tjänsten, inte en cache eller lokalt skapad produkt.
2. Kräver minst åtta tjänsteband och verifierar via verkliga REST-frågor att både **omdrev 1 och 2** har identifierbara källraster.
3. Dokumenterar rasterfunktionernas namn, CRS-/pixelstorleksmetadata och mängden identifierade omdrevsraster.
4. Redovisar kopplingen till officiella tekniska specifikationens benämningar för band 3 och 8.
5. Behåller ett **hårt stoppvillkor**: tjänstens enhet m²/ha gäller för den specificerade tjänsteprodukten; det är fortfarande inte bevis att de äldre nedladdade ZIP-GeoTIFF:ernas numeriska värden har exakt samma dataversion, värdeskala och bearbetningsregler.

Körningen exporterar endast aggregerad QA i JSON, inga källpixlar.

## Kvarstående kontroll innan fysisk trend

1. **Jämför värden i de faktiskt nedladdade ZIP-rastren med tjänstens band 3** för slumpmässigt eller geografiskt stratifierat utvalda koordinater och respektive omdrev, med explicit val av källa i tjänsten. Skillnader p.g.a. rastergrid och omsampling måste beaktas.
2. Undersök om tjänstens **band 8 UnixDay** för respektive omdrev kan ge mer exakt pixelvis skanningsdatum inom samma positiva NMD2018-skogsceller. Kontrollera mosaikregler och datumets härkomst.
3. Om värdeöverensstämmelsen kan styrkas, redovisa grundytans differens i **m²/ha** men håll separerat den statistiska frågan om modelljämförbarhet och avverkning.
4. Först därefter pröva förändring över verkligt daterade tidsintervall. En grundytedifferens är fortfarande inte samma sak som en faktisk årlig biomassaproduktion.

Inga biomassavärden eller historiska kolstockar för 2003 eller 2010 beräknas i denna PR.
