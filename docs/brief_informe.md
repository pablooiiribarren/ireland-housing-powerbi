# Brief de diseño del informe

Escrito el 04/12/2026 **a partir del informe ya construido**: recoge el diseño que tiene, no un encargo previo. Los motivos de cada decisión están en `docs/estado_proyecto.md`.

**Pregunta:** ¿cuánto ha subido el precio de la vivienda en Dublín frente al resto de Irlanda desde 2015, y qué parte de la subida de la mediana se debe a qué se vende y dónde?
**Lector:** persona de Irlanda no especialista. **Idioma:** inglés (en-IE).
**Tono:** sobrio; ninguna frase afirma más de lo que permiten los datos.
**Formato:** 4 páginas de 1280 px de ancho, ajuste a página; el alto crece con el contenido.

## Colores
| Uso | Color |
|---|---|
| Dublín | azul `#0072B2` (Okabe-Ito) |
| Resto de Irlanda y demás condados | bermellón `#D55E00` (Okabe-Ito) |
| Texto | `#252423`; secundario y pie `#605E5C` |
| Fondo de cuadros | blanco con borde `#E1DFDD` |

El color solo distingue las dos zonas. Las series de una misma zona se distinguen por el trazo: continuo (índice de mezcla fija), discontinuo (RPPI), punteado (mediana bruta).

## Reglas comunes
- Base 2015; comparaciones anuales 2015–2025. 2026 no aparece en ellas.
- Medidas de precio sin las ventas Not Full Market Price, sin las ventas en bloque (R5b) y sin precios menores de 25.000 €.
- **Rangos:** la diferencia del índice de mezcla fija con la mediana bruta y con el RPPI se da como rango de las tres reglas de bloque (sin regla, R5b, R5), en palabras («below», «above»), nunca como cifra única ni con signo.
- Toda cifra que venga de una sola regla lo dice (R5b).
- Cada cifra de resultado sale de una medida; ninguna está escrita a mano. Los subtítulos son frases generadas por medidas.
- Sin segmentadores: cada página responde sin elegir nada.
- Cada gráfico, tabla y tarjeta lleva texto alternativo.
- Los dos gráficos que se comparan lado a lado comparten eje.
- Pie en las cuatro páginas, como en el proyecto de Navarra: atribución a la PSRA y a la CSO con licencia o condiciones y fecha de descarga, cambios hechos a los datos y «Independent analysis, not endorsed by the PSRA or the CSO». Es texto fijo: `script/verify.py report` comprueba que es igual en todas las páginas y que las fechas son las del manifiesto.

## 1. Dublin vs rest of Ireland — ¿cuánto ha subido?
| Zona | Visual | Contenido |
|---|---|---|
| Cabecera | Título y frase | Quién sube menos con las tres reglas, rango del índice de mezcla fija y RPPI |
| Arriba | Dos tarjetas (Dublín, resto) | Mediana de 2025 y subida del índice de mezcla fija desde 2015 (R5b) |
| Principal | Líneas, 2015–2025 | Índice de mezcla fija (continuo) y RPPI (discontinuo) de las dos zonas |

## 2. How much is mix — ¿qué parte es la mezcla?
| Zona | Visual | Contenido |
|---|---|---|
| Cabecera | Título y frase | Rango de «ajustado frente a mediana bruta» en cada zona |
| Arriba | Dos gráficos de líneas, mismo eje | Mediana bruta, índice de mezcla fija y RPPI (R5b) |
| Centro izquierda | Tabla | Subidas 2015–2025 (R5b) y las dos diferencias como rango |
| Centro izquierda | Texto | Cómo leer las dos diferencias |
| Centro derecha | Texto | Qué puede mostrar y qué no |

## 3. Counties — ¿dónde ha subido más?
| Zona | Visual | Contenido |
|---|---|---|
| Cabecera | Título y frase | Posición de Dublín y mediana de los condados, como rango |
| Principal | Barras ordenadas | Índice de mezcla fija de 2025 por condado (R5b); en la información emergente, mediana y número de ventas |
| Subtítulo del gráfico | Texto de medida | Los cuatro condados con nueva y segunda mano unidas (marcados con asterisco) y por qué su posición no es un hallazgo |

## 4. Data, rules and limits — ¿de dónde sale y hasta dónde llega?
| Zona | Visual | Contenido |
|---|---|---|
| Cabecera | Título y frase | Registros y ventas incluidas |
| Arriba | Tabla | Fuentes, atribución, licencia y fecha de descarga (del manifiesto) |
| Izquierda | Tabla y tarjeta | Registros 2015–2025 por motivo de exclusión; filas descargadas y duplicados eliminados |
| Centro | Tabla | Mediana de Dublín cada año sin regla, con R5b y con R5 |
| Derecha | Texto | Límites |
| Abajo | Tabla | Subida 2015–2025 con cada regla y las dos diferencias como rango |

## Fuera de alcance
Precio por metro cuadrado, tipo de vivienda (casa o piso), tipo de comprador, geografía por debajo del condado, gráficos mensuales y explicaciones causales.
