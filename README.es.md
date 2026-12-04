# Precio de la vivienda en Irlanda: Dublín frente al resto del país, 2015–2025

*[English version](README.md)*

Un informe de Power BI (PBIP: modelo semántico e informe en ficheros de texto) hecho con datos públicos de Irlanda. Responde a una pregunta:

**¿Cuánto ha subido el precio de la vivienda en Dublín frente al resto de Irlanda desde 2015, y qué parte de la subida de la mediana se debe a qué se vende y dónde?**

Son cálculos propios a partir del Residential Property Price Register, contrastados con el índice oficial de precios. No son estadísticas oficiales. El informe está en inglés.

## Resultado principal

Entre 2015 y 2025 los precios subieron mucho menos en Dublín que en el resto de Irlanda. Se cumple en la mediana bruta y en un índice de mezcla fija construido aquí, con cada una de tres formas de tratar las probables ventas en bloque, y en el Residential Property Price Index (RPPI) de la CSO.

En la tabla, las subidas son las de la regla de bloques principal (R5b), con el rango de las tres reglas entre paréntesis. Las dos últimas filas dan solo el rango.

<!-- figures:results -->
|  | Dublín | Resto de Irlanda |
| --- | --- | --- |
| Mediana de precio, 2025 (R5b) | 483.000 € | 320.503 € |
| Subida de la mediana bruta, 2015–2025 | +63,7 % (+62,9 % a +72,7 %) | +137,4 % (+135,6 % a +146,2 %) |
| Subida del índice estratificado (mezcla fija) | +65,6 % (+64,6 % a +74,1 %) | +123,9 % (+122,2 % a +128,6 %) |
| Subida del RPPI de la CSO | +70,5 % | +125,3 % |
| Estratificado frente a mediana bruta (puntos) | de 1,4 a 1,8 por encima | de 13,4 a 17,6 por debajo |
| Estratificado frente a RPPI (puntos) | de 6,0 por debajo a 3,5 por encima | de 3,1 por debajo a 3,3 por encima |
<!-- /figures:results -->

Fuera de Dublín, el índice estratificado subió menos que la mediana bruta con las tres reglas: parte de la subida de la mediana desaparece al fijar la mezcla de condado y de vivienda nueva o de segunda mano. En Dublín subió algo más que la mediana, y allí el ajuste solo puede fijar la mezcla entre nueva y segunda mano, porque Dublín es un solo condado.

No se afirma ninguna diferencia entre el índice estratificado y el RPPI: cuál de los dos queda por encima depende de la regla de bloques.

<!-- figures:counties -->
En el índice estratificado de 2025 (2015 = 100), con las tres reglas de bloque, Dublín está entre 164,6 y 174,1, puesto 26 de 26 condados con las tres; la mediana de los condados va de 231,9 a 237,6.
En Leitrim, Longford, Monaghan, Offaly la vivienda nueva y la de segunda mano van juntas (demasiado pocas ventas de un tipo en algún año); están entre los 6 condados con menos ventas incluidas en 2025 (de 405 a 732). Su puesto no debe leerse como un hallazgo, incluido el primer puesto de Longford con R5b.
<!-- /figures:counties -->

## Páginas del informe

![Dublín frente al resto de Irlanda desde 2015](docs/screenshots/1-dublin-vs-rest.png)

![¿Cuánto de la subida es mezcla?](docs/screenshots/2-mix.png)

![Clasificación de los condados](docs/screenshots/3-counties.png)

![Datos, reglas y límites](docs/screenshots/4-data-rules-limits.png)

Los números de los visuales siguen el formato regional de quien abre el informe (la configuración de Windows en Power BI Desktop). Las capturas se hicieron con formato de estilo inglés. Las frases que genera el modelo están siempre en inglés de Irlanda.

## Fuentes de datos y licencias

El código de este repositorio (scripts, DAX, Power Query y definición del informe) tiene [licencia MIT](LICENSE). La licencia no cubre los datos: los datos del registro, y las cifras y capturas que los reproducen, siguen bajo las condiciones de reutilización de la PSRA, y los datos de la CSO bajo CC BY 4.0, descritas más abajo.

### Residential Property Price Register (PPR)

Fuente: Residential Property Price Register, © Property Services Regulatory Authority (PSRA). [Web del registro](https://www.propertypriceregister.ie/website/npsra/pprweb.nsf/page/ppr-home-en).

La PSRA permite reutilizar la información gratis en cualquier formato según sus [condiciones de reutilización](https://www.psr.ie/re-use-of-public-sector-information/). No nombra una licencia abierta. Las condiciones son:

- citar la fuente y el copyright de la PSRA al facilitar la información a otros;
- reproducir la información con exactitud;
- no usarla de forma engañosa;
- no usarla con el fin principal de anunciar o promocionar un producto o servicio;
- no usarla para fines ilegales, inmorales, fraudulentos o deshonestos, ni en su apoyo.

La PSRA no responde de la reutilización y no certifica que la información esté al día ni libre de errores. También advierte de que el registro no es un índice de precios.

### Central Statistics Office (CSO)

Fuente: Central Statistics Office, © Government of Ireland, con licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([política de copyright de la CSO](https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/)). Los ficheros `data/ref/rppi_hpm09.csv` y `data/ref/cso_hpa02.csv` son versiones modificadas: las tablas JSON-stat convertidas a CSV ordenado, sin filtrar ni limpiar.

### Ficheros usados

HPM09 (RPPI mensual) y HPA02 (transacciones anuales) alimentan el modelo. HPM02 solo se usó para contrastar con cifras oficiales. HPQ01 y HPM05 se descargaron al explorar; ninguna cifra de aquí los usa.

<!-- figures:sources -->
| Fichero | Origen | Licencia | Fecha de descarga | sha256 |
| --- | --- | --- | --- | --- |
| PPR-ALL.zip | [enlace](https://www.propertypriceregister.ie/website/npsra/ppr/npsra-ppr.nsf/Downloads/PPR-ALL.zip/%24FILE/PPR-ALL.zip) | PSRA re-use terms | 2026-12-04 | `b6e16779f3d0e309951a9ee1bbd1cb83da0525c9d901e816e21bd28d099b3b08` |
| CSO HPM09 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM09/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `d130557c03cf73fb0af48e69a5a64d8668d4e8c88491b96a43f9e46e75236dda` |
| CSO HPQ01 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPQ01/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `cc0b8265ea78955d94127c3b60fe4ab6c63024bf15b7aa82af068c17feb9b3e6` |
| CSO HPM02 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM02/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `e85f4755b5497e2a6c4dbbcff5741c33e9d09f039e86489e4cfb0e31eb40f064` |
| CSO HPA02 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPA02/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `2aeb302b2c58aadd3b0e8a4b4ff0f3f8c00db6b2350b80025a0edb282358905f` |
| CSO HPM05 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM05/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `03b8896049b057a4d9ed074bc0ce4511fbb9dff6b0a2698ef16b12bf2906da42` |
<!-- /figures:sources -->

Los datos del registro no están en el repositorio. Hay dos formas de obtenerlos:

- **La copia de la [release v1.0.0](https://github.com/pablooiiribarren/ireland-housing-powerbi/releases/tag/v1.0.0)** (`PPR-ALL-no-addresses.zip`) da exactamente las cifras publicadas aquí.
- **El fichero vigente de la web de la PSRA** cambia cada semana, así que las cifras serán distintas.

La copia de la release es una versión modificada del registro, hecha por `script/make_release_data.py` a partir del `PPR-ALL.zip` de la tabla: tiene la fecha, el condado, el precio, las marcas Not Full Market Price e IVA, la descripción y el tamaño tal como figuran, y sustituye la dirección y el Eircode por dos hashes SHA-256 (de ambos tal como están escritos, para la regla R3, y de la dirección normalizada, para R3b, R5b y R5). Ni aquí ni en la release se publica ninguna dirección ni Eircode. Esto es minimizar datos personales, no anonimizarlos: el registro es público, así que una fila puede volver a cruzarse con él, y quien tenga una dirección puede calcular su hash.

El registro completo de las descargas está en `data/manifest.json`.

## Método

### Reglas de limpieza y exclusión

<!-- figures:records -->
- 820.884 filas en el fichero descargado del registro
- 1.216 filas duplicadas eliminadas (R3 y R3b)
- 819.668 registros en el modelo
- 732.622 de ellos entran en las medidas de precio (todos los años)
- 628.926 registros con fecha 2015–2025
- 560.815 de ellos entran en las medidas de precio
<!-- /figures:records -->

<!-- figures:rules -->
| Regla | Criterio | Filas (aplicadas en este orden) |
| --- | --- | --- |
| R3 | Idénticas en todas las columnas: se deja una | 1.093 |
| R3b | Misma fecha, condado, precio y dirección normalizada: se deja una | 123 |
| R4 | Marcada Not Full Market Price | 41.503 |
| R5b | Misma fecha, precio y condado en grupos de 3 o más filas con direcciones distintas | 40.647 |
| R6c | Precio inferior a 25.000 € | 4.896 |
<!-- /figures:rules -->

- R3 y R3b eliminan filas del modelo. R4, R5b y R6c conservan el registro, con su motivo, pero lo dejan fuera de las medidas de precio. Los recuentos de ventas lo incluyen.
- R5b deja fuera los grupos de ventas con la misma fecha, precio y condado, por el juicio de que muchas son compras en bloque en las que el registro puede mostrar en cada dirección un total o un precio repartido. No está verificado: el registro no marca las ventas en bloque y no se ha revisado a mano ninguna muestra. La mayoría de las filas excluidas son de vivienda de segunda mano con precios que podría tener una sola vivienda, así que también quedan fuera ventas normales que coinciden.
- R5b es la regla principal por elección. El motivo es el ámbito: el RPPI cubre solo compras de hogares, y en Dublín la mediana con R5b queda más cerca de la mediana de la CSO para compradores que son hogares que la mediana sin regla, en todos los años 2015–2025. Es un motivo parcial: para el total de viviendas de Dublín, la regla más estricta R5 (grupos de 2 o más) queda aún más cerca, y en el total nacional las reglas apenas difieren.
- El suelo de R6c es el precio mínimo de una venta de mercado según la CSO ([documento técnico del RPPI](https://www.cso.ie/en/media/csoie/methods/residentialpropertypriceindex/RPPI_Technical_Paper.pdf), tabla 2).
- Los precios altos no se excluyen. Los casi duplicados que difieren en fecha o precio no tienen regla.
- Solo se comparan los años completos 2015–2025. 2026 está incompleto y queda fuera.

### Índice de mezcla fija (estratificado)

Para cada estrato (condado × nueva o segunda mano) y año se toma la mediana de las ventas incluidas. El índice de un año es la media ponderada de la mediana de cada estrato dividida por su mediana de 2015, con el número de ventas incluidas en 2015 como pesos fijos, por 100. Si un condado tiene menos de 30 ventas incluidas de vivienda nueva o de segunda mano en algún año, sus dos estratos se unen en todos los años.

<!-- figures:sensitivity -->
| Zona | Regla | Mediana bruta, 2015–2025 | Estratificado |
| --- | --- | --- | --- |
| Dublín | Sin regla de bloques | +72,7 % | +74,1 % |
| Dublín | R5b (usada) | +63,7 % | +65,6 % |
| Dublín | R5 | +62,9 % | +64,6 % |
| Resto de Irlanda | Sin regla de bloques | +146,2 % | +128,6 % |
| Resto de Irlanda | R5b (usada) | +137,4 % | +123,9 % |
| Resto de Irlanda | R5 | +135,6 % | +122,2 % |

El índice estratificado usa 48 estratos: 2 en Dublín y 46 en el resto.
En Dublín, las medianas con las tres reglas de bloque difieren como mucho un 9,8 %, en 2015: 275.000 € sin regla, 295.000 € con R5b y 302.000 € con R5.
<!-- /figures:sensitivity -->

### Contraste con el índice oficial

Las series del RPPI usadas son "Dublin - all residential properties" y "National excluding Dublin - all residential properties" (tabla HPM09). El valor anual es la media de los doce valores mensuales, con 2015 = 100.

- **Estratificado frente a mediana bruta** es el efecto de la mezcla observable (condado y nueva o segunda mano).
- **Estratificado frente a RPPI** es lo que queda: cosas que el registro no anota, diferencias de ámbito, diferencias de método y el tratamiento de las ventas en bloque.

Los recuentos y las medianas del registro se contrastaron además con las tablas de transacciones de la CSO. Las tablas están en `docs/contrast.md` (en inglés); qué explicaciones se sostienen se analiza en `docs/estado_proyecto.md` (`§8`). Los bloques A a E de ese fichero solo quitan duplicados exactos y filas Not Full Market Price; el bloque F aplica las reglas anteriores. El bloque F pone las medianas con las tres reglas de bloque junto a las de la CSO para todos los compradores y para hogares; no decide qué regla es la correcta.

## Qué se puede y qué no se puede afirmar

Se puede decir:

- cómo cambió la mediana de las ventas incluidas en Dublín, en el resto del país y en cada condado;
- cómo cambió el RPPI oficial en Dublín y en el país sin Dublín;
- cuánto varía el cambio de la mediana al fijar la mezcla de condado y de nueva o segunda mano, como rango de las tres reglas de bloque.

No se puede decir:

- si el índice estratificado subió más o menos que el RPPI: depende de la regla de bloques;
- que la diferencia con el RPPI sea un efecto composición: también difieren la superficie, el tipo de vivienda, la calificación energética, el tipo de comprador y el método hedónico de la CSO;
- por qué subieron los precios (salarios, oferta, tipos de interés);
- nada sobre el precio por metro cuadrado ni sobre ámbitos menores que el condado.

### Limitaciones

- El registro no distingue casas de pisos y no tiene un campo de superficie utilizable.
- No dice quién compró (hogar, empresa u organismo público). El RPPI cubre solo compras de hogares a precio de mercado.
- Los precios de la vivienda nueva deberían ir sin IVA, con excepciones en los datos, y se usan tal como figuran. Los niveles de precio de la CSO incluyen IVA, así que en vivienda nueva no son comparables.
- Falta el Eircode en la mayor parte del periodo y las direcciones son texto libre.
- En Dublín el índice solo fija la mezcla entre nueva y segunda mano.
- En los condados con los estratos unidos no queda fijada la mezcla entre nueva y segunda mano.
- La regla de ventas en bloque es un juicio no verificado, y el tamaño de las cifras principales depende de ella.
- El peso de la vivienda nueva creció, sobre todo fuera de Dublín, y casi toda figura sin IVA. Añadirle el IVA subiría el cambio de la mediana bruta y, con él, el efecto mezcla aparente.
- El índice pondera los estratos por su número de ventas de 2015. Ponderarlos por valor da una subida menor fuera de Dublín y, por tanto, un efecto mezcla mayor; Dublín apenas cambia.
- Algunos posibles duplicados no se pueden resolver y se conservan. No se ha revisado a mano una muestra.
- Los últimos meses del registro están incompletos porque las ventas se declaran después de la escritura.

## Estructura del repositorio

```text
data/manifest.json        qué se descargó: URL, fecha, tamaño, sha256
data/raw/                 registro tal como se descarga (fuera de git)
data/derived/             copia del registro sin direcciones (fuera de git)
data/ref/                 tablas de la CSO usadas (JSON-stat y CSV)
docs/estado_proyecto.md   decisiones, validaciones y pendientes
docs/                     perfilado, contraste con cifras oficiales, valores esperados, capturas
powerbi/                  proyecto de Power BI: ireland-housing.pbip, modelo semántico (TMDL), informe (PBIR)
script/                   descarga, preparación, perfilado y verificación; consultas DAX; pruebas
LICENSE                   licencia MIT del código
CLAUDE.md                 reglas de trabajo dadas al agente de IA
```

## Reproducir desde un clon limpio (Windows)

Hace falta Git, Python 3.11 y Power BI Desktop con soporte para proyectos de Power BI (PBIP). Probado en Windows 11 con Python 3.11.9 y Power BI Desktop 2.160. Todos los comandos son de PowerShell y se ejecutan desde la carpeta del repositorio.

**1. Clonar.** Elige una ruta corta, porque el informe tiene nombres de fichero largos.

```
git clone https://github.com/pablooiiribarren/ireland-housing-powerbi.git
cd ireland-housing-powerbi
```

**2. Crear el entorno de Python.**

```
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Si pip falla con un error de certificado porque un antivirus o un proxy inspecciona HTTPS, añade `--use-feature=truststore` al último comando.

**3. Obtener los datos.** Para reproducir las cifras publicadas, descarga `PPR-ALL-no-addresses.zip` de la [release v1.0.0](https://github.com/pablooiiribarren/ireland-housing-powerbi/releases/tag/v1.0.0), guárdalo **fuera** de la carpeta del repositorio y regístralo. Las tablas de la CSO necesarias ya están en git.

```
.venv\Scripts\python script\download_data.py --release-copy "$HOME\Downloads\PPR-ALL-no-addresses.zip"
.venv\Scripts\python script\prepare_ref.py
git status --short
```

Cambia la ruta si guardaste el zip en otro sitio. `git status` no debe imprimir nada: tus ficheros son los usados aquí. El primer comando rechaza un zip que no sea el anotado en `data/manifest.json`.

Para trabajar con datos actuales, ejecuta `script\download_data.py` sin opciones. Descarga el registro y las tablas de la CSO tal como están hoy, construye con ellos la copia sin direcciones y reescribe el manifiesto. Todo lo que sigue funciona igual, pero las cifras serán distintas de las publicadas aquí.

**4. Calcular los valores esperados desde los datos brutos.**

```
.venv\Scripts\python script\verify.py expected
git diff --exit-code docs/expected_metrics.json
```

El segundo comando no imprime nada cuando tu resultado es idéntico al publicado. Las pruebas de los scripts usan datos sintéticos:

```
.venv\Scripts\python script\tests\test_pipeline.py
.venv\Scripts\python script\tests\test_verify.py
.venv\Scripts\python script\tests\test_release.py
```

**5. Abrir el informe y apuntarlo a tus datos.**

1. Abre `powerbi\ireland-housing.pbip` en Power BI Desktop. Los visuales salen vacíos hasta que se cargan los datos.
2. En la cinta Inicio elige Transformar datos → Editar parámetros. Pon en `DataFolder` la ruta completa de la carpeta `data` de tu clon, sin barra invertida al final (por ejemplo `C:\work\ireland-housing-powerbi\data`). Pulsa Aceptar y aplica el cambio.
3. Después pulsa Actualizar en la cinta Inicio, aunque al aplicar el cambio ya se hayan cargado datos, y espera a que termine. Aplicar el cambio puede dejar vacías las tablas de fechas, condados y tipo de vivienda, y los visuales en blanco. Lee toda la copia del registro y tarda un rato.
4. Guarda con Ctrl+S si quieres conservar los datos. Desktop puede reescribir algunos ficheros del informe; `git checkout -- powerbi/ireland-housing.Report powerbi/ireland-housing.SemanticModel/definition/cultures` después de cerrarlo los recupera y conserva tu `DataFolder`.

**6. Comparar el modelo con los valores esperados**, con Power BI Desktop todavía abierto y sin otra ventana de Desktop:

```
.venv\Scripts\python script\verify.py compare
```

Termina con una línea que empieza por `[OK]`. Reescribe `docs/model_export.json` con los valores leídos de tu modelo.

Para comprobar las cifras de los dos README contra los valores esperados:

```
.venv\Scripts\python script\verify.py readme
```

## Cómo se validó

- Cada cifra de resultado del informe se calcula dos veces: con las medidas DAX del modelo y con `script/verify.py`, solo con la biblioteca estándar de Python (no comparte código con el modelo ni con los otros scripts, y lee el RPPI del JSON original). En el ordenador del autor calcula desde el registro tal como se descarga, direcciones incluidas, mientras el modelo lee la copia sin ellas; el script da valores esperados idénticos byte a byte desde cualquiera de los dos ficheros. Las cifras de resultado de esta página se generan a partir de esos valores y `verify.py readme` las comprueba; las fechas de descarga y los sha256 salen del manifiesto.
- La comparación se prueba cambiando valores a propósito y comprobando que cada cambio se detecta.

<!-- figures:validation -->
`verify.py compare` compara 2.227 valores del modelo con los calculados desde los datos brutos (0 diferencias en la última exportación, `docs/model_export.json`) y comprueba que detecta 17 errores introducidos a propósito.
<!-- /figures:validation -->

- Los recuentos por regla de limpieza salen además iguales en un segundo script, `script/profile_raw.py`, que necesita el fichero de la PSRA.
- Las filas que eliminan R3 y R3b por separado solo se contrastan entre los dos scripts, porque el modelo recibe los datos después de ambas reglas.

Dos límites de esta comprobación: las dos implementaciones las escribió el mismo agente de IA a partir de las mismas definiciones, así que un error en una definición aparecería en ambas; y que coincidan no dice si un método es el correcto.

## Uso de IA

El trabajo técnico (scripts, modelo semántico, informe, pruebas y documentación) lo hizo Claude Code, el agente de programación de Anthropic. Las decisiones de criterio (reglas, umbrales, medidas, diseño y redacción) las tomó Claude por delegación del autor, Pablo, que encargó las tareas, eligió la licencia del código, ejecutó en Power BI Desktop los pasos que requerían una persona y revisó el trabajo, en parte con un chat de Claude aparte. Las decisiones, sus motivos, las alternativas descartadas, los errores y las validaciones están registrados en `docs/estado_proyecto.md`. Antes de publicar, un agente de Claude aparte, sin el contexto del trabajo, revisó el repositorio; no es una revisión hecha por una persona.
