# Källspärr för observationsdatum innan volymrekonstruktion

**Status 2026-11-30:** Verifieringskod implementerad och testad mot **syntetiska** raster. Inga verkliga observationsdatum för SLU2015 respektive SGD2 har ännu verifierats på Luleås alla 25-metersceller. Inga nya historiska volym-/biomassavärden beräknas i detta steg.

## Kontroll som måste göras innan vi räknar tillbaka

| Modellankare | Tillåten metadata | Otillåtet |
|---|---|---|
| `SLU_SKOGSKARTA_2015` | `Datum_fran` från **SLU Skogskarta 2015:s** egna 2,5 km metadataindex | SGD2 UnixDay, generellt årtal 2015, enbart Sentinel2 `S2_datum` |
| `SKS_SGD_OMDREV2` | Datum från **SGD omdrev 2** band 8 (`UnixDay`), med verifierat `Omdrev=2` | SLU Skogskarta 2018 utan dokumenterad koppling |

**OBS:** De övre modellnamnen är avsiktligt strikt produktspecifika. Sätt inte `SKS_SGD_OMDREV2` som etikett för det faktiska SLU Skogskarta-rastret. Skapa i så fall först ett eget källverifierat ankare, eller avstå från datumstyrd rekonstruktion för den produkten.

### Minimikrav för källbevis

En lokal JSON-manifestfil för produkten och datumrastret ska ange `model_product`, `product`, `date_source`, `source_is_real`, `source_uri_or_filename`, `source_origin_description`; SGD kräver dessutom `mosaic_omdrev=2`; SLU2015 kräver `index_tile_size_m=2500`.

Exempel: **manifeststruktur, inte verkliga källdata**

```json
{
  "model_product": "SKS_SGD_OMDREV2",
  "product": "sgd2",
  "date_source": "SGD2 band 8 UnixDay",
  "source_is_real": true,
  "source_uri_or_filename": "VERIFIERAD_LOKAL_FIL",
  "source_origin_description": "Dokumenterad skanningsomgång och rasterprodukt",
  "mosaic_omdrev": 2
}
```

Verifiera sedan med:

```bash
python scripts/verify_observation_anchor_provenance.py \
  --model-product SKS_SGD_OMDREV2 \
  --model /lokalt/ratt_sgd2_biomassa_eller_volym.tif \
  --dates /lokalt/verifierade_sgd2_observationsdatum.tif \
  --source-evidence /lokalt/sgd2_ursprungsbevis.json \
  --output /lokalt/sgd2_observationskontroll.json
```

Skriptet läser hela 25-metersdatumrastret, kontrollerar EPSG:3006, källetiketter och datumintervall, geografiskt överlapp och skriver **endast metadata/QA**. Det räknar inte om ursprunglig volym eller biomassa.

## Återstående verkliga källbehov

1. **SLU Skogskarta 2015:** indexpolygoner (inklusive `Datum_fran`, eventuellt `Flygfotoar` och `Ruta_las`) över Luleå, tillhörande den verkliga volym-/biomassaprodukten. Datumet kan vara **senaste** flygfotot om flera använts.
2. **Skogliga grunddata omdrev 2:** ursprungligt omdrev 2-raster med band 8 UnixDay, verifierat `Omdrev=2` och direkt kopplat till motsvarande SGD2-volym/biomassa, inte en annan skogsprodukt som råkar kallas 2018.
3. **Avverkningsgeometrier:** Skogsstyrelsens verifierade `Avvdatum` från PR #141, i tillfälligt GeoPackage. Dessa ska klassas före/efter varje **riktigt observationsdatum**. `Arendear` får inte substitueras.
4. **Volymrekonstruktion:** kräver också trädslag, ålder, verifierat SI/bonitet och kalibrerad volymtillväxt. Dessa är skilda från källgranskningen.

## Källor

- [SLU Skogskarta produktbeskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-slu-skogskarta---produktbeskrivning.pdf) – 2,5 km metadataindex, `Datum_fran`.
- [Skogliga grunddata teknisk beskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/skogliga-grunddata---teknisk-beskrivning.pdf) – band 8 UnixDay och omdrev 2.
- [SLU Skogskarta](https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/).
