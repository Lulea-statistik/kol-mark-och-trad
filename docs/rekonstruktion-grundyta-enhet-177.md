# PR #177 – Granska grundytans originalenhet och ZIP-proveniens

## Varför detta prioriteras

PR #176:s godkända verkliga körning https://github.com/Lulea-statistik/kol-mark-och-trad/actions/runs/46674425992 visade att bland **31 250** NMD2018-skogsceller med positiva grundytevärden i omdrev 1/2 fanns **71** celler inom registrerade avverkningspolygoner under 2010–2017, fördelade på **14 unika polygon-ID:n i fyra av sex provfönster**. För dessa var medianen av parvisa råvärdesskillnader **−7,40** jämfört med **+1,65** för **31 179** skogsceller utan registrerad avverkningspolygon.

Dessa **råvärden får inte rapporteras som m²/ha eller m²/ha/år** innan originaldatans fysiska enhet och versionsskalning granskats. 14 polygon-ID:n är inte 14 oberoende avverkningar.

## Vad PR #177 kontrollerar

Skriptet `scripts/audit_basal_area_original_units_177.py`:

1. Läser om Skogsstyrelsens officiella Atom-flöden och öppnar riktiga Norrbottensarkiv `sks_Grundyta_omdrev1_25.zip` och `sks_Grundyta_omdrev2_25.zip`.
2. Läser central ZIP-katalog samt små textbaserade eventuella sidofiler (t.ex. XML, PRJ, TXT) **direkt från källarkivet**, högst 128 kB per textfil; redovisar eventuella textställen som nämner grundyta, enheter och skala. Binär källdata publiceras inte.
3. Öppnar vardera **originalraster** via GDAL, verifierar EPSG:3006 och läser rasterbandets eventuella enhetsfält, datatyp, upplösning, NoData, lagringsskala och offset samt relevanta rastertaggar.
4. Redovisar faktiska metadata **separat för omdrev 1 och 2**, utan tyst antagande att numeriskt råvärde är m²/ha. Enheten och datainsamlingens metod kan skilja sig även om lagrade siffror ser lika ut.
5. GitHub Actions underkänner realjobbet om en originalkälla inte går att läsa eller grundläggande rastermetadata saknas.

## Vad detta ännu inte bevisar

Även om metadata innehåller `m²/ha` är tillväxt inte automatiskt observerad. Den produktversionens officiella beskrivning måste fortfarande visa att lagrade råvärden, faktor, korrekt måttenhet, mätmodell och geografisk tillämplighet hör ihop. Modeller från omdrev 1 och 2 kan ha skillnader i metod. Därför markerar piloten uttryckligen `physical_units_certified_from_product_definition=false` och `omdrev_directly_comparable_verified=false`; dessa flaggor får inte ändras på grund av enbart en rastertagg.

Analyserna bygger på icke-representativa provfönster inom projektets preliminära Luleå-arbetsgeometri. NMD2018 är bara skogsstatus för 2018, och avsaknad av registrerad avverkning är inte bevis för orörd skog. Inga historiska beståndsvärden för 2003 eller 2010 eller årliga tillväxttal beräknas här.

## Nästa etapp

Utifrån de **faktiskt funna** enhetsfältens, sidofilernas och scale/offset-metadata måste eventuell kvarstående tvetydighet jämföras med Skogsstyrelsens fullständiga officiella produktbeskrivning. Först när de två originalrastrens numeriska omräkningsregler är förankrade kan analysen börja tolka grundyta i fysiska enheter och utreda metodjämförbarheten.
