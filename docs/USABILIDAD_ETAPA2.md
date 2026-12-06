# Usabilidad, etapa 2 — selección y edición

Versión de entrega: **1.48.84-dev**, 06-12-2026. Base: v1.48.83-dev,
`e39d7104a8d68e8045875c45cfb8695bcd1040ca`.

## Comportamiento

La sección Arquitectura de la paleta nativa acompaña a muros, puertas, ventanas
y muebles. La selección visible se resuelve a propietarios BIM, incluso cuando
un grupo contiene varias líneas del mismo muro. No se mantiene otro modelo.
El tipo y la planta de muro usan el catálogo del dibujo. El ancho de puerta es
el de su hoja principal; se conservan cerco y segunda hoja. Mano y apertura
siguen el eje dirigido del muro. El mueble conserva su altura sobre la planta.

Doble clic abre la ficha de edición. La del mueble usa los mismos campos y
validador de catálogo sin poblar la galería. Crear similar se ofrece de forma
independiente en menú, barra y `CREARSIMILARARQ`, sin cuadros de diálogo. Activa
la herramienta original con una definición temporal de un solo uso, sin cambiar
el modelo ni crear historial antes de colocar. Nueva colocación, nueva identidad.

## Validación y conservación

Se comparten `cambio_propiedades`, `normalizar_muro`, `opening_change`,
`validate_openings` y `muebles_catalogo.validar`. Antes de ejecutar una selección
se comprueba el conjunto final de carpinterías: dos cambios individualmente
válidos podían solaparse al aplicarse juntos. Una selección rechazada conserva
su huella y su historial. Un valor igual no añade Deshacer.

El editor de muebles conserva el mismo INSERT, manejador e identidad BIM.
Reutiliza el dibujo y la clave de bloque de creación, respeta las referencias
compartidas y reconcilia escalas, giros y simetrías CAD sin aplicarlos dos veces.
Cambiar dimensiones, giro, planta o montaje actualiza geometría y contrato por
el mismo camino. Deshacer restaura incluso la ausencia de atributos DXF y el
marco original. Fallos durante la creación del recurso restituyen el estado.
Las superficies de recintos continúan midiéndose por sus caras interiores.

## Comprobaciones reproducibles

- `test_usabilidad2_muebles.py`: 16 casos de edición, validación, referencias,
  escala, simetría, recursos, contrato y persistencia.
- `test_usabilidad2_paleta.py`: 19 casos de planta, tipo, ancho real de hoja,
  mano, apertura, antepecho, selección conjunta, bloqueo y valor sin cambios.
- `test_usabilidad2_doble_clic.py`: 15 casos de edición, creación explícita,
  plantilla, limpieza de activación fallida, ficha y variante textual.
- Los 50 casos se ejecutan sin modificar el código sobre la base y fallan;
  pasan tras las correcciones. El informe externo incluye XML y totales de
  toda la batería, comparación de omisiones y reaplicación de los parches.
- `tests/ventana_usabilidad2.py`: IngeCAD real con xcb y OpenGL; controles
  nativos de paleta, doble clic mediante ratón, cancelar/aceptar la ficha,
  crear otro mueble, un Deshacer/Rehacer, identidades y reapertura DXF con
  comparación del contrato. Incluye cinco capturas del plano y la paleta.
- IngeCAD 0.8.0 e IngeTrazo 0.6.4.2 permanecen sin cambios. Se comprueba la
  carga del paquete y la igualdad de las copias compartidas de la extensión.

## Límites deliberados

La longitud y el centro de muros curvos o de varios muros son de lectura.
Los datos de altura derivada y espesor de tipos con capas no cambian de modo
implícitamente. Las ayudas 2D no ofrecen altura física. La selección conjunta
de puerta y ventana usa solo las propiedades generales del anfitrión.
Crear similar admite muro recto/curvo, defensa, pilar, puerta, ventana y mueble;
armarios, forjados, cubiertas, recintos y vistas conservan sus órdenes propias.
El doble clic sí conserva sus fichas específicas. No se añaden vistas
asociativas, nuevas perspectivas ni imágenes fotorrealistas en esta etapa.
