# Tarea 6 — Auditoría del puente BIM IngeCAD ↔ IngeTrazo (solo lectura)

**Alcance:**
- `arquitectura/exchange.py`, `bim_export.py`, `roundtrip.py`, `roundtrip_model.py`, `sync.py`, `unidades_exportacion.py`, `version_ingetrazo.py`.
- Todo `ingetrazo_ext/`: `__init__.py`, `arquitectura_bim.py`, `_arqbim_sync.py`, `_arq_edit.py`, `_arq_virtuales.py`, `_arq_virtuales_escena.py`, `_arq_revision.py`, `_arq_metrado.py`, `_arq_presentacion.py`.
- La copia `arq_shared/` que genera `scripts/bundle_roundtrip.py`.

**Objetivos:**
- Que toda clase IFC, Pset, unidad, hueco y relación espacial llegue íntegra a IngeTrazo.
- Que el retorno `.arqcambios` no corrompa identidades en IngeCAD.

**Método:**
- Lectura completa de los ficheros.
- Análisis estático del cierre de imports de `arq_shared`.
- Cinco reproducciones ejecutables con stubs de `core` (anexo A).
- No se ha modificado ningún `.py`. La copia `arq_shared` se generó en el scratchpad, no en el repositorio.

## Resumen

| Gravedad | Nº | Hallazgos |
|---|---|---|
| CRÍTICO | 0 | — (A1 lo sería si IngeTrazo no incluye ezdxf; ver «Pendiente») |
| ALTO | 2 | A1 `arq_shared` exige ezdxf y la extensión no llega a registrarse; A2 una defensa con capas hace que IngeTrazo rechace el contrato entero |
| MEDIO | 4 | M1 clave de modelo = nombre del fichero; M2 identidad posicional de los huecos de forjado; M3 los límites virtuales movidos en IngeTrazo no vuelven; M4 tipos de carpintería sintéticos se escriben en el catálogo de IngeCAD |
| BAJO | 9 | B1–B9 |

**Veredicto.** En el camino feliz, el contrato transporta íntegros clases, Psets, unidades, huecos y planta. Lo comprueban dos veces:
- el validador de la extensión;
- la relectura del IGZ con `check_scene`.

En el retorno `.arqcambios`, `edit_wall`/`edit_opening` conservan las identidades de IngeCAD; no se ha encontrado ninguna vía que las corrompa. Los defectos son de dos tipos:
- **Disponibilidad:** el contrato o la extensión se rechazan enteros (A1, A2).
- **Identidad de segundo orden:** huecos de forjado (M2), modelos homónimos (M1) y catálogo (M4).

## Verificaciones positivas

1. **Identidad IFC estable.**
   - `exchange.ifc_guid` deriva el GlobalId del UUID persistente; los ids que no son UUID usan `uuid5`, así que también son estables.
   - Los objetos derivados tienen identidad determinista: `-hueco`, `-techo`, `-cuerpo`, `-rec`, `-ais-<uuid5>`.
   - Hay dos guardas de unicidad global:
     - `build`, l.505-515, sobre elementos y huecos;
     - `validate_contract`, sobre elementos, huecos, niveles v3 y particiones virtuales.
2. **Clases.**
   - Todas las clases que emite el exportador están en `allowed` de la extensión: IfcWall, IfcRailing, IfcColumn, IfcCovering, IfcDoor, IfcWindow, IfcSpace, IfcSlab, IfcRoof, IfcBeam, IfcMember e IfcBuildingElementProxy.
   - El mobiliario viaja como proxy con `ARQ_Mobiliario.ClaseIFCDeclarada`, y `bim_export.avisos_limitaciones` lo avisa. No se inventa una clase.
3. **Psets.**
   - Llegan completos a `group.ifc["psets"]` y a `group.ext["arquitectura"]`, que es el registro entero menos las caras.
   - El bloque `delivery` para el escritor IFC filtra por las reglas del anfitrión (`_entrega_ifc`). Es una limitación aguas arriba documentada en `aviso_ifc`, no una pérdida del contrato.
4. **Unidades.**
   - `"units": "m"` se exige en los dos extremos.
   - La conversión desde milímetros (`copia_en_metros`) trabaja sobre una copia profunda:
     - escala las entidades, los registros reconciliados y las dos claves de `rootdict` (`ARQ_BIM_LEVELS`, `ARQUITECTURA_PARAMETROS`), que son las únicas que existen;
     - cambia la huella documental.
   - La procedencia viaja en `source_insunits`.
5. **Huecos.**
   - Por cada hueco de muro viajan `id`, `guid`, `kind`, medidas y caras.
   - El validador comprueba:
     - que el hueco está dentro del muro, también en muros curvos;
     - que está bajo su altura;
     - la relación `fills` (GUID del vacío) ↔ `host` (muro).
   - `_etiqueta_hueco` distingue nicho (RECESS) de hueco pasante.
6. **Relación espacial.**
   - Hay `storey` por nombre y, en el contrato v3, por `level_id`/`guid`, validado contra el catálogo (`Referencia de nivel incoherente`).
   - La relación recinto ↔ armario viaja en `params.space_ids` y `ARQ_Armario.Recintos`.
7. **Retorno sin corrupción de identidad.**
   - `roundtrip.snapshot`:
     - rechaza los registros copiados sin reidentificar;
     - rechaza las identidades duplicadas.
   - `conflicts` exige el mismo `$FINGERPRINTGUID` y compara la huella de la revisión y cada registro `before`.
   - `accept` valida en un clon con `roundtrip_model.propose` y reproduce los pasos.
   - Después reenlaza cada orden a la entidad viva por id, en un único `SafeArchitecturalCommand`.
   - `edit_wall`/`edit_opening` conservan `id` (`existing=d['id']`).
   - La variante `-SINCRONIZARARQ` ofrece exactamente las mismas decisiones que el diálogo.
8. **Sin `round()` en la geometría.**
   - La extensión suelda con `geom/soldadura` (`_soldador`) para cerrar sólidos, medir huecos y ocultar costuras.
   - Los únicos `round()` están en valores de Pset (B7).
9. **Relectura.** `to_igz` guarda el IGZ, lo relee con el lector oficial y `check_scene` comprueba:
   - las identidades;
   - la estanqueidad;
   - el volumen, con una cota float32 explícita.
10. **Aislamiento.** `exchange`, `roundtrip_model`, `unidades_exportacion` y `version_ingetrazo` no importan PySide6 ni `core` en el nivel de módulo. `version_ingetrazo.detectar` lee la versión por AST, sin ejecutar código.

---

## ALTO

### A1 — La copia `arq_shared` exige `ezdxf`: sin él, la extensión no se registra

**Ubicación:**
- `ingetrazo_ext/arquitectura_bim.py`, `setup`, l.1076: importa `.recintos_virtuales`.
- Cadena de imports:

| Fichero | Línea | Import |
|---|---|---|
| `recintos_virtuales.py` | l.9 | `from . import superficies_calculo` |
| `superficies_calculo.py` | l.5 | `from .incidencias_ejecucion import …` |
| `incidencias_ejecucion.py` | l.9 | `from ezdxf.lldxf.const import DXFError` |

**Causa raíz:**
- `scripts/bundle_roundtrip.py` declara que copia «módulos sin dependencias del anfitrión».
- `incidencias_ejecucion` (incluido en `FILES`) importa ezdxf en cabecera, solo para añadir `DXFError` a `ERRORES_DATOS`.
- Las pruebas no lo detectan porque se ejecutan con ezdxf instalado.

El análisis estático del cierre de imports de los 58 ficheros copiados confirma que este es el único import externo en el nivel de módulo en el camino de `setup`. El resto de imports externos o ausentes son perezosos y pertenecen a ramas exclusivas de IngeCAD.

**Impacto real:**
- En un IngeTrazo cuyo intérprete no tenga ezdxf, `setup(app)` lanza `ModuleNotFoundError` en la l.1076.
- Eso ocurre **antes** de `app.add_file_opener(SUFFIX, open_arqbim)` (l.1084). No se registra el abridor `.arqbim`, ni el menú, ni el panel de propuestas.
- Todo el puente `IngeCAD -> .arqbim -> IngeTrazo -> IFC` queda inutilizable.
- Reproducido en el anexo A.1: `roundtrip_model`, `exchange`, `perfiles` y `version_ingetrazo` cargan bien; `recintos_virtuales` falla.

**Parche:**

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

**Test sugerido (`tests/test_arq_shared_sin_ezdxf.py`):**
1. Generar `bundle(tmp_path)`.
2. Instalar un `MetaPathFinder` que rechace `ezdxf`.
3. Cargar el paquete igual que `_arq_edit.shared()`.
4. Importar `recintos_virtuales`, `roundtrip_model` y `exchange`.

El script del anexo A.1 sirve de base.

### A2 — Una defensa con capas se exporta como `IfcRailing` con `material_layers`, e IngeTrazo rechaza el contrato entero

**Ubicación:** `arquitectura/exchange.py`.
- `build`, l.296-307: la clase sale de `defensas.ifc` y la barandilla o balaustrada es `IfcRailing`.
- `build`, l.350: llama a `wall_type_data` para cualquier muro.
- `wall_type_data`, l.567-571: escribe `el['material_layers']` sin mirar la clase.

**Causa raíz:**
- `wall_type_data` se escribió para `IfcWall`.
- La categoría «defensa» se añadió después y reutiliza el mismo camino.
- `edit_wall(wall_category='defensa')` conserva las capas: `esquemas_modelo.limpiar` solo retira `defense_type`/`void_ratio`.
- El panel de IngeTrazo también puede cambiar `wall_category`, que está en `WALL_FIELDS`.
- `integrity.audit` no lo detecta.

**Impacto real:**
- `validate_contract` aplica `ONLY_FOR["material_layers"] = {"IfcWall"}` y rechaza **todo** el `.arqbim`: «IfcRailing Barandilla: «material_layers» solo es válido en IfcWall».
- EXPORTARBIM informa de éxito. IngeTrazo no importa nada.
- Basta con reclasificar como barandilla un muro tipificado (anexo A.2).

**Parche:**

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

La información de capas se conserva en `ARQ_Capas` y en `params.wall_type`. Test sugerido: el del anexo A.2, invertido.

---

## MEDIO

### M1 — La clave del modelo en IngeTrazo es el nombre del fichero: otro proyecto homónimo sustituye al primero

**Ubicación:** `ingetrazo_ext/arquitectura_bim.py`, `open_arqbim`, l.1031 (`Path(path).name`), y `_arqbim_sync.prepare`, l.70-117.

**Causa raíz:**
- `model_key` identifica el contenedor por el nombre del fichero.
- `prepare` trata cualquier contrato con esa clave como una nueva revisión del mismo modelo:
  - los hijos de origen que no vienen se retiran (`root.adopt(children)`);
  - `models[model_key]` se sobrescribe.
- El nombre por defecto de EXPORTARBIM sin ruta de documento es `arquitectura.arqbim` (`bim_export._choose_path`).

**Impacto real:**
- Importar en el mismo documento un segundo proyecto con el mismo nombre de fichero:
  - borra en silencio las mallas del primero (anexo A.3: `['muroa1','muroa2']` pasa a `['murob1']`);
  - borra su definición y sus propuestas no exportadas.
- Es deshacible, pero sin aviso. El IFC posterior pierde el primer edificio.

**Parche:** contrastar la identidad documental del origen.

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

### M2 — Identidad posicional de los huecos de forjado: una edición nativa del sombreado cambia o intercambia sus GlobalId

**Ubicación:** `arquitectura/slabs.py`.
- `read`, l.60-66: los huecos salen en el orden de los `paths` del HATCH.
- `validate`, l.40-43:
  - si cambia el número de huecos, regenera **todos** los ids con `uuid5(id:hole:i)`;
  - si no cambia, los empareja por posición.
- `elements`, l.125: `zip(geo['holes'], m['hole_ids'])`.

**Causa raíz:**
- Solo la orden del plugin (`EditSlab`, l.90-92) hereda los ids por geometría.
- La lectura de un sombreado editado con las herramientas nativas de IngeCAD empareja por índice.

**Impacto real (anexo A.4):**
- **Borrar el contorno de un hueco:** los huecos que quedan reciben otro id. Su `IfcOpeningElement` cambia de GlobalId en cada exportación (`30KjIiykf5…` pasa a `3GdqUh_jvI…`).
- **Sustituir un contorno por otro en la misma posición del recorrido:** el hueco nuevo **hereda** la identidad del antiguo.
- Para IngeTrazo y el IFC, un hueco distinto pasa por ser el mismo. La trazabilidad de la revisión se rompe sin error.

**Parche:** heredar por geometría soldada en la lectura, igual que `EditSlab`.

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

`m` ya está reconciliado con el marco (`FR.reconcile`), así que un MOVE o ROTATE completo conserva todas las identidades.

### M3 — Los límites virtuales movidos en IngeTrazo no viajan en `.arqcambios`

**Ubicación:**
- `ingetrazo_ext/_arq_virtuales.py`, `actualizar`, l.100-225: recalcula recintos y techos y reescribe el contrato.
- `arquitectura/roundtrip.py`, `snapshot`, l.20: solo `wall/opening/column/space/slab`.
- `roundtrip_model.changes`, l.82-89: solo `WALL_FIELDS`/`OPEN_FIELDS`.
- `bim_export.avisos_limitaciones`, l.71-72: «no son editables en IngeTrazo».

**Causa raíz:**
- La edición asociativa de particiones virtuales se añadió en la extensión sin ampliar el esquema `arqcambios`.
- El aviso de EXPORTARBIM quedó desfasado: IngeTrazo sí deja moverlas. `_arq_edit` lo anuncia: «al moverlo … se actualizan sus recintos».

**Impacto real:**
- **Divergencia silenciosa** entre IGZ/IFC e IngeCAD. Los `IfcSpace` y falsos techos de IngeTrazo tienen otra superficie y otro volumen que el origen.
- El usuario exporta `.arqcambios` y cree que ha sincronizado. En la siguiente EXPORTARBIM, `prepare` restaura los recintos del origen sin decir nada.

**Parche mínimo:** no perder la intención y avisar. Ampliar `arqcambios` a v2 queda como evolución.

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

`virtual_partitions` y `virtual_partitions_origen` son los dos campos que ya guarda `definition`. `_arq_virtuales.actualizar` (l.206) conserva el origen al recalcular.

### M4 — `.arqcambios` escribe en el catálogo de IngeCAD tipos de carpintería que no existían

**Ubicación:**
- `arquitectura/roundtrip.py`, `snapshot`, l.26-32: añade a `catalog['opening']` un tipo por cada `type_name` de carpintería ausente del catálogo, con los valores del primer ejemplar.
- `_steps`, l.65-68: `values['opening_types']=cat['opening']`.

**Causa raíz:**
- El catálogo sintético sirve para que IngeTrazo ofrezca «el tipo de esta puerta», pero no se distingue del catálogo real.
- Cualquier cambio de catálogo en IngeTrazo (p. ej. «Guardar como tipo…» de un muro) devuelve `catalog.new` completo, sintéticos incluidos.
- SINCRONIZARARQ los persiste como `opening_types` reales.

**Impacto real:**
- El catálogo del dibujo crece con tipos que el usuario no ha creado.
- Sus valores son los del ejemplar que el recorrido encontró primero, no un tipo diseñado.
- Las carpinterías nuevas pueden crearse con valores inesperados.
- No corrompe identidades, pero muta datos del proyecto sin decisión explícita.

**Parche:**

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

Al añadir la marca cambia la huella de las instantáneas. Los `.arqcambios` anteriores al parche se presentarán como conflicto, que es el comportamiento conservador.

---

## BAJO

**B1 — `arquitectura_pending` sobrevive a la reimportación** (`_arqbim_sync.prepare`, l.100-101).
- `g.ext = {**previous.ext, **g.ext}` conserva la marca que `_arq_edit.edit` puso para los cambios de planta.
- Tras sincronizar en IngeCAD y reimportar, `_arq_metrado` sigue informando «Hay una propuesta pendiente de reconstruir en IngeCAD» (anexo A.3, segunda parte).

```diff
-                g.ext = {**copy.deepcopy(previous.ext or {}), **g.ext}
+                g.ext = {k: v for k, v in {**copy.deepcopy(previous.ext or {}), **g.ext}.items()
+                         if k not in ('arquitectura_pending', 'arquitectura_virtual_pending')}
```

**B2 — La reimportación descarta en silencio las propuestas no exportadas** (`_arqbim_sync.prepare`, l.112).
- `models[model_key] = definition` crea un `editing` nuevo.
- Las propuestas de `editing.current` que no se exportaron a `.arqcambios` se pierden. Solo se recuperan con Deshacer.
- **Parche:** si `previo['editing']['current'] != previo['editing']['origin']`, avisar o rechazar con «Exporte primero los cambios a IngeCAD».

**B3 — Una exportación escalada desde milímetros ofrece una edición que nunca se podrá aplicar** (`exchange.build`, l.528).
- La instantánea se toma de la copia, con una huella derivada (`unidades_exportacion`, l.108-113).
- SINCRONIZARARQ sobre el original siempre responde «El dibujo no es el origen de los cambios».
- **Parche:** en `build`, `"roundtrip": None if source_insunits else export_snapshot(drawing)`. `_arq_edit.initialise` ya deshabilita la edición con `roundtrip` nulo.

**B4 — `$INSUNITS=0` se acepta como metros sin aviso** (`bim_export.exportar_bim`, l.113).
- Un DXF sin unidades dibujado en milímetros llega a IngeTrazo ×1000.
- Además, `definition()` (`arquitectura_bim.py`, l.316-322) no conserva `units` ni `source_insunits`, y el IGZ pierde la procedencia.
- **Parche:**
  - `if units == 0: ctx.echo('EXPORTARBIM: $INSUNITS=0 (sin unidades): se interpreta como metros.')`;
  - añadir `"units"` y `"source_insunits"` a `definition`.

**B5 — Contrato con `IfcSlab` degradado a v1/v2** (`exchange.build`, l.501-504).
- Si `LV.load` falla, se añade un aviso y se escribe un contrato que `validate_contract` rechaza («Los forjados necesitan contrato v3»).
- EXPORTARBIM informa de éxito.
- **Parche:** relanzar `CatalogoNivelesInvalido` cuando haya `IfcSlab`/`IfcRoof`.

**B6 — `except Exception` que degradan sin aviso:**
- `exchange.py:419`: la sección del pilar pasa a ser su polígono. Un perfil ilegible se exporta como prisma macizo, con otro volumen y otra `CrossSectionArea`.
- `exchange.py:625`: `_usos` devuelve `{}` y el proyecto pierde TipoDeEdificio/UsoDBHE.
- `arquitectura_bim.py:428`: `_reglas_entrega` devuelve None ante cualquier fallo y el IFC pierde todo el bloque `delivery`.
- **Parche:** restringir a `(ValueError, KeyError, TypeError)`, `ImportError` en el caso de `_reglas_entrega`, y añadir el texto a `issues` o al log.

**B7 — `round()` en valores de Pset** (`exchange.py:446-447`, `767-772`).
- No es geometría, pero `ARQ_IngeCAD.Hoja`/`Cerco`/`PasoLibre*` y `ARQ_Perfil` difieren de `params`, que viajan a precisión completa.
- Dos fuentes de la misma magnitud en el IGZ.
- **Recomendación:** enviar el valor exacto y redondear solo al presentar.

**B8 — La reimportación no actualiza el nombre del grupo** (`_arqbim_sync.SyncCommand.do`, l.138).
- Se copian `mesh, ext, ifc, layer`, pero no `name`.
- Un elemento renombrado en IngeCAD conserva el nombre antiguo en el árbol de IngeTrazo, aunque `ifc["name"]` sea el nuevo.

```diff
-                group.mesh,group.ext,group.ifc,group.layer = new.mesh,new.ext,new.ifc,new.layer
+                group.mesh,group.ext,group.ifc,group.layer,group.name = new.mesh,new.ext,new.ifc,new.layer,new.name
```

En `undo`, guardar y restaurar `g.name` en `states`.

**B9 — Planta por defecto con mayúscula** (`muebles_modelo.py:125`, `bano_distribucion.py:201`).
- Ambos usan `"Planta Baja"`; el resto del plugin, `"Planta baja"` (`levels.py:18`).
- Un mueble sin `level` queda en una planta inexistente para `validate_contract`, que rechazaría el contrato entero.
- Hoy es latente: las herramientas de mobiliario fijan el nivel desde el catálogo.
- **Parche:** usar `"Planta baja"`, o mejor una constante compartida.

---

## Pendiente de verificar

- **Si el intérprete de IngeTrazo incluye `ezdxf`.**
  - Si no lo incluye, A1 pasa a CRÍTICO: la extensión no se instala.
  - Si lo incluye, A1 sigue siendo una violación del contrato de `arq_shared`.
- **Renombrar un nivel y el nombre `level` del mobiliario.** Comprobar si `catalog_steps` reescribe el campo `level` de todos los registros, mobiliario incluido. Si no lo hace, el contrato v3 llevaría un nombre que `vincular_nivel` no encuentra y `validate_contract` lo rechazaría.
- **Relaciones IFC del escritor de IngeTrazo.** RelVoids, RelFills y fronteras de espacio de la versión ensayada (0.6.4.2): `aviso_ifc` las declara pendientes aguas arriba. No se ha ejecutado el escritor oficial (no hay fuentes de IngeTrazo en el entorno).
- **Flujo completo de A2 con IngeCAD real.** No hay fuentes de IngeCAD en el entorno. Queda por comprobar el flujo `edit_wall(wall_category='defensa')` → EXPORTARBIM → apertura en IngeTrazo. La reproducción usa las funciones reales de exportación y validación sobre un registro equivalente.

## Anexo A — Reproducciones

Scripts en el scratchpad de la sesión (`t6/`). Se ejecutan desde la raíz del repositorio con `python3`.

**A.1 — `sin_ezdxf.py`.** Copia `arq_shared` con `bundle()` y la carga como `_arq_edit.shared()`, con ezdxf bloqueado.

```
OK    roundtrip_model
OK    exchange
OK    geom.soldadura
OK    perfiles
OK    version_ingetrazo
FALLO recintos_virtuales -> ModuleNotFoundError No module named 'ezdxf' (simulado)
```

**A.2 — `defensa_capas.py`.** Muro tipificado con `wall_category='defensa'`, pasado por `defensas.ifc`, `exchange._element`, `exchange.wall_type_data` y `arquitectura_bim.validate_contract`.

```
Clase: IfcRailing | material_layers: True
IngeTrazo rechaza el contrato completo: IfcRailing Barandilla: «material_layers» solo es válido en IfcWall
```

**A.3 — `clave_modelo.py`.** `_arqbim_sync.prepare` real con stubs de `core.history`/`core.group`.

```
Tras importar A: ['muroa1', 'muroa2']
Tras importar B (otro proyecto, mismo nombre): ['murob1']
Definición conservada: {'arquitectura.arqbim': {'proyecto': 'B'}}
Tras reimportar el modelo ya sincronizado: True        # B1: arquitectura_pending persiste
```

**A.4 — `huecos_forjado.py`.** `slabs.validate` real, simulando la lectura de un HATCH editado de forma nativa.

```
Inicial      h1 -> e3650c3f  h2 -> c052d4ac  GUID h2 30KjIiykf5gu80nqOODpED
Sin h1       h2 -> d09f47ab  GUID h2 3GdqUh_jvIc8zEDjCagXwt
h1→h3        h3 -> e3650c3f  (hereda la identidad de h1)
```

**A.5 — Cierre de imports de `arq_shared`** (análisis AST de los 58 ficheros copiados).
- El único import externo en el nivel de módulo es `incidencias_ejecucion.py:9 ezdxf`.
- Los demás imports externos o ausentes del bundle son perezosos y pertenecen a ramas exclusivas de IngeCAD. Por ejemplo:
  - `exchange.build` → `levels`, `slabs`, `grids`;
  - `cabinets` → diálogos;
  - `perfiles.filtrar_menu` → `core.plugins`.
- Ninguno está en los caminos que usa la extensión: `propose`, `preview_contract`, `wall_type_data`, `_filling`, `body_element`, `recalcular`.
