# Auditoría v1.48.78 — fase 2: comandos y ventanas nuevas

Entrega v1.48.81-dev, 5-12-2026. Base v1.48.80-dev,
`4ddef06bba516e420d874ab16855fce32760e6ff`.

## CSV de superficies de cubierta

`CUBCSV` y `-CUBCSV` mantienen la cubierta designada y las respuestas cuando la
ruta no termina en `.csv` o se produce un error de escritura. El aceptador eleva
`ErrorValidacionCampo` con la clave `path`; `PreguntasTexto` vuelve a ese campo.
No se abre un selector de archivos. La escritura sigue usando `abrir_atomico`,
por lo que se conserva un archivo previo ante un fallo durante la exportación.

Una fuente incoherente no se trata como una ruta mal escrita: se registra su
diagnóstico y termina la orden. La lectura CAD se protege con `ERRORES_DATOS`.
No se amplía esa tupla global para capturar errores de cualquier naturaleza.

## Punto del cuadro de pluviales

El punto se comprueba antes de modificar la propuesta. Cada intento usa una
copia; el rechazo repone los parámetros anteriores de la herramienta.

- Un punto inválido o un `ValueError` corregible vuelve a pedir coordenadas.
- Otros errores de datos y los de E/S se registran y terminan el comando.
- Un `RuntimeError`, incluido el fallo de restauración de la transacción, termina
  con un aviso explícito de revisar el dibujo. No se repite automáticamente ni
  se anuncia que todo se ha restaurado cuando esa garantía ha fallado.

La edición y regeneración siguen pasando por `apply_architectural_change`.
La medición se prepara antes del cambio. Una operación válida constituye un
único Deshacer; no se introduce otra pila de historial.

## Medidas de las nuevas ventanas

La creación lee ancho, altura y antepecho de `parameters_arq.load_defaults` para
el dibujo activo. Se aplica al arrancar `VENTANAARQ`/`-VENTANAARQ`, al elegir
Ventana en CARPINTERIA y al cambiar de familia en la ficha gráfica o textual.
La validación y la geometría continúan en las funciones existentes de carpintería.

La definición geométrica `openings.DEFAULTS` es la fuente de los valores iniciales
sin configuración guardada: **1,20 × 1,20 m y antepecho 0,90 m**. Se mantiene así
el valor efectivo que venía usando la herramienta, eliminando el 1,00 duplicado
de la configuración. No es una cota normativa ni un límite para el proyectista.
Un dibujo con otro valor guardado, incluido 1,00 m, conserva y utiliza ese dato.

La configuración solo inicializa nuevas ventanas. Las medidas explícitas de un
catálogo o modelo prevalecen; abrir una ficha de edición conserva las del elemento.
La ficha usada como muestra sin dibujo toma los valores iniciales geométricos.
No se modifica el cálculo de ancho de puerta por hojas y cerco. LINEASAMURO
conserva sus parámetros de conversión propios, sin aplicarles esta inicialización.

## Pruebas y recorrido nativo

Hay 52 casos nuevos: 48 fallaban sin las correcciones y 4 son controles.

- `test_auditoria78_f2_csv.py`: 16; ruta, reintento, fallo parcial de escritura,
  archivo anterior y fuente rechazada.
- `test_auditoria78_f2_pluviales.py`: 21; coordenadas, errores inducidos, fallo de
  regeneración después de editar, recuperación y fallo explícito del respaldo.
- `test_auditoria78_f2_antepecho.py`: 15; arranque, cambio de tipo, paridad de
  fichas, catálogo, configuración reversible, reapertura y edición existente.

`ventana_auditoria78_f2.py` recorre ambos CSV, el fallo inducido y posterior éxito
del cuadro de pluviales, la ficha gráfica y la creación textual de una ventana
con antepecho 1,37 m. Comprueba Deshacer/Rehacer y reapertura DXF, y guarda capturas.
El perfil del recorrido es Planos 2D; la batería general usa Modelo Térmico.

La restauración nativa puede cambiar el orden de iteración de `modelspace()`.
Se comparan por identidad todas las etiquetas DXF, bloques, capas, grupos,
parámetros y niveles. La evidencia distingue ese cambio de orden de un cambio de
datos. No se debilita la huella conservadora de concurrencia de las vistas previas.

Cada corrección se entrega en su propio commit con su prueba. Se conservan las
capas de recubrimiento de la fase 1, los agarres, la paleta y las áreas por caras
interiores de los recintos. Los anfitriones quedan intactos.

## Alcance pendiente

Esta fase no incluye los diagnósticos de pilares incompletos y memorias
incoherentes, los demás ajustes del manual ni la caché de auxiliares del modelador.
La corrección del reintento CSV se refiere al cuadro de superficies `CUBCSV`;
no se cambia aquí el formulario de exportación CSV hidráulica de pluviales.
La etapa 2 de usabilidad sigue pausada para atender la auditoría.
