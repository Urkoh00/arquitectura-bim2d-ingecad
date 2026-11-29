# Encargo a Codex — R48: cadena de exportación contra IngeTrazo 0.6.4.1 (caveat consciente de versión + capas de material del muro)

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.46-dev** (tras integrar R47; identidad
`Urkoh00`). Dirección: Claude. Ejecuta: Codex, con tests. **No publicar.**

## 0. Por qué (verificado sobre el código de 0.6.4.1)
IngeTrazo **0.6.4.1** cambia nuestra cadena IFC (ver `VERIFICACION_IngeTrazo_0.6.4.1_IFC_y_plugin`):
- **Mide por eje/lado/losa** (`core/bim.py::class_quantities` con `core/bim_shape`): la barra
  inclinada ya **no** sale por su caja; lo que no da medida fiable sale `None` y se omite.
- **Una `IfcBuildingStorey` por nombre de planta** (`formats/ifc.py::_write_storeys`, leyendo
  `tag["storey"]`). Nuestro importador **ya** rellena `tag["storey"]={name,elevation,id,guid}`
  desde el `level` de cada elemento (`ingetrazo_ext/arquitectura_bim.py`, ~línea 645), así que
  el **multi-planta ya funciona de extremo a extremo**.
- **Asocia material y escribe Psets arbitrarios** (`IfcMaterialLayerSetUsage` +
  `IfcRelAssociatesMaterial`, `IfcPropertySet`), para **cualquier** clase (ya no solo
  `IfcCovering`); `core/turkiye_delivery.layer_issues` valida las capas de forma general.

Dos cosas del plugin quedan desactualizadas frente a 0.6.4.1. **Validar contra un IngeTrazo
0.6.4.1 real** antes de dar por bueno cada cambio (lección de la 0.6.3.3: verificar, no suponer).

## 1. Tarea A — *Caveat* de EXPORTARBIM consciente de la versión
`arquitectura/bim_export.py` afirma hoy, contra 0.6.3.3, que IngeTrazo «escribe una sola
planta», «mide la barra inclinada desde su caja» y «la red de pluviales pierde
tipo/material/Pset». **Las tres son falsas con 0.6.4.1.**
- **Detecta la versión** de IngeTrazo en la exportación (de `INGETRAZO_SRC/core/version.py`
  `__version__`, o del propio puente; sin depender de que exista). Compárala de forma robusta.
- **IngeTrazo < 0.6.4.1:** mensaje actual.
- **IngeTrazo ≥ 0.6.4.1:** el IFC mide por eje/lado/losa, escribe **una planta por cada
  planta** del proyecto y asocia **material y Psets**; **quedan pendientes** los **huecos**
  (las puertas/ventanas no recortan `IfcOpeningElement` en el muro, salvo que se integre la
  propuesta upstream `0003-ifc-IfcRelFillsElement`) y las **fronteras de espacio**. La
  medición del plugin y la del IFC de 0.6.4.1 deben coincidir (verificable con `get_takeoff`).
- Si la versión **no se puede determinar**, mensaje neutro que lo diga (no supongas una).
- **Test** por cada rama (versión simulada): el texto correcto para <0.6.4.1, ≥0.6.4.1 y
  desconocida; sin tocar la lógica de exportación.

## 2. Tarea B — Enviar las capas de material del muro (ahora admitidas)
El escritor de 0.6.4.1 emite `IfcMaterialLayerSetUsage` para cualquier clase con `data["layer"]`.
El comentario de `ingetrazo_ext/arquitectura_bim.py` (~líneas 369-371) que **suprime las capas
de muro** «hasta que el escritor las acepte» queda **obsoleto**. Hay un **desajuste de forma**:
nuestro importador produce `material_layers` (lista) y `layer_offset` (número), mientras 0.6.4.1
lee `layer={axis,sense,offset,thickness}` + `layers=[{material,thickness}]`.
- En `_entrega_ifc`/`_etiqueta_material_muro`, para `IfcWall` y **con IngeTrazo ≥ 0.6.4.1**,
  **mapear** `material_layers`+`layer_offset` → `layer`/`layers`:
  - `layer.axis` = `AXIS2` (eje del muro), `layer.sense` = `POSITIVE`/`NEGATIVE` coherente con
    la referencia (`eje`/`izquierda`/`derecha`; `_etiqueta_material_muro` ya calcula el
    desplazamiento), `layer.offset` = ese desplazamiento, `layer.thickness` = espesor total.
  - `layers` = una entrada `{material, thickness}` por capa, de exterior a interior, con los
    mismos materiales y espesores de `material_layers`.
  - Respeta `core.turkiye_delivery.layer_issues` (que valida la forma) para no hacer fallar la
    exportación; si la versión es < 0.6.4.1, **no** envíes capas (comportamiento actual).
- **Guarda de versión** (feature-detect: existe `layer_issues`/`IfcMaterialLayerSetUsage`, o
  versión ≥ 0.6.4.1), para no romper IngeTrazo anteriores.
- **Test**: un muro multicapa con IngeTrazo ≥ 0.6.4.1 produce `layer`/`layers` bien formados
  (validados por `layer_issues`); con versión anterior, no se envían capas.

## 3. Reglas permanentes
- Identidad de TODOS los commits: `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`.
- Nunca `round()` para identidad; sin nombres comerciales; sin terceros; español.
- **Cada cambio con su test que falla primero.** Entregar para revisión de Claude (ZIP +
  `SHA256SUMS` + parches `git am` + informe). **No publicar.** **Batería completa verde.**

## 4. Nota sobre las propuestas upstream (ya en `docs/propuestas_upstream/`)
R47 trajo parches para IngeTrazo (`IfcRelFillsElement` de huecos = el I-4; `IfcSpace`→planta;
volumen doble precisión; atributos enumerados) e IngeCAD (reactores). **No** son parte de este
encargo: son propuestas para sus desarrolladores. Cuando `IfcRelFillsElement` se integre
upstream, el *caveat* de la Tarea A deberá dejar de listar los huecos como pendientes.
