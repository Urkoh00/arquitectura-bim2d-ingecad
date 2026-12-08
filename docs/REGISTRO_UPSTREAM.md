# Registro de errores, inconsistencias y carencias de IngeCAD e IngeTrazo

Este registro reúne lo que el desarrollo del plugin Arquitectura ha encontrado en los dos programas
anfitriones. Recoge también las consultas ya enviadas a sus desarrolladores. Se actualiza en cada
versión del plugin. Una prueba automática (`tests/test_registro_upstream.py`) comprueba que todos
los parches de `docs/propuestas_upstream/` figuran aquí.

**Política de envío (1-12-2026):** cualquier PR, incidencia, comentario o publicación
requiere autorización expresa del propietario. T01/T02 están atendidas en el
código de IngeTrazo 0.6.4.2; ese antecedente ya no justifica un bloqueo automático,
pero tampoco autoriza envíos. Lo pendiente se prepara para revisión de Claude.

**Evidencia:**
- **[A]** reproducido con el código oficial, con una prueba o un script;
- **[B]** deducido de la lectura del código, sin reproducir;
- **[U]** sin comprobar.

Todo se ha comprobado en Linux. **Nada se ha comprobado aún en Windows.**

**Versiones examinadas:**
- IngeCAD `main` @ `b625489` (29-10-2026);
- IngeTrazo `main` @ `e61132a` (1-11-2026).

El 6-11-2026 no había commits nuevos en ninguno de los dos.

**Estados:**
- *Enviada*: con incidencia abierta;
- *Preparada*: parche y pruebas listos, sin enviar;
- *Documentada*: descrita, sin parche;
- *Resuelta*: corregida upstream.

---

## IngeTrazo

### T15 — Clases de mobiliario y declaración explícita (1-12-2026)

**[A], Preparada, sin enviar.** IngeTrazo 0.6.4.2, publicado `65e2ed8`:
cuatro clases solicitadas se degradan a proxy. Propuestas separadas
`ingetrazo/0006-ifc-furniture-sanitary-appliance-classes.patch` y
`ingetrazo/0007-ifc-furnishing-explicit-declarations.patch`.
El segundo lee solo la declaración explícita del Pset actual `ARQ_Mobiliario`
si el objeto sigue como proxy; no cambia el modelo o el plugin.
Ejemplo real sintético: cuatro proxies antes, cuatro clases después, cero errores
EXPRESS en IFC4/IFC4.3. Catálogo R52 disponible: 127 físicas, 114 cubiertas y 13
proxies de otras clases, que no se reclasifican. Las seis clases adicionales
quedan como estudio con identificador pendiente, sin enviar ni ampliar T15.
IfcFurnishingElement tiene ocho atributos y no tiene PredefinedType; no se
inventan plantillas Qto para cantidades geométricas. Véanse
[informe, límites y pruebas](propuestas_upstream/ingetrazo/T15/INFORME_T15.md).

### R48B — Capas de muro y orientación del material (29-11-2026)

**[A], Enviada** el 1-12-2026 como incidencia **#1795** (ingelibre/ingetrazo), con el parche `0005` adjunto. IngeTrazo 0.6.4.2, commit oficial `65e2ed8`, rechaza capas en IfcWall salvo en `IfcCovering`.
Propuesta `ingetrazo/0005-ifc-layered-wall-material-frames.patch`: aceptar
capas opcionales en muros, losas y cubiertas, y orientar el marco material
del muro por su eje dirigido. IFC4/IFC4X3 reales, 52 casos de regresión
nuevos. La extensión conserva la detección de capacidad y exige eje recto
válido. Detalles y límites en [R48B](R48B_CAPAS_IFC_PROPUESTA.md).

| Ref. | Tipo | Asunto | Evidencia | Estado | Parche | Rodeo en el plugin |
|---|---|---|---|---|---|---|
| T-01 | Error | El volumen BIM pierde precisión lejos del origen (`core.bim.face_set_volume` en float32): un pilar de 0,27 m³ da +0,5 % a 300 m y −73 % a 3 km | [A] | **Resuelta en el código 0.6.4.2**: suma en doble precisión respecto a un vértice; se conserva el antecedente [#1221](https://github.com/ingelibre/ingetrazo/issues/1221) | `ingetrazo/0001-…` (parte `core/bim.py`) | Cantidades exactas calculadas en el plugin. **Efecto real el 9-11-2026:** la comprobación de la extensión comparaba ese volumen en float32 y rechazaba la importación de un plano dibujado a 35 m del origen (una puerta: 0,278689 frente a 0,278775 m³). La extensión mide ahora en doble precisión respecto a un vértice del sólido |
| T-02 | Carencia | El exportador IFC no usa las claves extra de `group.ifc` (GUID estable, planta, Psets, material, tipo, cantidades, huecos `IfcOpeningElement` + `IfcRelVoidsElement`) | [A] | **Atendida en 0.6.4.2**: identidad nativa, plantas y API `delivery`; los campos concretos del contrato se contrastan por propuesta (T04/T06/T15), sin suponer soporte de claves arbitrarias. Antecedente [#1222](https://github.com/ingelibre/ingetrazo/issues/1222) | `ingetrazo/0001-…` (parte `formats/ifc.py`) | Ninguno posible: sin el parche, el IFC pierde esa información |
| T-03 | Error | `IfcSpace` se escribe dentro de `IfcRelContainedInSpatialStructure` en vez de agregarse a la planta con `IfcRelAggregates`: 3 errores de reglas IFC4 en IfcOpenShell con 2 recintos | [A] | Preparada | `ingetrazo/0002-…` | Aviso en `EXPORTARBIM` |
| T-04 | Carencia | Las puertas y ventanas no se relacionan con su hueco (`IfcOpeningElement`/`IfcRelVoidsElement`/`IfcRelFillsElement`) | [A] | **Enviada** el 1-12-2026 como incidencia #1782 (ingelibre/ingetrazo), con el parche `0003` adjunto | `ingetrazo/0003-…` | Claves `group.ifc['openings']` y `['fills']` ya exportadas; fleco abierto en la incidencia: marco de coordenadas del hueco |
| T-05 | Carencia | Los atributos enumerados se escriben siempre `$`: un falso techo no puede ser `IfcCovering .CEILING.` ni una puerta indicar `OperationType`, ni una ventana `PartitioningType`. Otra extensión, cad2ingetrazo, ya escribe `group.ifc['predefined']`, `['object_type']` y `['load_bearing']`, que el exportador ignora. **Antes de enviar hay que acordar unos nombres de clave comunes** (`predefined` frente a `enums`) | [A] | Preparada; nombres de clave por acordar | `ingetrazo/0004-…` | Clave `group.ifc['enums']` ya exportada; Pset `ARQ_IngeCAD` |
| T-09 | Defecto | La medición de un `IfcWall` curvo es la superficie de su huella y no la de su paramento: `core/bim.py class_quantities` toma la cara de mayor área como paramento, y un muro curvo son muchas caras pequeñas, de modo que gana la cara superior. Además IngeTrazo sustituye las cantidades que trae el elemento (prueba del 10-11: un muro de 16,62 m × 0,10 sale con `Length` 0,615, `Width` 2,7 y metrado 1,66 m²). Propuesta: medir el paramento como la suma de las caras verticales de un lado (o área lateral = volumen / espesor) y respetar `Qto_*` ya presentes | [A] | Documentada, sin enviar (esperando #1221/#1222) | — | El `.arqbim` lleva las cantidades exactas del plugin |
| T-10 | Defecto | Un objeto IFC hecho de piezas (un grupo etiquetado, p. ej. `IfcWindow`, cuyas piezas son grupos hijos, que es el patrón del ejemplo oficial Windowizer) **no se escribe en el IFC**: `collect_objects` mide sus caras con las de los hijos, pero no las guarda en `obj['faces']`, y `save_ifc` usa `obj.get('faces') or group.mesh.faces`, vacía en el contenedor. Reproducido el 14-11 con IngeTrazo 0.6.1: de dos ventanas (una con su malla, otra con piezas hijas) solo se escribe la primera. Propuesta: guardar en `obj['faces']` las caras de `_tagged_group_faces` | [A] | Documentada, sin enviar (esperando #1221/#1222) | — | Las carpinterías del plugin llevan todas sus piezas en una sola malla con material por cara |
| T-12 | Observación | Con Qt 6.10, `core/group.py::_remap_uvws` lanza `TypeError: QMatrix4x4 object is not callable` al ensayar un contenedor por piezas (R12, Codex). Sin confirmar en la versión de Qt que usa IngeTrazo en Windows | [B] | Documentada, sin confirmar | — | — |
| T-13 | Carencia | El exportador IFC no construye un `IfcStair` que agregue sus `IfcStairFlight` y descansillos (`IfcSlab` LANDING); `IfcStairFlight` no está en `core/bim.py::IFC_CLASSES` (estudio R13, ffc7187). Solapa con #1222 y #984 | [B] | Documentada, sin enviar | — | La escalera del plugin irá como un `IfcStair` con tramos y descansillos como piezas de una sola malla; el contrato `.arqbim` llevará los componentes para cuando IngeTrazo los admita |
| T-15 | Carencia | Clases de mobiliario, sanitarios y equipos; intención explícita de R52 conservada al exportar IFC | [A] 0.6.4.2 oficial: reproducción con clases degradadas a proxy; validación y pruebas de la propuesta aislada | **Preparada**, para revisión de Claude; sin enviar | `ingetrazo/0006-ifc-furniture-sanitary-appliance-classes.patch` y `ingetrazo/0007-ifc-furnishing-explicit-declarations.patch` | Proxy con declaración en `ARQ_Mobiliario`; no cambia el modelo del plugin |
| T-06 | Carencia | No se escriben capas de material (`IfcMaterialLayerSet` / `IfcMaterialLayerSetUsage`): un muro multicapa llega con un único material | [A] | **Enviada** el 1-12-2026 como incidencia #1795 (ingelibre/ingetrazo), con el parche `0005` (marco de material por eje); verificada por Claude (52/52, EXPRESS limpio) | `ingetrazo/0005-…` | Pset `ARQ_Capas` con espesores y materiales; capacidad detectada por la extensión |
| T-07 | Carencia | No se escriben límites de espacio (`IfcRelSpaceBoundary`, 1.º/2.º nivel), útiles para el análisis térmico | [B] | Documentada | — | Recintos coplanarios con muros y falso techo, de los que pueden deducirse |
| T-08 | Carencia | Solo se escriben tipos (`IfcRelDefinesByType`) para muro, pilar, losa, viga y miembro; puertas, ventanas y revestimientos quedan sin tipo (`_TYPE_CLASSES` en `formats/ifc.py`) | [B] | Documentada | — | Nombre del tipo en el Pset |
| T-22 | Carencia | Los psets estándar de IFC4 de la escalera (`Pset_StairCommon`: `NumberOfRiser`, `NumberOfTreads`, `RiserHeight`, `TreadLength`) no caben en la tabla de entrega: `property_values` lanza `ValueError` ante una propiedad que no figure en ella | [A] 0.6.4.2 (`7f8adf5`) con una escalera de `ESCALERAARQ` | **Enviada** el 8-12-2026 como incidencia [#1850](https://github.com/ingelibre/ingetrazo/issues/1850) (ingelibre/ingetrazo), con el parche y los ficheros de prueba | `ingetrazo/0008-…` | Los datos quedan en el IGZ, en el contrato y en `ARQ_Escalera` |

### Otras extensiones de IngeTrazo con las mismas necesidades (estudio del 7-11-2026)

- **cad2ingetrazo 3.x** (GPL-3.0-or-later): marca sus grupos con `group.ifc` (clase, nombre, `predefined`, `object_type`, `load_bearing`). No escribe `IfcSpace`, plantas ni huecos relacionados: le afectan T-02, T-03, T-04 y T-05.
- **ArchXQ IT Lite 0.11** (GPL-3.0-or-later): guarda su modelo en `scene.plugin_data`, la ranura de datos que IngeTrazo reserva a cada extensión dentro del IGZ, y no marca clases IFC. Su IFC sale sin semántica BIM.

Las correcciones propuestas son generales: servirían a todas las extensiones de arquitectura, no solo a este plugin. Es un argumento a favor cuando se presenten.

## IngeCAD

| Ref. | Tipo | Asunto | Evidencia | Estado | Parche | Rodeo en el plugin |
|---|---|---|---|---|---|---|
| C-01 | Carencia | No hay reactores para plugins tras órdenes genéricas (COPY, MOVE, MIRROR, ROTATE, ERASE). Solo existe el reactor interno de cotas asociativas | [A] | **Resuelta en IngeCAD 0.8.0** (publicada el 10-11-2026) (9-11-2026: `PluginSpec.reactors`, «proposed by the architecture plugin») | `ingecad/0001-…` (ya no hace falta) | El plugin usa el reactor oficial si existe; sin él, `UNIONESARQ` |
| C-02 | Inconsistencia | Al borrar una entidad que pertenece a un grupo, el grupo sigue apuntando a ella. Al guardar, el miembro desaparece del grupo; si después se deshace el borrado, la entidad vuelve sin su grupo (`EraseCommand` desvincula, pero no toca los grupos) | [A] (script de reproducción abajo) | **Resuelta en IngeCAD 0.8.0** (publicada el 10-11-2026) («ERASE takes a member out of its group, U puts it back») | — | `DropGroupsCommand` se mantiene para versiones anteriores |
| C-03 | Carencia | Las herramientas de plugin no reciben el doble clic (`MainWindow.on_canvas_double_click` no tiene gancho) | [A] | **Resuelta en IngeCAD 0.8.0** (publicada el 10-11-2026) (`PluginSpec.on_double_click`) | — | Doble clic en muro, carpintería, pilar o recinto (v1.17); `EDITARARQ` en versiones anteriores |
| C-04 | Carencia | Las herramientas de plugin no reciben teclas de función (F5 está libre en IngeCAD) | [A] | **Resuelta en IngeCAD 0.8.0** (publicada el 10-11-2026) (`Tool.on_key`, teclas F4, F5 y F6) | — | F5 por `on_key`; atajo de ventana solo en versiones anteriores |
| C-05 | Carencia | El modo ortogonal solo sigue el ángulo del SCP; no hay ortogonal relativo a un elemento, que es lo útil para dibujar muros oblicuos | [A] | **Propuesta enviada** el 10-11-2026: variable SNAPANG de AutoCAD (#135) | — | Ninguno |
| C-06 | Inconsistencia | Deshacer una SIMETRÍA (`TransformCommand` con `upright`) de una entidad OCS, por ejemplo una polilínea, restaura sus propiedades y vértices pero no su XDATA, aunque la simetría sí transformó los puntos y vectores de XDATA (1011/1012). Las demás órdenes se deshacen con la matriz inversa y dejan la XDATA bien. Reproducción: polilínea con XDATA 1011; SIMETRÍA sin conservar el original; deshacer: los vértices vuelven y el punto 1011 queda reflejado | [A] (confirmada en 0.8.0) | **Enviada** el 10-11-2026 como solicitud de cambio #136 a ingelibre/ingecad (rama `fix-mirror-undo-xdata`): `_restore_entity` restaura también la XDATA; prueba nueva con polilínea, círculo, texto y línea; la suite de IngeCAD no cambia | — | El marco de referencia del plugin guarda también el contorno y se ignora si la geometría volvió a su sitio (`frame.read_frame`) |
| C-08 | Carencia | API pública para añadir controles de plugins junto a la capa activa, en la barra de capas o de estado | [A] | **PR [#151](https://github.com/ingelibre/ingecad/pull/151) abierta (19-11-2026)**, conjunta del nivel 3 del contrato; sin respuesta todavía. Rama: `feat/plugin-bar-controls` (`e534ce3`), `PluginSpec.bar_controls` con `BarControl`; 9 pruebas; rama conjunta `feat/plugin-contract-level-3` (`bb09de6`) | [Diseño y antecedentes](propuestas_upstream/ingecad/C08_CONTROLES_BARRAS.md) | Selector de nivel en la barra propia del plugin |
| C-09 | Carencia | Entidades derivadas: la geometría que regenera un complemento se edita sola con pinzamientos o PROPIEDADES, y la siguiente regeneración borra el cambio sin aviso | [A] | **PR [#151](https://github.com/ingelibre/ingecad/pull/151) abierta (19-11-2026)**, conjunta del nivel 3 del contrato; sin respuesta todavía. Rama: `feat/plugin-derived-geometry` (`59ed303`); 12 pruebas | Parche y descripción en el proyecto | Grupos por muro (`sync.py`) |
| C-10 | Carencia (descartada) | Almacén de datos de complementos con deshacer (XRecord) | [A] | **Aparcada (19-11-2026):** la XDATA del elemento más cargado ocupa 664 B, lejos del tope de 16 KB, y al guardar en DWG con el camino real de IngeCAD (DXF R2000 más LibreDWG con sus parches) se conservan íntegros la XDATA, los XRECORD del dibujo y los diccionarios de extensión. Observación: si se convierte fuera de IngeCAD desde DXF R2010 o posterior, LibreDWG cambia `\u00f3` por `\U+00f3` y quita los caracteres no ASCII de los XRECORD | — | Órdenes propias de XRECORD |
| C-11 | Carencia | Los complementos no pueden añadir herramientas al asistente de IA ni al servidor MCP | [A] | **PR [#151](https://github.com/ingelibre/ingecad/pull/151) abierta (19-11-2026)**, conjunta del nivel 3 del contrato; sin respuesta todavía. Rama: `feat/plugin-ai-tools` (`f85b8e8`); 10 pruebas | Parche y descripción en el proyecto | Ninguno |
| C-19 | Error | `on_point`, `on_option` y `preview_segments` de la herramienta de un complemento se llaman sin protección; `preview_segments` falla dentro del `paintEvent` en cada movimiento del ratón | [A] 0.8.0 (`32a15cb`) | **Enviada** el 8-12-2026 como incidencia [#175](https://github.com/ingelibre/ingecad/issues/175) (ingelibre/ingecad), con el parche | `ingecad/0002-…` | El plugin protege sus herramientas en esos métodos (frontera `ERRORES_ORDEN`) |

---

## Reproducciones

### C-02: grupos tras borrar y deshacer

```python
import ezdxf
from core.document import Document
from core.commands import History
from core import actions

d = Document(ezdxf.new()); msp = d.doc.modelspace()
a = msp.add_line((0, 0), (1, 0)); b = msp.add_line((0, 1), (1, 1))
g = d.doc.groups.new("G"); g.set_data([a, b]); g.dxf.selectable = 1
h = History(d)
h.execute(actions.EraseCommand([a]))
# el grupo sigue listando la entidad borrada
d.doc.saveas("g.dxf")    # al guardar, el miembro borrado se elimina del grupo
h.undo()
# la línea vuelve al dibujo, pero ya no pertenece al grupo
```

Resultado (IngeCAD `b625489`, ezdxf 1.4): grupo `['2F', '30']` tras borrar; `['30']` al releer el
fichero y tras deshacer. Se espera que el grupo recupere la línea al deshacer. Una solución mínima:
que `EraseCommand` guarde la pertenencia a grupos y la restaure en `undo`.

---

## Historial

- **1-12-2026 (T-04 rehecho sobre 0.6.4.2):** al atenderse T-02 de forma nativa, `formats/ifc.py::save_ifc` se reescribió y la cadena de huecos que el `0003` original (solo `IfcRelFillsElement`, +11 líneas) daba por existente desapareció. Se regenera el parche `0003` sobre `65e2ed8`: ahora aporta la cadena completa hueco→vaciado→relleno (`IfcOpeningElement` + `IfcRelVoidsElement` + `IfcRelFillsElement`), leyendo `group.ifc['openings']` (cajas de hueco con `faces`, `guid`, `predefined`, `quantities`) y `group.ifc['fills']`. Prueba nueva `tests/test_ifc_openings_fills_1549.py` (muro+hueco+puerta → 1 opening, 1 voids, 1 fills; validación EXPRESS limpia en IFC4; `fills` huérfano omitido sin fallar). Único fleco abierto para acordar con el desarrollador: el **marco de coordenadas del hueco** (hoy local al anfitrión; la prueba asume mundo, como la geometría del elemento). Solo toca `formats/ifc.py`. **Enviada por Urko el 1-12-2026 como incidencia #1782** con el `0003` adjunto. Además, en #1781 (T-15) se publicó un comentario ofreciendo el parche `0007` (adaptador `ARQ_Mobiliario`) como complemento opcional y separado del `0006`. Sin respuesta del mantenedor en ninguno todavía.
- **15-11-2026 (R17, Codex):** IngeTrazo 0.6.2 es compatible con la extensión (36 pruebas oficiales en 0.6.1, 78 en 0.6.2 y 32 cadenas de intercambio). T-01: la 0.6.2 corrige la cancelación numérica, pero mantiene el redondeo float32; se conserva el rodeo de doble precisión mientras se admita 0.6.1. Persisten T-02, T-04, T-10 y T-12.
- **15-11-2026:** las notas de IngeTrazo 0.6.2 dicen «BIM: un conjunto de caras mide su volumen a partir del propio conjunto (#1264, #1221)»: **T-01 resuelto en 0.6.2** (falta verificarlo con la versión instalada). #1222 (T-02) no aparece en las notas. Se mantiene el rodeo de doble precisión de la extensión hasta comprobarlo.
- **14-11-2026 (C1/D2):** T-14 (IngeTrazo no tiene `IfcGrid`) queda documentado, sin enviar; las rejillas viajan como datos. Codex observa que el exportador oficial pierde las dimensiones y relaciones de los huecos de muros curvos: se suma a T-09 y T-04, sin comunicación nueva.
- **14-11-2026 (R13, estudio de escaleras):** IngeTrazo 0.6.1 reconoce `IfcStair` pero no `IfcStairFlight` ni la agregación de tramos y descansillos: se registra T-13, sin comunicación nueva (solapa con #1222 y #984).
- **14-11-2026 (R12):** Codex vuelve a consultar #1221, #1222, #1264, #1272, #1333, #984 y las PR #135 y #136: todas abiertas, sin fusionar y sin comentarios. Mide T-09 con el IngeTrazo oficial (ffc7187): un muro curvo de 4,44 m de eje sale con `Length` 0,329 m y `Width` 2,70 m, y su huella se exporta como `NetSideArea`. Como #1222 ya pide conservar las cantidades del elemento, no se prepara una incidencia nueva. Su ensayo del contenedor por piezas (T-10) se detuvo con `TypeError: QMatrix4x4 object is not callable` en `core/group.py::_remap_uvws` con Qt 6.10; queda como observación sin confirmar (T-12), porque nuestra reproducción de T-10 no pasó por ahí. C-07 no se reproduce con IngeCAD 0.8.
- **14-11-2026:** auditoría R10 de Codex (plugin y extensiones). Según su revisión de antecedentes, las solicitudes enviadas a IngeCAD son **#135** (SNAPANG, C-05) y **#136** (deshacer SIMETRÍA con XDATA, C-06), abiertas; en IngeTrazo, #1221 y #1222 siguen sin respuesta y otro colaborador propone en **#1264** un cálculo de volumen de mayor precisión, relacionado con T-01; **#1272** (componentes de huecos) y **#1333** (ganchos de extensión) son de otros autores y se siguen sin intervenir. Se añade T-10 (objetos de varias piezas fuera del IFC), reproducido. (Las referencias T-09 y T-10 sustituyen a las provisionales T-07/T-08 de los días 10 y 14, que coincidían con otras ya usadas.)
- **10-11-2026 (noche):** primera prueba del usuario con IngeCAD 0.8 e IngeTrazo 0.6.1 en Windows 10: la cadena funciona y los dos IFC validan sin errores. En el metrado de IngeTrazo aparece T-09 (muros curvos medidos por su huella).
- **10-11-2026:** IngeCAD publica la 0.8.0 (la víspera estaba solo en la rama principal). Se envían a IngeCAD dos solicitudes de cambio desde Urkoh00/ingecad: la corrección de C-06 (`fix-mirror-undo-xdata`) y la variable SNAPANG para C-05 (`snapang`, #135). Las pruebas de IngeCAD esperan a que el mantenedor las autorice, como es habitual en una primera contribución.
- **9-11-2026 (noche, 3):** C-06 se confirma en IngeCAD 0.8.0 y se prepara la corrección (una línea en `core/actions.py` y una prueba). Con ella, la suite de IngeCAD da los mismos resultados (2568 superadas; los 8 fallos son del entorno sin pantalla y ocurren igual sin el cambio) y el plugin pasa sus 287 pruebas. No se ha enviado.
- **9-11-2026 (noche, 2):** la rama principal de IngeCAD prepara la 0.8.0 (aún sin publicar; la última publicada es la 0.7.0, del 29-10) con un nivel 2 del contrato de plugins. Resuelve C-01 (reactores; el código cita la propuesta de este plugin), C-02 (grupos tras borrar y deshacer), C-03 (doble clic) y C-04 (teclas de función para la herramienta activa). Además añade transacciones, selección y encuadre para plugins, pinzamientos propios, filtros de entrada y `api_version`. La v1.17 los usa cuando existen y mantiene sus rodeos para versiones anteriores. Siguen abiertas C-05 (ortogonal por elemento) y C-06 (deshacer SIMETRÍA y XDATA).

- **9-11-2026 (noche):** al aceptar las órdenes de IngeCAD sobre elementos BIM, se encuentra C-06. Se adopta la regla oficial de IngeTrazo para coordenadas lejanas (`formats/recenter.py`) en la extensión. La auditoría independiente de la v1.15 trae parches para IngeCAD (reactores, grupos tras borrar y deshacer) e IngeTrazo (GUID estables, `IfcSpace`, `IfcRelFillsElement`, atributos enumerados, volumen, importación en un paso). Se consolidarán con T-03 a T-05 y C-01 a C-02. No se envía nada hasta que respondan #1221 y #1222.

- **9-11-2026:** T-01 impedía importar en IngeTrazo 0.6.1 un plano lejos del origen (lo vio el usuario). Rodeo en la extensión: volumen en doble precisión. #1221 y #1222 siguen sin respuesta; no se envía nada nuevo.
- **7-11-2026:** se estudian las extensiones ArchXQ IT Lite, cad2ingetrazo y BlackFox-CAD. T-05 queda pendiente de acordar los nombres de clave con lo que ya usa cad2ingetrazo.
- **6-11-2026:** se crea el registro. Se añade C-02 (reproducido) y se comprueba que #1221 y #1222
  siguen sin respuesta.
- **6-11-2026:** se preparan T-04 (v1.10.0) y T-05 (v1.10.2).
- **6-11-2026:** se prepara T-03 (v1.7.0).
- **5-11-2026:** se envían T-01 y T-02; se prepara C-01.

### R21 — 18-11-2026: selección de extensiones

**T-16**, propuesta local sin enviar: notificación pública de cambios de selección
para paneles de extensiones. [Diseño, versiones y antecedentes](propuestas_upstream/ingetrazo/T16_SELECCION_EXTENSIONES.md).
El encargo llamaba T-15 a esta propuesta; T-15 ya está ocupado por IfcFurniture en
la base v1.28 y se conserva sin renumerarlo. Panel, historial y datos de documento
ya son utilizables en 0.6.1 y 0.6.2; el sondeo de selección es el único rodeo nuevo.

### 18-11-2026: norte y ubicación del proyecto en el IFC

**T-17**, **comunicada el 18-11-2026 como [#1493](https://github.com/ingelibre/ingetrazo/issues/1493)** (Urkoh00), con el parche revisado que reutiliza `core.sun.scene_north_deg` y `north_vector_xy`. En IngeTrazo 0.6.2.1, `formats/ifc.py::save_ifc` escribe
`TrueNorth = $` y deja vacías la latitud, la longitud y la cota del `IfcSite`, aunque la
escena guarda el norte (Herramientas ▸ Norte) y la ubicación. Comprobado [A] con el muro
sintético de las pruebas oficiales y norte a 30°. Hay una corrección local probada de 33
líneas en `formats/ifc.py`: 0 errores EXPRESS y las pruebas IFC oficiales intactas (11 correctas
y 1 omitida). Sin duplicados en GitHub (búsqueda del 18-11). Importa para el cálculo energético: la orientación de
cada fachada sale de `TrueNorth`. Mientras tanto, el plugin debe llevar el norte en su
contrato y en el listado de envolvente.

Mismo día, **publicado** como [comentario en #1222](https://github.com/ingelibre/ingetrazo/issues/1222#issuecomment-6992226477): el comentario sobre `IsExternal`, `PredefinedType`
(medianera, muro y solera en contacto con el terreno) y `Qto_SpaceBaseQuantities`, que
necesitan los importadores de modelos para el cálculo energético (T-02, T-05).
