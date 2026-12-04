# Precio de la vivienda en Irlanda: Dublín frente al resto, 2015–2025 (Power BI)

[English](README.md) · **Español**

## Requisitos

- **Windows** (probado en Windows 11).
- **Power BI Desktop** con soporte para proyectos de Power BI (PBIP) (probado con 2.160.1151.0, versión de Microsoft Store).
- **Python 3.11** (probado con 3.11.9) y **Git**.
- **Conexión a Internet** para obtener los paquetes y descargar los datos.
- **Espacio en disco:** unos 350 MB en total: unos 165 MB de datos descargados, 165 MB de entorno virtual de Python y 12 MB de caché de datos de Power BI.
- **ADOMD.NET**, solo para `script/verify.py compare` (ver [Comprobar las cifras](#comprobar-las-cifras)). El script usa la copia que viene dentro de Power BI Desktop, así que no hay nada más que instalar.

Las instrucciones paso a paso están en [Abrir y reproducir](#abrir-y-reproducir).

## Acerca del proyecto

Un proyecto independiente de Power BI hecho con datos abiertos sobre las ventas y los precios de la vivienda en Irlanda. No es una publicación oficial ni cuenta con el respaldo de la Property Services Regulatory Authority, de la Central Statistics Office ni de ningún otro organismo público. Las cifras son cálculos propios, no estadísticas oficiales. El informe está en inglés.

**Uso de IA:** el trabajo técnico lo hizo Claude Code, el agente de programación de Anthropic, y las decisiones de criterio las tomó Claude por delegación del autor, Pablo, que eligió la licencia y cómo se publican los datos. Todo está registrado en `docs/estado_proyecto.md`.

## La pregunta

> ¿Cuánto ha subido el precio de la vivienda en Dublín frente al resto de Irlanda desde 2015, y qué parte de la subida de la mediana se debe a qué se vende y dónde?

Se ponen lado a lado tres medidas de la subida:

| Medida | Qué es |
|---|---|
| Mediana bruta | Mediana del precio de las ventas incluidas en el año, a partir del registro |
| Índice de mezcla fija (estratificado) | Construido aquí: mantiene fija la mezcla de 2015 de condado y de vivienda nueva o de segunda mano |
| RPPI | El índice oficial de precios de la vivienda de la CSO |

Las ventas que parecen compras en bloque se pueden tratar de tres formas: sin regla, con la regla usada aquí (R5b: 3 o más ventas con la misma fecha, precio y condado) o con una más estricta (R5: 2 o más). Aquí solo se afirma lo que se cumple con las tres.

## Respuesta corta

- Entre 2015 y 2025 **los precios subieron mucho menos en Dublín que en el resto de Irlanda**. Se cumple en la mediana bruta y en el índice de mezcla fija con cada una de las tres reglas, y en el índice de la CSO.
- **Fuera de Dublín, parte de la subida de la mediana es mezcla:** el índice de mezcla fija subió menos que la mediana bruta con las tres reglas, sumando el IVA a la vivienda nueva y ponderando los estratos por valor. El sentido se mantiene en esas comprobaciones; el tamaño no ([hasta dónde llega](#hasta-dónde-llega-el-efecto-de-la-mezcla)).
- **En Dublín no se afirma ningún sentido:** con los precios del registro el índice subió algo más que la mediana, pero al sumar el IVA a la vivienda nueva se invierte. Allí el ajuste solo puede fijar la mezcla de nueva y segunda mano, porque Dublín es un único condado.
- **No se afirma ninguna diferencia entre el índice de mezcla fija y el RPPI:** cuál de los dos queda por encima depende de la regla de bloques.

Las subidas son las de la regla usada (R5b), con el rango de las tres reglas entre paréntesis. Las dos últimas filas dan solo el rango. Todas usan los precios del registro, que anota la vivienda nueva sin IVA.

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

### Condados

<!-- figures:counties -->
En el índice estratificado de 2025 (2015 = 100), con las tres reglas de bloque, Dublín está entre 164,6 y 174,1, puesto 26 de 26 condados con las tres; la mediana de los condados va de 231,9 a 237,6.
En Leitrim, Longford, Monaghan, Offaly la vivienda nueva y la de segunda mano van juntas (demasiado pocas ventas de un tipo en algún año); están entre los 6 condados con menos ventas incluidas en 2025 (de 405 a 732). Su puesto no debe leerse como un hallazgo, incluido el primer puesto de Longford con R5b.
<!-- /figures:counties -->

### Hasta dónde llega el efecto de la mezcla

La diferencia entre el índice de mezcla fija y la mediana bruta depende de cómo se construya. Estas comprobaciones no se usan en el resto del informe; las dos últimas filas muestran cuánta más vivienda nueva que de segunda mano deja fuera la regla de bloques.

<!-- figures:robustness -->
|  | Dublín | Resto de Irlanda |
| --- | --- | --- |
| Estratificado frente a mediana bruta, precios del registro (puntos, tres reglas) | de 1,4 a 1,8 por encima | de 13,4 a 17,6 por debajo |
| Lo mismo con un 13,5 % de IVA sumado a la vivienda nueva (tres reglas) | de 0,3 a 4,3 por debajo | de 18,7 a 25,3 por debajo |
| Lo mismo con estratos ponderados por valor, precios del registro (R5b) | 1,7 por encima | 21,4 por debajo |
| Subida de la mediana bruta con IVA sumado (R5b) | +65,8 % | +146,0 % |
| Subida del estratificado con ponderación por valor (R5b) | +65,4 % | +116,0 % |
| Parte de la vivienda nueva que R5b deja fuera, 2015–2025 | 14,6 % | 8,6 % |
| Parte de la de segunda mano que R5b deja fuera, 2015–2025 | 7,3 % | 2,8 % |
<!-- /figures:robustness -->

### Con cada regla de ventas en bloque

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

## Páginas del informe

Los números de los visuales siguen el formato regional de quien abre el informe (la configuración de Windows en Power BI Desktop). Las capturas se hicieron con formato de estilo inglés. Las frases que escribe el modelo están siempre en inglés de Irlanda. Todas las páginas terminan con el mismo pie: fuentes, licencias y fecha de descarga, cambios hechos a los datos y ausencia de respaldo.

### 1. Dublín frente al resto de Irlanda

Mediana de precio en 2025 y subida del índice de mezcla fija desde 2015 para Dublín y para el resto, y el índice anual de mezcla fija frente al de la CSO.

![Página Dublín frente al resto de Irlanda](docs/img/page1-dublin-vs-rest.png)

### 2. Cuánto es mezcla

Para cada zona, la mediana bruta, el índice de mezcla fija y el de la CSO; una tabla con las subidas y, como rango de las tres reglas, las diferencias entre ellas; y qué pueden y qué no pueden mostrar.

![Página Cuánto es mezcla](docs/img/page2-mix.png)

### 3. Condados

Condados ordenados por su índice de mezcla fija en 2025, con una nota sobre los cuatro condados en los que la vivienda nueva y la de segunda mano van juntas.

![Página Condados](docs/img/page3-counties.png)

### 4. Datos, reglas y límites

Fuentes con licencia y fecha de descarga, registros por motivo de exclusión, la mediana de Dublín cada año con cada regla de bloques, las subidas con cada regla y los límites.

![Página Datos, reglas y límites](docs/img/page4-data-rules-limits.png)

## Fuentes de datos y atribución

| Datos | Editor | Licencia o condiciones de reutilización |
|---|---|---|
| Residential Property Price Register (PPR): todas las ventas de vivienda declaradas desde 2010, [web del registro](https://www.propertypriceregister.ie/website/npsra/pprweb.nsf/page/ppr-home-en) | © Property Services Regulatory Authority (PSRA) | [Condiciones de reutilización de la PSRA](https://www.psr.ie/re-use-of-public-sector-information/); no se nombra ninguna licencia abierta |
| Residential Property Price Index (tabla HPM09) y transacciones de viviendas (tabla HPA02) | Central Statistics Office (CSO), © Government of Ireland | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([política de copyright de la CSO](https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/)) |
| Tablas HPM02, HPQ01 y HPM05 de la CSO, descargadas al explorar; HPM02 solo se usa para contrastar con cifras oficiales y ninguna cifra de aquí usa las otras dos | Central Statistics Office (CSO), © Government of Ireland | CC BY 4.0 |

La PSRA permite reutilizar el registro gratis en cualquier formato con cinco condiciones:

1. citar la fuente y el copyright de la PSRA al facilitar la información a otros;
2. reproducir la información con exactitud;
3. no usarla de forma engañosa;
4. no usarla con el fin principal de anunciar o promocionar un producto o servicio;
5. no usarla para fines ilegales, inmorales, fraudulentos o deshonestos, ni en su apoyo.

La PSRA no responde de la reutilización y no certifica que la información esté al día ni libre de errores. También advierte de que el registro no es un índice de precios. Los datos han sido transformados por este proyecto; ninguna de las dos instituciones lo respalda.

**Cambios hechos a los datos originales:**

- Registros duplicados eliminados: filas idénticas en todas las columnas, y filas con la misma fecha, condado, precio y dirección normalizada.
- Las ventas marcadas Not Full Market Price, las probables ventas en bloque y los precios inferiores a 25.000 € se conservan como registros pero quedan fuera de las medidas de precio.
- La descripción de la vivienda, escrita en inglés o en irlandés, se traduce a nueva o de segunda mano.
- Los precios se usan tal como figuran: no se añade el IVA.
- La dirección y el Eircode solo los usan las reglas de duplicados y de ventas en bloque; el modelo no los carga.
- Las medianas, el índice de mezcla fija y las subidas los calcula este proyecto.
- Las tablas de la CSO se convierten de JSON-stat a CSV ordenado sin filtrar (`data/ref/rppi_hpm09.csv`, `data/ref/cso_hpa02.csv`); los valores mensuales del índice se promedian por año; en el modelo, HPA02 se limita a las transacciones ejecutadas de todos los tipos de comprador por condado.

**El registro no está en este repositorio, ni tampoco ninguna dirección ni Eircode.** Lo que se publica es el manifiesto, `data/manifest.json`, con la dirección web, el tamaño, el sha256 y la fecha de descarga de cada fichero usado (ver [Descargar los datos](#3-descargar-los-datos)).

## Modelo de datos

Un esquema en estrella en modo Import. Todas las relaciones son de varios a uno con filtro en una sola dirección.

```mermaid
erDiagram
    dim_date ||--o{ fact_sale : sale_date
    dim_geography ||--o{ fact_sale : county
    dim_property ||--o{ fact_sale : dwelling_status
    dim_date ||--o{ fact_rppi : month_start
    dim_rppi_series ||--o{ fact_rppi : series_code
    dim_date ||--o{ fact_cso_transactions : year_start
    dim_geography ||--o{ fact_cso_transactions : county
    dim_source
```

<!-- figures:tables -->
| Tabla | Filas | Contenido |
| --- | --- | --- |
| `fact_sale` | 819.668 | Un registro del PPR tras las dos reglas de duplicados, con su motivo de exclusión |
| `fact_rppi` | 4.560 | Valores mensuales del índice de la CSO por serie |
| `fact_cso_transactions` | 3.744 | Transacciones de la CSO por año, condado, estado de la vivienda y tipo de venta |
| `dim_date` | 8.035 | Calendario |
| `dim_geography` | 26 | Condado y zona (Dublín o el resto) |
| `dim_property` | 2 | Nueva o segunda mano |
| `dim_rppi_series` | 20 | Series del índice de precios |
| `dim_source` | 3 | Fuentes, licencias y fechas de descarga, leídas del manifiesto |

El modelo tiene 75 medidas DAX.
<!-- /figures:tables -->

Los datos se transforman en Power Query. `dim_source` no tiene relaciones. Los precios solo se exponen mediante medidas.

## Decisiones principales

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
- El suelo de R6c es el precio mínimo de una venta de mercado según la CSO ([documento técnico del RPPI](https://www.cso.ie/en/media/csoie/methods/residentialpropertypriceindex/RPPI_Technical_Paper.pdf), tabla 2).
- Los precios altos no se excluyen. Los casi duplicados que difieren en fecha o precio no tienen regla.
- Solo se comparan los años completos 2015–2025. 2026 está incompleto y queda fuera.
- La geografía es el condado.

### Ventas en bloque

- R5b deja fuera los grupos de ventas con la misma fecha, precio y condado, por el juicio de que muchas son compras en bloque en las que el registro puede mostrar en cada dirección un total o un precio repartido. No está verificado: el registro no marca las ventas en bloque y no se ha revisado a mano ninguna muestra. La mayoría de las filas que excluye son de segunda mano con precios que podría tener una sola vivienda, así que también quedan fuera algunas coincidencias normales.
- **Por qué R5b y no R5.** La regla más estricta, R5, deja fuera también los grupos de exactamente 2. El azar por sí solo produciría la mayoría (tabla de abajo), sobre todo a precios redondos, así que inferimos que R5 quitaría sobre todo ventas normales. R5b quita solo los grupos de 3 o más, y la mayoría de sus filas superan lo que da el azar. Entendemos que esos grupos son sobre todo carteras compradas por empresas, fondos u organismos públicos. El índice de la CSO cubre solo compras de hogares, así que esas compras quedan fuera de él.
- **Hasta dónde llega ese motivo.** El último paso es un juicio, no algo que muestre el registro: no dice quién compra. La compra de varias viviendas por un hogar sí cuenta en el índice de la CSO. Muchos grupos de exactamente 3 podrían ser coincidencias, y algunos grupos pueden ser viviendas nuevas vendidas a hogares al mismo precio el mismo día. Además, R5b pesa más sobre la vivienda nueva que sobre la de segunda mano ([tabla](#hasta-dónde-llega-el-efecto-de-la-mezcla)).
- **En contra.** Las parejas en las que ningún precio es redondo se comportan de otra forma: apartando del barajado los grupos de 3 o más, el azar explica solo una pequeña parte, lo que indica que muchas no son coincidencias. R5b las conserva.
- **Sobre la estimación.** Supone que, dentro de un condado, mes y estado de la vivienda, es arbitrario qué precio cae en qué día. Los rangos de abajo abarcan dos formas de calcularlo: barajar todas las ventas, o apartar antes las ventas en grupos de 3 o más. La primera deja que los grupos grandes alimenten el azar y por eso lo sobrestima, en algunas filas por encima de lo observado.
- Como los datos no resuelven la elección, las diferencias con la mediana bruta y con el RPPI solo se publican como rango de las tres reglas.

<!-- figures:chance -->
| Mismo día, precio y condado | En los datos | Esperable por azar |
| --- | --- | --- |
| Grupos de exactamente 2, ambos precios redondos | 28.921 | entre el 84 % y el 98 % |
| Grupos de exactamente 2, ningún precio redondo | 2.900 | entre el 20 % y el 103 % |
| Grupos de exactamente 2 | 33.043 | entre el 79 % y el 99 % |
| Grupos de exactamente 3 | 4.524 | entre el 49 % y el 93 % |
| Filas en grupos de 3 o más | 46.440 | entre el 17 % y el 47 % |
<!-- /figures:chance -->

### Índice de mezcla fija (estratificado)

Para cada estrato (condado × nueva o segunda mano) y año se toma la mediana de las ventas incluidas. El índice de un año es la media ponderada de la mediana de cada estrato dividida por su mediana de 2015, con el número de ventas incluidas en 2015 como pesos fijos, por 100. Si un condado tiene menos de 30 ventas incluidas de vivienda nueva o de segunda mano en algún año, sus dos estratos se unen en todos los años.

### Contraste con el índice oficial

Las series del RPPI usadas son "Dublin - all residential properties" y "National excluding Dublin - all residential properties" (tabla HPM09). El valor anual es la media de los doce valores mensuales. La base de la CSO es 2015 = 100 y las series no se rebasan.

- **Mezcla fija frente a mediana bruta** es cuánto se mueve de forma distinta la mediana al fijar con este método la mezcla de condado y de nueva o segunda mano. No es una medida única del efecto de la mezcla: el tamaño cambia con las ponderaciones y con el IVA.
- **Mezcla fija frente a RPPI** es lo que queda: cosas que el registro no anota, diferencias de ámbito y de método y el tratamiento de las ventas en bloque.

Los recuentos y las medianas del registro se contrastaron además con las tablas de transacciones de la CSO. Las tablas están en `docs/contrast.md` (en inglés); qué explicaciones se sostienen se analiza en `docs/estado_proyecto.md`. Los bloques A a E de ese fichero solo quitan duplicados exactos y filas Not Full Market Price; el bloque F aplica las reglas anteriores y pone las medianas con las tres reglas junto a las de la CSO, para todos los compradores y para hogares. No decide qué regla es la correcta.

## Limitaciones

Se puede decir: cómo cambió la mediana de las ventas incluidas en Dublín, en el resto del país y en cada condado; cómo cambió el RPPI oficial en Dublín y en el país sin Dublín; y que fuera de Dublín la mediana subió más que con la mezcla de condado y de nueva o segunda mano fija.

No se puede decir: si el índice de mezcla fija subió más o menos que el RPPI; el tamaño del efecto de la mezcla como cifra única, ni su sentido en Dublín; que la diferencia con el RPPI sea un efecto composición, porque también difieren la superficie, el tipo de vivienda, la calificación energética, el tipo de comprador y el método de la CSO; por qué subieron los precios; ni nada sobre el precio por metro cuadrado o sobre ámbitos menores que el condado.

- El registro no distingue casas de pisos y no tiene un campo de superficie utilizable.
- No dice quién compró (hogar, empresa u organismo público). El RPPI cubre solo compras de hogares a precio de mercado.
- Los precios de la vivienda nueva deberían ir sin IVA, con excepciones en los datos, y se usan tal como figuran. Los niveles de precio de la CSO incluyen IVA, así que en vivienda nueva no son comparables.
- El peso de la vivienda nueva creció, sobre todo fuera de Dublín, y casi toda figura sin IVA. Esto cambia la subida de la mediana bruta y su diferencia con el índice de mezcla fija.
- Falta el Eircode en la mayor parte del periodo y las direcciones son texto libre.
- En Dublín el índice solo fija la mezcla entre nueva y segunda mano; en los condados con los estratos unidos esa mezcla no queda fijada.
- La regla de ventas en bloque es un juicio no verificado, y el tamaño de las cifras principales depende de ella.
- El índice pondera los estratos por su número de ventas de 2015. Ponderarlos por valor da una subida menor fuera de Dublín y, por tanto, un efecto de la mezcla mayor.
- El calendario del modelo acaba el 31 de diciembre de 2026: para usar ventas posteriores hay que ampliarlo en `dim_date` y en `script/verify.py`.
- La comprobación automática de las cifras de los README mira los bloques de cifras y los dígitos del resto; no revisa los números escritos con letra ni si una frase se sigue de sus cifras.
- Algunos posibles duplicados no se pueden resolver y se conservan. No se ha revisado a mano una muestra.
- Los últimos meses del registro están incompletos porque las ventas se declaran después de la escritura.
- El informe se comprobó con consultas y capturas; el uso interactivo no se probó a mano.
- Agentes de Claude aparte, sin el contexto del trabajo, revisaron el repositorio dos veces; los hallazgos de la segunda revisión y qué se hizo con cada uno están en `docs/estado_proyecto.md`. No es una revisión hecha por una persona.

## Abrir y reproducir

Los pasos 1 a 3 y el cálculo de los valores esperados se reprodujeron desde un clon limpio el 4 de diciembre de 2026. Los pasos 4 y 5 y la comparación con el modelo se hicieron desde un clon limpio el mismo día con una versión anterior del informe, y no se han repetido desde un clon. Lo demás que no se probó está marcado como tal. Todos los comandos son de PowerShell.

### 1. Clonar

Elige una ruta corta, porque el informe tiene nombres de fichero largos.

```powershell
git clone https://github.com/pablooiiribarren/ireland-housing-powerbi.git
cd ireland-housing-powerbi
```

Ejecuta todos los comandos siguientes desde esta carpeta (la raíz del repositorio).

### 2. Entorno de Python

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Si `pip` falla con `CERTIFICATE_VERIFY_FAILED` (visto con pip 24.0 cuando un antivirus o un proxy inspecciona HTTPS), ejecuta `.venv\Scripts\python -m pip install --use-feature=truststore -r requirements.txt`.

### 3. Descargar los datos

```powershell
.venv\Scripts\python script\download_data.py   # register -> data/raw/, CSO tables -> data/ref/
.venv\Scripts\python script\prepare_ref.py     # CSO tables as CSV -> data/ref/
```

Si la web del registro devuelve una página en lugar del zip (no ha ocurrido en las pruebas), descarga `PPR-ALL.zip` a mano y ejecuta `.venv\Scripts\python script\download_data.py --ppr-file <ruta del zip>` (no probado contra la web).

La descarga tardó menos de un minuto en la prueba.

**Comprueba que has obtenido los mismos datos.** El script anota en `data/manifest.json` lo que ha descargado: un fichero idéntico al publicado conserva su entrada, y uno distinto recibe su nuevo sha256 y tu fecha de descarga. Si todo es igual, `git status` no muestra nada. Para verlo fichero a fichero:

```powershell
$published = (git show HEAD:data/manifest.json | Out-String | ConvertFrom-Json).files
foreach ($f in (Get-Content data\manifest.json -Raw -Encoding UTF8 | ConvertFrom-Json).files) {
  $same = ($published | Where-Object path -eq $f.path).sha256 -eq $f.sha256
  "{0}: {1}" -f $f.path, $(if ($same) { "same" } else { "DIFFERENT" })
}
```

Los ficheros publicados son estos:

<!-- figures:sources -->
| Fichero | Origen | Licencia | Fecha de descarga | sha256 |
| --- | --- | --- | --- | --- |
| PPR-ALL.zip | [enlace](https://www.propertypriceregister.ie/website/npsra/ppr/npsra-ppr.nsf/Downloads/PPR-ALL.zip/%24FILE/PPR-ALL.zip) | PSRA re-use terms | 2026-12-04 | `b6e16779f3d0e309951a9ee1bbd1cb83da0525c9d901e816e21bd28d099b3b08` |
| PPR-ALL.csv | dentro de PPR-ALL.zip | PSRA re-use terms | 2026-12-04 | `965fe29ddd7a4d86c16aa9cbf14f933250ac28146da33b6d3f187cd9531b4ca1` |
| CSO HPM09 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM09/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `d130557c03cf73fb0af48e69a5a64d8668d4e8c88491b96a43f9e46e75236dda` |
| CSO HPQ01 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPQ01/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `cc0b8265ea78955d94127c3b60fe4ab6c63024bf15b7aa82af068c17feb9b3e6` |
| CSO HPM02 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM02/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `e85f4755b5497e2a6c4dbbcff5741c33e9d09f039e86489e4cfb0e31eb40f064` |
| CSO HPA02 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPA02/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `2aeb302b2c58aadd3b0e8a4b4ff0f3f8c00db6b2350b80025a0edb282358905f` |
| CSO HPM05 | [enlace](https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/HPM05/JSON-stat/2.0/en) | CC BY 4.0 | 2026-12-04 | `03b8896049b057a4d9ed074bc0ce4511fbb9dff6b0a2698ef16b12bf2906da42` |
<!-- /figures:sources -->

- **La PSRA actualiza el registro cada semana.** Una descarga posterior no coincidirá en `PPR-ALL.csv`, **y entonces las cifras pueden ser distintas de las publicadas aquí.** Que este proyecto sepa, la PSRA no ofrece versiones anteriores.
- La CSO también revisa sus tablas. Un sha256 distinto significa que el editor ha revisado o añadido datos.
- El pie del informe lleva como texto fijo la fecha de descarga de los ficheros publicados. Con datos más nuevos, la tabla de la página 4 muestra tu fecha y el pie no.
- Con ficheros distintos de los publicados, `verify.py report` y `verify.py readme` fallan, porque el pie y las cifras de los README son de esos ficheros.

### 4. Apuntar el modelo a tus datos

Abre `powerbi\ireland-housing.pbip` en Power BI Desktop. Los visuales salen vacíos, porque los datos importados no se guardan en el repositorio.

El parámetro de Power Query `DataFolder` contiene la ruta absoluta de la carpeta `data` y viene con la del autor. Cámbiala: *Inicio → Transformar datos* (la flecha bajo el botón) *→ Editar parámetros*, y pon la ruta completa de la carpeta `data` de tu clon, sin barra invertida al final (por ejemplo `C:\work\ireland-housing-powerbi\data`). Pulsa *Aceptar* y aplica el cambio.

### 5. Actualizar todo el modelo

Pulsa **Inicio → Actualizar** y espera a que termine; lee el registro entero.

- **No basta con aplicar el parámetro.** Puede dejar vacías las tablas de fechas, condados y tipo de vivienda, y los visuales en blanco.
- Para comprobar que se cargó todo, abre la vista de tabla y compara los recuentos de filas con [Modelo de datos](#modelo-de-datos) (con los ficheros publicados).
- No hace falta guardar. Guardar desde Power BI Desktop reescribe algunos ficheros del proyecto, y Git los mostrará como cambiados.

## Comprobar las cifras

Las cifras de resultado se calculan dos veces: con las medidas DAX del modelo y con `script/verify.py`, que solo usa la biblioteca estándar de Python, no comparte código con el modelo ni con los demás scripts y lee el índice de precios del fichero JSON original.

```powershell
.venv\Scripts\python script\verify.py expected   # from the raw files -> docs/expected_metrics.json
git diff --stat docs/expected_metrics.json       # no output: identical to the published values
.venv\Scripts\python script\verify.py compare    # the model against those values
.venv\Scripts\python script\verify.py report     # footer and fixed texts of the report
.venv\Scripts\python script\verify.py readme     # figures of both READMEs
```

- `compare` necesita el proyecto abierto en Power BI Desktop y **totalmente actualizado** (paso 5), y debe ser la única ventana de Power BI Desktop. Lee el modelo con la biblioteca ADOMD.NET que viene con Power BI Desktop (`script/export_measures.ps1`), probado solo con la versión de Microsoft Store. Reescribe `docs/model_export.json`.
- `report` comprueba que todas las páginas tienen el mismo pie, con las fechas de descarga del manifiesto, y que ninguna cifra de resultado está escrita a mano en el informe.
- `readme` comprueba las cifras de los dos README contra los valores esperados y el manifiesto, y que ambos tienen la misma estructura.
- No comprueba el dibujo (colores, disposición, etiquetas cortadas): eso se hizo mirando capturas.

<!-- figures:validation -->
`verify.py compare` compara 2.235 valores del modelo con los calculados desde los datos brutos (0 diferencias en la última exportación, `docs/model_export.json`) y comprueba que detecta 22 errores introducidos a propósito.
<!-- /figures:validation -->

- `readme` comprueba además que los recuentos por regla de limpieza, la estimación del azar y las comprobaciones del efecto de la mezcla salen iguales en un segundo script, `script/profile_raw.py`, y que la definición del modelo es la de la última exportación.
- Las filas que eliminan R3 y R3b por separado solo se contrastan entre los dos scripts, porque el modelo recibe los datos después de ambas reglas.
- Las pruebas de los scripts usan datos sintéticos: `.venv\Scripts\python script\tests\test_pipeline.py` y `.venv\Scripts\python script\tests\test_verify.py`.

Dos límites de esta comprobación: las dos implementaciones las escribió el mismo agente de IA a partir de las mismas definiciones, así que un error en una definición aparecería en ambas; y que coincidan no dice si un método es el correcto.

## Licencia

El código, las definiciones del modelo semántico y del informe de Power BI y la documentación escrita para este proyecto se publican con [licencia MIT](LICENSE).

La licencia MIT **no** cubre el material de terceros, que conserva sus propias condiciones (ver [Fuentes de datos y atribución](#fuentes-de-datos-y-atribución)):

- los datos, y todo lo derivado de ellos: las tablas de `data/ref/`, las cifras de la documentación, del informe y de `docs/expected_metrics.json` y `docs/model_export.json`, y las capturas de `docs/img/`. Los datos del registro siguen bajo las condiciones de reutilización de la PSRA; los de la CSO son CC BY 4.0;
- los textos de la PSRA y de la CSO citados en la documentación;
- el fichero del tema base que incluye Power BI Desktop en `powerbi/ireland-housing.Report/StaticResources/SharedResources/`, que es de Microsoft.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `powerbi/` | Proyecto de Power BI: modelo semántico (TMDL) e informe (PBIR) |
| `script/` | Scripts de descarga, preparación, perfilado y verificación, consultas DAX y pruebas |
| `data/` | Manifiesto de descarga y tablas de referencia de la CSO (`ref/`); el registro (`raw/`) no se versiona |
| `requirements.txt` | Dependencias de Python de los scripts |
| `LICENSE` | Licencia MIT del código (los datos mantienen sus condiciones) |
| `CLAUDE.md` | Reglas de trabajo dadas al agente de IA |
| `docs/estado_proyecto.md` | Registro del proyecto con decisiones y validaciones |
| `docs/brief_informe.md` | Brief de diseño del informe |
| `docs/` | Perfilado, contraste con cifras oficiales y valores esperados |
| `docs/img/` | Capturas del informe |
