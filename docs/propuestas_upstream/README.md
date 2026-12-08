# Propuestas a IngeCAD e IngeTrazo

Parches **propuestos**, no aplicados. Se discuten con su desarrollador mediante incidencias;
el plugin se adapta a lo que él decida. El registro completo de errores, inconsistencias y
carencias de ambos programas, con o sin parche, está en [`../REGISTRO_UPSTREAM.md`](../REGISTRO_UPSTREAM.md).

**No se envían más consultas hasta que respondan #1221 y #1222.**

| Proyecto | Incidencia | Tema | Parche | Estado |
|---|---|---|---|---|
| IngeTrazo | [#1850](https://github.com/ingelibre/ingetrazo/issues/1850) | T-22: `Pset_StairCommon` estándar (contrahuellas, huellas, medidas) desde `tag["psets"]`, fuera de la tabla de entrega turca | `ingetrazo/0008-…`, `T22_IngeTrazo.zip` | Abierta, 8-12-2026 |
| IngeCAD | [#175](https://github.com/ingelibre/ingecad/issues/175) | C-19: errores de la herramienta de un complemento en `on_point`, `on_option` y `preview_segments` (rompía el pintado) | `ingecad/0002-…`, `C19_IngeCAD.zip` | Abierta, 8-12-2026 |
| IngeTrazo | — (pendiente) | Capas de muro con marco por eje; capas opcionales en losas y cubiertas | `ingetrazo/0005-ifc-layered-wall-material-frames.patch` | R48B, contra 0.6.4.1; probado, sin presentar |
| IngeTrazo | [#1221](https://github.com/ingelibre/ingetrazo/issues/1221) | Volumen BIM impreciso lejos del origen (`core.bim.face_set_volume`, float32) | `ingetrazo/` (parte `core/bim.py`) | Abierta, 5-11-2026 |
| IngeTrazo | [#1222](https://github.com/ingelibre/ingetrazo/issues/1222) | El exportador IFC usa las claves extra de `group.ifc` (guid, planta, Psets, material, tipo, cantidades, huecos) | `ingetrazo/` (parte `formats/ifc.py`) | Abierta, 5-11-2026 |
| IngeCAD | — (pendiente) | Reactores de plugin tras comandos genéricos (COPY/MOVE/MIRROR) en el mismo paso de deshacer | `ingecad/` | Sin presentar: se esperará a la respuesta de las de IngeTrazo |
| IngeTrazo | — (pendiente) | `IfcSpace` se escribe dentro de `IfcRelContainedInSpatialStructure` y no se agrega a la planta: 2 errores de reglas IFC4 en IfcOpenShell; faltan `IfcRelSpaceBoundary` | `ingetrazo/0002-…` (3 líneas efectivas: agregar con `IfcRelAggregates`) | Comprobado el 6-11-2026: con el parche, 0 errores; se presentará tras la respuesta a #1221/#1222 |
| IngeTrazo | — (pendiente) | Puertas y ventanas sin `IfcRelFillsElement`: el IFC no dice qué hueco rellena cada una. Clave `group.ifc['fills']` con el GlobalId del hueco | `ingetrazo/0003-…` (11 líneas) | Comprobado el 6-11-2026 con 2 puertas, 1 ventana y 1 vano: 0 errores (IfcOpenShell, reglas EXPRESS); sin presentar |
| IngeTrazo | — (pendiente) | Atributos enumerados siempre `$`: un falso techo no puede ser `IfcCovering .CEILING.` ni una puerta decir cómo abre. Clave `group.ifc['enums']` (PredefinedType, OperationType, PartitioningType) | `ingetrazo/0004-…` | Comprobado el 6-11-2026: falso techo `.CEILING.`, puertas abatible y corredera, ventanas de 1 y 2 hojas; 0 errores; pruebas IFC/BIM de IngeTrazo correctas; sin presentar |
