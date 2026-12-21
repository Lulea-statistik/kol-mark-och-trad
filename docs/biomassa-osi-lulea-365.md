# ÖSI – verifiering av historiska beståndspunkter i Luleå (#365)

**Verifierat 2026-12-21 på den faktiska originalleveransen.** ÖSI är en historisk beståndsinventering, inte en oberoende biomassamätning. Ingen V3/V4 eller tidigare modellpopulation ändras.

## Rätt produkt och reproducerbarhet

- [Skogsstyrelsens separata ATOM-flöde för punkter](https://geodpags.skogsstyrelsen.se/geodataport/feeds/Osi_pkt.xml), [produktbeskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/osi---oversiktlig-skogsinventering-punkter---produktbeskrivning.pdf).
- Rätt fil är [sksOSIpunkt_gpkg.zip](https://geodpags.skogsstyrelsen.se/geodataport/data/sksOSIpunkt_gpkg.zip), 299 119 346 byte; SHA-256 `90cf9e709b7304690a5ce286a9b0436bc9f6c0736b961b3bae827e641217d7ac`. GeoPackage från 2024-02-19; 3 509 426 poster. Den länsvisa ZIP:n från #364 avser scannade kartor och är inte den primära punktleveransen.
- Faktisk GPKG CRS kontrollerad mot EPSG:3006 (även WKT). Projektets befintliga förenklade kommungräns har deklarerat/verifierat EPSG:4326; den transformerades till 3006 före punkt-i-polygon. Enbart R-tree för grovt urval, exakt geometrikontroll därefter.
- Faktiskt kodfält är tvådelat: LanKod=25 och KommunKod=80, inte en ensam kod 2580. [Maskinläsbart resultat](data/osi_lulea_audit_365.json), inklusive schema, källhashar och tre urval. [Skript](../scripts/audit_osi_lulea_365.py) reproducerar resultatet från ZIP och kommungräns; workflow verifierar och arkiverar oförändrad offentlig källa i GitHub Release, inte Git-historiken.

## Lokalt källutfall

| Kontroll | Antal |
|---|---:|
| Luleåkod | 27 191 |
| Inuti projektgräns | 27 190 |
| Båda | 27 179 |
| Endast kod | 12 |
| Endast geografiskt | 11 (9 Boden, 2 Piteå) |
| Produktiv skogsmark enligt Luleåkod | 27 190 |
| Myr enligt Luleåkod | 1 |

Kodurvalet är huvudredovisning; spatialt urval och snitt redovisas separat. Skillnaden kan bero på förenklad gräns, historiska uppgifter eller gränsnära punkter. Ingen automatisk rättning.

## Produktiv skogsmark, kodurval

| Mått | Resultat |
|---|---:|
| Summerad rapporterad areal (ej unik geografisk täckning) | 130 461,2 ha |
| Positiv ålder och positiv volym samtidigt | 22 927 poster |
| Ålder = 0 | 2 911 |
| Volym = 0 | 4 262 |
| Både ålder och volym = 0 | 2 910 |
| Ålder över 250 | 6 |
| Ålder över 300 | 1 |
| Median historisk ålder | 55 |
| Arealviktad historisk ålder, alla icke-negativa | 68,15 |
| Arealviktad ålder 0–250 | 67,94 |
| Arealviktad ålder 1–250 | 75,94 |
| Median råvolym per hektar | 60 |
| Arealviktad råvolym per hektar, inklusive noll | 69,98 |
| Arealviktad råvolym, positiva | 82,90 |
| Trädslagsfält sluter till 10 | 24 284 |

Inventeringsår 1981–1993 (2 poster 1981, trots att dokumentationen anger 1982–1993); 1988 störst med 7 173 produktiva poster. Inga saknade ålders- eller volymvärden i produktiva kodposterna. Åldersfältet AlderIdag uppfyller identiteten AlderIdag − Alder + Inventeringar = 2024 för samtliga 27 190 produktiva poster. Det är alltså ett framräknat fält, **inte en inventerad ålder 2024**; använd Alder och Inventeringar i historisk analys. Volym- och trädslagsfältens exakta enheter och kodkonventioner dokumenteras inte fullständigt i produktbeskrivningen; här återges därför råvärden, inte konverterad biomassa.

## Upprepade punkter – stor metodfråga

Alla 27 191 käll-ID:n är unika, men 1 599 punkter har två poster (1 598 grupper när endast produktiv skogsmark ingår). Bland produktiva grupper har 1 595 samma inventeringsår, 1 585 samma uppgivna areal och ingen samma ålder. Endast 57 har samma volym. Faos, Skifte, AvdNr och Del saknas för samtliga kodposter, så ett komplett bestånds-ID kan inte skapas från dessa fält. Kartid1 är inte unikt.

| Rent diagnostiskt scenario | Postantal | Summerad rapporterad areal ha | Arealviktad råålder | Arealviktad råvolym |
|---|---:|---:|---:|---:|
| Alla produktiva poster | 27 190 | 130 461,2 | 68,15 | 69,98 |
| En post per läge, lägsta ålder | 25 592 | 122 230,2 | 64,50 | 73,78 |
| En post per läge, högsta ålder | 25 592 | 122 229,0 | 72,39 | 74,54 |
| En post per läge, lägsta volym | 25 592 | 122 231,0 | 65,17 | 73,75 |
| En post per läge, högsta volym | 25 592 | 122 228,2 | 71,73 | 74,57 |

Varken alla-poster eller en-post-per-läge är ett verifierat unikt arealmått. Upprepade punkter kan avse alternativa registreringar eller flera beståndsskikt; välj inte bort poster godtyckligt. Redovisa dem som eget stratum och jämför med arkivkartor/leverantörsbesked om möjligt. Arealvägning är en diagnostisk skattning på rapporterade poster, inte representativ kommunstatistik.

## Beslut och nästa steg

**ÖSI har tydlig positiv informationspotential.** Jämför i #366 med verkliga SLU 2000 ålder och volym på gemensamma lägen och flera lokala stöd (punktcell, grannskap), med inventeringsår och trädslagsstrata. Avgränsa åldersframräkning till hypotetiskt kontinuerligt bestånd; före-2000-avverkningar/gallringar är inte fullständigt observerade. Skilj nollor från bortfall, upprepade punkter från unika, och pröva alternativkostnaden på samma population med och utan ÖSI. Inga nya historiska totalskattningar förrän stöd, täckning och beroenden är bedömda. Ingen påstådd oberoende fysisk biomassa eller V4.

Inga enskilda koordinater ingår i denna rapports JSON. Ursprungsfilen är offentlig; Release-arkivering är konfigurerad men ännu inte bekräftad före workflow-körning.
