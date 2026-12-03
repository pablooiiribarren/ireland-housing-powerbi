# Estado del proyecto — Power BI · Vivienda en Irlanda

Última actualización: 2026-12-03 (arranque; fase 0 sin empezar).

## 1. Fuentes

### Residential Property Price Register (PPR)
- Organismo: Property Services Regulatory Authority (PSRA). Web: https://www.propertypriceregister.ie/
- Contenido (según data.gov.ie): fecha de venta, precio y dirección de todas las viviendas compradas en Irlanda desde el 1 de enero de 2010, declaradas a Hacienda (Revenue) a efectos del impuesto de transmisión.
- Columnas (diccionario de data.gov.ie): Date of Sale (dd/mm/yyyy), Address, Postal Code, County, Price (€), Not Full Market Price, VAT Exclusive, Description of Property, Property Size Description.
- Existe un subconjunto solo de Dublín en data.smartdublin.ie / data.gov.ie (CSV por año, licencia CC BY). **No usar como fuente principal:** es un subconjunto y algunos ficheros no se actualizan desde 2019–2021.
- **Pendiente de verificar en la fase 0:** URL de descarga del registro completo (todos los condados, 2010 hasta hoy), licencia y condiciones de reutilización de la web oficial, frecuencia de actualización.

### Avisos de la propia PSRA sobre el registro (comprobados el 03/12 en su web)
- El registro **no pretende ser un índice de precios** ("not intended as a Property Price Index").
- En algunas transacciones el precio no es el precio de mercado completo; van marcadas con `**` (columna Not Full Market Price).
- Si una propiedad es en parte residencial y en parte no (p. ej., vivienda sobre un local), el registro solo recoge la parte residencial.
- En vivienda nueva, el precio debería figurar sin el IVA del 13,5 %.
- Cuando varios pisos se venden por un único precio, lo que aparece en el registro depende de lo declarado a Hacienda.

### Residential Property Price Index (RPPI) — CSO
- Central Statistics Office, API PxStat (JSON-stat). Tablas localizadas en data.gov.ie: **HPM09** y **HPQ01** ("Residential Property Price Index"), licencia CC BY 4.0.
- Uso previsto: contraste oficial de la evolución de precios.
- **Pendiente de verificar en la fase 0:** qué tabla tiene el desglose que necesitamos (mensual, regiones, Dublín, nueva / segunda mano), metodología del índice y si la CSO publica también recuentos de transacciones o medianas para contrastar.

## 2. Pregunta de negocio (borrador, sin decidir)
"¿Cuánto y dónde ha subido el precio de la vivienda en Irlanda desde 2010, con foco en Dublín? ¿Qué parte de lo que muestran las medianas es subida real de precios y qué parte es efecto de qué se vende?"

## 3. Riesgos de calidad a investigar en la fase 0
- Efecto composición: la mediana cambia si cambia la mezcla de viviendas vendidas (nueva / usada, zona, tamaño), aunque los precios no cambien. El RPPI de la CSO sirve de contraste.
- Ventas con Not Full Market Price; vivienda nueva sin IVA frente a usada con precio final.
- Ventas en bloque (varios pisos con un mismo precio y fecha).
- Direcciones en texto libre; cobertura de Postal Code (probablemente solo distritos de Dublín) y de Property Size Description por año.
- Posibles textos en irlandés en columnas categóricas.
- Duplicados y precios extremos.
- Codificación del CSV y formato del precio (símbolo €, separadores).

## 4. Decisiones pendientes
(Se rellenan tras la fase 0.)
- Pregunta de negocio definitiva.
- Fuente y versión de los datos.
- Reglas de limpieza y exclusión, con sus cifras.
- Medida de precio (mediana, índice propio, comparación con el RPPI).
- Nivel geográfico (condado, distrito postal de Dublín).
- Modelo en estrella.

## 5. Siguiente paso
Fase 0: localizar y descargar las fuentes, perfilar los datos y proponer pregunta, modelo y reglas. Sin Power BI todavía.
