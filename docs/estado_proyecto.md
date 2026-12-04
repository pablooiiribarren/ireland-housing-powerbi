# Estado del proyecto — Power BI · Vivienda en Irlanda

Última actualización: 2026-12-04 (fase 3: sin Release ni copia derivada; README, brief y pie del informe con la presentación del proyecto de Navarra).

## 0. Estado actual

**Fase 3: hecha.** Correcciones del informe, revisión independiente, rangos entre las tres reglas, licencia MIT, definición sin copia derivada (§9), README y capturas con la presentación de Navarra, `docs/brief_informe.md`, pie del informe, `verify.py compare` en Desktop (2.235 valores, 0 diferencias) y motivo de R5b calculado por dos vías (§11). Pendiente: abrir y actualizar el informe actual desde un clon limpio; revisión independiente de la presentación nueva y del motivo de R5b (la anterior es previa); muestra manual de casi duplicados. **Fase 2 (informe) y fase 1 (modelo): cerradas** (§5, §10, §12).

### Aviso «cambios pendientes en sus consultas»: causa probable y solución

| Cómo se abrió | Conexiones externas | ¿Aviso? |
|---|---|---|
| Original, TMDL sin anotaciones de consulta | Sí | Sí |
| Copia, sin anotaciones | Todavía no | No |
| La misma sesión de la copia | Después, sí | Sí |
| Original, con anotaciones | Primero no, después sí (CLI, ADOMD, MCP) | No |

- **Causa probable, no demostrada:** coinciden un TMDL escrito fuera de Desktop sin las anotaciones que Desktop pone a sus consultas y una conexión externa. Cada caso se ha observado una vez y no se conoce el mecanismo. No se sabe qué anotación importa.
- **Solución (comprobada en una sesión):** añadir al TMDL, con Desktop cerrado, `PBI_QueryOrder` (modelo), `PBI_ResultType` (parámetro) y `UnderlyingDateTimeDataType` (columnas de fecha), copiadas de lo que Desktop escribió en una copia desechable. Al guardar la copia, Desktop cambió a «Long Date» tres formatos de fecha; no se copió ese cambio, y al guardar el original no los volvió a tocar.
- **Si reaparece:** no pulsar «Aplicar cambios» ni «Descartar cambios»; cerrar sin guardar. El incidente en que «Aplicar» borró tablas (§10) fue con consultas creadas en el modelo en vivo; no se ha probado qué hace con consultas cargadas desde TMDL.

### Resumen de la fase 0

| Paso | Estado |
|---|---|
| 1. Fuentes: URL, licencia, frecuencia, tablas CSO | Hecho (verificado en web el 03/12/2026; definiciones de la CSO leídas el 04/12/2026). Ver §1. |
| 2. `script/download_data.py` | Ejecutado contra las fuentes reales el 04/12/2026 sin errores. |
| 3. `script/profile_raw.py` → `docs/profiling.md` | Generado con los datos reales, incluida la §8b (diagnóstico de bloques). Su §10 aplica la secuencia aprobada (§6). |
| 4. Contraste con cifras oficiales → `docs/contrast.md` | Generado (bloques A–E). Resultados en §8. |
| 5. Pregunta, modelo, reglas y medida | §4–§7 reescritas según las decisiones del 04/12/2026 (§9). |

La fase 0 empezó en un entorno en la nube sin acceso a las fuentes; la descarga y el perfilado se hicieron en el PC. Orden, con el intérprete de `.venv` (`py -3.11 -m venv .venv`):

```
python -m pip install -r requirements.txt
python script/tests/test_pipeline.py    # pruebas con datos sintéticos (sin red)
python script/download_data.py          # descarga + manifiesto; exit 1 si algo falla
python script/profile_raw.py            # -> docs/profiling.md + docs/profiling_summary.json
python script/contrast_official.py      # -> docs/contrast.md
python script/prepare_ref.py            # -> data/ref/rppi_hpm09.csv y cso_hpa02.csv
python script/tests/test_verify.py      # pruebas de verify.py
python script/verify.py expected        # -> docs/expected_metrics.json
python script/verify.py compare         # con el proyecto abierto y actualizado en Desktop
```

En este PC, Avast intercepta el TLS y `pip` necesita `--use-feature=truststore` (usa el almacén de certificados de Windows; la verificación sigue activa).

`download_data.py` descarga a una carpeta temporal y solo sustituye los ficheros y el manifiesto si todas las fuentes pasan las comprobaciones; si no, deja todo como estaba y escribe `data/manifest.failed.json`.

Si la web del PPR devuelve una página HTML en vez del zip (tiene un aviso que hay que aceptar), el script falla con un mensaje claro: descargar `PPR-ALL.zip` a mano y ejecutar `python script/download_data.py --ppr-file <ruta>`.

## 1. Fuentes

### 1.1 Residential Property Price Register (PPR) — fuente principal

| Campo | Valor | Verificado |
|---|---|---|
| Organismo | Property Services Regulatory Authority (PSRA), en virtud de la sección 86 de la Property Services (Regulation) Act 2011 | Sí (data.gov.ie) |
| Página | https://www.propertypriceregister.ie/website/npsra/pprweb.nsf/page/ppr-home-en | Sí |
| Descarga completa | https://www.propertypriceregister.ie/website/npsra/ppr/npsra-ppr.nsf/Downloads/PPR-ALL.zip/$FILE/PPR-ALL.zip (enlace "Download All" de la portada) | Sí: descargada el 04/12/2026 sin que apareciera el aviso HTML |
| Cobertura | Todas las viviendas compradas en Irlanda desde el 1/1/2010, según lo declarado a Revenue para el impuesto de transmisión (stamp duty) | Sí |
| Frecuencia | Semanal según gov.ie. La portada mostraba "REGISTER LAST UPDATED - 02/12/2026 17:50:25" el 03/12/2026. La web de la PSRA no publica calendario. | Sí |
| Licencia / reutilización | La PSRA no nombra una licencia abierta. Su página de reutilización (https://www.psr.ie/re-use-of-public-sector-information/) permite reutilizar gratis en cualquier formato con condiciones: citar la fuente y el copyright de la PSRA, reproducir con exactitud, no usar de forma engañosa ni con fin principal publicitario; sin garantía de exactitud; y (releída el 04/12/2026, faltaba en este resumen y en el texto de licencia del manifiesto) no usar para fines ilegales, inmorales, fraudulentos o deshonestos. data.gov.ie etiqueta el subconjunto de Dublín como CC BY, pero eso no cubre explícitamente el fichero completo. | Sí |
| Fecha de descarga y sha256 | 04/12/2026; zip `b6e16779f3d0…` (Last-Modified del servidor: 02/12/2026). Completo en `data/manifest.json` | Sí |
| Contenido descargado | 820.884 filas; fechas de venta del 01/01/2010 al 27/11/2026; CSV en cp1252 (euro = byte 0x80); precio como `€365,000.00` (único formato) | Sí (perfilado) |

Avisos de la PSRA (nota informativa de la web):
- No es un índice de precios ("not intended as a Property Price Index").
- Algunas ventas no reflejan el precio de mercado completo; van marcadas (columna Not Full Market Price).
- En inmuebles mixtos solo se registra la parte residencial.
- En vivienda nueva el precio "debería" ir sin IVA (la nota dice 13,5 %).
- Ventas de varios pisos por un precio único: depende de lo declarado a Revenue (una dirección con el total, cada piso con el precio dividido, o todas las direcciones con el total).
- **Date of Sale = fecha de la escritura (deed) tal como la introduce quien presenta la declaración**, no la fecha de presentación. La búsqueda de la web filtra por `dt_execution_date`.
- La PSRA no edita los datos: los errores tipográficos de la declaración aparecen tal cual; las correcciones llegan por declaraciones modificadas.
- La declaración se presenta normalmente en 44 días desde la escritura (Revenue), a veces más tarde → **los meses más recientes están incompletos**.

Fuente descartada como principal: subconjunto de Dublín en data.smartdublin.ie / data.gov.ie (CC BY), por ser parcial y no actualizarse (recursos de 2019–2022).

Cabecera real del CSV (perfilado del 04/12/2026): `Date of Sale (dd/mm/yyyy)`, `Address`, `County`, `Eircode`, `Price (€)`, `Not Full Market Price`, `VAT Exclusive`, `Description of Property`, `Property Size Description`. El diccionario de data.gov.ie indica `Postal Code`; el fichero trae `Eircode`. Not Full Market Price y VAT Exclusive solo toman `Yes` / `No`. En la consulta web, la PSRA marca con `**` las ventas que no son a precio de mercado completo.

### 1.2 CSO — Residential Property Price Index (RPPI) y tablas de transacciones

Licencia CSO: **CC BY 4.0**, copyright Government of Ireland; citar la fuente (https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/). El JSON-stat de PxStat solo trae el titular del copyright, sin campo de licencia.

URL de descarga (JSON-stat 2.0): `https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/<TABLA>/JSON-stat/2.0/en`. Metadatos revisados el 03/12/2026 con `ReadMetadata`; todas las tablas con fecha de actualización 18/11/2026.

| Tabla | Contenido | Periodo | Uso |
|---|---|---|---|
| **HPM09** | RPPI mensual (base 2015=100) y variaciones 1/3/12 meses. 20 series: Nacional, Dublín y Nacional sin Dublín (todas / casas / pisos); 4 áreas de Dublín (solo casas); 7 regiones (solo casas). | 2005-01 a 2026-09 | **Índice oficial principal para el contraste** |
| HPQ01 | RPPI trimestral (2015=100) y variaciones; desglose nueva / existente. Solo nacional. | 2010T1 a 2026T3 | Contraste nueva vs. segunda mano (nacional) |
| **HPM02** | Transacciones mensuales por condado (26 + total): volumen, valor, precio medio y mediana; por estado (nueva/existente), evento (presentación / escritura), tipo de comprador (hogar —primera vivienda, ex-propietario, no ocupante— / no hogar) y tipo de venta (mercado / no mercado). | 2010-01 a 2026-09 | **Contraste de recuentos** |
| **HPA02** | Igual que HPM02, anual (medianas anuales de verdad). | 2010 a 2025 | **Contraste de medianas** |
| HPM05 | Compras de hogares a precio de mercado por región RPPI (incluye las 4 áreas de Dublín); casa / piso; nueva / existente. | 2010-01 a 2026-09 | Posible desglose casa/piso (el PPR no lo tiene) |

Metodología del RPPI (notas de la CSO):
- Fuente principal: declaraciones de stamp duty de Revenue (la misma que el PPR), cruzadas con los certificados energéticos BER de la SEAI (superficie, tipo de vivienda) y con GeoDirectory (zona e índice de privación Pobal HP).
- Solo entran las declaraciones con cruce satisfactorio con BER y GeoDirectory (~75 % en el lanzamiento de 2016).
- Excluye compras de no hogares, compras no de mercado y autoconstrucción.
- Regresión hedónica móvil de 12 meses, ajustada por composición; pesos anuales según el valor de las transacciones del año anterior.
- Los subíndices regionales y de áreas de Dublín se apoyan en pocas transacciones y la CSO avisa de que pueden ser volátiles (en notas de 2016–2018 los llamaba experimentales).

**Definiciones de la CSO que condicionan el contraste** (RPPI Technical Paper, leído el 04/12/2026; el PDF está fechado en julio de 2021 según sus metadatos: https://www.cso.ie/en/media/csoie/methods/residentialpropertypriceindex/RPPI_Technical_Paper.pdf):
- **IVA:** los precios del índice y de los indicadores adicionales (volúmenes, medias, medianas) **incluyen IVA al 13,5 %** cuando procede. El documento es anterior al 9 % de los pisos nuevos (08/10/2025); no sabemos cómo lo aplica la CSO desde entonces.
- **Venta de mercado:** sin relación declarada entre comprador y vendedor, **precio ≥ 25.000 €** y otras condiciones de su tabla 2 (contraprestación no inferior al valor de mercado declarado, tipo de instrumento, ciertas exenciones y transmisiones). La CSO considera poco fiable el campo de mercado de la declaración. Se describe para el RPPI; **supuesto:** HPM02/HPA02 usan la misma definición.
- **Varias viviendas en una declaración:** cada una cuenta como unidad, al precio medio del lote; el volumen son viviendas, no transacciones.
- **Escrituras (Executions):** las cifras se dan por definitivas 12 meses después de la escritura; las declaraciones posteriores se ignoran.

**En git (decisión 6):** `HPM09.json`, `HPQ01.json` y `HPA02.json` en `data/ref/` (CC BY 4.0: hay que atribuir a la CSO en el README). HPM02 y HPM05 solo constan en el manifiesto. También se versionan `data/ref/rppi_hpm09.csv` y `cso_hpa02.csv` (unos 18 MB el segundo), que genera `prepare_ref.py` sin filtrar y que lee el modelo; su sha256 y el de su fuente están en `data/manifest.json`. `.gitattributes` evita que git cambie sus bytes.

**Recomendación:** HPM09 como índice de contraste (mensual, Dublín y regiones, casas/pisos) y HPQ01 solo para nueva/existente a nivel nacional. HPM02/HPA02 para contrastar recuentos y medianas: el PPR no tiene tipo de comprador, así que la comparación correcta es contra "All Buyer Types" y fechas de escritura ("Executions").

## 2. Pregunta de negocio
Decidida el 04/12/2026: P1 por condado (§4 y §9). El borrador original fue la base: "¿Cuánto y dónde ha subido el precio de la vivienda en Irlanda desde 2010, con foco en Dublín? ¿Qué parte de lo que muestran las medianas es subida real de precios y qué parte es efecto de qué se vende?"

## 3. Hallazgos sobre los datos que condicionan el diseño (documentación y perfilado del 04/12/2026)

1. **El PPR no distingue casa / piso.** `Description of Property` solo indica nueva / segunda mano. Toda comparación por tipo tiene que venir de la CSO.
2. **El PPR no indica tipo de comprador** (hogar / inversor / institución). El RPPI solo cubre hogares a precio de mercado: el ámbito nunca coincide del todo.
3. **El IVA de vivienda nueva cambió:** desde el 8/10/2025 hasta el 31/12/2030 los pisos nuevos tributan al 9 % (antes 13,5 %). Como el PPR no distingue casa/piso, **no se puede reconstruir el precio con IVA** de forma fiable desde octubre de 2025. Propuesta: publicar siempre el precio tal como figura (sin IVA en vivienda nueva) y decirlo.
4. Desfase de presentación: los últimos meses del PPR están incompletos (ver §6, R8).
5. Ventas en bloque: según la PSRA el registro puede repetir el precio total en varias direcciones; hay que detectarlas y excluirlas de las medidas de precio.
6. Direcciones en texto libre, sin normalizar: limitan el nivel geográfico por debajo del condado y el emparejamiento de ventas repetidas. profile_raw.py usa una normalización simple (mayúsculas, sin puntuación) solo para detectar duplicados y bloques.
7. **Property Size Description no es utilizable:** rellena en el 12,4–25,3 % de las filas en 2010–2018, 0,2 % en 2019 y prácticamente nada desde 2020. Además tiene dos etiquetas parecidas ("greater than 125" y "greater than or equal to 125").
8. **No hay columna Postal Code, solo Eircode:** 0,0–0,8 % de cobertura en 2010–2020 (0,1 % en 2015), 51,4 % en 2021 y 74–77 % en 2022–2026. Con esa columna no se pueden construir distritos de Dublín con base 2015: la geografía es el condado (§9, decisión 5).
9. **2.399 viviendas nuevas figuran con VAT Exclusive = No** (frente a 145.386 con Yes): "vivienda nueva = precio sin IVA" no se cumple siempre.
10. **Etiquetas en irlandés** en Description of Property: `Teach/Árasán Cónaithe Atháimhe` (45, segunda mano), `Teach/Árasán Cónaithe Nua` (3, nueva) y `Teach/?ras?n C?naithe Nua` (1, nueva, con la codificación dañada: trae "?" en lugar de las vocales acentuadas). La correspondencia explícita está en `script/common.py` (`DWELLING_STATUS`); un valor no previsto queda sin clasificar. Property Size Description también tiene variantes en irlandés (3 filas).
11. **El redondeo de los precios depende del IVA.** En segunda mano el 88,2 % de los precios son múltiplos de 1.000 €. En vivienda nueva solo el 15,3 % tal como figuran, pero el 53,1 % cumple que precio × 1,135 está a ≤ 1 € de un múltiplo de 1.000 € (`profiling.md` §8b). **Inferido:** muchos precios nuevos son un precio redondo con IVA registrado sin él. Para detectar "precios redondos" hay que tratar los dos estados por separado.
12. **En algunos años la mediana de la CSO en vivienda nueva coincide con la del PPR × 1,135** (`contrast.md` D): nacional 2011 (181.312 y 181.312 €), 2019 (339.990 y 340.001 €) y 2022 (379.999 y 380.000 €); Dublín 2010 (247.663 en ambos), 2011 (209.975 y 209.987 €) y 2012 (203.000 en ambos). No ocurre todos los años (Dublín 2023: +10,8 %).

## 4. Pregunta de negocio (aprobada el 04/12/2026)

**P1, por condado:** *¿Cuánto ha subido el precio de la vivienda en Dublín frente al resto de Irlanda desde 2015 y qué parte de la subida de la mediana se debe a qué se vende y dónde?*

- **Alcance:** años completos 2015–2025, base 2015. 2026 queda fuera de las comparaciones anuales. Geografía: condado (Dublín es un solo condado).
- **Se podrá afirmar:** evolución de la mediana de las ventas incluidas (reglas de §6) en Dublín, en el resto del país y por condado; evolución del RPPI oficial (series de Dublín y nacional sin Dublín); cuánto cambia la mediana al fijar la mezcla de condado × nueva/segunda mano.
- **No se podrá afirmar:** que la diferencia restante con el RPPI sea "efecto composición" (también influyen superficie, tipo, BER, comprador y método hedónico, que el PPR no tiene); causas (salarios, oferta, tipos de interés); precio por m²; nada por debajo del condado.
- **Límite para la parte de Dublín:** con un solo condado, el índice estratificado de Dublín solo fija la mezcla nueva/segunda mano. Los cambios de zona o de tipo de vivienda dentro de Dublín quedan sin corregir.
- Por qué 2015: es la base del RPPI, y en los primeros años hay pocas ventas.

P2 (dónde ha subido más, con distritos de Dublín) y P3 (peso y precio de la vivienda nueva) no se eligieron.

## 5. Modelo en estrella (construido en la fase 1)

Como se ha construido (`powerbi/ireland-housing.SemanticModel/definition`):
- Parámetro `DataFolder`: ruta absoluta de `data/`. **Hay que cambiarlo al clonar** (documentarlo en el README).
- 7 tablas, 7 relaciones de un solo sentido y 30 medidas; `dim_date` marcada como tabla de fechas; sin fecha automática (30 medidas eran las de la fase 1; hoy son 75). Cultura del modelo `en-IE` (fase 2; solo se pudo cambiar abriendo el proyecto sin la caché `.pbi`, §10). Los textos dinámicos usan `FORMAT(…, "en-IE")`; los visuales numéricos siguen el formato regional de quien mira (§12).
- `fact_sale` no carga la dirección; lleva además `dwelling_status`, `county` y `stratum`.
- `dim_geography` **no** tiene la región RPPI: ninguna medida la necesita (se usan las series de Dublín, nacional sin Dublín y nacional).
- `fact_cso_transactions`: solo condados (sin «All Counties»), *Executions* y *All Buyer Types*.
- El índice estratificado ignora los filtros de `dim_property` y queda en blanco si no hay exactamente un año completo de 2015–2025.

Añadido en la fase 2 (sin cambiar las consultas ni las 30 medidas anteriores):
- Tabla `dim_source` (consulta nueva sobre `data/manifest.json`, sin relaciones): fuente, atribución, licencia, fecha de descarga y filas del fichero del PPR.
- Columna calculada `dim_geography[county_label]`: nombre del condado, con asterisco si sus dos estados están unidos en un estrato.
- Columna calculada `fact_sale[exclusion_label]` (fase 3): `exclusion_reason` con «€» en vez de «EUR», para no tocar la consulta.
- 35 medidas en `fact_sale`, carpeta `Report`: cifras del último año de comparación por zona, textos de los subtítulos, color de condado, límites comunes de los ejes y filas descargadas / duplicadas. Al cerrar la fase 2 eran 8 tablas y 65 medidas; la fase 3 añadió 10 de sensibilidad (hoy 75).

Diseño previsto al aprobar la fase 0 (histórico; lo construido es lo de arriba):

| Tabla | Tipo | Granularidad | Contenido |
|---|---|---|---|
| `fact_sale` | Hechos | Una fila por registro del PPR tras R1–R3 | `price_eur`, claves de fecha / condado / inmueble, `is_nfmp`, `is_vat_exclusive`, `is_bulk_r5b`, `is_bulk_r5`, `is_below_25k`, `include_in_price` (regla principal), `exclusion_reason` |
| `fact_rppi` | Hechos | Mes × serie RPPI (HPM09) | `index_value` (2015=100) |
| `fact_cso_transactions` (opcional) | Hechos | Año × condado × estado (HPA02, Executions / All Buyer Types) | volumen, mediana: solo para la página de contraste |
| `dim_date` | Dimensión | Día | año, trimestre, mes, inicio de mes, `is_annual_comparison_year` (2015–2025), `is_complete_month` |
| `dim_geography` | Dimensión | Condado (26) | condado, `is_dublin`, área (Dublín / resto de Irlanda), región RPPI (**supuesto** a verificar en la fase 1 con HPM05) |
| `dim_property` | Dimensión | Estado | nueva / segunda mano (correspondencia explícita, inglés e irlandés) |
| `dim_rppi_series` | Dimensión | Serie RPPI | ámbito (Nacional / Dublín / sin Dublín / región), tipo (todas / casas / pisos) |

Decisiones de diseño y por qué:
- Sin código postal ni banda de tamaño: ninguno de los dos tiene cobertura utilizable (§3).
- Los estratos (condado × nueva/segunda mano) no son una tabla: salen de cruzar `dim_geography` y `dim_property`.
- Las filas excluidas de las medidas de precio **se quedan** en `fact_sale` con su motivo: los recuentos siguen cuadrando con el registro y la exclusión es auditable. Las dos marcas de bloque permiten publicar la sensibilidad (sin regla / R5b / R5).
- `fact_rppi` va aparte porque tiene otra granularidad. Se relaciona con `dim_date` (por inicio de mes) y con `dim_rppi_series`; la comparación con el PPR se hace en medidas DAX, sin relación muchos-a-muchos.
- La correspondencia condado → región RPPI está en `dim_geography`, no en los hechos.

## 6. Reglas de limpieza y exclusión

Los recuentos de cada regla los calcula `profile_raw.py` (sección 10 de `docs/profiling.md`): por separado y, para las aprobadas, en la secuencia R1 → R2 → R3 → R3b → R4 → R5b → R6c. `script/verify.py` los recalcula con otra implementación (`docs/expected_metrics.json`). Datos descargados el 04/12/2026: 820.884 filas. Los motivos están en §9.

| Regla | Criterio | Tratamiento (aprobado) | Filas (regla sola) | Filas (en la secuencia) |
|---|---|---|---|---|
| R1 | Fecha no dd/mm/aaaa o precio no numérico | Eliminar (el modelo falla al actualizar si aparece una) | 0 | 0 |
| R2 | Fecha anterior a 2010 o posterior a la descarga | Eliminar | 0 | 0 |
| R3 | Duplicado exacto (todas las columnas brutas iguales) | Dejar uno | 1.093 | 1.093 |
| R3b | Casi duplicado A: misma fecha, condado, precio y dirección normalizada | Dejar uno: el marcado NFMP si lo hay; si no, el primero del fichero | 123 | 123 |
| R4 | Not Full Market Price = Yes | Fuera de las medidas de precio; dentro de los recuentos | 41.759 | 41.503 |
| R5 | Posible venta en bloque: misma fecha, precio y condado con ≥2 direcciones distintas (R5b: grupos de ≥3 filas) | R5b es la regla principal; sin regla y R5, como sensibilidad | R5: 112.891; R5b: 46.947 (grupos sobre todas las filas) | R5b: 40.647 (grupos formados tras R3 y R3b) |
| R6 | Precio < 10.000 € (variantes: R6c < 25.000 €; R6b < 30.000 €) | R6c, fuera de las medidas de precio | < 10.000: 1.105; < 25.000: 8.323; < 30.000: 11.986 | R6c: 4.896 |
| R7 | Precio > 5 M€ | No se excluye | 1.078 | quedan 991 en las incluidas |
| R8 | Meses posteriores a 2025-12 | Sin gráficos mensuales | ventas desde el 01/10/2026 (2 últimos meses, incompletos): 9.157 | fuera de la secuencia |
| R9 | Valores inesperados en Not Full Market Price / VAT Exclusive | El modelo y `verify.py` no los admiten | 0 | fuera de la secuencia |
| — | Casi duplicados B (misma dirección y precio a 1–30 días) y C (misma dirección y fecha, precios distintos) | **Sin regla: limitación** | B: 203 pares; C: 822 grupos (§7 del perfilado) | — |
| — | Descripción en irlandés | Correspondencia explícita, valor a valor | 49 filas en 3 variantes (45, 3 y 1) | — |

**Resultado:** 819.668 filas en `fact_sale` (tras R3 y R3b), de las que 732.622 están incluidas en las medidas de precio (560.815 en 2015–2025); 991 de las incluidas superan 5 M€. `profile_raw.py` y `verify.py` dan los mismos recuentos.

Las marcas `is_bulk_r5b` / `is_bulk_r5` se forman sobre las filas que quedan tras R3 y R3b, incluidas las NFMP y las baratas: 46.440 y 112.526 filas marcadas. Formando los grupos sobre todas las filas brutas, el paso R5b quitaría 40.750 en vez de 40.647 (103 filas de diferencia).

R3b: 115 grupos, 123 filas sobrantes. Dentro de un grupo pueden diferir NFMP (30 grupos; conservando la primera fila habrían quedado incluidas 14 ventas que otra copia marca como no de mercado), nueva / segunda mano (11 grupos; se queda la de la fila conservada), Eircode, IVA y tamaño. El registro no dice cuál es la corrección.

**Diagnóstico de bloques** (`profiling.md` §8b):
- Parejas (grupos de 2): 14,0 % de vivienda nueva, 89,4 % de precios redondos (definición de §3.11), 6,0 % NFMP. En las filas fuera de cualquier grupo: 16,9 %, 83,4 % y 4,5 % (cálculo aparte).
- **Corrección de una lectura anterior (04/12/2026):** se comparaban las parejas del mismo día con las de 7 días como si por azar fueran iguales ("1,5 veces" en precios redondos, "41 veces" en no redondos). Por azar se esperan la mitad del mismo día, así que aquellas cifras no medían el exceso sobre la casualidad.
- Grupos de exactamente 2: mismo día / 7 días = 28.915 / 36.024 (redondos), 2.898 / 592 (no redondos), 1.222 / 1.732 (mixtos).
- La referencia "7 días ÷ 2" se queda corta porque el volumen diario varía. Estimación mejor (cálculo aparte, una sola vía: barajar precios dentro de condado, mes y estado, sin las celdas de 3 o más): por azar saldrían unas 24.300 de las 28.915 parejas redondas (84 %), 1.160 de las 1.222 mixtas (95 %) y 570 de las 2.898 no redondas (20 %). Calibración sobre las parejas a 7 días (observado / simulado): 1,03, 1,01 y 0,77. *(Después: calculado por dos vías, ver «Motivo de R5b: estimación del azar».)*
- **Inferido:** las parejas redondas y mixtas son en su mayoría casualidad; las no redondas, en su mayoría no. Es coherente con dejar las parejas dentro (R5b).
- Sensibilidad de la mediana anual (sin R3, R4 ni R6c) a ninguno / R5b / R5: diferencia máxima **1,6 % nacional** y **9,8 % en Dublín** (2015, año base: 275.000 / 295.000 / 302.000 €).

## 7. Cómo medir el precio

1. **Mediana** de las ventas incluidas (R3, R4, R5b, R6c), no la media: la distribución tiene cola larga. Siempre con su n.
2. **Índice de mediana estratificada** (propio): mediana por estrato **condado × nueva/segunda mano**, agregada con pesos fijos del año base 2015 (número de ventas incluidas). Anual, 2015–2025. Corrige la composición **solo en lo observable**. Tras la decisión 14, el resto de Irlanda tiene 46 estratos; Dublín, 2.
   - **Aviso: habrá estratos con n pequeño.** Con las reglas aprobadas, 21 de los 572 estrato-año (26 condados × 2 × 11 años) tienen menos de 30 ventas, todos de vivienda nueva: Longford (9), Leitrim (5), Offaly (4) y Monaghan (3); el mínimo es 3 y uno cae en 2015, el año de los pesos. **Resuelto** (decisión 14): umbral 30; la nueva de Leitrim, Longford, Monaghan y Offaly se une a su segunda mano en todos los años. Quedan 48 estratos (2 de Dublín, 46 del resto). Las cifras de este punto son anteriores a R3b.
3. **Tres líneas en el mismo gráfico (2015=100):** mediana bruta, mediana estratificada y RPPI (HPM09), para Dublín (serie "Dublin") y el resto (serie nacional sin Dublín).
   - Bruta − estratificada = efecto de la mezcla observable (condado y nueva/segunda mano). Se puede afirmar.
   - Estratificada − RPPI = lo que queda: atributos no observados (zona dentro del condado, superficie, tipo, BER), diferencias de ámbito (comprador, ventas no de mercado no marcadas) y de método. No se puede atribuir a una sola causa.
4. Precios nominales tal como figuran en el registro (vivienda nueva sin IVA según la PSRA, con las excepciones de §3). La CSO publica con IVA: los niveles de vivienda nueva no son comparables directamente.
5. La página de metodología publica la sensibilidad a la regla de bloques: sin regla, R5b (principal) y R5.
6. Opción para más adelante: índice de ventas repetidas emparejando la misma dirección normalizada.

## 8. Contraste con cifras oficiales (método y resultados)

`script/contrast_official.py` genera `docs/contrast.md` (datos del 04/12/2026; años completos 2010–2025; un año cuenta como completo solo si se ejecuta después del 1 de abril del siguiente):
- **A. Recuentos anuales** (nacional y por condado): filas del PPR frente a HPM02 *Volume of Sales*, *Executions*, *All Buyer Types*, todas las ventas y solo mercado. Se usa *Executions* porque Date of Sale es la fecha de escritura. Incluye las filas sin NFMP con precio < 25.000 €.
- **B. Medianas anuales** (nacional y Dublín): PPR sin NFMP frente a HPA02 mercado, todos los compradores y solo hogares.
- **C. Mediana bruta del PPR frente al RPPI** (2015=100), indicativo.
- **D. Medianas por estado** (nueva / segunda mano) frente a HPA02; vivienda nueva también con PPR × 1,135 hasta 2024.
- **E. Hueco de volumen de mercado** (CSO − PPR sin NFMP) frente a las compras de mercado de no hogares (HPM02, `Type of Buyer` = `Non-Household Buyer`) y a las filas del PPR > 5 M€.

| Hipótesis | Resultado | Evidencia |
|---|---|---|
| La CSO usa precios con IVA en vivienda nueva | **Confirmada** (documentada, §1.2) y coherente con D | Nueva sin ajustar: 6,9–13,1 % por debajo (nacional). Con × 1,135: de −1,4 % a +5,7 %. En Dublín el ajuste deja de −8,7 % a +10,8 %: no cierra la diferencia todos los años |
| La diferencia de medianas se concentra en vivienda nueva | **Confirmada** (D) | Segunda mano: de −3,8 % a 0,0 % nacional y de −0,9 % a +4,1 % en Dublín |
| "Not Full Market Price" no coincide con "Non-Market" de la CSO | **Confirmada** (definición distinta y recuentos) | 2025: 3.253 filas NFMP frente a 11.372 ventas no de mercado en la CSO |
| Las ventas < 25.000 € no marcadas explican que la ratio de mercado pase de más a menos del 100 % en 2019 | **Descartada como causa principal** (A) | Son 127–918 filas al año. Sin ellas la ratio sigue pasando de 99,4 % (2018) a 94,1 % (2019), y 2010–2017 sigue por encima del 100 % |
| Los compradores no hogares explican la diferencia con "todos los compradores" | **Descartada** para esa comparación | El PPR y "All Buyer Types" los incluyen por igual. Solo sería relevante frente a la columna de hogares; no se ha probado por separado |
| Las compras de muchas viviendas por no hogares (una fila en el PPR, muchas en la CSO) explican el cambio de signo de 2019 | **No se puede decidir** (E) | A favor: en 2019 los no hogares suben 3.488 y el hueco 3.220; las filas > 5 M€ pasan de 39 a 76; en 2020 bajan ambos. En contra: de 2010 a 2018 los no hogares pasan de 669 a 9.621 y el hueco sigue negativo (−87 a −1.996); las variaciones anuales solo van en el mismo sentido 9 de 15 veces. Son totales anuales con tendencia: no permiten enlazar compras con filas |
| Bloques como una fila o varias | **No probada** | La CSO cuenta cada vivienda (§1.2); el PPR depende de lo declarado |
| Transmisiones exentas ausentes, revisiones de la CSO, declaraciones modificadas, corte de 12 meses de la CSO | **No probadas** | Haría falta otra fuente o comparar descargas de fechas distintas |
| Año en curso y últimos meses incompletos | **No probada** | Solo se comparan años completos |

Indicio adicional sobre 2019 (cálculo aparte, una sola vía): la suma de precios del PPR sin NFMP supera todos los años el valor de mercado de la CSO (entre 0,2 % y 10,1 %), también después de que los recuentos se inviertan; es compatible con compras de varias viviendas registradas en una fila por el total, pero no lo demuestra.

Sin demostrar: la causa del cambio de signo de 2019 (de 2018 a 2019 las ventas de mercado de la CSO crecen un 8,1 % y las filas del PPR sin NFMP un 2,1 %); que el total del PPR sea el 76,4–91,6 % de las escrituras de la CSO; las diferencias entre condados (72,4–95,2 % en 2025); el exceso del ajuste de IVA en Dublín. El bloque C es indicativo: la brecha con el RPPI no mide por sí sola el efecto composición.

## 9. Decisiones tomadas

Decisiones tomadas por Claude por delegación de Pablo (2026-12-04). Obligatorias; copiadas en `CLAUDE.md`, sección "Definiciones".

**1. Pregunta principal: P1, por condado.**
- Motivo: se responde con lo que el PPR tiene completo (precio, fecha, condado, nueva/segunda mano) y se contrasta directamente con las series del RPPI de Dublín y de la nacional sin Dublín.
- Descartadas: P2 (dónde ha subido más, con distritos de Dublín), porque no hay distritos con base 2015 (§3.8) y en condados pequeños hay estratos con pocas ventas; P3 (peso y precio de la vivienda nueva), porque depende del tratamiento del IVA, que no se puede reconstruir desde octubre de 2025 (§3.3).

**2. Periodo: base 2015; análisis anual 2015–2025; 2026 fuera de las comparaciones anuales.**
- Motivo: 2015 es la base del RPPI, así que índices propios y oficiales comparten referencia; 2026 está incompleto.
- Descartadas: base 2010, con menos ventas en los primeros años (19.816 filas sin NFMP en 2010 frente a 47.444 en 2015); incluir 2026 como año parcial, que mezclaría meses incompletos con años completos.

**3. Ventas en bloque: R5b (≥3 filas) como regla principal; sin regla y R5 como sensibilidad en la página de metodología.**
- Motivo (redactado de nuevo el 04/12/2026, decisión 16): la mayoría de las parejas puede salir por azar (79–99 %; 84–98 % de las redondas), así que excluirlas quitaría sobre todo ventas normales (inferido). La elección importa en Dublín (hasta 9,8 % en la mediana, 2015), por eso se publica la sensibilidad.
- Descartadas: R5 (≥2) como principal (112.891 filas marcadas frente a 46.947); no aplicar regla, que dejaría el precio total de un lote repetido en varias direcciones (aviso de la PSRA, §1.1).
- Límite: las parejas no redondas parecen en su mayoría no casuales (el azar explica un 20 % sin los grupos de 3 o más; hasta un 103 % barajando todo, variante que sobrestima) y con R5b se quedan. La decisión original se tomó con una lectura errónea del control (corregida en §6). Calculado por dos vías (§11).

**4. Umbral bajo de precio: R6c, se excluye < 25.000 €.**
- Motivo: es el mínimo de una venta de mercado según la CSO (RPPI Technical Paper, tabla 2: https://www.cso.ie/en/media/csoie/methods/residentialpropertypriceindex/RPPI_Technical_Paper.pdf): un criterio externo y citable.
- Descartadas: R6 (< 10.000 €) y R6b (< 30.000 €), sin referencia oficial que las respalde; no poner umbral, que mantendría importes que la CSO no considera de mercado.

**5. Geografía: condado.**
- Motivo: está en todas las filas desde 2010 y permite comparar con las tablas de la CSO por condado.
- Descartadas: distritos postales de Dublín y Eircode (cobertura del 0,1 % en 2015; §3.8); geocodificar las direcciones de texto libre, que añadiría una fuente externa y un error de asignación no medido; regiones del RPPI como nivel principal, más gruesas que el condado.

**6. Datos de referencia en git: `HPM09.json`, `HPQ01.json` y `HPA02.json`; HPM02 y HPM05 solo en el manifiesto.**
- Motivo: las tres son pequeñas (unos 1,4 MB en total), de licencia CC BY 4.0, y fijan la versión usada aunque la CSO revise las tablas. HPM02 (14 MB) y HPM05 (4 MB) pesan más.
- Descartadas: versionar las cinco; no versionar ninguna.
- Consecuencia: `contrast_official.py` usa HPM02 (bloques A y E). Quien reproduzca descargará la versión vigente; si la CSO la ha revisado, el sha256 no coincidirá con el manifiesto y esas cifras pueden cambiar.

**7. Reproducibilidad: el repo publica solo el manifiesto; no hay Release ni copia derivada** (decisión del 04/12/2026, la última de tres).
- Motivo: mismo procedimiento que el proyecto anterior (navarra-air-quality-powerbi) y no redistribuir direcciones.
- Cómo: `data/manifest.json` guarda URL, fecha de descarga, tamaño y sha256 de cada fichero; el README explica cómo descargar de la PSRA y la CSO y comparar los sha256.
- Consecuencia: la PSRA actualiza el registro cada semana, así que **quien reproduzca más tarde no obtendrá el mismo fichero y las cifras pueden cambiar**. Las publicadas solo se pueden recalcular exactamente con el fichero del autor.
- Descartadas: adjuntar `PPR-ALL.zip` a una Release (primera decisión; redistribuye direcciones); adjuntar una copia sin direcciones ni Eircode con dos hashes (segunda decisión; llegó a escribirse y probarse y se retiró entera, commit `b4e26b9` revertido; ningún fichero se publicó).

Decisiones 8–15, tomadas por Claude por delegación de Pablo (2026-12-04), al cerrar la fase 0. Obligatorias; copiadas en `CLAUDE.md`.

**8. R3 (duplicado exacto): dejar uno.**
- Motivo: coinciden las 9 columnas; no hay nada en el registro que distinga dos ventas.
- Descartada: dejar ambas, que contaría dos veces el mismo registro.

**9. R3b (casi duplicados A): dejar uno.**
- Motivo: misma fecha, condado, precio y dirección salvo mayúsculas o puntuación: es la misma vivienda declarada dos veces.
- Qué copia: la marcada NFMP si la hay, si no la primera del fichero. Es el supuesto más conservador (regla 6): ante dos declaraciones contradictorias, la venta no entra en las medidas de precio.
- Descartadas: dejar siempre la primera (el orden del fichero no indica cuál es la corrección); dejar ambas.

**10. Casi duplicados B y C: sin regla, como limitación.**
- Motivo: pueden ser reventas, viviendas distintas con la misma dirección escrita o declaraciones corregidas; el registro no permite distinguirlo.
- Descartadas: quedarse con la más reciente; excluir ambas. La revisión manual de una muestra queda sin hacer.

**11. R4 (NFMP): fuera de las medidas de precio, dentro de los recuentos.**
- Motivo: la PSRA dice que no reflejan el precio de mercado completo (§1.1), pero son ventas registradas.
- Descartadas: eliminarlas (los recuentos dejarían de cuadrar con el registro); incluirlas en precio.

**12. R7 (> 5 M€): no se excluye.**
- Motivo: la mediana es robusta a la cola alta y no hay un umbral oficial; los lotes con precio repetido ya salen por R5b.
- Descartada: excluir > 5 M€ con un umbral propio. Limitación: puede haber compras de varias viviendas registradas en una fila por el total.

**13. R8: sin gráficos mensuales después de 2025-12.**
- Motivo: la declaración llega semanas después de la escritura y los meses recientes están incompletos; 2026 ya está fuera de las comparaciones anuales.
- Descartada: cortar solo los 2 últimos meses, un corte que se movería con cada descarga.

**14. Estratos con n < 30 en algún año de 2015–2025: la vivienda nueva del condado se une a su segunda mano en todos los años.**
- Motivo: un cociente de medianas con pocas ventas es inestable; unir en todos los años mantiene la misma definición de estrato en toda la serie y todas las ventas dentro.
- Afecta a Leitrim, Longford, Monaghan y Offaly: quedan 48 estratos (2 de Dublín, 46 del resto); la celda más pequeña tiene 30 ventas.
- Descartadas: quitar los estratos (cambia la cobertura); unir solo los años con n < 30 (la definición cambiaría entre años); aceptar cualquier n.
- Limitación: en esos cuatro condados el índice no fija la mezcla nueva / segunda mano.

**15. Pesos del índice estratificado: número de ventas incluidas en 2015, base fija.**
- Motivo: Laspeyres con base 2015, la misma referencia que el RPPI; el índice cambia solo porque cambian las medianas.
- Descartadas: pesos encadenados anuales (como el RPPI), más difíciles de explicar y reproducir; pesos por valor.

Decisiones del 04/12/2026 posteriores a la revisión independiente (Claude en el chat, por delegación; la licencia, de Pablo):

**16. R5b se mantiene como regla principal.**
- **Motivo vigente (Pablo, 04/12/2026, precisado tras la segunda revisión), apoyado en §8b:** las parejas son sobre todo coincidencias, así que R5 quita sobre todo ventas normales; R5b quita los grupos de 3 o más, que se toman por carteras compradas por empresas, fondos u organismos, que el RPPI (solo compras de hogares) no cubre. La formulación inicial («carteras u otras compras de varias viviendas, que el RPPI tampoco cubre») decía más que la CSO: el RPPI excluye a los no hogares, no las compras de varias viviendas, y cada vivienda de una declaración múltiple cuenta como unidad (§1). La primera parte se infiere del cálculo; la segunda es un juicio. R5b deja fuera el 14,6 % de la vivienda nueva de Dublín frente al 7,3 % de la de segunda mano (8,6 % y 2,8 % en el resto).
- Motivo retirado: que R5b ajustara mejor al ámbito del RPPI por quedar su mediana más cerca de la mediana CSO de hogares. `contrast.md` F solo lo sostenía en parte (en Dublín R5b gana a «sin regla» en los 11 años, pero R5 queda aún más cerca en el total; en el total nacional no se cumple en 2020 ni en 2022–2025). `contrast.md` F se conserva como contraste.

**17. La diferencia con el RPPI y el efecto de la mezcla se publican como rango entre las tres reglas.**
- Motivo: su tamaño, y en el caso del RPPI cuál queda por encima, dependen de una elección que los datos no resuelven. Solo son afirmaciones principales las que se cumplen con las tres.
- Cómo: sin signos, en palabras («6,0 por debajo a 3,5 por encima»). El sentido del efecto de la mezcla se afirma **solo fuera de Dublín** (se mantiene con las tres reglas, con el IVA sumado a la nueva y con pesos por valor). En Dublín no se afirma: con IVA se invierte (segunda revisión, §11). Su tamaño no es una cifra única: va de unos 13 a 25 puntos según la comprobación. Dublín sube menos que el resto y queda 26.º de 26 condados con las tres reglas.
- Siguen apareciendo, etiquetadas como R5b y junto a su rango, las subidas, las medianas y las series de los gráficos.

**18. Licencia MIT para el código** (`LICENSE`, «Copyright (c) 2026 pablooiiribarren», igual que en navarra-air-quality-powerbi; decidido por Pablo). Los datos mantienen sus condiciones. El nombre que figuró antes sigue en el historial de git.

## 10. Registro de validaciones

| Fecha | Qué | Esperado | Obtenido |
|---|---|---|---|
| 2026-12-03 | `script/tests/test_pipeline.py` sobre datos sintéticos (27 comprobaciones, incluidas 8 con entradas rotas a propósito: zip truncado, vacío, HTML, inexistente; CSV truncado y desactualizado; JSON-stat con longitud errónea y truncado) | 27/27 | 27/27 |
| 2026-12-03 | Integración de fase0 en main: revisión del diff de estado_proyecto.md | Sin pérdidas de contenido | Faltaban columnas del PPR, el marcador `**` y dos riesgos; restaurados |
| 2026-12-03 | `script/tests/test_pipeline.py` en el PC (Python 3.11.9, pandas 2.3.3, numpy 2.3.4), antes del commit de integración | 27/27 | 27/27 |
| 2026-12-04 | Descarga real + manifiesto (`download_data.py`) | exit 0, 7 ficheros con sha256 | exit 0; 7 ficheros con sha256, sin errores. PPR: 820.884 filas, 01/01/2010–27/11/2026; tablas CSO actualizadas el 18/11/2026 |
| 2026-12-04 | Perfilado real (`profile_raw.py`) y recuento independiente de la §10 (solo biblioteca estándar, script temporal fuera del repo) | exit 0; `profiling.md` y `profiling_summary.json`; los dos recuentos coinciden | exit 0; ficheros generados; coinciden todas las cifras de la §10 (por separado, en orden, 674.125 restantes y corte de R8) |
| 2026-12-04 | Contraste con CSO (`contrast_official.py`) y recálculo independiente desde el CSV y los JSON-stat | exit 0; `contrast.md` con A, B y C y sin condados sin emparejar; los dos cálculos coinciden | exit 0; sin condados sin emparejar; coinciden A (nacional y condados de 2025), B y C |
| 2026-12-03 | `test_pipeline.py` con Python 3.13, pandas 2.3.3 y numpy 2.3.4 (en el entorno de la fase 0) | 27/27 | 27/27 |
| 2026-12-04 | Rama remota: `git ls-remote --symref origin HEAD` y contenido de `fase0` antes de borrarla | HEAD = main; nada en `fase0` que falte en `main` | HEAD = main; `fase0` (`f1240f7`) sin ficheros ni líneas ausentes de la integración `986b2ba`; borrada |
| 2026-12-04 | Pruebas nuevas escritas antes del código (resultados esperados calculados a mano en `synthetic.py`) | Antes: 27 pasan y las 20 nuevas fallan. Después: 47/47 | Antes: 27/47. Después: 47/47 |
| 2026-12-04 | Segunda descarga: sha256 frente al manifiesto anterior | zip `b6e16779f3d0…` si la PSRA no ha publicado otra versión | Idéntico, igual que el CSV y las 5 tablas CSO; `--verify-only` OK; sin "\" en las rutas. Las dos descargas son del mismo día (13 minutos) y de la misma publicación: no prueba la reproducibilidad entre semanas |
| 2026-12-04 | Recuentos R1–R9 frente a la ejecución anterior | Sin cambios; la secuencia termina en R6 | Sin cambios (R6: 422 en orden); quedan 675.106 |
| 2026-12-04 | Recálculo independiente (solo biblioteca estándar) de R6c, la secuencia, §8b, la columna < 25.000 € de A | Coinciden | Coinciden salvo dos porcentajes de §8b a 0,1 puntos, por un doble redondeo en el código nuevo; corregido y regenerado |
| 2026-12-04 | Pruebas de los 5 fallos y de los diagnósticos 8b / E escritas antes del código (esperados a mano en `synthetic.py`; dos esperados de §8b cambian porque cambia la definición de "redondo") | Antes: fallan las nuevas. Después: todo en verde | Antes: 46/68. Después: 68/68 |
| 2026-12-04 | Descarga con el flujo nuevo contra las fuentes reales, en una copia de los scripts fuera del repo | exit 0 y los mismos sha256 que el manifiesto | exit 0; 7 ficheros idénticos; sin restos temporales |
| 2026-12-04 | Recálculo independiente de §8b (redondeo por estado y por tamaño, grupos de 2) y del bloque E | Coinciden | Coinciden |
| 2026-12-04 | Etiquetas de `Type of Buyer` en HPM02; hogares + no hogares = todos (mercado, escrituras, 2010–2025) | Diferencia 0 | `Non-Household Buyer`; diferencia 0 todos los años |
| 2026-12-04 | Recuentos con las reglas aprobadas, por dos vías | Coinciden | 732.605 filas; 560.790 en 2015–2025; 21 de 572 estratos con n < 30 |
| 2026-12-04 | `.gitignore`: qué JSON de `data/ref/` entran | Solo HPM09, HPQ01 y HPA02 | Solo esos tres; HPM02, HPM05 y `data/raw/` ignorados |
| 2026-12-04 | **Incidente: Desktop descartó consultas creadas desde fuera.** Modelo creado con el Modeling MCP sobre Desktop abierto (parámetro, 7 tablas, relaciones, 30 medidas) y validado (1.976 valores, 0 diferencias). Al guardar, Desktop pidió aplicar cambios de consultas pendientes; Claude recomendó "Aplicar cambios" | El modelo se recarga igual y sigue validando | Desktop eliminó 6 de las 7 tablas y las 7 relaciones (quedaron `fact_sale` y 23 medidas, 14 en error); `verify.py compare` no pudo ejecutarse. Nada se había guardado: el disco no cambió. Causa no determinada (sobrevivió la tabla creada sola; se perdieron las seis creadas en un segundo lote). La exportación TMDL del MCP seguía mostrando el modelo anterior hasta reconectar: no sirve para comprobar cambios hechos por Desktop |
| 2026-12-04 | Copia del modelo anterior al incidente (`backup/model_tmdl_2026-12-04/`) | 7 tablas con su M, `DataFolder`, 30 medidas, 7 relaciones | 7, 7 consultas M, 1 parámetro, 30 y 7. Le faltaba marcar `dim_date[date]` como clave |
| 2026-12-04 | Secuencia aprobada (R3→R3b→R4→R5b→R6c) por dos implementaciones: `profile_raw.py` y `verify.py` | Mismos recuentos | 819.668 filas; 732.622 incluidas; NFMP 41.503; bloque 40.647; < 25.000 € 4.896. Las dos implementaciones las escribió Claude |
| 2026-12-04 | `prepare_ref.py`: CSV de HPM09 y HPA02 | Todas las celdas, ordenadas, con sha256 en el manifiesto | 20.880 y 186.624 filas |
| 2026-12-04 | Modelo en Desktop (antes del incidente): casos límite con el esperado escrito antes | Blanco en 2026, 2014, un mes, RPPI por condado y sin año; Dublín 2025 solo nueva con otra mediana e igual índice estratificado | Como se esperaba (mediana nueva 466.960,35 €, n 3.271) |
| 2026-12-04 | `verify.py compare`: errores introducidos a propósito | Los 13 se detectan | 13/13 |
| 2026-12-04 | TMDL escrito sin conexión desde la copia (commit `d32f9a2`) | Igual que la copia salvo `isKey`; carga con 7 tablas, 30 medidas, 7 relaciones | Como se esperaba |
| 2026-12-04 | Primera comparación tras abrir el proyecto | 0 diferencias | **Falló:** 429 diferencias porque la actualización no se había ejecutado (tablas sin datos). La exportación vacía sobrescribió `model_export.json`; restaurado desde git |
| 2026-12-04 | Proyecto abierto desde disco y actualizado | Definición igual al commit; `fact_sale` 819.668; 0 errores; `verify.py compare` 0 diferencias y 13 detectados | Igual (solo cambian metadatos de `database.tmdl` en la exportación); 819.668 / 4.560 / 3.744 / 8.035 / 26 / 2 / 20 filas; 1.976 valores, 0 diferencias, 13/13 |
| 2026-12-04 | **Aviso tras actualizar:** «cambios pendientes en sus consultas» con las consultas ya cargadas desde el TMDL | Sin aviso | Barra roja. Sin `unappliedChanges.json`; el MCP solo había leído. No se pulsó ningún botón ni se guardó; se cerró Desktop. Causa en estudio con una copia desechable |
| 2026-12-04 | Copia desechable del proyecto: abrir, actualizar y guardar **sin conexiones externas** | Si el problema está en la definición, sale el aviso | No salió, ni al actualizar ni al guardar. Desktop añadió al guardar `PBI_QueryOrder`, `PBI_ResultType` y `UnderlyingDateTimeDataType` (5 columnas) y cambió a «Long Date» el formato de `month_start` (2) y `year_start` |
| 2026-12-04 | La misma copia, después de dos lecturas externas (`powerbi-desktop status` y `verify.py compare` por ADOMD) | Sin aviso (solo se lee) | `verify.py`: 0 diferencias, 13/13. **El aviso apareció** (visto por Pablo). Hipótesis: lo provoca la conexión externa, no la definición. No se sabe cuál de las dos lecturas |
| 2026-12-04 | Anotaciones llevadas al original con Desktop cerrado, conservando los formatos `yyyy-mm` / `yyyy` | Solo líneas añadidas; carga con 7 tablas, 30 medidas, 7 relaciones | 14 líneas añadidas, ninguna cambiada; 7 / 30 / 7 sin conexión |
| 2026-12-04 | Original con anotaciones: abrir, actualizar y Ctrl+S sin conexiones externas | Sin aviso; TMDL sin cambios | Sin aviso (visto por Pablo). Desktop solo escribió `diagramLayout.json` (se conserva) y una línea de `report.json` (restaurada) |
| 2026-12-04 | Tres lecturas externas, de una en una, mirando la barra tras cada una: `powerbi-desktop status`, `verify.py compare` (ADOMD) y conexión del Modeling MCP | Con la hipótesis «basta una conexión externa», alguna lo provoca | Ninguna (visto por Pablo): la hipótesis así planteada no se sostiene. 1.976 valores, 0 diferencias, 13/13; 7 tablas, 30 medidas, 7 relaciones, 0 errores; `fact_sale` 819.668 |
| 2026-12-04 | Cambio de cultura del modelo es-ES → en-IE (`culture`, `sourceQueryCulture`, `cultures/en-IE.tmdl`) en el proyecto original, escrito con Desktop cerrado (commit `a84aead`) | Abre, actualiza y valida igual | **Desktop no abre el proyecto:** «La propiedades de referencia cultural e intercalación del objeto de modelo solo se pueden cambiar antes de que se haya creado cualquier otro objeto». Cerrado sin guardar. Revertido (`034a70c`); `powerbi/` idéntico a `d0f437e`. Inferido: choca con el modelo guardado en `.pbi/cache.abf`; se prueba en una copia sin `.pbi` |
| 2026-12-04 | Cambio a `en-IE` en una copia sin carpeta `.pbi` | Abre y actualiza sin errores | Como se esperaba (visto por Pablo); Desktop no reescribió la definición |
| 2026-12-04 | Valores de las cifras del informe, escritos en `expected_metrics.json` antes de las medidas; pruebas de `verify.py` con un caso calculado a mano | Pruebas en verde | 73/73 (antes de escribir el código fallaban) |
| 2026-12-04 | Medidas y `dim_source` en una copia desechable: abrir, actualizar, Ctrl+S; `verify.py compare` | 0 diferencias, 17/17; sin aviso | 2.178 valores, 0 diferencias, 17/17; sin barra. Desktop añadió solo `lineageTag` y `dim_source` en `PBI_QueryOrder` |
| 2026-12-04 | Original: cultura `en-IE` (caché apartada), medidas, `dim_source`, `county_label`; abrir, actualizar, Ctrl+S | 0 diferencias, 17/17 | 2.205 valores, 0 diferencias, 17/17. Repetido con el informe abierto: igual |
| 2026-12-04 | `powerbi-report-author validate` | Sin errores en visuales ni tema | Solo 2 errores de `$schema` en `ireland-housing.pbip` y `definition.pbir`, ficheros que no se han tocado; aviso de un esquema no descargable (`report` 3.4.0), no validado |
| 2026-12-04 | Capturas de las 4 páginas con Windows en `es-ES` | `1,234` y € delante | **Falló:** cards, tablas y gráficos en formato español; solo los textos con `FORMAT` en `en-IE` salían bien |
| 2026-12-04 | Capturas con formato regional Español (Estados Unidos) | `1,234.5`, €, fechas en inglés | Como se esperaba; ningún `$` ni mes en español |
| 2026-12-04 | Revisión de capturas: correcciones | Sin cortes ni solapes | Corregidos: tablas cortadas (3), ranking sin 2 condados, nota de condados agrupados truncada, líneas suavizadas (ahora rectas), botón «Filtro (n)» sobre las tablas (tema propio) |
| 2026-12-04 | Captura final de la página 4 | Los 11 años de la tabla de sensibilidad y las 3 fuentes, sin cortes | Como se esperaba. Queda una barra de desplazamiento sobrante en la tabla de fuentes (todas las filas visibles) |
| 2026-12-04 | Fase 3, correcciones del informe: esperado escrito antes (subtítulo de la página 4: 560.815 de 628.926, 2015–2025; etiqueta «Below €25,000») | Pruebas en verde; en `expected_metrics.json` solo cambia el texto del subtítulo | Antes del código fallaban; 75/75. Un solo cambio en `expected_metrics.json` |
| 2026-12-04 | Original con la columna `exclusion_label` y el subtítulo nuevo, escritos con Desktop cerrado: abrir, actualizar, Ctrl+S, `verify.py compare` | 0 diferencias, 17/17; sin aviso | 2.205 valores, 0 diferencias, 17/17; sin barra de consultas (visto por Pablo). Ctrl+S reescribió ficheros del informe (esquema de visual 2.9.0 → 2.15.0, orden de claves) y añadió metadatos lingüísticos a `cultures/en-IE.tmdl`; restaurados desde git, después se recargó Desktop |
| 2026-12-04 | Capturas de las 4 páginas, recortadas al lienzo | Sin barra de desplazamiento en fuentes; sin panel «Filtros» | Como se esperaba. La primera captura de la página 1 salió corrupta; repetida tras recargar |
| 2026-12-04 | Página de reutilización de la PSRA releída antes de escribir los README | Las cuatro condiciones anotadas | Son **cinco**; añadida la que faltaba (§1.1 y README) |
| 2026-12-04 | Repetir `download_data.py` y `prepare_ref.py` con los mismos datos (pruebas escritas antes) | Manifiesto idéntico, con la fecha de la primera descarga | Antes: se reescribía con la hora de cada ejecución, y `expected_metrics.json` (que guarda su hash) no podía salir idéntico en un clon. Corregido; 90/90. Manifiesto y esperados se escriben con LF (`.gitattributes`) |
| 2026-12-04 | `verify.py readme` (pruebas escritas antes): bloques de cifras de los dos README contra `expected_metrics.json` y el manifiesto; ningún otro número que no sea una definición; la misma estructura en los dos idiomas | Una cifra cambiada, un número escrito a mano, un bloque o una imagen que falte se detectan | Como se esperaba; 85/85. Sobre los README escritos: primero 8 avisos (números de paso y un «800.000» a mano, quitado), después OK |

## 11. Revisión independiente y siguiente paso

### Revisión independiente (2026-12-04)
La hizo un subagente de Claude sin el contexto del trabajo; no es una revisión humana. Reprodujo las cifras (pasos 1–4 del README, DAX y Power Query frente a la documentación, cifras de las capturas) y no encontró secretos, correos ni datos brutos en el historial. Hallazgos y qué se hizo:

| Hallazgo | Qué se hizo |
|---|---|
| **Grave.** Solo se publicaba cómo cambia la *mediana* con la regla de bloques, no el resultado principal. | Corregido. Subida 2015–2025 sin regla, con R5b y con R5 en `verify.py`, en medidas, en la página 4 y en los README. Estratificado: Dublín +74,1 / +65,6 / +64,6 %; resto +128,6 / +123,9 / +122,2 %. Estratificado frente a RPPI: Dublín de 6,0 puntos por debajo a 3,5 por encima; resto de 3,1 por debajo a 3,3 por encima (decisión 17). |
| R5b no está justificada con datos: la tasa de falsos positivos de los grupos de 3 o más nunca se midió. | **R5b no se cambia** (definición 3, aprobada; la evidencia no decide). Se añadió el bloque F a `contrast.md` y los README dicen que es un juicio no verificado. De las 32.484 filas de 2015–2025 que excluye R5b (aplicada después de NFMP), el 64,4 % son de segunda mano y el 96,2 % de 500.000 € o menos. Dublín 2015, segunda mano: CSO todos los compradores 275.000, PPR sin regla 275.563; CSO hogares 290.000, PPR con R5b 291.750. El RPPI cubre hogares. **Para que Pablo lo revise antes de publicar.** |
| El efecto mezcla fuera de Dublín depende de la ponderación. | Limitación en los README. Resto de Irlanda: +123,9 % con pesos por número de ventas, +116,0 % con pesos por valor (la revisión obtuvo 115,3 con otra formulación); Dublín +65,6 / +65,4. No se cambian los pesos (definición 13). Comprobación puntual, no cubierta por `verify.py`. |
| El IVA de la vivienda nueva afecta también al cambio bruto y al efecto mezcla. | Limitación en los README. Peso de la vivienda nueva fuera de Dublín: 11,3 % (2015) y 23,8 % (2025). Sumando 13,5 % a la nueva, la mediana subiría 146,0 % en el resto y 65,8 % en Dublín (frente a 137,4 y 63,7). No se corrige el precio: el registro no permite saber el tipo aplicable. Comprobación puntual. |
| Los README decían que `contrast.md` estaba en español y no avisaban de que no aplica R3b, R5b ni R6c. | Corregido. |
| No hay `LICENSE`; informe sin «© PSRA»; la Release redistribuye direcciones. | Pie del informe con «© PSRA» y «© Government of Ireland, CC BY 4.0». Licencia MIT (decisión 18). Sin Release (decisión 7). |
| Faltaba la quinta condición de la PSRA en `download_data.py` y en el manifiesto. | Añadida (manifiesto editado a mano solo en ese texto; ficheros y sha256 sin cambios). |
| Las páginas 1–2 no avisaban de los cuatro condados unidos. | Aviso en el texto de la página 2, junto con el de la regla de bloques. La medida `Pooled Strata Note` sigue sin usarse. |
| Los README atribuían un uso a HPQ01 y HPM05 que no existe; HPM05 nunca se contrastó. | Texto corregido. HPM05 sigue sin usarse. |
| Comentario de versiones en `requirements.txt`; `git checkout -- powerbi` revertía `DataFolder`; árbol y textos alternativos en inglés en el README en español. | Corregidos. |
| `profiling.md` §8b da medianas algo distintas de las del informe (Dublín 2018 sin regla 344.328 frente a 344.585; 2022 con R5b 415.000 frente a 414.097). | No se cambia: §8b es perfilado previo, forma los grupos sobre todas las filas y no aplica R3b. Las cifras publicadas son las de `verify.py`. |
| `expressions.tmdl` publica una ruta local. | No se cambia: la ruta no contiene datos personales y el README explica cómo fijar `DataFolder`. |

La lista de casi duplicados sin regla (§6) y la falta de revisión manual de una muestra siguen como limitaciones.

### Prueba de reproducción desde un clon limpio (2026-12-04)
Clon en una carpeta temporal en el commit `e304be8`, siguiendo solo el README. El zip del PPR fue una copia local del que se adjuntará a la Release, porque la Release aún no existe: **la descarga desde la Release no está probada**.

| Paso | Esperado | Obtenido |
|---|---|---|
| 1–3 (clonar, `.venv`, datos) | `git status` vacío | Vacío (pip necesitó `--use-feature=truststore`, ya previsto en el README) |
| 4 (`verify.py expected`) | `expected_metrics.json` idéntico al versionado | Idéntico byte a byte; pruebas 90/90 y 85/85 |
| 5 (Desktop, a cargo de Pablo) | Todas las tablas cargadas | A la primera, fechas, condados y tipo de vivienda quedaron vacías (visuales en blanco); tras Actualizar, completas. No consta si se había pulsado Actualizar la primera vez. README aclarado en los dos idiomas |
| 6 (`verify.py compare`) | 0 diferencias | 2.205 valores, 0 diferencias, 17 de 17 errores introducidos detectados |

Las medidas y la tabla añadidas tras la revisión son posteriores a este clon.

### Retirada de la copia derivada (2026-12-04)
| Comprobación | Esperado | Obtenido |
|---|---|---|
| Scripts, manifiesto, `.gitignore` y consulta `fact_sale` frente a la versión anterior a la copia (`b4e26b9^`) | Iguales, salvo los cambios posteriores (rangos) | Iguales |
| `verify.py expected` | Solo cambia el sha256 del manifiesto en las entradas | Solo esa línea |
| Pruebas; `download_data.py --verify-only` | Todas pasan; todo OK | pipeline 91/91, verify 103/103; OK |
| `data/derived/` en el ordenador del autor | No existe | Borrada |

### Prueba desde un clon limpio con descarga real (2026-12-04, commit `b84dd47`)
Siguiendo el README tal como está escrito, pasos 1 a 3 y comprobaciones sin Desktop.

| Comprobación | Esperado | Obtenido |
|---|---|---|
| `download_data.py` contra las webs de la PSRA y la CSO | Descarga sin aviso HTML | 25 s; 820.884 filas |
| Fragmento del README que compara sha256 | Todo «same» el mismo día | 7 de 7 «same»; `git status` vacío |
| `verify.py expected` | Sin diferencias con el publicado | Sin diferencias |
| Pruebas y `verify.py report` | Pasan | 91/91, 116/116, OK |
| `verify.py readme` | Solo falla la exportación antigua del modelo | Eso |
| `pip install` sin `--use-feature=truststore` | Puede fallar en este equipo | Falló; con la opción, bien |

El README decía que el script reescribe el manifiesto con la fecha de quien descarga; la prueba mostró que no (conserva las entradas idénticas) y se corrigió. **No probado:** abrir y actualizar el informe actual desde un clon; una descarga con un registro ya cambiado.

### Motivo de R5b: estimación del azar (2026-12-04)
Pablo pide apoyar R5b en §8b y no en la cercanía a la mediana de la CSO. El control de §8b a 7 días no da el «~84 %»; salía de una estimación aparte de una sola vía (§6). Ahora está calculada por dos vías: `verify.chance_groups` (Python puro, escribe `chance` en `docs/expected_metrics.json`) y `profile_raw.chance_estimate` (pandas, §8b de `docs/profiling.md`), con otro código y otros números aleatorios. `verify.py readme` falla si los recuentos observados difieren o si alguna proporción difiere en más de 1 punto.

Población: registros tras R3 y R3b, todos los años. Barajado de precios (con su clase redondo / no redondo) dentro de condado, mes y estado; 3 repeticiones. Variantes: A, todas las ventas; B, sin las ventas de grupos de 3 o más.

| Grupos (misma fecha, precio y condado) | Observado | `verify.py` B – A | `profile_raw.py` B – A |
|---|---|---|---|
| De exactamente 2, ambos redondos | 28.921 | 83,9 – 97,9 % | 84,3 – 97,8 % |
| De exactamente 2 | 33.043 | 78,8 – 99,0 % | 79,0 – 99,2 % |
| De exactamente 3 | 4.524 | 49,7 – 94,1 % | 49,8 – 94,3 % |
| Filas en grupos de 3 o más | 46.440 | 16,8 – 47,5 % | 16,9 – 47,0 % |

Comprobación cruzada: 33.043 parejas y 46.440 filas son los que dan los indicadores del modelo (`is_bulk_r5`, `is_bulk_r5b`).

**Lo que se sostiene:** la mayoría de las parejas que R5 quita de más puede salir por azar (79–99 %), así que se infiere que R5 quitaría sobre todo ventas normales. **Lo que es juicio:** que los grupos de 3 o más sean carteras. La mayoría de sus filas (53–83 %) supera el azar, pero la mitad o más de los grupos de exactamente 3 puede salir por azar, el registro no dice quién compra y puede haber vivienda nueva vendida a hogares al mismo precio (§8b: 28,9 % nueva en grupos de 3 a 5, 51,6 % en 6 a 10), que el RPPI sí cubre. Los dos README lo dicen con esos límites.

**Alternativas descartadas:** dejar el «~84 %» como cifra de una sola vía (incumple la regla 5 de CLAUDE.md); apoyarlo en el control a 7 días (su referencia se queda corta, §6); dar solo la cifra de 84 % (es el extremo bajo del rango).

### Presentación nueva en Desktop y cierre (2026-12-04)
| Comprobación | Esperado | Obtenido |
|---|---|---|
| `verify.py compare` tras actualizar y guardar | 0 diferencias | 2.235 valores, 0 diferencias, 17 de 17 errores introducidos detectados |
| Capturas de las 4 páginas | Textos completos, sin barras, pie legible | Primera tanda: subtítulo de la página 1 cortado y casi invisible, barra en «How to read» de la página 2. Corregido (fuente 10 en la frase, más alto el cuadro de la página 2) y repetidas: bien |
| Estimación del azar, dos vías | Mismos recuentos; proporciones a menos de 1 punto | Mismos recuentos; diferencia máxima 0,5 puntos |
| Pruebas nuevas antes del código | Fallan | Fallaron (116/117; 91/92 y 121/122) |

### Siguiente paso
1. Abrir y actualizar el informe actual desde un clon limpio.
2. Revisión independiente de la presentación nueva y del motivo de R5b, si Pablo la pide.
3. Revisión manual de una muestra de casi duplicados (§6).

### Segunda revisión independiente (2026-12-04, commit `bf53335`)
Un agente de Claude nuevo, sin el contexto de la sesión y sin modificar el repositorio, recalculó las cifras principales con su propio código: **coinciden**. Los problemas estaban en lo que se afirmaba a partir de ellas.

| Hallazgo | Qué se ha hecho |
|---|---|
| **Bloqueante.** «En Dublín el índice subió algo más que la mediana» cambia de signo al sumar el IVA a la vivienda nueva (comprobado: mediana +65,8 %, índice +65,6 %). | Se retira la afirmación (README, frase y textos de las páginas 2 y 4, decisión 17). Sensibilidades al IVA y a la ponderación calculadas por dos vías (`verify.robustness`, `profile_raw.robustness_estimate`) y publicadas. Las medidas siguen con precios del registro: no se puede saber el tipo de IVA de cada vivienda. |
| El motivo de R5b atribuía a la CSO que excluye las compras de varias viviendas. | Corregido en README y decisión 16; añadido el peso de R5b sobre la vivienda nueva. |
| El tamaño del efecto de la mezcla se presentaba como una medida única. | Redacción cambiada; tabla «Hasta dónde llega el efecto de la mezcla». |
| Se omitían las parejas no redondas y se decía que las dos vías las respaldaban sin calcularlas. | Calculadas por las dos vías (20 % a 103 %), publicadas como indicio en contra, y dicho que barajar todo sobrestima el azar. |
| El informe presentaba la regla de bloques como hecho y el aviso de IVA solo hablaba de niveles. | Etiqueta «Probable bulk sale (R5b)», dos avisos en «Limits» y uno en la página 2. |
| Recuentos por regla, pesos por valor e IVA sin comprobación automática. | `verify.py readme` compara ahora recuentos, azar y sensibilidades entre las dos vías. |
| Con otros datos, `report` y `readme` fallan y el README no lo decía; el calendario acaba el 31/12/2026. | Dicho en los README. **El calendario no se cambia:** es una consulta de Power Query y cambiarla exige rehacer sus anotaciones; queda como limitación. |
| La frase sobre la revisión previa a publicar estaba desfasada. | Actualizada. |
| `verify.py readme` no ligaba la exportación a la versión del modelo; `compare` omitía una entrada ausente; los errores introducidos no tocaban las tablas del informe. | La exportación guarda el sha256 de las definiciones y `readme` lo compara; una entrada ausente falla; 5 errores introducidos más. |
| `README_CONSTANTS` admite números pequeños en cualquier contexto y no mira cifras en letra; en `test_verify.py` la «exportación correcta» sintética se construye con la misma función que lo esperado. | **No se corrige:** distinguirlo exigiría entender cada frase; dicho como limitación en los README. La comparación real se hace contra el modelo en Desktop. |
| Tarjetas de frase sin texto alternativo; brief; docstring de `download_data.py`; partes obsoletas de este documento; nota de la página 3 sin «under R5b»; RPPI «2015 = 100». | Corregidos. |
| `contrast.md` F y la página 4 redondean distinto la misma mediana (diferencia de 1 €). | **No se corrige:** la mediana cae en medio euro y cada vía redondea a su manera; las cifras publicadas son las de `verify.py`. |
| Los JSON de la CSO en `data/ref/` incluyen el nombre y contacto de una persona de la CSO como metadato oficial. | **No se cambia:** es metadato publicado por la CSO y quitarlo rompería los sha256. |
| El historial de git conserva el nombre completo en la licencia anterior. | **No se cambia:** reescribir el historial es irreversible; decisión de Pablo. |
| Los rangos de azar salían de 3 barajados. | Ahora 20; algunos enteros cambian en 1 punto. |

El revisor no pudo leer las condiciones de la PSRA (bloqueo de la web), no abrió Desktop, no descargó datos ni revisó línea a línea `profile_raw.py`, `test_pipeline.py`, `synthetic.py` ni el esquema PBIR.

## 12. Informe: diseño y motivos

(Los README siguen la fase 3: las cifras de resultado van en bloques que genera `verify.py readme --write`; para cambiar una cifra se cambia el dato o el código, nunca el README a mano. Los números en español usan formato español.)

| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| Azul `#0072B2` para Dublín y bermellón `#D55E00` para el resto, en todas las páginas | Par de la paleta Okabe-Ito, distinguible con daltonismo | Colores del tema base, asignados por orden de serie |
| Estilo de línea además del color: continua = estratificado, discontinua = RPPI, punteada = mediana | El color queda reservado para la zona | Un color por índice |
| Líneas rectas | La interpolación suave dibuja valores que no existen entre dos años | La del tema base |
| Mismo eje vertical (50–250) en los gráficos de índices, calculado por medidas | Las dos zonas se comparan sin engaño; el eje no empieza en 0 porque la referencia es 100 | Eje automático por gráfico |
| Ranking de condados con barras desde 0 y las 26 a la vista (página de 800 px) | La longitud de una barra solo es comparable desde 0; Dublín queda último y tiene que verse | Mapa (servicio externo); desplazamiento |
| Leitrim, Longford, Monaghan y Offaly con asterisco y nota bajo el título, incluido que el primer puesto de Longford no es un hallazgo | Su índice no fija la mezcla nueva / segunda mano y tienen pocas ventas: están entre los 6 condados con menos ventas en 2025 (405–732), aunque no son los 4 más pequeños | Quitarlos; marcarlos solo en la información sobre herramientas |
| El subtítulo de condados da la posición de Dublín y la mediana de los condados, no el primero ni el último | No destacar un puesto que descansa en pocas ventas | «Highest Longford (295.9)» |
| Cifras de los subtítulos y de la nota calculadas por medidas | Ninguna cifra de resultados escrita a mano. Los años 2015, 2025 y 2026 y el umbral de 25.000 € sí están escritos en títulos y textos: son definiciones (§9) y habrá que revisarlos si cambia el periodo | Texto fijo |
| Formatos numéricos según la configuración regional del lector; `en-IE` fijado solo en los textos | Es como funciona Power BI; convertir las cifras a texto estropearía ejes y ordenación. **Supuesto no comprobado:** un lector con configuración irlandesa o inglesa ve `1,234.5` en el servicio | Medidas de texto para cards y tablas |
| Panel de filtros oculto | Los filtros de los visuales son parte de la definición, no opciones del lector | Dejarlo plegado |
| Tema propio mínimo (`IrelandHousing-….json`): solo apaga la franja de botones que el tema base pone en las tablas | Mostraba «Filtro (n)» en el idioma de Desktop y tapaba filas. El esquema no admite la propiedad en el visual | Dejarlo |
| Texto «qué se puede y qué no se puede afirmar» en la página 2, según §4 | La diferencia con el RPPI no mide por sí sola la composición | — |

Fase 3 (revisión del chat sobre las capturas): el subtítulo de la página 4 cuenta 2015–2025, como la tabla de motivos (antes mezclaba el total de todos los años, que ya está en «Whole download»). La medida `Data Subtitle` es la única que se ha modificado. Las capturas (hoy en `docs/img/`) van recortadas al lienzo.

No verificado: la información sobre herramientas y el texto alternativo (están en la definición, no se ven en capturas), el informe en vista de lectura o en el servicio, y el contraste de color con un simulador de daltonismo.
