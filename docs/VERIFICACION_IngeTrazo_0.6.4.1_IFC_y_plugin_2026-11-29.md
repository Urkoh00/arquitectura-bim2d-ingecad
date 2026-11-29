# Verificación — IngeTrazo 0.6.4.1: mejoras IFC y qué cambian para el plugin

> **Contraste posterior de Codex sobre la etiqueta publicada `v0.6.4.1`**:
> el escritor sigue rechazando capas de `IfcWall` en `object_issues`, aunque
> `layer_issues` acepte su forma. Tampoco admite cualquier Pset ni todas las
> clases de pluviales. Las afirmaciones generales de I-3 y del apartado 2.3
> quedan matizadas por el caso real de [R48](R48_CADENA_INGETRAZO_0641.md).
> Se conserva debajo el estudio recibido como antecedente.

Fecha: 2026-11-29. Verificado **sobre el código fuente** de 0.6.4.1 (`ingetrazo-main`,
`__version__ = "0.6.4.1"`), no solo sobre las notas de versión.

## 1. Estado de los cinco defectos que documenté (vs. 0.6.3.3)

| Nº | Defecto (0.6.3.3) | 0.6.4.1 | Dónde |
|----|-------------------|---------|-------|
| **I-1** | Barra inclinada medida por su caja (lima de 4,5 m → ~3,10 m); muros y losas por bbox | **RESUELTO** | `core/bim.py::class_quantities` mide por `core/bim_shape.axis_length` (vigas, barras, pilotes, miembros, barandillas), `wall_side` (muro por un lado) y `slab_side` (losa entera); cantidades como `Qto_*`. Una forma sin medida fiable da `None` y se omite de CSV/IFC/takeoff («none is better than a wrong one»). |
| **I-2** | Una sola `IfcBuildingStorey` (todo en una planta) | **RESUELTO** | `formats/ifc.py::_write_storeys`: una `IFCBUILDINGSTOREY` por nombre de planta de la etiqueta `storey`, con `IfcRelContainedInSpatialStructure` (elementos) e `IfcRelAggregates` (espacios y plantas→edificio). Es la contribución **#1585 del propio Urko**. |
| **I-3** | Pluviales/elementos pierden tipo/material/Pset | **RESUELTO en el escritor** | `_properties` escribe **Psets arbitrarios** (`IfcPropertySet` + `IfcPropertySingleValue`/enumerado/lista + `IfcRelDefinesByProperties`); asocia **material** (`IfcMaterial`/`IfcMaterialLayerSetUsage` + `IfcRelAssociatesMaterial`); y `Status` en `Pset_<Clase>Common`. Queda supeditado a que la clase esté soportada y a que el plugin envíe los datos. |
| **I-4** | Sin `IfcOpeningElement` + `RelVoids`/`RelFills` (las puertas/ventanas no abren hueco en el muro IFC) | **PENDIENTE** | `IFCOPENINGELEMENT` está declarado en la lista de tipos pero **no se emite** en ningún sitio; no hay `RELVOIDS`/`RELFILLS`. |
| **I-5** | Sin `IfcRelSpaceBoundary` (2.º nivel) | **PENDIENTE** | No se escribe ninguna frontera de espacio. |

**Resumen:** se resuelven **I-1, I-2 e I-3** (los tres que más dañaban la medición y la
estructura espacial). Quedan **I-4 (huecos)** e **I-5 (fronteras de espacio)** como futuras
aportaciones a IngeTrazo.

Otras mejoras relevantes para nosotros: motor de topología en Rust (idéntico al de Python,
mucho más rápido en modelos grandes), `get_takeoff`/`inge-takeoff` (JSON con los mismos
GlobalId y cantidades que el IFC — útil para **validar** nuestra medición), panel BIM con
clases IFC traducidas, y mejoras de importación `.skp`.

## 2. Qué cambia para el plugin

### 2.1 Lo que ya funciona de extremo a extremo (sin tocar el plugin)
El contrato de etiqueta que lee 0.6.4.1 (`formats/ifc.py::_storey_of`, `metadata`) es, por
objeto, un `ifc` con `class`, `storey{name,elevation,id}`, `status`, `material` y
propiedades. **Nuestro importador `ingetrazo_ext/arquitectura_bim.py` ya rellena
`tag["storey"]={name,elevation,id,guid}`** desde el `level`/`level_id` de cada elemento
(líneas 644-647) y ya envía `material` (nombre) y los Psets admitidos por clase. Por tanto:

- **Multi-planta (I-2): funciona ya.** Al exportar a un IngeTrazo 0.6.4.1, cada planta del
  plugin se convierte en su `IfcBuildingStorey`. No hace falta cambiar el plugin.
- **Medición defendible por IFC (I-1): disponible.** Con 0.6.4.1 la medición de muros,
  pilares, vigas, losas y cubierta en el IFC pasa a ser por eje/lado/losa entera, con
  `metrado` y `Qto_*`. Deja de ser cierto que «la medición defendible es solo la de los CSV
  del plugin»: ahora también lo es la del IFC de 0.6.4.1 (contrastable con `get_takeoff`).

### 2.2 Acción concreta 1 — Actualizar el *caveat* de EXPORTARBIM (obsoleto)
El mensaje actual de `arquitectura/bim_export.py` afirma, contra 0.6.3.3, que IngeTrazo
«escribe una sola planta», «mide la barra inclinada desde su caja» y «la red de pluviales
pierde tipo/material/Pset». **Las tres afirmaciones son falsas con 0.6.4.1.** Propuesta:
hacer el *caveat* **consciente de la versión** de IngeTrazo (detectarla al exportar):
- IngeTrazo < 0.6.4.1: mensaje actual.
- IngeTrazo ≥ 0.6.4.1: el IFC mide por eje/lado/losa, escribe una planta por cada planta del
  proyecto y asocia material y Psets; **quedan pendientes** los huecos (las puertas/ventanas
  no recortan `IfcOpeningElement` en el muro) y las fronteras de espacio. La medición del
  plugin y la del IFC de 0.6.4.1 deben coincidir (verificable con `get_takeoff`).

### 2.3 Acción concreta 2 — Enviar las capas de material del muro (ahora admitidas)
El escritor de 0.6.4.1 emite `IfcMaterialLayerSetUsage` para **cualquier** clase con
`data["layer"]` (ya no solo `IfcCovering`); `core/turkiye_delivery.layer_issues` valida las
capas de forma general. El comentario de nuestro importador (`arquitectura_bim.py`, líneas
369-371) que **suprime las capas de muro** «hasta que el escritor las acepte» queda obsoleto.

Pero hay un **desajuste de forma**: nuestro importador produce `material_layers` (lista) y
`layer_offset` (número), mientras 0.6.4.1 lee `layer={axis,sense,offset,thickness}` +
`layers=[{material,thickness}]`. Acción: en `_entrega_ifc`/`_etiqueta_material_muro`, para
`IfcWall` y con IngeTrazo ≥ 0.6.4.1, **mapear** `material_layers`+`layer_offset` a
`layer`/`layers`, con `axis`/`sense` coherentes con la referencia del muro (el
`_etiqueta_material_muro` ya calcula el desplazamiento). Con guarda de versión para no
romper IngeTrazo anteriores. Resultado: muros con **construcción por capas** real en el IFC.

### 2.4 Lo que sigue siendo aportación a IngeTrazo (no del plugin)
- **I-4 huecos**: que el escritor emita `IfcOpeningElement` + `IfcRelVoidsElement` (hueco en
  el muro) + `IfcRelFillsElement` (puerta/ventana que lo rellena). El plugin ya exporta
  `openings_ids`/`fills`/`host`; falta que el escritor los materialice.
- **I-5 fronteras de espacio**: `IfcRelSpaceBoundary` (2.º nivel) entre recintos y muros.

## 3. Recomendación
1. Actualizar el *caveat* de EXPORTARBIM consciente de versión (2.2) — cambio pequeño, con
   test. **Verificarlo contra un IngeTrazo 0.6.4.1 real** antes de darlo por bueno (no
   renumerar a ciegas, como la lección de la 0.6.3.3).
2. Mapear las capas de material de muro a `layer`/`layers` con guarda de versión (2.3) —
   mejora de calidad BIM, con test y validación en 0.6.4.1 real.
3. Mantener I-4 e I-5 como aportaciones propuestas a IngeTrazo (actualizar
   `APORTACIONES_IngeTrazo_*` y `HALLAZGO_*`: I-1/I-2/I-3 resueltos; I-4/I-5 abiertos).
