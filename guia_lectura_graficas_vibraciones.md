# Guía de lectura de las gráficas de vibraciones

## Objetivo del documento

Este documento explica qué representa cada gráfica del notebook de comparación de vibraciones entre transportes, qué significan sus ejes y cómo deben interpretarse los resultados.

Las aceleraciones lineales están expresadas en **m/s²**. En los datos actuales hay recorridos de autobús, coche, tren y moto. El notebook unificado muestra dos análisis: la aceleración total sin filtrar del análisis original y la señal filtrada por ejes del análisis añadido.

## Qué columnas se utilizan

El análisis utiliza `time`, `ax`, `ay`, `az`, `latitude`, `longitude` y `speed`. Con ellas se calculan el tiempo transcurrido, la magnitud de la aceleración, las métricas de vibración, la velocidad y los mapas.

Las columnas `gFx`, `gFy`, `gFz`, `wx`, `wy`, `wz` y `altitude` no se utilizan en la comparación principal. Esta decisión mantiene el trabajo centrado en una sola pregunta: comparar la vibración registrada por los distintos transportes.

`gFx`, `gFy` y `gFz` corresponden a otra representación de la aceleración, mientras que `wx`, `wy` y `wz` describen velocidad angular del giroscopio. Mezclarlas con `ax`, `ay` y `az` requeriría explicar magnitudes físicas adicionales y comprobar que todos los transportes las registran de la misma forma. La altitud podría estudiarse en un trabajo posterior, pero no es necesaria para la comparación básica de vibraciones.

## Conceptos básicos

### Magnitud de la aceleración

El teléfono mide la aceleración en tres ejes:

$$
|a| = \sqrt{a_x^2 + a_y^2 + a_z^2}
$$

`|a|` es la magnitud instantánea de la aceleración lineal. Cada muestra produce un valor diferente. Sin filtrar, también recoge aceleraciones de frenadas, giros, arranques y otras maniobras; por sí sola no aísla la vibración periódica.

### RMS

El RMS es la raíz cuadrática media de todos los valores de `|a|` de un recorrido:

$$
RMS = \sqrt{\frac{1}{N}\sum_{i=1}^{N}|a_i|^2}
$$

`|a|` es una medida instantánea; el RMS es un resumen del recorrido. En el análisis sin filtrar, un RMS mayor significa más aceleración lineal total registrada, no necesariamente más vibración. En el análisis filtrado, el RMS se calcula sobre la banda indicada y describe mejor esa componente vibratoria.

### Percentil 95

El P95 es el valor por debajo del cual se encuentra el 95 % de las muestras. Sirve para estudiar las vibraciones fuertes habituales sin depender tanto de un único pico extremo.

## 1. Boxplots de RMS y P95

### Qué muestra

La primera figura contiene dos gráficos:

- RMS por recorrido.
- P95 por recorrido.

Cada punto representa un archivo o recorrido completo. La caja resume la distribución de los recorridos de cada transporte.

### Cómo leer los ejes

- Eje horizontal: tipo de transporte.
- Eje vertical izquierdo: RMS o P95 de la aceleración, en m/s².
- Punto negro: valor de un recorrido individual.
- Caja: zona central de los valores.
- Línea dentro de la caja: mediana.

### Cómo interpretarlo

Si una caja aparece más arriba, ese transporte presenta valores de vibración mayores. Si la caja es más alta, existe más variabilidad entre recorridos.

Los puntos negros son especialmente importantes cuando hay pocos recorridos. Las cajas de dos recorridos resumen muy poca variabilidad y no constituyen una distribución estable.

En la salida original actual hay 2 recorridos de autobús, 7 de coche, 6 de tren y 3 de moto. Parte de las grabaciones de tren y moto son muy incompletas; por eso el número de archivos no equivale al número de trayectos completos comparables.

## 2. Distribución de la magnitud de aceleración

### Qué muestra

El histograma representa cómo se distribuyen los valores instantáneos de `|a|` durante los recorridos.

Cada color corresponde a un transporte.

### Cómo leer los ejes

- Eje horizontal: magnitud de la aceleración `|a|`, en m/s².
- Eje vertical: densidad de muestras.
- Curva o línea de cada color: concentración de valores para un transporte.

### Cómo interpretarlo

Una distribución desplazada hacia la derecha indica aceleraciones generalmente mayores. Una distribución muy extendida indica más variabilidad.

Las colas derechas representan episodios de vibración intensa. Es importante distinguir entre una distribución desplazada completa y una distribución normalmente baja con algunos picos aislados.

Esta figura complementa el RMS: el RMS resume la intensidad, mientras que el histograma permite ver la forma completa de los datos.

## 3. Evolución temporal de un recorrido y RMS móvil

### Qué muestra

La figura representa un recorrido de ejemplo en función del tiempo:

- Línea fina: `|a|` instantánea.
- Línea más suave: RMS móvil calculado en ventanas de aproximadamente un segundo.

### Cómo leer los ejes

- Eje horizontal: tiempo desde el inicio del recorrido, en segundos.
- Eje vertical: aceleración, en m/s².

### Cómo interpretarlo

Los picos de la línea fina corresponden a golpes o cambios bruscos. La línea de RMS móvil permite localizar tramos que permanecen vibratorios durante más tiempo.

Un pico aislado puede deberse a un bache, un golpe o un error puntual. Un tramo elevado en el RMS móvil representa una vibración más persistente y suele ser más interesante para comparar transportes.

## 4. Vibración temporal normalizada

### Qué muestra

Todos los recorridos se reescalan desde el 0 % hasta el 100 % de su duración. Así se pueden comparar recorridos que duran tiempos diferentes.

### Cómo leer los ejes

- Eje horizontal: porcentaje del recorrido.
- Eje vertical: magnitud de aceleración `|a|`, en m/s².
- Cada línea: un recorrido.

### Cómo interpretarlo

Esta figura permite observar en qué parte relativa del trayecto aparecen los valores altos.

Si varias líneas de un mismo transporte suben en la misma zona, podría existir un tramo común problemático. Si las líneas son muy diferentes, las vibraciones dependen más de las condiciones particulares de cada recorrido.

La normalización facilita la comparación visual, pero no significa que los recorridos se hayan realizado por la misma ruta.

## 5. Velocidad media frente a RMS

### Qué muestra

Cada punto representa un recorrido completo. Se compara la velocidad media registrada con el RMS de ese recorrido.

### Cómo leer los ejes

- Eje horizontal: velocidad media del recorrido.
- Eje vertical: RMS, en m/s².
- Color: transporte.

### Cómo interpretarlo

Una tendencia ascendente indicaría que los recorridos más rápidos tienden a presentar más vibración. Sin embargo, una correlación no demuestra causalidad.

La velocidad puede estar relacionada con otros factores: tipo de vía, firme, tráfico, frenadas o estilo de conducción.

En la salida guardada del notebook original, la correlación entre velocidad media y RMS es aproximadamente **−0,614**. Es una correlación calculada entre recorridos, con pocos datos y transportes mezclados; no demuestra que al aumentar la velocidad disminuya la vibración ni permite separar la velocidad del tipo de ruta o transporte.

## 6. Velocidad frente a vibración muestra a muestra

### Qué muestra

En esta figura cada punto es una muestra individual del sensor, no un recorrido completo. Se representan solamente los archivos que tienen velocidad registrada.

### Cómo leer los ejes

- Eje horizontal: velocidad registrada.
- Eje vertical: `|a|`, en m/s².
- Color: transporte.

### Cómo interpretarlo

Permite estudiar si, dentro de los recorridos, la vibración aumenta cuando aumenta la velocidad.

Es normal que haya muchos puntos y bastante dispersión. Una nube vertical indica que se alcanzan distintos niveles de vibración a velocidades parecidas. Los puntos muy altos representan picos de aceleración.

No se deben tratar todas las muestras como recorridos independientes. Las muestras del mismo trayecto están relacionadas entre sí; por eso la comparación principal se hace con métricas calculadas por recorrido.

## 7. Mapas interactivos de Folium

### Qué muestra

Los mapas representan el recorrido GPS del coche o la moto. Cada punto muestra la posición del móvil y contiene información del instante registrado.

El mapa dispone de dos capas seleccionables:

- Vibración `|a|`.
- Velocidad.

### Cómo leerlo

En la capa de vibración:

- Colores más intensos: mayor aceleración.
- Colores claros: menor aceleración.

En la capa de velocidad:

- Colores más intensos: mayor velocidad.
- Colores claros: menor velocidad.

Al pasar el cursor o pulsar un punto se muestran transporte, vibración, velocidad y tiempo.

### Cómo interpretarlo

El mapa permite localizar geográficamente los tramos más vibratorios y comprobar si coinciden con tramos de mayor velocidad.

Si aparece mucha vibración con poca velocidad, podría deberse a un bache, una superficie irregular o una maniobra brusca. Si vibración y velocidad aumentan juntas, la velocidad podría estar contribuyendo al resultado.

Solo se pueden dibujar los recorridos cuyos archivos contienen coordenadas válidas. Hay mapas para archivos de autobús, coche y algunos recorridos de tren y moto; no todos los archivos tienen GPS utilizable.

## 8. Tabla de métricas por transporte

Aunque no sea una gráfica, la tabla de resumen es necesaria para interpretar correctamente las figuras. Incluye RMS, P95, desviación típica, duración, frecuencia de muestreo y muestras por minuto por encima de un umbral de aceleración (la salida original lo denomina `pics_per_min`, pero no cuenta impactos individuales).

Los valores de aceleración total sin filtrar en la salida original son:

| Transporte | Recorridos | RMS medio | P95 medio |
|---|---:|---:|---:|
| Autobús | 2 | 1,151 m/s² | 2,010 m/s² |
| Coche | 7 | 1,082 m/s² | 2,089 m/s² |
| Tren | 6 | 1,147 m/s² | 2,073 m/s² |
| Moto | 3 | 3,016 m/s² | 6,229 m/s² |

## Interpretación global

En el análisis original, coche, autobús y tren tienen medias de RMS total parecidas; la moto aparece más alta. Sin embargo, las grabaciones de moto son muy incompletas, así que esta tabla no basta para concluir que la moto sea más vibratoria.

## Segundo análisis: vibración filtrada por ejes

El notebook unificado ejecuta también `analisis_vibraciones_ejes.py`. Este análisis aplica a `ax`, `ay` y `az` un filtro pasa-altos de **0,5 Hz** seguido de un pasa-bajos de **30 Hz**. Así atenúa cambios muy lentos y excluye frecuencias cercanas al límite de Nyquist de las grabaciones de 100 Hz. Es un filtro exploratorio, no una ponderación normalizada de comodidad humana.

Las grabaciones se dividen en tramos cuando hay huecos mayores que el máximo entre 0,05 s y cinco intervalos de muestreo típicos. Solo se filtran segmentos de al menos 5 s; se descarta el primer segundo de cada segmento para reducir el transitorio del filtro. El resumen principal por transporte usa recorridos con cobertura de al menos 80 % y 30 s o más de señal analizada. Los parciales se conservan en el resultado por recorrido, pero no se mezclan en ese resumen.

### Orientación del teléfono

`ax`, `ay` y `az` son los ejes del teléfono. Su correspondencia con los ejes del vehículo depende de cómo se colocó el móvil y de si la aplicación remapeó los sensores. Para la colocación descrita en el coche —pantalla hacia arriba y borde superior hacia el conductor— se puede interpretar aproximadamente `az` como vertical, `ay` como longitudinal y `ax` como lateral, siempre que los ejes grabados coincidan con los del dispositivo. No se debe trasladar esa interpretación al autobús, tren o moto sin confirmar que la posición fue la misma.

`rms_3d` combina los tres ejes filtrados y no depende de la orientación del móvil. Sirve para comparar la intensidad tridimensional registrada, pero no dice en qué dirección ocurrió.

### Resultados filtrados actuales

Mediana del RMS filtrado entre recorridos con cobertura alta:

| Transporte | Recorridos de cobertura alta | RMS `ax` | RMS `ay` | RMS `az` | RMS 3D |
|---|---:|---:|---:|---:|---:|
| Autobús | 2 | 0,288 | 0,244 | 0,821 | 0,904 |
| Coche | 6 | 0,273 | 0,294 | 0,394 | 0,568 |
| Tren | 2 | 0,131 | 0,172 | 0,252 | 0,332 |
| Moto | 0 | — | — | — | — |

Un archivo de moto contiene unos 254 s de tramos medibles de un registro de 1.424 s (cobertura aproximada del 18 %); su RMS 3D filtrado es 1,941 m/s², pero solo describe esos fragmentos. Los otros dos archivos de moto no tienen segmentos continuos de 5 s. Por eso la moto no aparece en el resumen de recorridos completos comparables.

Con los recorridos de cobertura alta disponibles, el RMS 3D filtrado es mayor en autobús, seguido de coche y tren. El número de trayectos sigue siendo pequeño y pueden diferir el teléfono, su soporte, la orientación, la velocidad y la ruta. La comparación es descriptiva y se refiere a estas grabaciones.

### Archivos resultantes del análisis filtrado

- `resultados_finales/vibraciones_filtradas_por_recorrido.csv`: métricas por archivo, cobertura, huecos y clasificación como alta o parcial.
- `resultados_finales/vibraciones_filtradas_por_transporte.csv`: medianas por transporte usando solo recorridos de cobertura alta.
- `resultados_finales/vibraciones_archivos_no_incluidos.csv`: archivos sin segmentos utilizables o sin columnas de aceleración lineal compatibles.

La columna `pics_per_min` del análisis original cuenta muestras por encima de un umbral; no equivale al número de impactos individuales. En el análisis filtrado no se usa como recuento de baches.

## Conclusión global

> En las grabaciones con cobertura alta, el análisis filtrado de 0,5–30 Hz muestra mayor RMS 3D en autobús que en coche y tren. No hay un recorrido de moto con cobertura suficiente para incluirlo en esa comparación. El análisis original sin filtrar muestra una moto más alta, pero sus archivos son incompletos y esa métrica también incluye aceleraciones de maniobra. Los resultados describen las mediciones disponibles y no permiten afirmar que un tipo de transporte sea siempre más vibratorio.

La comparación por eje solo debe llamarse vertical, lateral o longitudinal cuando la orientación del móvil esté documentada y sea comparable. Cuando no lo esté, se presentan los ejes del teléfono y el RMS 3D.
