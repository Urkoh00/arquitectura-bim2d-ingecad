> Documento histórico de R48. La CI y el ensayo actuales se actualizan a
> IngeTrazo 0.6.4.2 en [R50](r50/INFORME_R50.md); las reservas del escritor
> se han vuelto a comprobar. No interpretar la versión de esta reproducción
> histórica como el objetivo actual de pruebas.

# R48 — Cadena contra IngeTrazo 0.6.4.1

Propuesta para revisión de Claude, 29-11-2026. Base: v1.48.46-dev.
**A implementada. B preparada, con un bloqueo comprobado en el escritor publicado.**

## Fuente ensayada

Se ha usado la etiqueta oficial `v0.6.4.1` de `ingelibre/ingetrazo`, commit
`1d9ddb6e`, sin cambios en sus fuentes. No se ensayan versiones anteriores
reales: las ramas de versión del encargo se prueban con valores simulados.

Las notas oficiales reconocen a `@Urkoh00` por la contribución #1585 de
plantas IFC. La prueba de R48 comprueba esa estructura espacial, además
de las cantidades, contra el escritor y el lector IGZ reales.

## A — Aviso de EXPORTARBIM

`version_ingetrazo.py` lee el literal `__version__` de
`INGETRAZO_SRC/core/version.py`, si está disponible. Usa AST, no ejecuta el
archivo ni importa el `core.version` del proceso de IngeCAD, que pertenece
al editor 2D. No busca instalaciones ni exige disponer de esas fuentes.

La comparación usa componentes numéricos, admite tres y cuatro componentes,
prefijo `v`, información de construcción y candidatas/dev. Una candidata
0.6.4.1-rc no se considera la publicación final; 0.6.10 es posterior a
0.6.4.1. Una expresión dinámica, archivo ausente o valor ambiguo produce
versión desconocida. No se presupone una versión.

El aviso tiene tres ramas:

- Anterior a 0.6.4.1: conserva el aviso histórico solicitado por R48.
- Desde 0.6.4.1: explica la medición por eje/lado/losa y las plantas por nombre;
  pide contrastar cantidades e identifica las limitaciones comprobadas.
- Desconocida: mensaje neutro, sin atribuir defectos ni capacidades concretos.

Se usa el mismo aviso al terminar la exportación existente. No se modifica
el contrato, la selección de destino ni las variantes sin ventana.

## B — Qué admite realmente la publicación

La premisa del encargo no se cumple completamente en la etiqueta publicada:

```text
IngeTrazo: 0.6.4.1
layer_issues(candidato): []
object_issues(muro, required=False):
  Material layers are only implemented for IfcCovering
```

`formats/ifc.py::save_ifc` llama a `object_issues` antes de escribir el
archivo, también sin un perfil de entrega especial. Por tanto, incluir
`delivery.layer` para un muro hace fallar la exportación completa. Que
`layer_issues` exista y apruebe los datos **no demuestra que IfcWall esté
admitido**. La misma restricción se confirmó en el main consultado.

El código prepara `layer={axis,sense,offset,thickness}` y una copia de
`layers=[{material,thickness}]` a partir de los datos existentes. Conserva
el desplazamiento de la referencia; cuando el tipo declara exterior–interior,
usa el exterior resuelto para establecer el sentido y la cara de arranque.
Una cara exterior indeterminada queda pendiente. No se inventan materiales
ni espesores, ni se invierte la lista para ocultar un problema de referencia.

Los tipos anteriores sin orden explícito conservan la secuencia del contrato
y su desplazamiento previo; no se afirma que dicha secuencia sea exterior–interior.

Los datos preparados quedan en la etiqueta del IGZ, junto a los originales
`material_layers` y `layer_offset`. Antes de incorporarlos a `delivery`,
la guarda comprueba tanto `layer_issues` como `object_issues` en los dos
esquemas admitidos. Si se rechazan, los conserva y añade `layer_warning`.
En 0.6.4.1 no se envía el bloque de capas del muro al IFC; la exportación
operativa mantiene la asociación de material que ya admitía el escritor.

La rama positiva se prueba con un validador simulado, identificado como tal.
**No equivale a haber exportado un IfcWall multicapa con 0.6.4.1.**

## Referencial y alcance de futuras correcciones

El descriptor AXIS2 se refiere al marco local del muro: su normal transversal,
no una dirección global arbitraria. El escritor actual coloca los BRep en
coordenadas globales con una colocación común; no crea un marco de material
orientado por el eje de cada muro. Una futura habilitación de clases debe
revisar también ese referencial, especialmente en muros girados o trasladados.
Quitar el rechazo del validador por sí solo no demuestra coherencia geométrica.
Las pruebas de mapeo girado de R48 comprueban el descriptor preparado, no una
orientación de capas IFC que el escritor publicado no permite generar.

No se modifican los anfitriones, no se parchean sus reglas en ejecución y
no se fuerza a un muro a pasar por otra clase IFC para sortear la restricción.

## Otras precisiones sobre el encargo

- Los Psets se filtran por clase y campo. `property_values` sigue rechazando
  los no incluidos en sus reglas: no es soporte arbitrario de cualquier Pset.
- `IfcPipeSegment` y `IfcPipeFitting` no figuran en `core.bim.IFC_CLASSES` de
  esta publicación. Las clases no admitidas se exportan como proxy; por ello
  no se declara resuelta toda la semántica IFC de la red de pluviales.
- La medición comprobada se refiere a las cantidades comparables de los casos
  entregados. No certifica todas las geometrías y todos los campos posibles.
- Las relaciones de huecos y las fronteras de espacio siguen pendientes.
  Las propuestas upstream existentes no se aplican ni se publican aquí.

## Repetición

Con las dependencias de pruebas y las fuentes de IngeCAD 0.8.0 e IngeTrazo
0.6.4.1:

```bash
export INGECAD_SRC=/ruta/ingecad
export INGETRAZO_SRC=/ruta/ingetrazo
ARQ_PERFIL=termico QT_QPA_PLATFORM=offscreen python -m pytest -q
```

`tests/test_r48_cadena_real.py` crea un modelo sintético con muros multicapa,
losa, cubierta y barras inclinadas en dos plantas. Después ejecuta
`scripts/verificar_cadena_r48.py` en un proceso separado con el modelador real.
Compara IFC/get_takeoff y las cantidades comunes del plugin; valida EXPRESS,
comprueba plantas y elevaciones, y demuestra el rechazo real al forzar capas.

El proceso escribe contrato, IGZ, IFC y un JSON de verificación. No usa planos
del propietario. La CI se fija a `v0.6.4.1`; IngeCAD permanece en `v0.8.0`.
