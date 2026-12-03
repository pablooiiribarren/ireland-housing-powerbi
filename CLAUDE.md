# Proyecto: Vivienda en Irlanda — Power BI (PBIP)

## Contexto
- Informe de Power BI con datos públicos de compraventas de vivienda en Irlanda, contrastados con el índice oficial de precios.
- Estado completo del proyecto (fuentes, decisiones, validaciones, pendientes): `docs/estado_proyecto.md`. **Léelo entero antes de cualquier cambio.**
- Informe en **inglés** (público de Irlanda). README en inglés y `README.es.md` como traducción completa; cualquier cambio en un README se aplica también en el otro.
- Rutas: datos brutos `data/raw/`, referencia `data/ref/`, scripts `script/`, proyecto Power BI `powerbi/`.

## Forma de trabajar
1. Antes de cambiar el modelo o el informe: `git commit` del estado actual.
2. Modelo: cambios mediante el Power BI Modeling MCP. Informe: PBIR con la skill de informes y su CLI. No escribir JSON de PBIR de memoria.
3. Orden con Power BI Desktop: primero el modelo, después pedir Ctrl+S y hacer commit, y solo entonces tocar el informe. Si Ctrl+S reescribe ficheros del informe que no tocaba, restaurarlos desde git antes del commit. No pedir Ctrl+S mientras Desktop tenga una versión del informe más antigua que la del disco: recargar antes.
4. Después de cada cambio, validar:
   - Modelo: consultas DAX `EVALUATE` con el resultado esperado escrito **antes** de ejecutarlas.
   - Informe: validar PBIR → recargar Desktop → captura → revisar la imagen.
5. Toda cifra que aparezca en el informe o en los README se calcula por dos vías (medida y cálculo independiente sobre los datos) y tiene que coincidir. `script/verify.py` lo automatiza; incluye pruebas con errores introducidos a propósito.
6. Si falta información, no inventarla: tomar el supuesto más conservador, documentarlo y listarlo en el resumen final.
7. Registrar decisiones, supuestos y validaciones en `docs/estado_proyecto.md`.
8. No modificar `data/raw/`. Los scripts de descarga comprueban la integridad contra el catálogo y fallan si falta algún fichero; manifiesto con sha256 y fecha de descarga.
9. Si una operación pasa más de 10 minutos sin respuesta: parar, explicar qué se hacía y no reintentar a ciegas. Mirar primero si Desktop tiene un diálogo abierto.
10. Al terminar una tarea: resumen con lo hecho, supuestos, validaciones (esperado frente a obtenido) y lo que no se pudo verificar.

## Calidad de los datos
- Cada fuente documentada con URL, licencia, condiciones de reutilización y fecha de descarga.
- Contrastar con cifras oficiales siempre que existan; si no coinciden, explicar por qué antes de seguir.
- Las afirmaciones del informe no pueden ir más allá de lo que permiten los datos: distinguir lo observado de lo inferido.

## Definiciones
Pendientes de decidir en la fase 0 (ver `docs/estado_proyecto.md`, sección "Decisiones pendientes"). Cuando se aprueben, se escriben aquí y pasan a ser obligatorias.

## Publicación
- Repositorio público; autoría de los commits con la dirección noreply de GitHub.
- Antes de publicar: revisión por un agente independiente que no haya participado y prueba de reproducción desde un clon limpio siguiendo solo el README.
