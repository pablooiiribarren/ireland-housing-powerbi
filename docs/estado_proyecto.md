# Estado del proyecto — Power BI · Vivienda en Irlanda

Última actualización: 2026-12-04 (fase 0: descarga, perfilado y contraste ejecutados con datos reales; **decisiones de §9 pendientes**).

## 0. Resumen de la fase 0

| Paso | Estado |
|---|---|
| 1. Fuentes: URL, licencia, frecuencia, tablas CSO | Hecho (verificado en web el 03/12/2026; definiciones de la CSO leídas el 04/12/2026). Ver §1. |
| 2. `script/download_data.py` | Ejecutado contra las fuentes reales el 04/12/2026 sin errores. |
| 3. `script/profile_raw.py` → `docs/profiling.md` | Generado con los datos reales, incluida la §8b (diagnóstico de bloques). |
| 4. Contraste con cifras oficiales → `docs/contrast.md` | Generado (bloques A–D). Resultados en §8. |
| 5. Propuesta (preguntas, modelo, reglas, medida) | Redactada en §4–§7, con recuentos reales en §6. **Sin aprobar.** |

La fase 0 empezó en un entorno en la nube sin acceso a las fuentes; la descarga y el perfilado se hicieron en el PC. Orden, con el intérprete de `.venv` (`py -3.11 -m venv .venv`):

```
python -m pip install -r requirements.txt
python script/tests/test_pipeline.py    # pruebas con datos sintéticos (sin red)
python script/download_data.py          # descarga + manifiesto; exit 1 si algo falla
python script/profile_raw.py            # -> docs/profiling.md + docs/profiling_summary.json
python script/contrast_official.py      # -> docs/contrast.md
```

En este PC, Avast intercepta el TLS y `pip` necesita `--use-feature=truststore` (usa el almacén de certificados de Windows; la verificación sigue activa).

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
| Licencia / reutilización | La PSRA no nombra una licencia abierta. Su página de reutilización (https://www.psr.ie/re-use-of-public-sector-information/) permite reutilizar gratis en cualquier formato con condiciones: citar la fuente y el copyright de la PSRA, reproducir con exactitud, no usar de forma engañosa ni con fin principal publicitario; sin garantía de exactitud. data.gov.ie etiqueta el subconjunto de Dublín como CC BY, pero eso no cubre explícitamente el fichero completo. | Sí |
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

**Recomendación:** HPM09 como índice de contraste (mensual, Dublín y regiones, casas/pisos) y HPQ01 solo para nueva/existente a nivel nacional. HPM02/HPA02 para contrastar recuentos y medianas: el PPR no tiene tipo de comprador, así que la comparación correcta es contra "All Buyer Types" y fechas de escritura ("Executions").

## 2. Pregunta de negocio (borrador, sin decidir)
Ver propuesta en §4. El borrador original sigue siendo la base: "¿Cuánto y dónde ha subido el precio de la vivienda en Irlanda desde 2010, con foco en Dublín? ¿Qué parte de lo que muestran las medianas es subida real de precios y qué parte es efecto de qué se vende?"

## 3. Hallazgos sobre los datos que condicionan el diseño (documentación y perfilado del 04/12/2026)

1. **El PPR no distingue casa / piso.** `Description of Property` solo indica nueva / segunda mano. Toda comparación por tipo tiene que venir de la CSO.
2. **El PPR no indica tipo de comprador** (hogar / inversor / institución). El RPPI solo cubre hogares a precio de mercado: el ámbito nunca coincide del todo.
3. **El IVA de vivienda nueva cambió:** desde el 8/10/2025 hasta el 31/12/2030 los pisos nuevos tributan al 9 % (antes 13,5 %). Como el PPR no distingue casa/piso, **no se puede reconstruir el precio con IVA** de forma fiable desde octubre de 2025. Propuesta: publicar siempre el precio tal como figura (sin IVA en vivienda nueva) y decirlo.
4. Desfase de presentación: los últimos meses del PPR están incompletos (ver §6, R8).
5. Ventas en bloque: según la PSRA el registro puede repetir el precio total en varias direcciones; hay que detectarlas y excluirlas de las medidas de precio.
6. Direcciones en texto libre, sin normalizar: limitan el nivel geográfico por debajo del condado y el emparejamiento de ventas repetidas. profile_raw.py usa una normalización simple (mayúsculas, sin puntuación) solo para detectar duplicados y bloques.
7. **Property Size Description no es utilizable:** rellena en el 12,4–25,3 % de las filas en 2010–2018, 0,2 % en 2019 y prácticamente nada desde 2020. Además tiene dos etiquetas parecidas ("greater than 125" y "greater than or equal to 125").
8. **No hay columna Postal Code, solo Eircode:** 0,0–0,8 % de cobertura en 2010–2020 (0,1 % en 2015), 51,4 % en 2021 y 74–77 % en 2022–2026. Con esa columna no se pueden construir distritos de Dublín con base 2015. Afecta a lo previsto en §4, §5 y §7; la decisión está en §9.
9. **2.399 viviendas nuevas figuran con VAT Exclusive = No** (frente a 145.386 con Yes): "vivienda nueva = precio sin IVA" no se cumple siempre.
10. **Etiquetas en irlandés** en Description of Property: `Teach/Árasán Cónaithe Atháimhe` (45, segunda mano), `Teach/Árasán Cónaithe Nua` (3, nueva) y `Teach/?ras?n C?naithe Nua` (1, nueva, con la codificación dañada: trae "?" en lugar de las vocales acentuadas). La correspondencia explícita está en `script/common.py` (`DWELLING_STATUS`); un valor no previsto queda sin clasificar. Property Size Description también tiene variantes en irlandés (3 filas).

## 4. Propuesta de preguntas de negocio

**P1 (recomendada como principal).** *¿Cuánto ha subido el precio de la vivienda en Dublín frente al resto de Irlanda desde 2015 y qué parte de la subida de la mediana se debe a qué se vende y dónde?*
- Se podrá afirmar: evolución de la mediana de las ventas registradas (con las reglas de §6) por área y año; evolución del RPPI oficial; cuánto cambia la mediana al fijar la mezcla de estratos observables (condado × nueva/segunda mano, y distrito postal en Dublín si la cobertura lo permite).
- No se podrá afirmar: que la diferencia restante con el RPPI sea "efecto composición" (también influyen superficie, tipo, BER, comprador y método hedónico, que el PPR no tiene); causas (salarios, oferta, tipos); precio por m².
- Por qué 2015 y no 2010: es la base del RPPI, y en los primeros años hay pocas ventas (la CSO cifra 14.830 compras de mercado de hogares en 2010); 2010 puede mostrarse como contexto.

**P2.** *¿Dónde (condados y distritos postales de Dublín) ha subido más el precio entre 2015 y el último año completo?*
- Se podrá afirmar: rankings de variación de la mediana con tamaño de muestra y un intervalo (p. ej. bootstrap); solo diferencias cuyos intervalos no se solapen.
- No se podrá afirmar: rankings en condados pequeños con pocas ventas; distritos fuera de Dublín (el código postal solo existe en Dublín, a confirmar en el perfilado).

**P3.** *¿Cómo ha cambiado el peso de la vivienda nueva y su diferencia de precio con la de segunda mano?*
- Se podrá afirmar: cuota de vivienda nueva en el registro por año y área; diferencia de medianas nueva vs. segunda mano **sin IVA**, contrastada con HPQ01 a nivel nacional.
- No se podrá afirmar: "prima de vivienda nueva" con IVA ni ajustada por tamaño o tipo.

P1 encaja mejor con el objetivo (una pregunta concreta, contraste oficial claro y un hallazgo explicable). P2 y P3 pueden ser páginas de apoyo.

## 5. Propuesta de modelo en estrella

| Tabla | Tipo | Granularidad | Contenido |
|---|---|---|---|
| `fact_sale` | Hechos | Una fila por registro del PPR tras R1–R3 | `price_eur`, claves de fecha / geografía / inmueble, `is_nfmp`, `is_vat_exclusive`, `is_bulk_candidate`, `include_in_price` (bool), `exclusion_reason` |
| `fact_rppi` | Hechos | Mes × serie RPPI (HPM09) | `index_value` (2015=100) |
| `fact_cso_transactions` (opcional) | Hechos | Año × condado × estado (HPA02, filtrado a Executions / All Buyer Types) | volumen, mediana — solo para la página de contraste |
| `dim_date` | Dimensión | Día | año, trimestre, mes, inicio de mes, `is_complete_month` (desfase de presentación) |
| `dim_geography` | Dimensión | Condado × distrito postal (distrito solo en Dublín; "n/a" fuera) | condado, `is_dublin`, región RPPI (correspondencia de HPM05), distrito |
| `dim_property` | Dimensión | Estado × banda de tamaño | nueva / segunda mano (unificando inglés e irlandés), banda de tamaño (escasa) |
| `dim_rppi_series` | Dimensión | Serie RPPI | ámbito (Nacional / Dublín / región), tipo (todas / casas / pisos) |

Decisiones de diseño y por qué:
- Las filas excluidas de las medidas de precio **se quedan** en `fact_sale` con su motivo: los recuentos siguen cuadrando con el registro y la exclusión es auditable. Las medidas de precio filtran por `include_in_price`.
- `fact_rppi` va aparte porque tiene otra granularidad (mes × serie). Se relaciona con `dim_date` (por inicio de mes) y con `dim_rppi_series`; la comparación con el PPR se hace en medidas DAX, sin relación muchos-a-muchos.
- La correspondencia condado → región RPPI está en `dim_geography`, no en los hechos.

## 6. Reglas de limpieza y exclusión (propuesta; sin aprobar)

Los recuentos de cada regla los calcula `profile_raw.py` (sección 10 de `docs/profiling.md`): por separado y aplicadas en orden R1–R6. Datos descargados el 04/12/2026: 820.884 filas.

| Regla | Criterio | Tratamiento propuesto | Filas (regla sola) | Filas (en orden) |
|---|---|---|---|---|
| R1 | Fecha no dd/mm/aaaa o precio no numérico | Eliminar | 0 | 0 |
| R2 | Fecha anterior a 2010 o posterior a la descarga | Eliminar | 0 | 0 |
| R3 | Duplicado exacto (todas las columnas brutas iguales) | Dejar uno | 1.093 | 1.093 |
| R4 | Not Full Market Price = Yes | Fuera de medidas de precio; dentro de recuentos | 41.759 | 41.519 |
| R5 | Posible venta en bloque: misma fecha, precio y condado con ≥2 direcciones distintas (variante R5b: ≥3) | Fuera de medidas de precio. Elegir R5 o R5b tras revisar el perfilado (en Dublín dos ventas al mismo precio redondo el mismo día pueden ser casualidad) | R5: 112.891; R5b: 46.947 | R5: 102.744 (R5b no se aplica en la secuencia) |
| R6 | Precio < 10.000 € (variantes: R6c < 25.000 €, mínimo de venta de mercado de la CSO; R6b < 30.000 €) | Fuera de medidas de precio; umbral final tras ver la cola baja | < 10.000 €: 1.105; < 25.000 €: 8.323; < 30.000 €: 11.986 | < 10.000 €: 422 (las variantes no se aplican) |
| R7 | Precio > 5 M€ | Revisar, no excluir por defecto (la mediana es robusta); excluir solo si es bloque | 1.078 | no se aplica; 981 de las filas restantes superan 5 M€ |
| R8 | Ventas de los 2 últimos meses con datos | Fuera de gráficos de tendencia (incompletos) | 9.157 (ventas desde el 01/10/2026) | fuera de la secuencia |
| R9 | Valores inesperados en Not Full Market Price / VAT Exclusive | Revisar antes de decidir | 0 | fuera de la secuencia |
| — | Casi duplicados (misma dirección y precio a ≤30 días; misma dirección y fecha con precios distintos) | Revisión manual de una muestra; sin regla automática hasta verla | (§7 del perfilado) misma fecha, condado, precio y dirección normalizada con texto distinto: 228 filas, 123 sobrantes; misma dirección y precio a 1–30 días: 203 pares; misma dirección y fecha con precios distintos: 822 grupos | fuera de la secuencia |
| — | Descripción en irlandés | Unificar con su equivalente en inglés (correspondencia explícita, valor a valor) | (§4 del perfilado) 49 filas en 3 variantes (45, 3 y 1) | fuera de la secuencia |

Filas que quedan para las medidas de precio tras la secuencia R1–R6: **675.106** de 820.884. R7 se informa aparte y no se excluye.

**Diagnóstico de bloques** (`profiling.md` §8b; sirve a la decisión 3 de §9, sin tomarla):
- Parejas (grupos de 2): 14,0 % de vivienda nueva, 86,1 % de precios múltiplos de 1.000 €, 6,0 % NFMP. En las filas que no están en ningún grupo: 16,9 %, 75,8 % y 4,5 % (cálculo aparte). Los grupos de 6 o más tienen mucha más vivienda nueva (42–53 %) y menos precios redondos (22–35 %).
- Control: 291.184 parejas de filas con mismo condado y precio el mismo día, frente a 74.414 a 7 días. Por tipo de precio (cálculo aparte): redondos, 103.909 frente a 69.820 (1,5 veces); no redondos, 187.275 frente a 4.594 (41 veces). **Inferido:** con precio redondo buena parte de las coincidencias del mismo día son casualidad; con precio no redondo casi ninguna. Los recuentos de parejas crecen con el cuadrado del tamaño del grupo, así que los grandes pesan mucho.
- Sensibilidad de la mediana anual (sin R3, R4 ni R6c) a ninguno / R5b / R5: diferencia máxima **1,6 % nacional** y **9,8 % en Dublín** (2015, el año base propuesto: 275.000 / 295.000 / 302.000 €).

## 7. Cómo medir el precio

1. **Mediana** de las ventas incluidas (no la media: la distribución tiene cola larga). Siempre con su n; ocultar celdas con n por debajo de un umbral a decidir (propuesta: 30).
2. **Índice de mediana estratificada** (propio): mediana por estrato (condado × nueva/segunda mano; en Dublín, distrito postal si hay cobertura), agregada con pesos fijos del año base 2015 (volumen de ventas). Corrige la composición **solo en lo observable**.
3. **Tres líneas en el mismo gráfico (2015=100):** mediana bruta, mediana estratificada y RPPI (HPM09).
   - Bruta − estratificada = efecto de la mezcla observable (geografía y nueva/segunda mano). Se puede afirmar.
   - Estratificada − RPPI = lo que queda: atributos no observados (superficie, tipo, BER), diferencias de ámbito (comprador, ventas no de mercado no marcadas) y de método. No se puede atribuir a una sola causa.
4. Precios nominales sin IVA en vivienda nueva, tal como figuran en el registro (ver §3.3).
5. Opción para más adelante: índice de ventas repetidas emparejando la misma dirección normalizada. Controla mejor la calidad, pero depende de la calidad del emparejamiento de direcciones en texto libre.

## 8. Contraste con cifras oficiales (método y resultados)

`script/contrast_official.py` genera `docs/contrast.md` (datos del 04/12/2026; años completos 2010–2025):
- **A. Recuentos anuales** (nacional y por condado): filas del PPR frente a HPM02 *Volume of Sales*, *Executions*, *All Buyer Types*, todas las ventas y solo mercado. Se usa *Executions* porque Date of Sale es la fecha de escritura. Incluye las filas sin NFMP con precio < 25.000 €.
- **B. Medianas anuales** (nacional y Dublín): PPR sin NFMP frente a HPA02 mercado, todos los compradores y solo hogares.
- **C. Mediana bruta del PPR frente al RPPI** (2015=100), indicativo.
- **D. Medianas por estado** (nueva / segunda mano) frente a HPA02; vivienda nueva también con PPR × 1,135 hasta 2024.

| Hipótesis | Resultado | Evidencia |
|---|---|---|
| La CSO usa precios con IVA en vivienda nueva | **Confirmada** (documentada, §1.2) y coherente con D | Nueva sin ajustar: 6,9–13,1 % por debajo (nacional). Con × 1,135: de −1,4 % a +5,7 %. En Dublín el ajuste deja de −8,7 % a +10,8 %: no cierra la diferencia todos los años |
| La diferencia de medianas se concentra en vivienda nueva | **Confirmada** (D) | Segunda mano: de −3,8 % a 0,0 % nacional y de −0,9 % a +4,1 % en Dublín |
| "Not Full Market Price" no coincide con "Non-Market" de la CSO | **Confirmada** (definición distinta y recuentos) | 2025: 3.253 filas NFMP frente a 11.372 ventas no de mercado en la CSO |
| Las ventas < 25.000 € no marcadas explican que la ratio de mercado pase de más a menos del 100 % en 2019 | **Descartada como causa principal** (A) | Son 127–918 filas al año. Sin ellas la ratio sigue pasando de 99,4 % (2018) a 94,1 % (2019), y 2010–2017 sigue por encima del 100 % |
| Los compradores no hogares explican la diferencia con "todos los compradores" | **Descartada** para esa comparación | El PPR y "All Buyer Types" los incluyen por igual. Solo sería relevante frente a la columna de hogares; no se ha probado por separado |
| Bloques como una fila o varias | **No probada** | La CSO cuenta cada vivienda (§1.2); el PPR depende de lo declarado |
| Transmisiones exentas ausentes, revisiones de la CSO, declaraciones modificadas, corte de 12 meses de la CSO | **No probadas** | Haría falta otra fuente o comparar descargas de fechas distintas |
| Año en curso y últimos meses incompletos | **No probada** | Solo se comparan años completos |

Sin explicar: el cambio de signo de 2019 (de 2018 a 2019 las ventas de mercado de la CSO crecen un 8,1 % y las filas del PPR sin NFMP un 2,1 %); que el total del PPR sea el 76,4–91,6 % de las escrituras de la CSO; las diferencias entre condados (72,4–95,2 % en 2025); el exceso del ajuste de IVA en Dublín. El bloque C es indicativo: la brecha con el RPPI no mide por sí sola el efecto composición.

## 9. Decisiones pendientes (para Pablo)
1. Pregunta principal: P1 (recomendada), P2 o P3.
2. Año base: 2015 (recomendado, base del RPPI) o 2010.
3. Regla de bloques: R5 (≥2 direcciones) o R5b (≥3), tras ver el perfilado.
4. Umbral bajo de precio (R6): 10.000 € o 30.000 €, tras ver la cola baja.
5. Nivel geográfico: condado + distritos de Dublín (si la cobertura del código postal lo permite).
6. Datos de referencia de la CSO: ¿se versionan en git (CC BY 4.0 lo permite; HPM02 puede pesar decenas de MB) o solo el manifiesto? Ahora están en `.gitignore`.
7. Reproducibilidad: el PPR cambia cada semana y el sha256 con él. ¿Se publica una copia del fichero usado (la reutilización está permitida citando a la PSRA) o solo el manifiesto con la fecha?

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

## 11. Siguiente paso
Decidir los puntos de §9 (con §6, §8 y `profiling.md` §8b a la vista) y escribirlos en CLAUDE.md, sección "Definiciones". Después, fase 1 (Power Query y modelo). Pendiente además: revisión manual de una muestra de casi duplicados (§6), `script/verify.py` y los README.
