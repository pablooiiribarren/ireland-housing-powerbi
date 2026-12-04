# Proyecto: Vivienda en Irlanda — Power BI (PBIP)

## Contexto
- Informe de Power BI con datos públicos de compraventas de vivienda en Irlanda, contrastados con el índice oficial de precios.
- Estado completo del proyecto (fuentes, decisiones, validaciones, pendientes): `docs/estado_proyecto.md`. **Léelo entero antes de cualquier cambio.**
- Informe en **inglés** (público de Irlanda). README en inglés y `README.es.md` como traducción completa; cualquier cambio en un README se aplica también en el otro.
- Rutas: datos brutos `data/raw/`, referencia `data/ref/`, scripts `script/`, proyecto Power BI `powerbi/`.

## Forma de trabajar
1. Antes de cambiar el modelo o el informe: `git commit` del estado actual.
2. La cultura del modelo no se puede cambiar en un modelo con objetos; fijarla al crearlo.
   Modelo: cambios mediante el Power BI Modeling MCP. Informe: PBIR con la skill de informes y su CLI. No escribir JSON de PBIR de memoria.
3. No crear ni modificar consultas de Power Query en el modelo en vivo de Desktop desde herramientas externas; escribir en el TMDL con Desktop cerrado.
   Toda consulta escrita en TMDL debe llevar las anotaciones que pone Desktop (`PBI_QueryOrder`, `PBI_ResultType`, `UnderlyingDateTimeDataType`), obtenidas guardando una copia desechable del proyecto, no inventadas. Después: abrir, actualizar y Ctrl+S antes de conectar herramientas externas. Si aparece «cambios pendientes en sus consultas», no pulsar «Aplicar cambios» ni «Descartar cambios»: cerrar sin guardar (causa y pruebas en `docs/estado_proyecto.md`, §0).
   Orden con Power BI Desktop: primero el modelo, después pedir Ctrl+S y hacer commit, y solo entonces tocar el informe. Si Ctrl+S reescribe ficheros del informe que no tocaba, restaurarlos desde git antes del commit. No pedir Ctrl+S mientras Desktop tenga una versión del informe más antigua que la del disco: recargar antes.
4. Después de cada cambio, validar:
   - Modelo: consultas DAX `EVALUATE` con el resultado esperado escrito **antes** de ejecutarlas.
   - Informe: validar PBIR → recargar Desktop → captura → revisar la imagen.
5. Toda cifra que aparezca en el informe o en los README se calcula por dos vías (medida y cálculo independiente sobre los datos) y tiene que coincidir. `script/verify.py` lo automatiza; incluye pruebas con errores introducidos a propósito.
6. Si falta información, no inventarla: tomar el supuesto más conservador, documentarlo y listarlo en el resumen final.
7. Registrar decisiones, supuestos y validaciones en `docs/estado_proyecto.md`.
8. No modificar `data/raw/`. Los scripts de descarga comprueban la integridad contra el catálogo y fallan si falta algún fichero; manifiesto con sha256 y fecha de descarga.
9. Si una operación pasa más de 10 minutos sin respuesta: parar, explicar qué se hacía y no reintentar a ciegas. Mirar primero si Desktop tiene un diálogo abierto.
10. Al terminar una tarea: resumen con lo hecho, supuestos, validaciones (esperado frente a obtenido) y lo que no se pudo verificar.
11. Pablo ha delegado en Claude las decisiones de criterio y de resultado (reglas, umbrales, medidas, diseño, redacción del informe): decidir con el criterio más defendible, documentar el motivo y las alternativas, y seguir sin preguntar. Parar solo ante acciones irreversibles o externas (visibilidad del repo, Releases, borrar ramas o ficheros remotos), fallos de integridad de datos o una operación bloqueada más de 10 minutos.

## Calidad de los datos
- Cada fuente documentada con URL, licencia, condiciones de reutilización y fecha de descarga.
- Contrastar con cifras oficiales siempre que existan; si no coinciden, explicar por qué antes de seguir.
- Las afirmaciones del informe no pueden ir más allá de lo que permiten los datos: distinguir lo observado de lo inferido.

## Definiciones
Tomadas por Claude por delegación de Pablo (2026-12-04). Son obligatorias (motivos y alternativas en `docs/estado_proyecto.md`, §9).

1. **Pregunta principal:** P1, por condado: cuánto ha subido el precio de la vivienda en Dublín frente al resto de Irlanda desde 2015 y qué parte de la subida de la mediana se debe a qué se vende y dónde.
2. **Periodo:** base 2015; análisis anual 2015–2025. 2026 queda fuera de las comparaciones anuales.
3. **Ventas en bloque:** regla principal R5b: se excluyen de las medidas de precio las ventas con la misma fecha, precio y condado en grupos de 3 o más filas con al menos 2 direcciones distintas. La sensibilidad sin regla y con R5 (grupos de 2 o más) se publica en la página de metodología.
4. **Umbral bajo de precio:** R6c: se excluyen de las medidas de precio las ventas de menos de 25.000 €, mínimo de una venta de mercado según la CSO (RPPI Technical Paper, tabla 2: https://www.cso.ie/en/media/csoie/methods/residentialpropertypriceindex/RPPI_Technical_Paper.pdf).
5. **Geografía:** condado.
6. **Datos de referencia:** se versionan en git `data/ref/HPM09.json`, `HPQ01.json` y `HPA02.json`; HPM02 y HPM05 solo constan en el manifiesto. También se versionan `data/ref/rppi_hpm09.csv` y `cso_hpa02.csv` (los genera `script/prepare_ref.py`).
7. **Reproducibilidad:** como en [navarra-air-quality-powerbi](https://github.com/pablooiiribarren/navarra-air-quality-powerbi): sin Release y sin copia derivada. El repo publica solo el manifiesto (`data/manifest.json`: sha256, tamaño y fecha de descarga) y el README explica cómo descargar de la PSRA y la CSO y comparar los sha256 con los publicados, avisando de que la PSRA actualiza el registro cada semana y de que, si el sha256 no coincide, las cifras pueden cambiar. Motivo: mismo procedimiento que Navarra y no redistribuir direcciones.
8. **Duplicados:** R3 (filas idénticas en todas las columnas): se deja una. R3b (misma fecha, condado, precio y dirección normalizada): se deja una, la marcada Not Full Market Price si la hay y si no la primera del fichero. Los casi duplicados B (misma dirección y precio a 1–30 días) y C (misma dirección y fecha, precios distintos) no tienen regla: son una limitación. Los grupos de bloque se forman después de R3 y R3b.
9. **R4:** las ventas Not Full Market Price quedan fuera de las medidas de precio y dentro de los recuentos.
10. **R7:** los precios altos no se excluyen.
11. **R8:** no hay gráficos mensuales después de 2025-12.
12. **Estratos pequeños:** si un condado tiene menos de 30 ventas incluidas en la vivienda nueva o de segunda mano en algún año de 2015–2025, su vivienda nueva se une a la de segunda mano en todos los años.
13. **Pesos del índice estratificado:** número de ventas incluidas de cada estrato en 2015, base fija.
14. **Lo que se afirma:** la diferencia con el RPPI y el efecto de la mezcla se publican como rango entre las tres reglas de bloque (sin regla, R5b, R5), nunca como cifra única ni con signo. Solo son afirmaciones principales las que se cumplen con las tres.
15. **Licencia:** MIT para el código (`LICENSE`); los datos mantienen sus condiciones (PSRA y CC BY 4.0).

## Publicación
- Repositorio público; autoría de los commits con la dirección noreply de GitHub.
- Antes de publicar: revisión por un agente independiente que no haya participado y prueba de reproducción desde un clon limpio siguiendo solo el README.
