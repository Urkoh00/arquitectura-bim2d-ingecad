# Auditoría · Tarea 4: herramientas de edición, conversión, documentación y heredadas

**Alcance: 77 módulos, 22 559 líneas.**

- Muros: `wall_tools`, `wall_operaciones`, `wall_constraints`, `wall_categories`, `muros_agarres`, `curve_tools`.
- Pilares, huecos, forjados y armarios: `column_tools`, `columns`, `opening_tools`, `slab_tools`, `cabinet_tools`, `cabinets`.
- Conversión de planos: `convert_tools`, `conversion_*`, `entrada_revisada`, `vendor/walldetect`.
- Mobiliario, documentación y vistas: `muebles*`, `memoria_*`, `vistas_*`, `perspectiva_*`, `cotas*`, `superficies*`.
- Rejilla e importación: `grids`, `grid_tools`, `importar_plantagen`.
- Heredadas: `legacy_*`.

**Modo: solo lectura.** No se ha modificado ningún `.py`. Los parches son propuestas en `diff`.

**Método:**

1. **Código muerto.** Para cada función o clase de primer nivel, conté sus referencias por nombre en todo el repositorio, separando las de producción y las de `tests/`. Después crucé el resultado con el registro de órdenes `TOOL_CLASSES` de `__init__.py`.
2. **Excepciones.** Inventario de los 49 `except Exception` del alcance, clasificados según si avisan, deshacen y relanzan, o callan.
3. **Edición, borrado y copia.** Seguí el ciclo de vida de cada vínculo entre elementos: `grid_link` (pilar → eje), `wall_id` (hueco → muro), `view_id` (vista), y la identidad de los huecos que se crean en orden diferida (`DeferredCommand`). Lo contrasté con `sync.sync_changes`, `frame.transform_record` y los `KINDS` de `reactor.py`, que deciden qué tipos reciben identidad nueva al copiar.
4. **Sin pruebas ejecutadas.** IngeCAD y ezdxf no están instalados, así que no se ha ejecutado `pytest`. Las afirmaciones salen de leer el código, citando ficheros y líneas. Lo que depende del host se marca como «pendiente de verificar».

## Resumen

| Gravedad | Nº | Hallazgos |
|---|---|---|
| CRÍTICO | 0 | — |
| ALTO | 2 | A1: borrar la rejilla deja pilares con vínculos colgantes y bloquea EXPORTARBIM. A2: mover o copiar un pilar vinculado conserva la marca de su intersección original. |
| MEDIO | 5 | M1: LINEASAMURO crea huecos con UUID nuevo en cada Rehacer y descarta huecos sin avisar. M2: copiar un eje de rejilla duplica su identidad. M3: copiar una vista duplica su identidad y ACTUALIZAR destruye una de las dos. M4: UNIRMURO pierde sin avisar las propiedades del segundo muro. M5: el reconocimiento de planos se salta bloques y entidades sin avisar. |
| BAJO | 7 | B1–B7 (código muerto, órdenes heredadas, excepciones de vista previa y otras) |

**Lo que se ha verificado y está bien:**

- **BORRATRAMO, PARTEMURO y DIVIDEMURO** (`wall_tools.split_wall`):
  - El tramo anterior conserva la identidad del muro; el posterior recibe un `create_wall` que clona las propiedades del esquema (`esquemas_modelo.propiedades_clonado_muro`).
  - Los huecos del tramo posterior se recolocan con su misma identidad (`_rehost` con `existing=d["id"]`).
  - Si hay una carpintería en el tramo que se quiere quitar, la operación se detiene.
- **ESTIRAMURO y PIVOTAMURO** (`wall_operaciones.reshape_wall`): los huecos conservan su distancia al extremo fijo, y la orden falla si alguno queda fuera del muro.
- **MOVERCARP:** comprueba que el hueco cabe entre sus referencias, tanto con clic como con distancia tecleada (`temp_dims.placement_from_distance`).
- **Agarres de muro** (`muros_agarres.CambioAgarreMuro`): construye la transacción después de la vista previa nativa y arrastra las esquinas coincidentes de muros rectos del mismo nivel.
- **`VistaArq.do` y `PlanoMemoria.do`:** los `except Exception` recogen lo creado a medias, deshacen y relanzan. No silencian nada.
- **Copia de muros, pilares, huecos, recintos, forjados y mobiliario:** `sync.sync_changes` da identidad nueva a la copia, con el orden de manejadores como criterio estable, y anota `copied_from`.
- **`importar_plantagen`:** exige metros y hace una sola transacción. El `except Exception` (l. 73) informa al usuario.
- **Excepciones:**

| Categoría | Nº | Ejemplos |
|---|---|---|
| Informan al usuario (`echo`) y la orden sigue | 31 | `wall_tools` (BORRATRAMO, UNIRMURO, MURO…), `column_tools`, `opening_tools._edit`, `convert_tools` |
| Deshacen y relanzan | 4 | `vistas_arq.py:325`, `memoria_plano.py:227`, `legacy_tools.py:62` y `:114` |
| Solo vista previa o atajos de Qt (devuelven `[]` o `None`) | 9 | `opening_tools.py:555/698/828/949/958`, `wall_tools.py:254/264/540/553` |
| **Callan con efecto en el resultado** | 5 | `wall_tools.py:486` (B4), `convert_tools.py:111` y `vendor/walldetect.py:159` (M5), `cotas.py:215/220` (B5), `legacy_tools.py:980` (B6) |

---

## ALTO

### A1. Borrar la rejilla (o un eje) deja los pilares vinculados a ejes inexistentes y EXPORTARBIM queda bloqueado

**Dónde:**
- `grids.py`, `delete_grid()` (l. 317-334).
- `grids.py`, `RegenerateGrid.build()` (l. 236-246, `if link['u'] not in byid …: continue`).
- `grids.py`, `contract()` (l. 381-391), llamado por `exchange.py:516`.

**Causa raíz.** Ningún paso del borrado retira el `grid_link` de los pilares:

1. `delete_grid`, cuando hay una sola rejilla, borra todas las entidades de la capa `LAYER`. Su docstring lo dice: «no toca … los pilares vinculados».
2. Con varias rejillas, añade `RegenerateGrid`, que **salta en silencio** (`continue`) los pilares cuyo vínculo apunta a ejes que ya no existen.
3. Lo mismo ocurre con un ERASE nativo de un eje, porque `GridReactor` también acaba en `RegenerateGrid`.
4. Al exportar, `exchange.build` llama a `grids.contract`, que lanza este error: `ValueError('Un pilar conserva un vínculo con ejes ausentes o paralelos; repare la rejilla antes de exportar')`.

**Impacto en el flujo IngeCAD → `.arqbim` → IngeTrazo → IFC:**
- Una orden del propio plugin (BORRAR REJILLA) deja el dibujo **imposible de exportar**.
- No hay ninguna orden de «reparar» que quite el vínculo. El usuario tiene que editar cada pilar a mano, o deshacer el borrado.

**Parche.** Cuando faltan los ejes, el vínculo se retira dentro de la misma transacción, de modo que Deshacer lo restaura:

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

Con la lista de ejes vacía, `RegenerateGrid.build` no llega a la marca de sincronización, porque está protegida por `if aa:` (l. 304).

### A2. Un pilar vinculado conserva la marca de su intersección original al moverlo o copiarlo a otra intersección

**Dónde:**
- `frame.py`, `transform_record()`, rama `column` (l. 238-280): transforma `center`, pero no `grid_link`.
- `sync.py`, `sync_changes()` (l. 85-93): la copia recibe `id` nuevo y `copied_from`, y **hereda `grid_link` tal cual**.
- `grids.py`, `current_link()` (l. 110-121): recalcula el desfase, pero la marca (`mark`) sale siempre de `link['u']` y `link['v']`.

**Causa raíz.** El vínculo se guarda con los identificadores de los ejes (`u` y `v`) y un desfase local. Al mover el pilar, el sistema lo interpreta siempre como «desplazamiento manual respecto a la misma intersección». Ese es el comportamiento buscado para pequeños ajustes (comentario en `RegenerateGrid.build`, l. 249).

Pero un pilar copiado de A-1 a B-2 se queda vinculado a A-1 con un desfase de una crujía, y pasa esto:
1. Al exportar se escribe `Pset_ColumnCommon.Reference = "A-1"` y el nombre «Pilar [A-1]» (`exchange.py:426-433`).
2. Al mover el eje A, `RegenerateGrid` **desplaza también el pilar que está en B-2**.

**Impacto:**
- El IFC lleva una referencia de rejilla equivocada, sin aviso.
- La geometría cambia de forma inesperada al editar ejes.
- Se puede producir al copiar en matriz (COPY o ARRAY), que es lo habitual en una estructura de pilares.

**Parche.** Si tras la transformación el centro del pilar cae sobre otra intersección, se revincula a ella. Si es una copia que no cae sobre ninguna intersección, se suelta:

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

Este `seen` es el conjunto de identificadores **antes** de añadir el actual, así que la condición se evalúa antes de `seen.add(new["id"])`. Si un pilar movido sigue cerca de su propia intersección (dentro de la tolerancia de `binding`, 0,02), conserva su vínculo y su desfase.

**Pendiente de verificar en el host:** que `sync_changes` se ejecute después de COPY y de ARRAY también en pilares que no tienen ARQMARCO (el código de `seen` así lo indica).

---

## MEDIO

### M1. LINEASAMURO (ventana) crea huecos con UUID nuevo en cada Rehacer y descarta huecos sin avisar

**Dónde:** `convert_tools.py`, `LineasAMuroTool._convert()`, función interna `openings_cmd` (l. 868-886).

**Causa raíz:**
- `DeferredCommand` **vuelve a construir** su orden en cada Rehacer, porque las entidades de muro se recrean.
- `openings_cmd` llama a `create_opening(...)` sin `existing=`, y `architectural_v10.opening_record` (l. 123) genera entonces `uuid4()`.
- La misma conversión en `conversion_plan.commit` (l. 632-647) **ya está corregida**: reserva `opening_ids` fuera de la fábrica y lo justifica en un comentario. Las dos rutas de confirmación están duplicadas y han divergido (deuda de coautoría).
- Además, `if wall is None: continue` (l. 873) descarta un hueco sin contarlo ni avisar.

**Impacto:** con Deshacer y Rehacer después de LINEASAMURO, todos los huecos reconocidos cambian de identidad, y con ella su GlobalId en IFC. Se rompen las marcas de carpintería (`memoria_*`), las vistas y cualquier referencia externa.

**Parche:**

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

**Recomendación estructural:** que `_convert` construya un `plan` y delegue en `conversion_plan.commit`, para que haya una sola ruta de confirmación.

### M2. Copiar un eje de rejilla duplica su identidad: la rejilla deja de regenerarse y la exportación falla

**Dónde:**
- `reactor.py:28`: `KINDS` no incluye `grid_axis`.
- `sync.py:33`: tampoco.
- `grids.validate_axes()` (l. 123-131).

**Causa raíz:**
- Una COPY nativa de un eje conserva su XDATA, incluidos `id`, `grid_id` y `label`.
- Ninguna sincronización asigna identidad nueva a `grid_axis`.
- `GridReactor` detecta el cambio, porque `snapshot` es un diccionario por `id` y la copia sobrescribe al original. Ejecuta entonces `RegenerateGrid.build`, que empieza con `validate_axes` y lanza `'Identidad de eje duplicada; no copie ejes sin crear otra rejilla'`.

**Impacto:**
- La rejilla deja de regenerarse (cotas, burbujas, pilares vinculados).
- `exchange.build` → `grids.contract` → `validate_axes` también falla, así que **no se exporta**.
- Copiar es una edición CAD básica, y el error solo indica qué no hacer.

**Parche** (dar identidad y etiqueta nuevas a la copia, como hace `sync` con los demás tipos):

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

Faltan dos piezas, que hay que comprobar:
- `_siguiente_etiqueta` no existe; se crearía a partir de `letter` y del prefijo y sufijo que ya hay en `grids.py`.
- Hay que confirmar que `SetAxis` acepta cambiar `id` y `label` (su constructor recibe `**changes`).

**Alternativa mínima:** declarar la copia de ejes como no admitida y que `GridReactor` borre la copia con un aviso, en lugar de dejar el dibujo bloqueado.

### M3. Copiar una vista (sección o alzado) duplica su identidad y ACTUALIZAR destruye una de las dos

**Dónde:**
- `vistas_arq.py`, `VistaArq.__init__` (l. 133: `self.grupo = "ARQVISTA_" + id`).
- `vistas_arq.py`, `VistaArq.do` (l. 288-289: `anteriores` = todo lo que tenga `view_id == id`).
- `vistas_arq.py`, `actualizar()` (l. 377-400).

**Causa raíz:**
- `arq_view` tampoco está en los `KINDS` de `reactor` ni de `sync`, así que una COPY del ancla y su dibujo conserva `id` y `view_id`.
- `actualizar` crea un `VistaArq` por cada ancla.
- El primero retira el dibujo de **las dos** vistas y redibuja la suya. El segundo toma como `anteriores` lo que acaba de dibujar el primero (mismo `view_id`), lo retira y dibuja la suya.
- Además, las dos comparten el grupo `ARQVISTA_<id>`.

**Impacto:** después de ACTUALIZAR solo queda dibujada una vista, sin aviso, y el grupo mezcla anclas. La documentación gráfica pierde una vista.

**Parche** (identidad nueva para una vista copiada antes de actualizar):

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

Esta guarda evita la pérdida. La solución completa es la misma que en M2: añadir `arq_view` a la sincronización de copias.

### M4. UNIRMURO conserva las propiedades del primer muro y pierde sin avisar las del segundo

**Dónde:** `wall_tools.py`, `UnirMuroTool.on_point()` (l. 1480-1530) y `_join_curved()` (l. 1532-1573).

**Causa raíz:** para unir los muros solo se comprueban espesor, paralelismo y eje común. Altura, base, nivel (`level_id`), restricción de altura (`height_constraint`, `top_level_id`, `roof_id`…), tipo, capas, `wall_category` y `cara_exterior` del segundo muro se descartan al borrarlo.

**Impacto:**
- Unir un muro de 3,00 m con otro «hasta cubierta», o de otra planta, produce un muro único con los datos del primero. El tramo que venía del segundo cambia de altura y de categoría térmica.
- Las mediciones IFC (GrossVolume) y el informe DB-HE cambian sin que el usuario lo haya pedido.

**Parche:**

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

Se aplica lo mismo en `_join_curved`.

### M5. El reconocimiento de planos se salta bloques y entidades sin avisar

**Dónde:**
- `convert_tools.py:111`: `_entities.walk`, `except Exception: return`.
- `vendor/walldetect.py:156-160`: `_safe`, `except Exception: pass`, aplicado a **cada entidad de primer nivel**, incluido todo un INSERT con sus bloques anidados (l. 152).

**Causa raíz:** un bloque con una entidad que ezdxf no puede descomponer (`virtual_entities`), o un error de geometría en un nivel profundo, descarta el bloque **entero** sin contarlo.

**Impacto:**
- LINEASAMURO o la conversión por evidencias producen un modelo con muros o huecos de menos.
- El informe de reconocimiento (`recognition["warnings"]`) no lo menciona, y el usuario da por bueno un plano incompleto.

**Parche** (contar y avisar):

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

El llamador vuelca `OMITIDOS` y `skipped` en `recognition["warnings"]`. Al ser un módulo `vendor/`, el cambio debe mantener su API pública.

---

## BAJO

### B1. Código muerto

| Elemento | Situación | Propuesta |
|---|---|---|
| `legacy_tools.MuroTool` (l. 221-374) y `legacy_tools.PilarTool` (l. 375-444) | Se registran en `TOOL_CLASSES` (`__init__.py:56`), pero la l. 95 las **sustituye** por `MuroCarasTool` y `PilarPerfilesTool`. No se pueden alcanzar; solo se exportan en `__all__`. | Eliminarlas, o dejar un alias si una dependencia externa las importa. |
| `columns.PilarBimTool` (l. 35-70) | Se importa en `__init__.py:65` pero no se registra. `tests/ruff_admitido.json:39` lo tiene aceptado como «imported but unused». | Eliminar la clase y la entrada de `ruff_admitido`. |
| `cabinets.clip_air` (l. 656-672) | No tiene **ninguna** referencia (ni en tests). Depende de `geom.solids._minus`, que es privada. | Eliminarla. |
| `convert_tools.entities_in_rect` (l. 397) | Solo la usan los tests; producción usa `indexed_entities`. | Moverla a los tests como utilidad, o documentarla como API. |
| `memoria_carpinteria.renombrar` (l. 322) | Solo la usan los tests: renombrar una marca de carpintería no está conectado a ninguna orden ni ficha. | Conectarla a MEMORIACARP o retirarla. |
| `importar_plantagen.importar_datos` (l. 25) | Solo la usan los tests. La orden usa `importar_archivo`. | Si es la API para IngeTrazo u otro programa, documentarla. Si no, dejarla interna. |

```diff
--- a/arquitectura/cabinets.py
+++ b/arquitectura/cabinets.py
-def clip_air(envelope, obstacles):
-    """Remove occupied envelopes using the same cell boundary engine as R16-3."""
-    ...
-    return {**envelope,'cells':cells,'faces':S.boundary(cells),
-            'volume':sum(P.area(p)*(hi-lo)for p,(lo,hi)in cells)}
```

### B2. Las órdenes heredadas PUERTA, VENTANA y ARMARIO siguen registradas, con nombres que se confunden con las BIM

**Dónde:** `legacy_tools.py`, l. 445-568.

**Qué hacen:**
- Dibujan primitivas **sin identidad BIM** en las capas `ARQ-PUERTAS`, `ARQ-VENTANAS` y `ARQ-ARMARIOS` (la leyenda de `leyenda_cad` las presenta como carpinterías).
- Cada primitiva es un `ctx.execute` independiente (`legacy_support._execute_entity`): una puerta de 1 hoja son 11 pasos de Deshacer.

**Por qué importa:**
- Conviven con PUERTAARQ, VENTANAARQ y ARMARIOBIM.
- Un usuario que escriba PUERTA obtiene un símbolo que no se exporta a IFC ni computa en la memoria.

**Propuesta:** quitarlas de `TOOL_CLASSES` (menú «Herramientas antiguas» solo bajo perfil heredado), o redirigir PUERTA a PUERTAARQ como ya se hace con MURO y PILAR en `__init__.py:95`.

```diff
-TOOL_CLASSES = tuple(MuroCarasTool if t.name == "MURO" else PilarPerfilesTool if t.name == "PILAR" else t for t in TOOL_CLASSES) + (
+_SUSTITUTAS = {"MURO": MuroCarasTool, "PILAR": PilarPerfilesTool, "PUERTA": PuertaArqTool, "VENTANA": VentanaArqTool2}
+TOOL_CLASSES = tuple(_SUSTITUTAS.get(t.name, t) for t in TOOL_CLASSES) + (
```

Habría que comprobar que no queden nombres duplicados en `TOOL_CLASSES` después de la sustitución.

### B3. La tabla de armarios reescribe todas las filas y redondea `altura_division`

**Dónde:** `cabinets.aplicar_tabla` (l. 529-567) y `tabla_armarios` (l. 570-618).

**Qué pasa:**
1. Se genera un `opening_change` para **cada** fila, aunque no haya cambiado, y en los armarios de nicho se vuelve a ejecutar `ajustar_frente`. Cambiar una fila puede reajustar los frentes de todas.
2. `QDoubleSpinBox.setDecimals(6)` y `setRange(0.06, 1000)` redondean y limitan el valor leído, aunque el usuario no lo toque.

**Parche:**

```diff
     for entidad, opciones in filas:
         registro = metadata(entidad)
+        if all(registro.get(k) == v for k, v in opciones.items()
+               if not (k == 'altura_division' and abs(v - registro.get(k, v)) <= 5e-7)):
+            continue                                  # fila sin cambios: no se reescribe
```

### B4. `MuroCarasTool._auto_reference` cae en silencio a la referencia configurada

**Dónde:** `wall_tools.py:486`.

**Qué pasa:** si falla `walls_in` (XDATA corrupta en cualquier muro), devuelve `self.reference` sin avisar. A diferencia de las demás capturas de vista previa, esta decide la **geometría creada**: `on_point` la usa en la l. 608. El muro nuevo queda en la cara contraria, desplazado su espesor.

```diff
-        except Exception:  # noqa: BLE001
-            return self.reference
+        except (ValueError, KeyError, TypeError) as exc:
+            self.ctx.echo(f"MURO: cara automática no disponible ({exc}); se usa la referencia «{self.reference}».")
+            return self.reference
```

### B5. `cotas.py:213-222`: el `undo` ignora que no se pueda borrar el estilo o la capa de cota

**Qué pasa:** `except Exception: pass` deja en el dibujo un `DIMSTYLE` o una capa huérfanos cuando siguen en uso, por ejemplo una cota que el usuario hizo con ese estilo.

**Propuesta:** comprobar si están en uso antes de borrarlos, como ya hace `vistas_arq.undo`, y capturar solo `DXFTableEntryError`/`ValueError`.

### B6. `legacy_tools.py`: dos capturas que ocultan errores

- **TRAMA (l. 980).** Cualquier error, incluida una capa bloqueada o un fallo de transacción, se presenta como «API hatch no disponible» y dibuja un relleno aproximado.
- **HIPERVINCULO (l. 1044).** `os.path.basename` no lanza nunca con `str`, así que esa guarda es código muerto.

```diff
-        except Exception:
+        except (AttributeError, TypeError, NotImplementedError):   # API de sombreado ausente
             self.ctx.echo("API hatch no disponible — generando relleno aproximado.")
```

### B7. `superficies.AreaTableCommand.do`: un fallo a mitad del primer dibujo deja entidades sueltas

**Qué pasa:** si `add_text` o `set_placement` fallan después de crear líneas, `made` queda a medias y `creada=False`. La transacción externa deshace lo que conoce (`self.made`), pero el borrado previo (`self.erase`) ya se ha ejecutado.

**Propuesta:** envolver el cuerpo en `try`/`except`, llamar a `self.undo(document)` y relanzar, como hacen `VistaArq` y `PlanoMemoria`.

---

## Pendiente de verificar con el host

1. Qué hace IngeCAD cuando el comando que devuelve un reactor (`GridReactor.react`) lanza `ValueError`: si deshace la orden del usuario o solo informa (afecta a M2).
2. Que `sync_changes` se ejecute después de ARRAY nativo (A2).
3. Si alguna integración externa importa `legacy_tools.MuroTool`, `PilarTool` o `columns.PilarBimTool` (B1).
4. Que `SetAxis` admita cambiar `id` y `label` (parche de M2).
