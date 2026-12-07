# Plan de consolidación · flujo IngeCAD → IngeTrazo → IFC

- **Fuentes:** `TAREA_1_NUCLEO`, `TAREA_2_GEOMETRIA`, `TAREA_3_CUBIERTAS`, `TAREA_4_HERRAMIENTAS`, `TAREA_5_UI` y `TAREA_6_PUENTE_BIM` (versión auditada `1.48.90-dev`).
- **Versión objetivo:** `1.49.01-dev`.
- **Resultado de la consolidación:** 79 hallazgos en los informes, **63 tras eliminar duplicados**. Por gravedad: 1 CRÍTICO, 12 ALTO, 25 MEDIO y 25 BAJO.
- **Criterio para fusionar duplicados:** dos hallazgos se fusionan cuando comparten causa raíz y se corrigen con el mismo parche, aunque aparezcan en módulos distintos. En ese caso, la fila lista todos sus identificadores de origen (p. ej., `T1-A2 · T2-B6`).
- **Columna «Estado»:** indica lo que se ha aplicado en `1.49.01-dev`:
  - ✅ aplicado;
  - ◐ aplicado en parte, o sustituido por una guarda equivalente;
  - ⏳ pendiente, con su motivo.
- **Parches:** el anexo B reproduce, en el mismo orden, todos los parches `diff` de los informes de origen.

## 1. Duplicados fusionados

| Grupo | Hallazgos de origen | Causa raíz común | Corrección única |
|---|---|---|---|
| D1 · Unidades | T3-A1 · T3-A2 · T3-M3 · T6-B3 · T6-B4 | Cálculo en unidades de dibujo con datos métricos; `$INSUNITS` no se exige ni se informa | `unidades_exportacion.exigir_metros(dibujo, orden)` en cubiertas, pluviales, estructura y DB-HE; aviso con `$INSUNITS=0`; `roundtrip` nulo si la exportación procede de mm; factor de `IFCSIUNIT` al importar espesores |
| D2 · Marco ARQMARCO en Deshacer | T1-A2 · T2-B6 | `_xdata` reescribe `ARQMARCO`, pero `undo` solo restaura `ARQINGECAD` | Guardar y restaurar el marco (`FRAME_APPID`) en `EditArchitecturalCommand` y `EditSlab`; conciliar el marco antes de editar |
| D3 · Tolerancias y `round()` | T1-M8 · T2-A2 · T2-A3 · T2-B1 · T3-B2 · T6-B7 | Tolerancias locales (1e-6, 1e-9) y claves con `round()` en lugar de `geom/soldadura.TOLERANCIA` | Claves por `Soldador`; `TOLERANCIA` importada en `validate_wall`, `integrity` y `wall_network`; valores exactos en los Pset (redondeo solo al presentar) |
| D4 · Hermeticidad | T2-M1 · T2-C1 | Sólidos abiertos en UTM, sin comprobar antes de exportar; comprobador duplicado en la extensión | Origen local entero en `solids`; `soldadura.es_estanco` compartido por IngeCAD y la extensión |
| D5 · Excepciones silenciadas | T1-M3 · T1-B1 · T1-B2 · T1-B4 · T1-B6 · T2-M3 · T3-B1 · T4-M5 · T4-B4 · T4-B5 · T4-B6 · T6-B6 | `except Exception: pass/continue/return` con efecto en el resultado | Capturas acotadas `(ValueError, KeyError, TypeError)`, aviso en `issues`/`echo` y registro con `logging` |
| D6 · Identidad al copiar | T4-A2 · T4-M2 · T4-M3 · T6-M2 · T3-B3 · T3-M1 | `sync.KINDS` y `reactor.KINDS` no cubren ejes ni vistas; identidad posicional (huecos de forjado, aristas y pares de cubierta) | Identidad nueva para las copias; herencia geométrica de identificadores (`_heredar_huecos`); estaciones ancladas al vértice inicial |
| D7 · Modo sin diálogos / Qt opcional | T5-M1 · T5-B1 · T5-B4 · T6-A1 | Importaciones de PySide6 o ezdxf obligatorias en rutas que deben funcionar sin ellas | `bim_dialogs.available(ctx)` antes de abrir un `QFileDialog`; PySide6 y ezdxf importados de forma condicional |
| D8 · Dependencias invertidas | T2-M2 · T2-B5 · T3-M2 | El núcleo de cálculo importa módulos de órdenes (`core.commands`) | `nivel()` pasa a `cubiertas.py`; `cut_band` pasa a `geom/bandas_hueco.py`; `estructura_apoyos` deja de importar `cubiertas_cad` |
| D9 · Código muerto y heredado | T1-M7 · T1-B5 · T4-B1 · T4-B2 | Rutas de lectura duplicadas y herramientas sustituidas que siguen exportadas | Una sola lectura (`exchange.read_model`); `plugin_spec()` devuelve `PLUGIN`; retirar `clip_air`, `PilarBimTool`… |

## 2. Hallazgos consolidados, ordenados por gravedad

Notación: `T<n>-<id>` es la tarea de origen y el identificador del hallazgo en su informe.

### CRÍTICO

| # | Origen | Hallazgo | Ubicación | Corrección | Estado |
|---|---|---|---|---|---|
| C-01 | T2-C1 (+D4) | Sólidos abiertos en coordenadas UTM: muros curvos con huecos, defensas giradas y recintos con forjado parcial. IngeTrazo rechaza el `.arqbim` | `geom/solids.py` `wall_solid`, `layered_wall_solid` | Calcular en un origen local entero (`_origen_local`, `_spec_local`, `_a_absolutas`) y volver a coordenadas absolutas al final | ✅ |

### ALTO

| # | Origen | Hallazgo | Ubicación | Corrección | Estado |
|---|---|---|---|---|---|
| A-01 | T1-A1 | Una entidad con XDATA ilegible desaparece del modelo, y la regeneración retira sus carpinterías | `architectural.py`, `wall_network._plan_openings` | `architectural.ilegible(entity)`; si hay ilegibles, no se huerfanizan huecos y se informa | ✅ |
| A-02 | T1-A2 · T2-B6 (D2) | `EditArchitecturalCommand`/`EditSlab` no restauran `ARQMARCO` al deshacer; `edit_wall`/`edit_opening` editan sin conciliar el marco | `architectural.py`, `slabs.py` | Guardar y restaurar `FRAME_APPID`; `frame.reconcile` antes de editar | ✅ |
| A-03 | T2-A1 | El encuentro de dos arcos del mismo círculo es inestable (error de área de hasta 0,43 m²) | `geom/curves._circle_circle` | Si los centros y radios coinciden dentro de `10·TOL`, devolver `[]` | ✅ |
| A-04 | T2-A2 · T1-M8 (D3) | Tolerancias incoherentes en `solids` y en el núcleo | `geom/solids._boundary_local`, `_fix_tjunctions`; `validate_wall`, `integrity`, `wall_network` | `Soldador(SNAP)`, umbral `SNAP²`, `TOLERANCIA` importada | ✅ |
| A-05 | T2-A3 (D3) | `round()` como identidad de vértices (invariante 1) | `geom/polygon.key`, `junctions.plan_outline`, `geom/curves` | Claves por `Soldador` (`Claves`, `mismo_punto`); un bucle abierto se registra como aviso (no se lanza error para no romper lecturas antiguas) | ◐ |
| A-06 | T3-A1 (D1) | Cubiertas, pluviales y estructura calculan en unidades de dibujo con tablas métricas | `cubiertas_cad.crear/editar`, `cubiertas_tools._preparar_fuente`, `estructura_apoyos.resolver`, `pluviales_hs5` | `exigir_metros(dibujo, orden)` | ✅ |
| A-07 | T3-A2 (D1) | `BIBLIOTECAHE envolvente` da «CUMPLE» falsos en dibujos en mm | `he_envolvente.filas`, `he_fichas` | `exigir_metros` | ✅ |
| A-08 | T4-A1 | Borrar la rejilla o un eje deja pilares con vínculos colgantes y bloquea EXPORTARBIM | `grids.delete_grid`, `RegenerateGrid.build` | Retirar el `grid_link` en la misma transacción | ✅ |
| A-09 | T4-A2 (D6) | Un pilar movido o copiado conserva la marca de su intersección original | `sync.sync_changes` | Revincular con `grids.binding`, o soltar el vínculo si la copia queda fuera de la rejilla | ✅ |
| A-10 | T6-A1 (D7) | `arq_shared` exige `ezdxf`; sin él, la extensión de IngeTrazo no se registra | `incidencias_ejecucion.py:9` | Importación condicional (`DXFError` de reserva) | ✅ |
| A-11 | T6-A2 | Una defensa con capas se exporta como `IfcRailing` con `material_layers` e IngeTrazo rechaza el contrato entero | `exchange.wall_type_data` | `material_layers` solo para `IfcWall` | ✅ |
| A-12 | T2-M1 → ALTO por D4 | IngeCAD exporta sin comprobar la hermeticidad | `exchange._element` | `soldadura.es_estanco(caras)` en `exchange.write` (`comprobar_estanqueidad`); la extensión conserva su validador propio | ◐ |

### MEDIO

| # | Origen | Hallazgo | Ubicación | Corrección | Estado |
|---|---|---|---|---|---|
| M-01 | T1-M1 | `SafeArchitecturalCommand` deshace seguimientos que no llegaron a aplicarse | `transactions.py` | Conjunto `followups` con los seguimientos aplicados | ✅ |
| M-02 | T1-M2 | El reactor no ve ediciones nativas de elementos sobre `POINT` | `reactor.TIPOS`, `_geometria` | Añadir `POINT` | ✅ |
| M-03 | T1-M3 (D5) | `except Exception: pass` en `_plan_openings` desplaza carpinterías | `wall_network._plan_openings` | Incidencia + conjunto `sin_estado_previo` | ✅ |
| M-04 | T1-M4 | `MigrateLegacyWalls.undo` destruye los ejes nuevos; Rehacer crea otros manejadores | `migration.py` | Conservar `new_entities`; desenlazar y reenlazar en lugar de borrar | ✅ `unlink_entity` + `reenlazar` (ezdxf); Rehacer reutiliza los mismos manejadores |
| M-05 | T1-M5 | `_xdata` escribe a medias con un catálogo de niveles inválido; la barra de niveles lanza un error cada 500 ms | `architectural._xdata`, `level_layers.refresh` | Calcular capa y nivel antes de `set_xdata`; capturar `CatalogoNivelesInvalido` | ✅ |
| M-06 | T1-M6 | Sin límite de tamaño de XDATA | `architectural._xdata` | Error si el registro supera 15 000 bytes | ✅ |
| M-07 | T1-M7 (D9) | Cadena de lectura heredada duplicada | `diagnostico_arq` | Usar `exchange.read_model` | ◐ `diagnostico_arq` ya usa `read_model`; `collect`/`junction_report` se conservan para otros llamadores |
| M-08 | T2-M2 · T2-B5 · T3-M2 (D8) | El núcleo de cálculo depende de módulos de órdenes | `geom/*`, `slabs.py`, `estructura_apoyos` | Mover `nivel()` a `cubiertas.py`; `estructura_apoyos` sin `cubiertas_cad` | ✅ (cubiertas) · ⏳ (`cut_band`, `slabs_modelo` no se han movido) |
| M-09 | T2-M3 (D5) | `except Exception` en `bands.column_inputs` | `geom/bands.py` | Capturar `ValueError`/`KeyError` y avisar | ✅ |
| M-10 | T3-M1 (D6) | Los pares y correas cambian de identidad al editar el contorno | `estructura_*` | Estaciones ancladas a `start_vertex_id` | ⏳ cambia la numeración de barras existentes; requiere migración |
| M-11 | T3-M3 (D1) | `catalogo_constructivo` importa espesores IFC sin leer la unidad del fichero | `catalogo_constructivo.py` | Factor de `IFCSIUNIT` `LENGTHUNIT` | ✅ |
| M-12 | T4-M1 (D6) | LINEASAMURO crea huecos con UUID nuevo en cada Rehacer y descarta huecos sin avisar | `convert_tools._convert` | Reservar los `opening_ids` fuera de la fábrica; error si falta el muro | ✅ |
| M-13 | T4-M2 (D6) | Copiar un eje duplica su identidad; la rejilla deja de regenerarse | `grids.RegenerateGrid` | Guarda: un aviso claro en lugar del bloqueo | ◐ solo el aviso; `grid_axis` no se ha añadido a `sync.KINDS` |
| M-14 | T4-M3 (D6) | Copiar una vista duplica su identidad; ACTUALIZAR destruye una | `vistas_arq.actualizar` | Guarda de identidad duplicada antes de actualizar | ✅ |
| M-15 | T4-M4 | UNIRMURO pierde las propiedades del segundo muro | `wall_tools.UnirMuroTool` | Rechazar la unión si las propiedades difieren | ✅ |
| M-16 | T4-M5 (D5) | El reconocimiento de planos se salta bloques sin avisar | `vendor/walldetect._safe`, `convert_tools._entities` | Contar y avisar en `recognition["warnings"]` | ✅ |
| M-17 | T5-M1 (D7) | Siete selectores de archivo ignoran `available()`/`sin_dialogos` | `bim_export`, `biblioteca_termica`, `catalogo_constructivo`, `levels`, `grid_tools`, `parameters_arq`, `roundtrip` | `bim_dialogs.available(ctx)` antes de `QFileDialog` | ✅ |
| M-18 | T5-M2 | `-BIBLIOTECAHE` no ofrece `he`, `zona`, `verano` ni `envolvente` | `linea_archivos` | Añadir las cuatro acciones | ✅ |
| M-19 | T6-M1 | La clave del modelo en IngeTrazo es el nombre del fichero: un proyecto homónimo sustituye al primero | `_arqbim_sync.prepare` | Rechazar si `source_id` difiere | ✅ |
| M-20 | T6-M2 (D6) | Identidad posicional de los huecos de forjado | `slabs.read` | `_heredar_huecos` por geometría soldada | ✅ |
| M-21 | T6-M3 | Los límites virtuales movidos en IngeTrazo no viajan en `.arqcambios` | `_arq_edit.estado_editable` | Rechazar la exportación con límites virtuales movidos; corregir el texto de `avisos_limitaciones` | ✅ |
| M-22 | T6-M4 | `.arqcambios` escribe en el catálogo tipos de carpintería que no existían | `roundtrip.snapshot`, `_steps` | Marcar los tipos sintéticos como `derivado` y filtrarlos | ✅ |
| M-23 | T6-B5 → MEDIO | Contrato con `IfcSlab` degradado a v1/v2 con EXPORTARBIM «correcto» | `exchange.build` | Relanzar `CatalogoNivelesInvalido` | ✅ |
| M-24 | T6-B3 (D1) | Exportación escalada desde mm ofrece una edición imposible de aplicar | `exchange.build` | `roundtrip` nulo si `source_insunits` | ✅ |
| M-25 | T6-B4 (D1) | `$INSUNITS=0` se acepta como metros sin aviso; el IGZ pierde la procedencia | `bim_export`, `arquitectura_bim.definition` | Aviso; `units`/`source_insunits` en `definition` | ✅ |

### BAJO

| # | Origen | Hallazgo | Estado |
|---|---|---|---|
| B-01 | T1-B1 · T1-B2 · T1-B4 · T1-B6 · T3-B1 · T4-B4 · T4-B5 · T4-B6 · T6-B6 (D5) | Capturas `except Exception` silenciosas en `wall_network`, `reactor`, `__init__`, `migration`, `biblioteca_termica`, `wall_tools`, `cotas`, `legacy_tools` y `exchange` | ✅ acotadas en `wall_network`, `biblioteca_termica`, `wall_tools`, `legacy_tools` y `exchange`; ◐ resto con `logging` |
| B-02 | T1-B3 | El reactor ignora las aristas de arco de un HATCH | ✅ |
| B-03 | T1-B5 · T4-B1 (D9) | Nombres muertos; `_spec_kwargs()` dos veces | ◐ `clip_air` retirado; `plugin_spec()` se mantiene (las pruebas necesitan una especificación por perfil) |
| B-04 | T1-B7 | `levels.bind` distingue mayúsculas | ✅ `casefold()` |
| B-05 | T1-B8 | `RouteLevels.ensure` fuera del `try` | ⏳ depende de `core.history` |
| B-06 | T1-B9 | Siete listas de tipos BIM; claves en inglés y español | ◐ claves documentadas en `esquemas_modelo`; listas pendientes |
| B-07 | T2-B1 (D3) | `round()` muerto en `solids` | ✅ |
| B-08 | T2-B2 | `_fix_tjunctions` O(V·E) | ⏳ rendimiento, sin efecto en el resultado |
| B-09 | T2-B3 | `cut_polygon(extra=1e-3)` iguala la flecha de cuerda | ✅ `2·CHORD` |
| B-10 | T2-B4 | Flecha de la carpintería curva (2 mm) frente a la del muro (1 mm) | ✅ `min(…, CHORD)` |
| B-11 | T3-B2 (D3) | `round()` al importar vidrios | ✅ |
| B-12 | T3-B3 (D6) | Aristas `roof_edge` con `uuid4` ante claves ambiguas | ⏳ ligado a M-10 |
| B-13 | T3-B4 | Dos presentaciones de la pendiente | ✅ `pendientes.mostrar` |
| B-14 | T3-B5 | `ADIMENSIONALES` sin `arm`/`division` | ✅ |
| B-15 | T3-B6 | Nomenclatura Claude/Codex en `estructura_tools` | ◐ |
| B-16 | T3-B7 · T3-B8 | Orden del espacio modelo y orden de UUID como criterio | ✅ orden por manejador |
| B-17 | T4-B2 | PUERTA y VENTANA heredadas registradas con nombres que se confunden con las BIM | ⏳ cambio de comportamiento visible; se propone para 1.50 |
| B-18 | T4-B3 | La tabla de armarios reescribe todas las filas | ✅ |
| B-19 | T4-B7 | `AreaTableCommand.do` deja entidades sueltas si falla | ✅ |
| B-20 | T5-B2 | Filtro global del tabulador sin desinstalar | ✅ |
| B-21 | T5-B3 | «Crear similar» de puerta o ventana arranca CARPINTERIA | ✅ |
| B-22 | T6-B1 | `arquitectura_pending` sobrevive a la reimportación | ✅ |
| B-23 | T6-B2 | La reimportación descarta propuestas sin aviso | ✅ aviso en `open_arqbim` (no se rechaza la reimportación) |
| B-24 | T6-B8 | La reimportación no actualiza el nombre del grupo | ✅ |
| B-25 | T6-B9 | «Planta Baja» con mayúscula | ✅ |

## 3. Orden de aplicación

Cada bloque depende solo de los anteriores. Así, el flujo es exportable al terminar cada uno:

1. **Puente y contrato** (A-10, A-11, M-23, M-24, M-25, B-22, B-24): la extensión se registra y el contrato no se rechaza por un solo elemento.
2. **Unidades** (D1: A-06, A-07, M-11): ningún cálculo métrico sobre un dibujo en mm.
3. **Geometría** (C-01, A-03, A-04, A-05, A-12, B-07, B-09, B-10): sólidos estancos en UTM y una sola tolerancia.
4. **Identidad** (A-01, A-02, A-08, A-09, M-12…M-14, M-20, M-22): ningún GlobalId cambia sin una orden del usuario.
5. **Simetría `do()`/`undo()`** (M-01, M-03, M-05, M-06).
6. **Interfaz** (M-17, M-18, B-20, B-21).
7. **BAJO** restantes.

## 4. Mejoras funcionales incluidas en 1.49.01-dev

| Petición | Implementación |
|---|---|
| Cubiertas en metros | `exigir_metros` en todas las órdenes de cubierta, pluviales y estructura. La forma geométrica (`nivel`) se unifica en `cubiertas.py` |
| Cuadro de diálogo de muros paralelos | `MUROPARALELO` abre una ficha con distancia, número de copias, lado, tipo de muro y propiedades; `-MUROPARALELO` es la variante en texto |
| Ventanas por defecto | Ventanas cerradas por defecto, con la manilla hacia el interior del recinto. Al abrirlas, la hoja se dibuja con su espesor |
| Esquinas en alzados | ALZADOARQ dibuja las aristas verticales en los extremos y quiebros de cada muro visible |
| Fichas propias de forjado y cubierta | Doble clic sobre un forjado o una cubierta abre su ficha, como la de los muros |
| Parámetros iniciales | PARAMETROSARQ incluye forjado (canto, cota, tipo) y cubierta plana e inclinada (espesor, pendiente, vuelo, tipo) |

### 4.1 Estado real de las peticiones

- **MUROPARALELO**: ficha «Muros paralelos» (`bim_dialogs.parallel_walls_dialog`) con tipo del catálogo o genérico, espesor, distancia, número de muros (1–50), altura y cota base. Opciones de texto `N/Número` y `F/Ficha`. Las bases curvas siguen creando un solo muro por designación.
- **Ventanas**: siguen cerradas por defecto (ángulo 0). La manilla pasa a la cara hacia la que abre la hoja (el interior); antes quedaba hacia el hueco exterior. Si el muro tiene `cara_exterior` fijada, la ventana abre hacia el interior sin importar el lado pulsado. La hoja abierta se dibuja en planta como un rectángulo con su espesor.
- **Alzados**: comprobado que ALZADOARQ ya dibuja esquinas exteriores, interiores y escalonamientos (`tests/test_v14901_alzado_esquinas.py`). No ha hecho falta cambiar el código.
- **Fichas de forjado y cubierta**: ya existían, tanto con doble clic como al crear. Ahora toman sus valores iniciales de PARAMETROSARQ.
- **PARAMETROSARQ**: nuevas pestañas «Forjados» (espesor, cara superior, clase, nombre y material) y «Cubiertas» (tipo por defecto, plana o inclinada; cota de aleros; pendiente, vuelo y espesor de cada tipo). También están en `-PARAMETROSARQ`. Los valores por defecto conservan los anteriores (forjado de 0,20 m; cubierta del 50 % sin vuelo y de 0,20 m).

### 4.2 Parches externos sobre 1.48.90 (evaluados)

| # | Gravedad declarada | Veredicto | Estado |
|---|---|---|---|
| 1 | CRÍTICO, doble `undo()` en cubiertas | No reproducible. `RegenerateContoursCommand.do` llama a `cubiertas.do` fuera de su `try`, y `SafeArchitecturalCommand` solo deshace las órdenes completadas | No aplicado |
| 2 | ALTO, no restaurar tras un `undo` fallido | Empeoraría el estado. `RespaldoCreacion.restaurar` es la red de seguridad (capas, grupos, espacio modelo), y el error se sigue lanzando | No aplicado |
| 3 | MEDIO, MEMORIACARP Actualizar | Real | ✅ |
| 4 | MEDIO, `geometria_hueco` | Real: una carpintería sin formar detenía toda la tabla HE | ✅ |
| 5 | MEDIO, `memoria_carpinteria.medir` | Real (mensaje) | ✅ |
| 6 | MEDIO, `paleta_arq._valor` | Real: lanzaba `StopIteration` si falta el anfitrión | ✅ |
| 7 | MEDIO, `muebles_pared` solo 2D | Real: una pieza de altura 0 a la cota base del muro se rechazaba | ✅ |
| 8 | BAJO, `_ensure_layers` | Real (una entrada de historial por capa) | ✅ |

Además, las tarjetas de MEMORIACARP (`memoria_dibujo`) usan la misma altura de manilla que la memoria: el eje de giro, no el centro de la caja de la manilla vertical (unos 6 cm de diferencia).

### 4.3 Hallazgos no aplicados en esta versión

T3-M1, T3-B6, T3-B8 (orden de UUID), T1-B8, T1-B9, T4-B2 y T2-B2 pasan a 1.50.

## 5. Pendiente de verificar con el host

- Las pruebas de `tests/` que cargan el complemento en IngeCAD no se han podido ejecutar con el anfitrión real. Se ha usado un núcleo simulado: 938 pruebas superadas, igual que la línea base, sin fallos nuevos. Los 537 fallos y 492 errores restantes se deben al núcleo simulado.
- Los parches se han comprobado con compilación y con pruebas sin IngeCAD (`geom`, `exchange`, `arq_shared`, diálogos *offscreen*).
- Antes de publicar, hay que ejecutar la batería completa con el anfitrión.

## Anexo B · Parches de los informes de origen

Bloques `diff` copiados literalmente de cada informe y agrupados por hallazgo. Las referencias de línea corresponden a la versión 1.48.90-dev.


### TAREA_1_NUCLEO


**A1 — Una entidad con XDATA ilegible desaparece del modelo sin aviso y la regeneración retira sus carpinterías**

```diff
--- a/arquitectura/architectural.py
+++ b/arquitectura/architectural.py
@@ def metadata(entity):
     return None
 
 
+def ilegible(entity):
+    """True si la entidad lleva XDATA ARQINGECAD que no se puede interpretar.
+    Distingue «dato dañado» de «entidad CAD sin datos BIM»."""
+    try:
+        return entity.has_xdata(APPID) and metadata(entity) is None
+    except (AttributeError, TypeError):
+        return False
+
+
 def collect(document):
--- a/arquitectura/wall_network.py
+++ b/arquitectura/wall_network.py
@@ def _plan_openings(self,document,records):
-        from .architectural import metadata
+        from .architectural import metadata, ilegible
         from .geom import junctions as J
         from . import openings as OP
         specs={w.id:w for w in J.walls_from_records(records)}
+        # Un anfitrión ilegible no es un muro borrado: no se retiran sus huecos.
+        hay_ilegibles=any(ilegible(x) for x in document.doc.modelspace())
+        def _orfana(e,label):
+            if hay_ilegibles:
+                self.issues.append(f'{label}: su muro tiene datos BIM ilegibles; '
+                                   'se conserva sin regenerar (ARQVALIDAR)')
+            else:
+                self.orphans.append(e)
@@
             if host is None and pts is None:
-                self.orphans.append(e)
+                _orfana(e,label)
                 continue
@@
                     if best is None:
                         if host is None:
-                            self.orphans.append(e)
+                            _orfana(e,label)
                             continue
@@
             if host is None:
-                self.orphans.append(e)
+                _orfana(e,label)
                 continue
```


**A2 — `EditArchitecturalCommand` no es simétrico respecto a `ARQMARCO`, y `edit_wall`/`edit_opening` editan sin conciliar el marco**

```diff
--- a/arquitectura/architectural_v10.py
+++ b/arquitectura/architectural_v10.py
@@ class EditArchitecturalCommand:
     def __init__(self,entity,record,points=None,position=None):
+        from .frame import FRAME_APPID
         self.entity=entity
@@
         self.old_record=copy.deepcopy(metadata(entity))
+        self.old_frame=([(t.code,copy.deepcopy(t.value)) for t in entity.get_xdata(FRAME_APPID)]
+                        if entity.has_xdata(FRAME_APPID) else None)
@@
     def undo(self,document):
+        from .frame import FRAME_APPID
         self._apply(document,self.old_record,self.old_points,self.old_position)
+        # _xdata reescribe un marco identidad: se devuelve el que había.
+        if self.old_frame is None:
+            self.entity.discard_xdata(FRAME_APPID)
+        else:
+            self.entity.set_xdata(FRAME_APPID,self.old_frame)
         if self.old_insert_z is not None:
@@ def edit_wall(entity, *, ...):
     d=metadata(entity)
     if not d or d.get('kind')!='wall':raise ValueError('Entidad no es un muro ARQ')
-    d=copy.deepcopy(d)
+    from .frame import reconcile
+    d=copy.deepcopy(reconcile(entity,d))   # un DESPLAZA pendiente no se revierte
@@ def edit_opening(entity,*,offset=None,...):
     from . import openings as OP
-    d=metadata(entity)
+    from .frame import reconcile
+    d=metadata(entity)
+    d=reconcile(entity,d) if d else d
```


**M1 — `SafeArchitecturalCommand` deshace seguimientos `dimassoc_followup` que no llegaron a aplicarse**

```diff
--- a/arquitectura/transactions.py
+++ b/arquitectura/transactions.py
@@ def do(self, document):
         applied = []
+        followups = set()
         try:
             for command in self.commands:
                 command.do(document)
                 applied.append(command)
                 followup = getattr(command, 'dimassoc_followup', None)
                 if followup is not None:
                     followup.do(document)
+                    followups.add(id(command))
@@
             for command in reversed(applied):
                 try:
                     followup = getattr(command, 'dimassoc_followup', None)
-                    if followup is not None:
+                    if followup is not None and id(command) in followups:
                         followup.undo(document)
```


**M2 — El reactor no detecta ediciones nativas de muros y carpinterías antiguos sobre `POINT`**

```diff
--- a/arquitectura/reactor.py
+++ b/arquitectura/reactor.py
-TIPOS = ("LWPOLYLINE", "HATCH", "INSERT")
+TIPOS = ("LWPOLYLINE", "HATCH", "INSERT", "POINT")
@@ def _geometria(e):
     if e.dxftype() == "INSERT":
         ...
+    if e.dxftype() == "POINT":
+        return (tuple(e.dxf.location),)
     if e.dxftype() == "LWPOLYLINE":
```


**M3 — `except Exception: pass` en `_plan_openings` puede desplazar carpinterías al confundir «muro movido» con «carpintería movida»**

```diff
@@ def _plan_openings(self,document,records):
         olds={}
+        sin_estado_previo=set()
         for e,old,new,_fr in self.sync or []:
             if (old or {}).get('kind')=='wall' and old.get('id')==new.get('id'):
                 try:
                     olds[old['id']]=J.walls_from_records([(old['id'],old)])[0]
-                except Exception:
-                    pass
+                except (ValueError, TypeError, KeyError) as exc:
+                    sin_estado_previo.add(old['id'])
+                    self.issues.append(f'Muro {old["id"][:8]}: geometría anterior no válida ({exc}); '
+                                       'sus carpinterías conservan su posición en el muro')
@@
             if pts is not None:
                 before=olds.get(new['wall_id'],host)
-                same=before is not None and all(...)
+                same=(new['wall_id'] in sin_estado_previo) or (
+                    before is not None and all(math.dist(p,q)<1e-6
+                        for p,q in zip(pts,OP.carrier_points(before,new))))
```


**M4 — `MigrateLegacyWalls.undo` destruye los ejes nuevos, así que rehacer crea otros manejadores**

```diff
--- a/arquitectura/migration.py
+++ b/arquitectura/migration.py
@@ class MigrateLegacyWalls(Command):
     def __init__(self):
         self.before=None
-        self.new_handles=[]
+        self.new_entities=[]
         self.count=0
     def do(self, document):
         msp=document.doc.modelspace()
+        from .architectural import reenlazar
+        if self.new_entities:                       # rehacer: las mismas entidades
+            for e in self.before or []:
+                if e.is_alive and e.dxf.owner is not None:msp.unlink_entity(e)
+            for e in self.new_entities:reenlazar(msp,e)
+            document.dirty=True;return
@@
-            self.new_handles.append(axis.dxf.handle)
+            self.new_entities.append(axis)
@@
     def undo(self,document):
         msp=document.doc.modelspace()
-        for h in self.new_handles:
-            e=document.doc.entitydb.get(h)
-            if e is not None and e.is_alive:msp.delete_entity(e)
+        for e in self.new_entities:
+            if e.is_alive and e.dxf.owner is not None:msp.unlink_entity(e)
```


**M5 — `_xdata` escribe a medias si el catálogo de niveles es inválido, y la barra de niveles lanza una excepción cada 500 ms**

```diff
--- a/arquitectura/architectural.py
+++ b/arquitectura/architectural.py
@@ def _xdata(msp, entity, obj):
     payload = json.dumps(obj, ensure_ascii=True, separators=(',', ':'))
     parts = [payload[i:i+200] for i in range(0, len(payload), 200)]
-    entity.set_xdata(APPID, [(1000, part) for part in parts])
-    if obj.get('kind')=='wall' and obj.get('wall_category'):
+    target=None
+    if obj.get('kind')=='wall' and obj.get('wall_category'):
         from .wall_categories import category,layer_name
         target=layer_name(category(obj),doc.layers)
-        from .levels import load
+        from .levels import load              # puede fallar: antes de mutar nada
         if load(doc).get('layer_managed') and obj.get('level_id'):
             ...
-        if target in doc.layers:entity.dxf.layer=target
+    entity.set_xdata(APPID, [(1000, part) for part in parts])
+    if target is not None:
+        if target in doc.layers:entity.dxf.layer=target
         if entity.dxftype()=='LWPOLYLINE' and not entity.closed:
             entity.dxf.invisible=1
--- a/arquitectura/level_layers.py
+++ b/arquitectura/level_layers.py
@@     def refresh():
         doc=ctx.document
         if doc is None:widget.setEnabled(False);return
-        widget.setEnabled(True);data=load(doc)
+        from .levels import CatalogoNivelesInvalido
+        try:data=load(doc)
+        except CatalogoNivelesInvalido as exc:
+            widget.setEnabled(False);widget.setToolTip(str(exc));return
+        widget.setEnabled(True)
```


**M6 — No hay límite de tamaño del XDATA de una entidad**

```diff
@@ def _xdata(msp, entity, obj):
     payload = json.dumps(obj, ensure_ascii=True, separators=(',', ':'))
+    # Límite DXF de XDATA por entidad (~16 KiB, todas las APPID). Se deja margen
+    # para ARQMARCO y para las cabeceras 1001/1000.
+    if len(payload) > 15000:
+        raise ValueError(f"Datos BIM de {obj.get('kind')} {obj.get('id','')} demasiado grandes "
+                         f"para XDATA ({len(payload)} bytes): simplifique el contorno")
     parts = [payload[i:i+200] for i in range(0, len(payload), 200)]
```


**M7 — Cadena de lectura heredada duplicada: `collect`/`validate_wall`/`junction_report` frente a `exchange.read_model`/`geom.junctions`**

```diff
--- a/arquitectura/__init__.py
+++ b/arquitectura/__init__.py
 def diagnostico_arq(ctx, *args):
-    from .architectural import collect
-    from .architectural_v10 import junction_report
+    from .exchange import read_model
     try:
-        model=collect(ctx.document)
-        joints=junction_report(model['walls'])
-        ctx.echo(f"ARQ: {len(model['walls'])} muros y {sum(len(w['openings']) for w in model['walls'])} huecos; encuentros detectados: {len(joints)}")
-        for j in joints:
-            ctx.echo(f"  {j['type']} entre {j['a'][:8]} y {j['b'][:8]} en ({j['point'][0]:.3f}, {j['point'][1]:.3f})")
-        if joints: ctx.echo('Encuentros en planta: la capa ARQ-MUROS contiene la unión 2D. La unión 3D/IFC sigue pendiente.')
+        # Misma lectura que UNIONESARQ y EXPORTARBIM: una sola definición.
+        muros, pilares, huecos, avisos = read_model(require_document(ctx).doc, strict=False)
+        ctx.echo(f"ARQ: {len(muros)} muros, {len(pilares)} pilares y {len(huecos)} huecos")
+        for aviso in avisos:
+            ctx.echo('  Aviso: '+str(aviso))
     except (ValueError,KeyError,TypeError) as err:
```


**M8 — Tolerancias dispersas que no proceden de `geom/soldadura.py`**

```diff
--- a/arquitectura/architectural.py
+++ b/arquitectura/architectural.py
+from .geom.soldadura import TOLERANCIA
@@ def validate_wall(w):
-            if overlap>1e-8 and vertical>1e-8:raise ValueError(...)
+            if overlap>TOLERANCIA and vertical>TOLERANCIA:raise ValueError(...)
@@
-        if (not furniture and x < prev-1e-8) or x < -1e-8 or x+width>length+1e-8:
+        if (not furniture and x < prev-TOLERANCIA) or x < -TOLERANCIA or x+width>length+TOLERANCIA:
@@
-        if sill < 0 or sill+height>w['height']+1e-8:
+        if sill < -TOLERANCIA or sill+height>w['height']+TOLERANCIA:
--- a/arquitectura/integrity.py
+++ b/arquitectura/integrity.py
-TOL = 1e-6
+from .geom.soldadura import TOLERANCIA as TOL
--- a/arquitectura/wall_network.py
+++ b/arquitectura/wall_network.py
-            if new['offset']<-1e-9 or new['offset']+width>host.length+1e-9:
+            if new['offset']<-TOLERANCIA or new['offset']+width>host.length+TOLERANCIA:
```


### TAREA_2_GEOMETRIA


**C1 — Sólidos abiertos en proyectos georreferenciados (UTM): muros curvos con huecos, defensas y envolventes de recinto**

```diff
--- a/arquitectura/geom/solids.py
+++ b/arquitectura/geom/solids.py
@@
+def _origen_local(pieces):
+    """Origen entero junto a la huella: restarlo es exacto en double y deja los
+    recortes en coordenadas pequeñas (UTM: ~1e-9 m de ruido → ~1e-15 m)."""
+    xs = [q[0] for pc in pieces for q in pc]
+    ys = [q[1] for pc in pieces for q in pc]
+    return (math.floor(min(xs)), math.floor(min(ys))) if xs else (0, 0)
+
+
+def _spec_local(spec, o):
+    if spec is None or not (o[0] or o[1]):
+        return spec
+    from .junctions import Wall
+    w = Wall(spec.id, (spec.a[0] - o[0], spec.a[1] - o[1]), (spec.b[0] - o[0], spec.b[1] - o[1]),
+             spec.thickness, spec.reference, spec.priority, spec.order, spec.bulge)
+    w.lo, w.hi = spec.lo, spec.hi          # conserva una banda ajustada (proxy)
+    return w
+
+
+def _a_absolutas(faces, o):
+    if not (o[0] or o[1]):
+        return faces
+    vuelta = {}
+    def abs3(v):
+        k = id(v)                                   # mismo vértice → mismo resultado
+        if k not in vuelta:
+            vuelta[k] = (v[0] + o[0], v[1] + o[1], v[2])
+        return vuelta[k]
+    return [([abs3(v) for v in outer], [[abs3(v) for v in h] for h in holes])
+            for outer, holes in faces]
+
+
 def wall_solid(pieces, a, u, base, height, openings=(), spec=None):
     """(faces, exact_volume) of one wall from its junction footprint."""
-    cells = _snap(_cells(pieces, (a, u), float(base), float(height), list(openings), spec))
+    o = _origen_local(pieces)
+    local = [[(q[0] - o[0], q[1] - o[1]) for q in pc] for pc in pieces]
+    a = (a[0] - o[0], a[1] - o[1])
+    cells = _snap(_cells(local, (a, u), float(base), float(height), list(openings),
+                         _spec_local(spec, o)))
     vol = sum(P.area(reg) * (z1 - z0) for reg, (z0, z1) in cells)
-    return boundary(cells), vol
+    return _a_absolutas(boundary(cells), o), vol
@@ def layered_wall_solid(bands, spec, base, openings=()):
-    cells=[]
+    o = _origen_local([pc for _lo, _hi, g in bands for pc in g['pieces']])
+    sl = _spec_local(spec, o)
+    cells=[]
     for lo,hi,geometry in bands:
         shifted=[dict(o_,sill=float(base)+float(o_['sill'])-lo) for o_ in openings]
-        cells.extend(_cells(geometry['pieces'],(spec.a,spec.u),lo,hi-lo,shifted,spec))
+        piezas=[[(q[0]-o[0],q[1]-o[1]) for q in pc] for pc in geometry['pieces']]
+        cells.extend(_cells(piezas,(sl.a,sl.u),lo,hi-lo,shifted,sl))
     cells=_snap(cells)
-    return boundary(cells),math.fsum(P.area(poly)*(hi-lo) for poly,(lo,hi) in cells)
+    return _a_absolutas(boundary(cells),o),math.fsum(P.area(poly)*(hi-lo) for poly,(lo,hi) in cells)
```

```diff
--- a/arquitectura/exchange.py
+++ b/arquitectura/exchange.py
@@ def build(drawing, project="Proyecto", ...):
-    walls, columns, openings, issues = read_model(drawing, skip=skip)
+    walls, columns, openings, issues = read_model(drawing, skip=skip)
+    # Cálculo en un origen local exacto: el ruido de coma flotante en UTM
+    # (≈1e-9 m) deja astillas en los recortes (TAREA 2, C1).
+    origen = _origen_proyecto(walls, columns)
+    walls, columns, openings = _trasladar(walls, columns, openings, -origen)
     ...
-    return contract
+    return _trasladar_contrato(contract, origen)   # vértices por identidad, deterministas
```


**A1 — El encuentro entre dos arcos del mismo círculo es numéricamente inestable**

```diff
--- a/arquitectura/geom/curves.py
+++ b/arquitectura/geom/curves.py
+from .soldadura import TOLERANCIA
@@ def _circle_circle(f, g):
     (_k, c0, r0), (_k2, c1, r1) = f, g
     dx, dy = c1[0] - c0[0], c1[1] - c0[1]
     dd = math.hypot(dx, dy)
-    if dd < 1e-12 or dd > r0 + r1 + 1e-9 or dd < abs(r0 - r1) - 1e-9:
+    # Dos caras del mismo círculo (centros calculados por dos caminos): no se
+    # cortan; la esquina cae en el corte radial de sus extremos.
+    if dd <= 10 * TOLERANCIA and abs(r0 - r1) <= 10 * TOLERANCIA:
+        return []
+    if dd < 1e-12 or dd > r0 + r1 + 1e-9 or dd < abs(r0 - r1) - 1e-9:
         return []
```


**A2 — Tolerancias incoherentes dentro del generador de sólidos**

```diff
--- a/arquitectura/geom/solids.py
+++ b/arquitectura/geom/solids.py
@@ def _boundary_local(cells):
-    canon = Soldador().punto
+    # La misma tolerancia que _snap: lo que se unió en planta se une en 3D.
+    canon = Soldador(SNAP).punto
@@ def _fix_tjunctions(faces):
     verts = {}
     for outer, holes in faces:
         for loop in (outer, *holes):
             for v in loop:
-                verts[tuple(round(c, R) for c in v)] = v
+                verts[id(v)] = v                # ya soldados: la identidad basta
@@
-                if (cx * cx + cy * cy + cz * cz) / ll < 1e-18:
+                if (cx * cx + cy * cy + cz * cz) / ll < SNAP * SNAP:
                     mids.append((t, v))
```


**A3 — `round()` sigue siendo la identidad de los vértices en el núcleo (invariante 1)**

```diff
--- a/arquitectura/geom/polygon.py
+++ b/arquitectura/geom/polygon.py
-KEY = 9            # decimals used to identify coincident points (1 nm)
-
-
-def key(p):
-    return (round(p[0], KEY) + 0.0, round(p[1], KEY) + 0.0)
+from .soldadura import Soldador
+
+
+class Claves:
+    """Identidad de vértices por soldadura (sin fronteras de redondeo). Una
+    instancia por operación (merge, boundary_edges, plan_outline)."""
+    def __init__(self):
+        self._s = Soldador()
+    def __call__(self, p):
+        return self._s.indice((float(p[0]), float(p[1]), 0.0))
@@ def boundary_edges(pieces, tags=None):
+    key = Claves()
     tags = tags if tags is not None else [None] * len(pieces)
@@ def loops_from_edges(edges):
+    key = Claves()   # (o la misma instancia de boundary_edges, pasada como argumento)
@@
             cand = nxt.get(key(cur))
             if not cand:
-                break
+                raise ValueError('Contorno abierto al unir piezas (vértice sin continuación)')
--- a/arquitectura/geom/junctions.py
+++ b/arquitectura/geom/junctions.py
@@ def plan_outline(result, cuts=None):
+    from .soldadura import Soldador
+    soldar = Soldador()
@@
-                k=(tuple(round(v,7) for v in a),tuple(round(v,7) for v in b),tuple(owners))
+                k=(soldar.indice((*a, 0.0)), soldar.indice((*b, 0.0)), tuple(owners))
@@
-        off = round(P.cross(u, a), 7)
-        k = (tag, round(u[0], 7), round(u[1], 7), off)
+        rectas = groups_soldador.setdefault(tag, Soldador())
+        k = (tag, rectas.indice((u[0], u[1], P.cross(u, a))))
```


**M1 — IngeCAD exporta sin comprobar la hermeticidad, y el comprobador está duplicado**

```diff
--- a/arquitectura/geom/soldadura.py
+++ b/arquitectura/geom/soldadura.py
+def es_estanco(caras, tolerancia=TOLERANCIA):
+    """Criterio único (exportador, extensión y pruebas): cada arista soldada
+    con dos usos y orientaciones opuestas. Devuelve (bool, n_aristas_malas)."""
+    from collections import Counter
+    s = Soldador(tolerancia); usos, sentido = Counter(), Counter()
+    for exterior, huecos in caras:
+        for lazo in (exterior, *huecos):
+            k = [s.indice(tuple(p)) for p in lazo]
+            for a, b in zip(k, k[1:] + k[:1]):
+                if a == b:
+                    continue
+                c = (min(a, b), max(a, b)); usos[c] += 1; sentido[c] += 1 if a < b else -1
+    malas = sum(1 for c, n in usos.items() if n != 2 or sentido[c])
+    return malas == 0, malas
--- a/arquitectura/exchange.py
+++ b/arquitectura/exchange.py
@@ def _element(ident, cls, m, faces, volume, plan_area, level):
+    from .geom.soldadura import es_estanco
+    cerrado, malas = es_estanco(faces)
+    if not cerrado:
+        raise ValueError(f'{cls} {ident}: sólido no estanco ({malas} aristas); '
+                         'no se exporta (ARQVALIDAR lo señala)')
```


**M3 — `except Exception` en `bands.column_inputs` oculta errores de recubrimiento de pilares**

```diff
-        except Exception:  # noqa: BLE001  (an old record: the footprint is all)
-            core, cover = None, 0.0
+        except (KeyError, TypeError, ValueError) as exc:   # registro antiguo
+            core, cover = None, 0.0
+            avisos.append(f'Pilar {cid}: recubrimiento no interpretable ({exc}); '
+                          'se usa su huella completa')
```


### TAREA_3_CUBIERTAS


**A1. Cubierta, pluviales y estructura calculan en unidades de dibujo pero sus datos y tablas son métricos, sin exigir metros**

```diff
--- a/arquitectura/unidades_exportacion.py
+++ b/arquitectura/unidades_exportacion.py
@@
 from .esquemas_modelo import AREAS, LONGITUDES, PUNTOS, VOLUMENES
 
 
+def exigir_metros(dibujo, orden):
+    """Los motores de cubierta, pluviales, estructura y HE trabajan en metros.
+    Un dibujo en otra unidad se convierte explícitamente (UNITS) antes de modelar."""
+    if int(dibujo.header.get("$INSUNITS", 0)) not in (0, 6):
+        raise ValueError(orden + " exige metros; convierta las unidades del dibujo explícitamente")
+
+
 def _coordenadas(valor, factor):
--- a/arquitectura/cubiertas_cad.py
+++ b/arquitectura/cubiertas_cad.py
@@ def crear(modelo):
     def fabrica(espacio):
         from .levels import load
+        from .unidades_exportacion import exigir_metros
 
+        exigir_metros(espacio.doc, "CUBIERTAARQ")
         catalogo = load(espacio.doc)
@@ def editar(entidad, modelo):
     from .architectural_v10 import EditArchitecturalCommand
+    from .unidades_exportacion import exigir_metros
 
+    exigir_metros(entidad.doc, "CUBIERTAARQ")
     anterior = leer(entidad)
--- a/arquitectura/cubiertas_tools.py
+++ b/arquitectura/cubiertas_tools.py
@@     def _preparar_fuente(self, documento, entidades):
         from .arq_properties import resolve_arch_entity
         from .levels import load
+        from .unidades_exportacion import exigir_metros
 
+        exigir_metros(documento.doc, "CUBIERTAARQ")   # aviso temprano, antes de la ficha
         self.desde_muros = False
--- a/arquitectura/estructura_apoyos.py
+++ b/arquitectura/estructura_apoyos.py
@@ def resolver(dibujo, modelo):
     from .exchange import build
     from .levels import load
+    from .unidades_exportacion import exigir_metros
 
+    exigir_metros(dibujo, "Comprobación previa de estructura")
     elementos = [
```


**A2. El informe DB-HE 1 (`BIBLIOTECAHE envolvente`) da «CUMPLE» falsos en dibujos en mm**

```diff
--- a/arquitectura/he_envolvente.py
+++ b/arquitectura/he_envolvente.py
@@ def filas(dibujo):
     from .parameters_arq import general_options
+    from .unidades_exportacion import exigir_metros
 
+    # U = 1/(Rsi + Σ e/λ + Rse) exige espesores en metros: en mm daría U≈0 y CUMPLE.
+    exigir_metros(dibujo, "BIBLIOTECAHE envolvente")
     general = general_options(dibujo)
--- a/arquitectura/he_fichas.py
+++ b/arquitectura/he_fichas.py
@@
     if documento is not None:
         general = general_options(documento)
         try:
+            from .unidades_exportacion import exigir_metros
+            exigir_metros(documento.doc, "Ficha DB-HE")
             modelo = he_envolvente.preparar(documento.doc)
         except ValueError as error:
             motivo = str(error)
```


**M1. La identidad (y el GlobalId) de pares y correas cambia de barra física al editar el contorno**

```diff
--- a/arquitectura/cubiertas_estructura.py
+++ b/arquitectura/cubiertas_estructura.py
@@ def descriptores(modelo):
     for faceta in facetas.values():
         base = C.base_local(faceta)
         base["eje_s"] = _lateral(modelo, faceta, base["eje_s"])
         origen = base["origen"][:2]
+        marco = next(f for f in config["frames"] if f["facet_id"] == faceta["id"])
+        ancla = next(v["xy"] for a in [modelo["outer"], *modelo["holes"]]
+                     for v in a["vertices"] if v["id"] == marco["start_vertex_id"])
@@
             coordenadas = [
                 math.fsum((p[i] - origen[i]) * transversal[i] for i in range(2))
                 for p in faceta["outer"]
             ]
             minimo, maximo = min(coordenadas), max(coordenadas)
-            cantidad = max(0, math.ceil((maximo - minimo) / paso - 0.5))
+            cero = math.fsum((ancla[i] - origen[i]) * transversal[i] for i in range(2))
+            # Estación k: recta en cero + (k + 0,5)·paso. k es coordenada de retícula
+            # respecto al vértice identificado, estable si el paño crece por otro lado.
+            primera = math.ceil((minimo - cero) / paso - 0.5)
+            ultima = math.floor((maximo - cero) / paso - 0.5)
+            cantidad = max(0, ultima - primera + 1)
             if cantidad > 10000:
                 raise ValueError(
                     "La separación produce más de 10000 estaciones en un paño"
                 )
-            for estacion in range(cantidad):
-                posicion = minimo + (estacion + 0.5) * paso
+            for estacion in range(primera, ultima + 1):
+                posicion = cero + (estacion + 0.5) * paso
```


**M2. `estructura_apoyos` (motor de estructura) importa `cubiertas_cad`, y con él `core.commands`**

```diff
--- a/arquitectura/cubiertas.py
+++ b/arquitectura/cubiertas.py
@@
 CAPA = "ARQ-CUBIERTAS"
 
 
+def nivel(modelo, catalogo):
+    encontrado = next((n for n in catalogo["levels"] if n["id"] == modelo["level_id"]), None)
+    if encontrado is None:
+        raise ValueError("La cubierta referencia un nivel inexistente")
+    return encontrado
+
+
 def huella_entrada(modelo):
--- a/arquitectura/cubiertas_cad.py
+++ b/arquitectura/cubiertas_cad.py
@@
-def nivel(modelo, catalogo):
-    encontrado = next((n for n in catalogo["levels"] if n["id"] == modelo["level_id"]), None)
-    if encontrado is None:
-        raise ValueError("La cubierta referencia un nivel inexistente")
-    return encontrado
+nivel = C.nivel  # compatibilidad: la regla pura vive en el motor
--- a/arquitectura/estructura_apoyos.py
+++ b/arquitectura/estructura_apoyos.py
@@
 from . import cubiertas as C
-from . import cubiertas_cad as CAD
 from . import cubiertas_estructura_cad as EC
@@ def resolver(dibujo, modelo):
     return desde_elementos(
-        modelo, CAD.nivel(modelo, load(dibujo))["elevation"], elementos
+        modelo, C.nivel(modelo, load(dibujo))["elevation"], elementos
     )
```


**M3. `catalogo_constructivo` importa espesores IFC sin leer la unidad de longitud del fichero**

```diff
--- a/arquitectura/catalogo_constructivo.py
+++ b/arquitectura/catalogo_constructivo.py
@@
+_PREFIJOS = {"MILLI": 1e-3, "CENTI": 1e-2, "DECI": 1e-1, None: 1.0, "$": 1.0}
+
+
+def _factor_longitud(ent):
+    """Factor a metros de la LENGTHUNIT del IfcProject; metros si no se declara."""
+    for tipo, a in ent.values():
+        if tipo == "IFCSIUNIT" and len(a) > 3 and str(a[1]).strip(".") == "LENGTHUNIT":
+            prefijo = str(a[2]).strip(".") if a[2] not in (None, "$") else None
+            if prefijo not in _PREFIJOS:
+                raise ValueError(f"Unidad de longitud IFC no admitida: {prefijo}")
+            return _PREFIJOS[prefijo]
+    return 1.0
+
+
 def soluciones_de(entidades, origen, avisos):
     """Soluciones (por código) de las entidades de un fichero."""
+    factor = _factor_longitud(entidades)
     props_material = _materiales(entidades)
@@
-            espesor = _numero(c[1])
+            espesor = _numero(c[1])
+            espesor = None if espesor is None else espesor * factor
```


**B1. `biblioteca_termica.py:383`: `except Exception` silencia cualquier fallo de `require_document`**

```diff
-            except Exception:
+            except (RuntimeError, ValueError, AttributeError):
                 doc = None
```


**B2. `biblioteca_termica.py:183`: `round(sc * FACTOR_G, 6)` al importar vidrios**

```diff
-                                      "g": None if sc is None else round(sc * FACTOR_G, 6)}
+                                      "g": None if sc is None else sc * FACTOR_G}
```


**B3. `cubiertas_cad.ActualizarCubiertas.do` (l. 401-418): las aristas `roof_edge` estrenan `uuid4` cuando su clave es ambigua**

```diff
-                        clave = _clave_arista(linea)
-                        candidatos = anteriores.get(clave, [])
+                        clave = _clave_arista(linea)
+                        ordinal = vistos_clave[clave] = vistos_clave.get(clave, -1) + 1
+                        candidatos = anteriores.get(clave, [])
                         identificador = (
-                            candidatos[0]
-                            if len(candidatos) == 1 and multiplicidad[clave] == 1
+                            candidatos[ordinal]
+                            if len(candidatos) == multiplicidad[clave]
                             else uuid.uuid4().hex
                         )
```


**B4. La pendiente se presenta con dos implementaciones distintas**

```diff
 def _texto_pendiente(pct, unidad):
-    if unidad == "%":
-        return f"{pct:.0f}%"
-    if unidad in ("grados", "°"):
-        return f"{math.degrees(math.atan(pct / 100.0)):.1f}°"
-    return f"{pct / 100.0:.3f} m/m"
+    from .pendientes import mostrar
+    return mostrar(pct / 100.0, unidad)
```


**B5. `magnitudes_modelo.ADIMENSIONALES` no declara `arm` ni `division`**

```diff
-    'frame_fraction', 'color', 'index', 'row', 'column', 'station',
+    'frame_fraction', 'color', 'index', 'row', 'column', 'station', 'arm', 'division',
```


**B6. Nomenclatura y coautoría Claude/Codex**

```diff
--- a/arquitectura/cubiertas_pluviales.py
+++ b/arquitectura/cubiertas_pluviales.py
-            filas.append({**original, "role": original["rol"], "segments": [],
+            filas.append({**original, "segments": [],
```


**B7. La copia de cubiertas depende del orden del espacio modelo**

```diff
-        for entidad, anterior in fuentes:
+        for entidad, anterior in sorted(fuentes, key=lambda f: int(f[0].dxf.handle, 16)):
```


### TAREA_4_HERRAMIENTAS


**A1. Borrar la rejilla (o un eje) deja los pilares vinculados a ejes inexistentes y EXPORTARBIM queda bloqueado**

```diff
--- a/arquitectura/grids.py
+++ b/arquitectura/grids.py
@@ class RegenerateGrid(Command):
             link = (copy.deepcopy(rec['grid_link']) if self.before_axes
                     else current_link(doc.doc, rec, byid))
-            if link['u'] not in byid or link['v'] not in byid:continue
+            if link['u'] not in byid or link['v'] not in byid:
+                # Eje borrado: el pilar queda libre en su sitio (un Deshacer lo revincula).
+                libre = {k: v for k, v in rec.items() if k != 'grid_link'}
+                if libre != m: commands.append(SetColumn(entity, libre))
+                continue
             e,mu=byid[link['u']];f,mv=byid[link['v']];p=intersect(e,f)
@@ def delete_grid(drawing,grid_id=None):
     if grid_id is None or (len(ids)==1 and grid_id in ids):
         objetivo=[e for e in list(msp) if e.dxf.layer==LAYER]
-        return SafeArchitecturalCommand('ARQ BORRAR REJILLA',[EraseCommand(objetivo)])
+        return SafeArchitecturalCommand('ARQ BORRAR REJILLA',[EraseCommand(objetivo),RegenerateGrid(snapshot(drawing))])
```


**A2. Un pilar vinculado conserva la marca de su intersección original al moverlo o copiarlo a otra intersección**

```diff
--- a/arquitectura/sync.py
+++ b/arquitectura/sync.py
@@ def sync_changes(drawing, tol=1e-9, notes=None, marcos=None):
         if m["id"] in seen:
             new["id"] = uuid.uuid4().hex
             new["copied_from"] = m["id"]
             if m['kind']=='slab':new['hole_ids']=[uuid.uuid4().hex for _ in range(max(0,len(e.paths)-1))]
             changed = True
+        if new.get('kind') == 'column' and new.get('grid_link') and (changed or m["id"] in seen):
+            from .grids import binding
+            enlace = binding(drawing, new['center'])
+            previo = new['grid_link']
+            if enlace and (enlace['u'], enlace['v']) != (previo['u'], previo['v']):
+                new['grid_link'] = enlace                  # cayó en otra intersección
+            elif enlace is None and m["id"] in seen:
+                new.pop('grid_link')                        # copia fuera de la rejilla
+                if notes is not None:
+                    notes.append(f"{new.get('name') or 'Pilar'}: copia fuera de la rejilla; sin vínculo")
```


**M1. LINEASAMURO (ventana) crea huecos con UUID nuevo en cada Rehacer y descarta huecos sin avisar**

```diff
--- a/arquitectura/convert_tools.py
+++ b/arquitectura/convert_tools.py
@@     def _convert(self, lo, hi):
+        import uuid
+        opening_ids = [uuid.uuid4().hex for _ in openings]   # fuera de la fábrica: estables al Rehacer
         def openings_cmd(_document):
             cmds = []
             for index,(k, pos, width, kind, hinge, face) in enumerate(openings):
                 wall = wall_cmds[k].entity
                 if wall is None:
-                    continue
+                    raise ValueError("Un muro reconocido no se creó; no se colocan sus huecos")
                 extra = {"side": 1 if face >= 0 else -1, "hinge": 1 if hinge > 0 else 0,
+                         "existing": opening_ids[index],
                          **recognition["attributes"][index]}
```


**M2. Copiar un eje de rejilla duplica su identidad: la rejilla deja de regenerarse y la exportación falla**

```diff
--- a/arquitectura/grids.py
+++ b/arquitectura/grids.py
@@ class RegenerateGrid(Command):
     def build(self,doc):
         from .frame import reconcile
+        commands=[]
+        vistos={}
+        for entidad,registro in sorted(axes(doc.doc),key=lambda z:int(z[0].dxf.handle,16)):
+            if registro['id'] in vistos:                      # copia nativa: nueva identidad
+                etiquetas={m['label'] for _e,m in axes(doc.doc) if m['grid_id']==registro['grid_id']}
+                nuevo={**registro,'id':uuid.uuid4().hex,'copied_from':registro['id'],
+                       'label':_siguiente_etiqueta(registro['label'],etiquetas)}
+                commands.append(SetAxis(entidad,endpoints(entidad),**{k:nuevo[k] for k in ('id','label','copied_from')}))
+            vistos[registro['id']]=entidad
+        if commands:
+            return SafeArchitecturalCommand('ARQ COPIA DE EJE',[*commands,RegenerateGrid(self.before_axes,self.before_centers)])
         validate_axes(doc.doc)
-        msp=doc.doc.modelspace();aa=axes(doc.doc);byid={m['id']:(e,m) for e,m in aa}
-        commands=[]
+        msp=doc.doc.modelspace();aa=axes(doc.doc);byid={m['id']:(e,m) for e,m in aa}
```


**M3. Copiar una vista (sección o alzado) duplica su identidad y ACTUALIZAR destruye una de las dos**

```diff
--- a/arquitectura/vistas_arq.py
+++ b/arquitectura/vistas_arq.py
@@ def actualizar(ctx, solo_obsoletas=False, identificadores=None):
     documento = require_document(ctx)
     existentes = vistas(documento.doc)
+    vistos = set()
+    for indice, (ancla, datos) in enumerate(sorted(existentes, key=lambda z: int(z[0].dxf.handle, 16))):
+        if datos['id'] in vistos:
+            raise ValueError(f"La vista «{datos.get('nombre')}» está copiada con la misma identidad; "
+                             "borre la copia y créela con SECCIONARQ/ALZADOARQ")
+        vistos.add(datos['id'])
```


**M4. UNIRMURO conserva las propiedades del primer muro y pierde sin avisar las del segundo**

```diff
@@ class UnirMuroTool(Tool):
             f1, f2 = _wall_frame(m1), _wall_frame(m2)
             if abs(f1.t - f2.t) > 1e-6:
                 raise ValueError("Los muros tienen distinto espesor")
+            from .esquemas_modelo import propiedades_clonado_muro as _props
+            distintas = sorted(k for k in set(_props(m1)) | set(_props(m2)) | {"height", "base"}
+                               if m1.get(k) != m2.get(k) and k not in ("name",))
+            if distintas:
+                raise ValueError("Los muros difieren en " + ", ".join(distintas)
+                                 + "; iguale sus propiedades antes de unirlos")
```


**M5. El reconocimiento de planos se salta bloques y entidades sin avisar**

```diff
--- a/arquitectura/vendor/walldetect.py
+++ b/arquitectura/vendor/walldetect.py
-def _safe(fn, *args) -> None:
+_OMITIDAS: list = []
+
+
+def _safe(fn, *args) -> None:
     try:
         fn(*args)
-    except Exception:  # noqa: BLE001 — one bad entity never stops the read
-        pass
+    except Exception as exc:  # noqa: BLE001 — one bad entity never stops the read
+        entidad = args[0] if args else None
+        _OMITIDAS.append(f"{getattr(entidad, 'dxftype', lambda: '?')()} "
+                         f"{getattr(getattr(entidad, 'dxf', None), 'handle', '?')}: {exc}")
@@
-    return {"segs": segs, "unit": unit}
+    omitidas, _OMITIDAS[:] = list(_OMITIDAS), []
+    return {"segs": segs, "unit": unit, "skipped": omitidas}
--- a/arquitectura/convert_tools.py
+++ b/arquitectura/convert_tools.py
@@ def _entities(drawing):
         try:
             parts = list(insert.virtual_entities())
-        except Exception:  # noqa: BLE001  (an unreadable block is skipped)
+        except Exception as exc:  # noqa: BLE001  (an unreadable block is skipped, and reported)
+            OMITIDOS.append(f"bloque {insert.dxf.name} ({insert.dxf.handle}): {exc}")
             return
```


**B1. Código muerto**

```diff
--- a/arquitectura/cabinets.py
+++ b/arquitectura/cabinets.py
-def clip_air(envelope, obstacles):
-    """Remove occupied envelopes using the same cell boundary engine as R16-3."""
-    ...
-    return {**envelope,'cells':cells,'faces':S.boundary(cells),
-            'volume':sum(P.area(p)*(hi-lo)for p,(lo,hi)in cells)}
```


**B2. Las órdenes heredadas PUERTA, VENTANA y ARMARIO siguen registradas, con nombres que se confunden con las BIM**

```diff
-TOOL_CLASSES = tuple(MuroCarasTool if t.name == "MURO" else PilarPerfilesTool if t.name == "PILAR" else t for t in TOOL_CLASSES) + (
+_SUSTITUTAS = {"MURO": MuroCarasTool, "PILAR": PilarPerfilesTool, "PUERTA": PuertaArqTool, "VENTANA": VentanaArqTool2}
+TOOL_CLASSES = tuple(_SUSTITUTAS.get(t.name, t) for t in TOOL_CLASSES) + (
```


**B3. La tabla de armarios reescribe todas las filas y redondea `altura_division`**

```diff
     for entidad, opciones in filas:
         registro = metadata(entidad)
+        if all(registro.get(k) == v for k, v in opciones.items()
+               if not (k == 'altura_division' and abs(v - registro.get(k, v)) <= 5e-7)):
+            continue                                  # fila sin cambios: no se reescribe
```


**B4. `MuroCarasTool._auto_reference` cae en silencio a la referencia configurada**

```diff
-        except Exception:  # noqa: BLE001
-            return self.reference
+        except (ValueError, KeyError, TypeError) as exc:
+            self.ctx.echo(f"MURO: cara automática no disponible ({exc}); se usa la referencia «{self.reference}».")
+            return self.reference
```


**B6. `legacy_tools.py`: dos capturas que ocultan errores**

```diff
-        except Exception:
+        except (AttributeError, TypeError, NotImplementedError):   # API de sombreado ausente
             self.ctx.echo("API hatch no disponible — generando relleno aproximado.")
```


### TAREA_5_UI


**M1 — Siete selectores de archivo ignoran `available()` / `sin_dialogos`**

```diff
--- a/arquitectura/bim_export.py
+++ b/arquitectura/bim_export.py
@@ def _choose_path(ctx):
     from .compat import dialog_parent
+    from .bim_dialogs import available
+    if not available(ctx):
+        ctx.echo('EXPORTARBIM: el selector requiere una ventana; indique una ruta o use -EXPORTARBIM.')
+        return None
     window = dialog_parent(ctx)
     try:
         from PySide6.QtWidgets import QApplication, QFileDialog
-        if QApplication.instance() is None:
-            ctx.echo('EXPORTARBIM: el selector requiere una ventana; indique una ruta o use -EXPORTARBIM.')
-            return None
```

```diff
--- a/arquitectura/biblioteca_termica.py
+++ b/arquitectura/biblioteca_termica.py
@@ def _elegir_fichero(ctx):
     try:
-        from PySide6.QtWidgets import QApplication,QFileDialog
-        if QApplication.instance() is None:
+        from .bim_dialogs import available
+        if not available(ctx):
             return None
+        from PySide6.QtWidgets import QFileDialog
```

```diff
--- a/arquitectura/catalogo_constructivo.py
+++ b/arquitectura/catalogo_constructivo.py
@@ def _elegir_ficheros(ctx):
     try:
-        from PySide6.QtWidgets import QApplication, QFileDialog
-        if QApplication.instance() is None:
+        from .bim_dialogs import available
+        if not available(ctx):
             return None
+        from PySide6.QtWidgets import QFileDialog
```

```diff
--- a/arquitectura/roundtrip.py
+++ b/arquitectura/roundtrip.py
@@ def sincronizar_arq(ctx,*args):
     from pathlib import Path
     from .compat import require_document,dialog_parent
-    from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox,QDialog,QVBoxLayout,QTableWidget,QTableWidgetItem,QComboBox,QDialogButtonBox
-    hay_ventana = QApplication.instance() is not None
+    from .bim_dialogs import available
+    hay_ventana = available(ctx)
+    if hay_ventana:
+        from PySide6.QtWidgets import QFileDialog,QMessageBox,QDialog,QVBoxLayout,QTableWidget,QTableWidgetItem,QComboBox,QDialogButtonBox
```


**M2 — `-BIBLIOTECAHE` no ofrece `he`, `zona`, `verano` ni `envolvente`**

```diff
--- a/arquitectura/linea_archivos.py
+++ b/arquitectura/linea_archivos.py
@@
             campos = [
                 opcion(
                     "accion",
                     "Biblioteca térmica",
-                    [(t.capitalize(), t) for t in ("estado", "importar", "buscar", "u")],
+                    [(t.capitalize(), t) for t in ("estado", "importar", "buscar", "u",
+                                                   "he", "zona", "verano", "envolvente")],
                 ),
-                texto("ruta", "Ruta del catálogo", lambda v: v["accion"] == "importar"),
-                texto("consulta", "Texto o composición", lambda v: v["accion"] in ("buscar", "u")),
+                texto("ruta", "Ruta del catálogo o del CSV",
+                      lambda v: v["accion"] in ("importar", "envolvente")),
+                texto("consulta", "Texto, composición o zona",
+                      lambda v: v["accion"] in ("buscar", "u", "he", "zona")),
                 opcion(
                     "posicion",
                     "Posición de la composición",
                     [("Vertical", ""), ("Techo", "techo"), ("Suelo", "suelo")],
-                    lambda v: v["accion"] == "u",
+                    lambda v: v["accion"] in ("u", "he"),
                 ),
             ]
@@ def _biblioteca(self, valores):
-        if accion == "importar":
+        if accion in ("importar", "envolvente"):
             if not valores["ruta"].strip():
-                raise ValueError("Indique la ruta del catálogo")
+                raise ValueError("Indique la ruta")
             biblioteca_he(self.ctx, accion, valores["ruta"])
-        elif accion in ("buscar", "u"):
+        elif accion in ("buscar", "u", "he", "zona"):
             consulta = valores["consulta"]
-            if accion == "u" and valores["posicion"]:
+            if accion in ("u", "he") and valores["posicion"]:
                 consulta += " / " + valores["posicion"]
-            biblioteca_he(self.ctx, accion, consulta)
+            biblioteca_he(self.ctx, accion, *([consulta] if consulta.strip() else []))
+        elif accion == "verano":
+            biblioteca_he(self.ctx, accion)
         else:
```


**B2 — El filtro global del tabulador no se desinstala**

```diff
--- a/arquitectura/tabulador.py
+++ b/arquitectura/tabulador.py
@@
     app = QApplication.instance()
     if app is None:
         return False
+    previo = getattr(app, "_arq_tab_filter", None)
+    if previo is not None and previo is not _FILTER:
+        app.removeEventFilter(previo)          # recarga del plugin
     if _FILTER is not None:
         _FILTER.services = services
         return True
@@
     _FILTER = _TabFilter(app)
     app.installEventFilter(_FILTER)
+    app._arq_tab_filter = _FILTER
```


**B3 — «Crear similar» de una puerta o ventana siempre arranca CARPINTERIA**

```diff
--- a/arquitectura/double_click.py
+++ b/arquitectura/double_click.py
@@ def crear_similar(ctx, entity):
     if tipo == 'opening':
         if datos.get('cabinet'):
             raise ValueError('El armario se define e inserta con ARMARIOBIM')
+        herramienta = {'door': 'PUERTAARQ', 'window': 'VENTANAARQ'}.get(
+            datos.get('type'), 'CARPINTERIA')
         from .paleta_arq import _medida_hueco
```


### TAREA_6_PUENTE_BIM


**A1 — La copia `arq_shared` exige `ezdxf`: sin él, la extensión no se registra**

```diff
--- a/arquitectura/incidencias_ejecucion.py
+++ b/arquitectura/incidencias_ejecucion.py
@@
-from ezdxf.lldxf.const import DXFError
+try:
+    from ezdxf.lldxf.const import DXFError
+except ImportError:  # copia arq_shared en IngeTrazo: no hay ezdxf ni errores DXF
+    class DXFError(Exception):
+        """Marcador: en IngeTrazo nunca se lanza."""
```


**A2 — Una defensa con capas se exporta como `IfcRailing` con `material_layers`, e IngeTrazo rechaza el contrato entero**

```diff
--- a/arquitectura/exchange.py
+++ b/arquitectura/exchange.py
@@ def wall_type_data(el, record, thickness, issues=None, *, lados=None):
     if layers:
         total=sum(float(t) for t,_ in layers)
         if abs(total-thickness)>5e-4:issues.append('Muro '+record['id']+': las capas no suman el espesor')
-        el['material_layers']=[{'thickness':float(t),'material':mat}for t,mat in layers]
+        if el.get('ifc_class', 'IfcWall') == 'IfcWall':
+            # IfcRailing/IfcCovering no admiten apilado de capas en el contrato
+            el['material_layers']=[{'thickness':float(t),'material':mat}for t,mat in layers]
         el['psets']['ARQ_Capas']={f'Capa {i}':f'{float(t):.3f} m {mat}'.strip()for i,(t,mat)in enumerate(layers,1)}
```


**M1 — La clave del modelo en IngeTrazo es el nombre del fichero: otro proyecto homónimo sustituye al primero**

```diff
--- a/ingetrazo_ext/_arqbim_sync.py
+++ b/ingetrazo_ext/_arqbim_sync.py
@@ def prepare(scene, incoming, data, model_key, definition):
     root = owners[0] if owners else None
+    if root is not None:
+        previo = ((scene.plugin_data.get('arquitectura') or {}).get('models') or {}).get(model_key) or {}
+        antes = ((previo.get('editing') or {}).get('origin') or {}).get('source_id')
+        ahora = (data.get('roundtrip') or {}).get('source_id')
+        if antes and ahora and antes != ahora:
+            raise ValueError('Ya hay otro proyecto importado como ' + model_key +
+                             '; renombre el .arqbim para importarlo como modelo distinto')
```


**M2 — Identidad posicional de los huecos de forjado: una edición nativa del sombreado cambia o intercambia sus GlobalId**

```diff
--- a/arquitectura/slabs.py
+++ b/arquitectura/slabs.py
@@ def read(entity, *, vincular=True):
     geo=region(loops[0],loops[1:]);out={**m,'outer':geo['outer'],'holes':geo['holes'],'base':zs[0]-float(m['thickness'])}
+    out['hole_ids']=_heredar_huecos(m.get('holes',[]),m.get('hole_ids',[]),geo['holes'])
     from .levels import bind
@@
+def _heredar_huecos(anteriores, ids, nuevos):
+    """Cada contorno conserva el id del contorno idéntico (soldado); los demás, id nuevo."""
+    from .geom.soldadura import Soldador
+    s = Soldador()
+    clave = lambda h: frozenset(s.indice((float(x), float(y), 0.0)) for x, y in h)
+    previos = {clave(h): i for h, i in zip(anteriores, ids)} if len(anteriores) == len(ids) else {}
+    return [previos.pop(clave(h), None) or uuid.uuid4().hex for h in nuevos]
```


**M3 — Los límites virtuales movidos en IngeTrazo no viajan en `.arqcambios`**

```diff
--- a/ingetrazo_ext/_arq_edit.py
+++ b/ingetrazo_ext/_arq_edit.py
@@ def estado_editable(app,key):
-    editing=(models[key]or{}).get('editing')
+    editing=(models[key]or{}).get('editing')
+    if editing and _virtuales_movidas(models[key]):
+        raise ValueError('Hay límites virtuales movidos en IngeTrazo y .arqcambios no los '
+                         'transporta. Reprodúzcalos en IngeCAD antes de exportar los cambios.')
@@
+def _virtuales_movidas(modelo):
+    """Los límites movidos en IngeTrazo no tienen campo en arqcambios v1."""
+    return (modelo.get('virtual_partitions') or []) != (modelo.get('virtual_partitions_origen') or [])
```

```diff
--- a/arquitectura/bim_export.py
+++ b/arquitectura/bim_export.py
@@ def avisos_limitaciones(datos):
-        avisos.append(f"{len(virtuales)} límites virtuales son referencias y no son "
-                      "editables en IngeTrazo (se omiten como objeto).")
+        avisos.append(f"{len(virtuales)} límites virtuales viajan como referencia: si se "
+                      "mueven en IngeTrazo, el cambio no vuelve por SINCRONIZARARQ.")
```


**M4 — `.arqcambios` escribe en el catálogo de IngeCAD tipos de carpintería que no existían**

```diff
--- a/arquitectura/roundtrip.py
+++ b/arquitectura/roundtrip.py
@@ def snapshot(drawing):
             catalog['opening'].append({'name':name,'type':r['type'],'cabinet':bool(r.get('cabinet')),
-              'values':{k:r[k]for k in M.OPEN_FIELDS if k in r}});known.add(name)
+              'values':{k:r[k]for k in M.OPEN_FIELDS if k in r},'derivado':True});known.add(name)
@@ def _steps(document,data,decisions):
-        values['wall_types']=cat['wall'];values['opening_types']=cat['opening']
+        values['wall_types']=cat['wall']
+        values['opening_types']=[t for t in cat['opening'] if not t.get('derivado')]
```


**B1 — `arquitectura_pending` sobrevive a la reimportación**

```diff
-                g.ext = {**copy.deepcopy(previous.ext or {}), **g.ext}
+                g.ext = {k: v for k, v in {**copy.deepcopy(previous.ext or {}), **g.ext}.items()
+                         if k not in ('arquitectura_pending', 'arquitectura_virtual_pending')}
```


**B8 — La reimportación no actualiza el nombre del grupo**

```diff
-                group.mesh,group.ext,group.ifc,group.layer = new.mesh,new.ext,new.ifc,new.layer
+                group.mesh,group.ext,group.ifc,group.layer,group.name = new.mesh,new.ext,new.ifc,new.layer,new.name
```
