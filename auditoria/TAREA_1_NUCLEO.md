# Tarea 1 — Auditoría del núcleo: persistencia XDATA, transacciones, reactores, niveles y validación

- **Versión auditada:** `1.48.90-dev` (`arquitectura/__init__.py:40`), rama `claude/amazing-fermi-y6us1e`, commit `b33c425`. Coincide con el volcado `AUDITORIA_FUENTES_v1.48.90-dev.md`.
- **Alcance (13 módulos, 3 988 líneas):** `__init__.py`, `architectural.py`, `architectural_v10.py`, `frame.py`, `reactor.py`, `transactions.py`, `wall_network.py`, `levels.py`, `level_layers.py`, `integrity.py`, `validacion_fuentes.py`, `migration.py`, `esquemas_modelo.py`. Para seguir causas se consultaron también `respaldo_creacion.py`, `sync.py`, `exchange.py`, `unidades_exportacion.py` y `muebles.py`, sin auditarlos.
- **Modo:** solo lectura. No se ha modificado ningún `.py`. Los parches son propuestas en formato `diff`.
- **Límites de la verificación:** en el contenedor no están las fuentes de IngeCAD (`core.*`, `../ingecad`) ni `ezdxf`, así que no se ha ejecutado la batería de pruebas. Lo que depende del comportamiento del anfitrión (`CompositeCommand.undo`, `dimassoc_followup`) se marca como **pendiente de verificar**.

## Resumen

| Gravedad | Nº | Hallazgos |
|---|---|---|
| CRÍTICO | 0 | — |
| ALTO | 2 | A1 XDATA ilegible → la regeneración borra carpinterías y saca el muro del modelo 3D · A2 `EDITARARQ` no restaura `ARQMARCO` al deshacer y no concilia el marco antes de editar |
| MEDIO | 8 | M1 seguimientos `dimassoc_followup` en la reversión · M2 el reactor ignora las entidades `POINT` · M3 `except Exception: pass` en `_plan_openings` · M4 `ARQMIGRAR` destruye los ejes al deshacer · M5 `_xdata` escribe a medias si el catálogo de niveles es inválido · M6 sin límite de tamaño de XDATA · M7 cadena heredada `collect`/`junction_report` duplicada · M8 tolerancias dispersas, sin `Soldador` |
| BAJO | 9 | B1–B9 (excepciones silenciadas menores, listas de tipos divergentes, código muerto, nombres mixtos…) |

**Invariantes que se cumplen en este alcance:**

- **Invariante 1:** ninguna llamada a `round()` en los 13 módulos. `wall_network.contornos_coinciden` usa `geom.soldadura.TOLERANCIA`. `reactor._geometria` compara coordenadas exactas, sin redondeo.
- **Invariante 3:** `esquemas_modelo.py`, `validacion_fuentes.py` y `frame.py` son Python puro (no importan `PySide6` ni `core`). `levels.py` y `level_layers.py` importan `PySide6` solo dentro de las funciones de interfaz (`form`, `install_toolbar`…), y no figuran entre los motores puros.
- **Invariante 2, en su mayor parte:** las regeneraciones retiran las entidades del espacio y las conservan (no las destruyen), y `_plan_columns` guarda y restaura el marco (`wall_network.py:114,133-137`). Las excepciones a ese patrón son A2 y M4.

---

## ALTO

### A1 — Una entidad con XDATA ilegible desaparece del modelo sin aviso y la regeneración retira sus carpinterías

1. **Ubicación**
   - `arquitectura/architectural.py`, función `metadata()` (líneas 69-80).
   - `arquitectura/wall_network.py`, `RegenerateContoursCommand._plan_openings` (líneas 236-273) y `_do` (líneas 602-604).
   - `arquitectura/reactor.py`, `_snapshot` (líneas 63-77).
2. **Causa raíz**
   - `metadata()` convierte un JSON dañado (`ValueError`) en `None`, es decir, en «esta entidad no es BIM». Solo `integrity.audit` distingue el caso `ilegible`; la regeneración, el reactor y `exchange.read_model(strict=False)` no lo hacen.
   - Si el muro anfitrión queda ilegible, `specs.get(m['wall_id'])` devuelve `None` y sus carpinterías pasan a `self.orphans`. En `_do` (l. 602-604) se retiran del dibujo con el mensaje genérico «N carpintería(s) eliminada(s) con su muro», aunque el muro sigue dibujado.
   - Es un caso de excepción silenciada que provoca desincronización 2D/3D.
3. **Impacto**
   - El muro deja de existir para `read_model`, de modo que no tiene caras en `.arqbim`/`.igz` ni `IfcWall`, y sus huecos desaparecen del plano.
   - Basta con que otro CAD trunque el XDATA (véase M6) o con una edición manual del DXF.
   - Se puede deshacer, pero el usuario recibe un mensaje que atribuye la pérdida a un borrado que no hizo.
4. **Parche**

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

---

### A2 — `EditArchitecturalCommand` no es simétrico respecto a `ARQMARCO`, y `edit_wall`/`edit_opening` editan sin conciliar el marco

1. **Ubicación**
   - `arquitectura/architectural_v10.py`, `EditArchitecturalCommand.__init__/_apply/undo` (líneas 183-225), `edit_wall` (234-236) y `edit_opening` (292).
   - El mismo patrón aparece en `wall_network.py`, `_apply_spaces` (349-358) y `_apply_openings` (300-312).
2. **Causa raíz**
   - `_apply` llama a `_xdata`, y este a `frame.set_frame()` (`architectural.py:61-65`), que sustituye el marco por la identidad con el testigo de la geometría actual.
   - `undo` restaura registro, vértices, capa e `invisible`, pero **no** el marco anterior. En cambio, `_plan_columns` sí lo guarda y lo restaura.
   - Además, `edit_wall` y `edit_opening` parten de `metadata(entity)` sin `frame.reconcile`, mientras que `levels.catalog_steps` (l. 110-111) y `double_click` sí concilian.
3. **Impacto**
   - El docstring de `reactor.py` (l. 15-16) promete que en un IngeCAD sin reactores la conciliación ocurre «en la siguiente orden del plugin». No es así con `EDITARARQ` ni con `PROPIEDADESARQ`.
   - Secuencia: el usuario hace `DESPLAZA` de un muro (los vértices y el marco se mueven, pero `a`/`b` en XDATA quedan obsoletos) y luego edita el espesor. `edit_wall` recalcula `axis_points(d)` con los `a`/`b` antiguos, devuelve el eje a su posición anterior y escribe un marco identidad. El movimiento se pierde y `Deshacer` no lo recupera, porque el marco ya no lo registra.
   - En IngeCAD 0.8, con reactores, el marco suele ser la identidad en reposo y el defecto queda latente. Aun así, `undo` no restaura el estado byte a byte (invariante 2).
4. **Parche**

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

`_apply_spaces` y `_apply_openings` necesitan el mismo tratamiento: añadir el marco anterior a la tupla de `space_edits`/`opening_edits` y restaurarlo en la rama `'old'`, como ya hace `_apply_columns`.

---

## MEDIO

### M1 — `SafeArchitecturalCommand` deshace seguimientos `dimassoc_followup` que no llegaron a aplicarse

1. **Ubicación:** `arquitectura/transactions.py`, `SafeArchitecturalCommand.do` (líneas 35-74).
2. **Causa raíz**
   - La orden entra en `applied` **antes** de ejecutar su `followup.do`. Si este falla, la reversión llama a `followup.undo` sobre algo que no se aplicó.
   - Además, la clase no sobrescribe `undo`: el `Deshacer` normal depende de que `core.commands.CompositeCommand.undo` del anfitrión deshaga también los seguimientos. **Pendiente de verificar** con las fuentes de IngeCAD.
3. **Impacto:** las cotas asociativas pueden quedar mal tras un fallo parcial, y `failures` puede convertir el error original en un `RuntimeError` engañoso.
4. **Parche**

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

---

### M2 — El reactor no detecta ediciones nativas de muros y carpinterías antiguos sobre `POINT`

1. **Ubicación:** `arquitectura/reactor.py`, constante `TIPOS` (línea 30), `_geometria` (33-48) y `_snapshot` (64-77).
2. **Causa raíz**
   - `TIPOS = ("LWPOLYLINE", "HATCH", "INSERT")`, mientras que `architectural.collect`, `migration` y `sync.sync_changes` siguen aceptando registros `POINT` (v1.2.4), y `migration.py:6-8` declara que «siguen siendo válidos sin migrar».
   - Tras un `DESPLAZA` de un `POINT`, el reactor no genera `SyncCommand`.
3. **Impacto:** el XDATA y el `.arqbim` quedan desfasados respecto al dibujo hasta la siguiente orden del plugin o `UNIONESARQ`. Si esa orden es `EDITARARQ`, el movimiento se pierde (véase A2).
4. **Parche**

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

---

### M3 — `except Exception: pass` en `_plan_openings` puede desplazar carpinterías al confundir «muro movido» con «carpintería movida»

1. **Ubicación:** `arquitectura/wall_network.py`, `RegenerateContoursCommand._plan_openings` (líneas 225-230 y 246-247).
2. **Causa raíz**
   - Si `walls_from_records` falla con la geometría anterior del muro, se ignora en silencio.
   - Entonces `before = olds.get(id, host)` usa el muro **nuevo**, los portadores no coinciden (`same=False`) y la carpintería se reinterpreta como desplazada por el usuario. Se recalcula su `offset` o se emite «quedó fuera de su muro».
3. **Impacto:** puertas y ventanas cambian de posición en 2D, 3D e IFC tras un `ESTIRA` o una edición de agarres, sin avisar de la causa.
4. **Parche**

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

---

### M4 — `MigrateLegacyWalls.undo` destruye los ejes nuevos, así que rehacer crea otros manejadores

1. **Ubicación:** `arquitectura/migration.py`, `MigrateLegacyWalls.do/undo` (líneas 20-48).
2. **Causa raíz**
   - `undo` llama a `msp.delete_entity(e)` sobre los ejes creados, y un `do` posterior (rehacer) crea ejes nuevos con otros manejadores.
   - Esto rompe el contrato de las demás órdenes («retirar y conservar», `wall_network.py:40-43`; «rehacer reutiliza sus entidades», `transactions.py:19`).
   - Dentro de `migrar_arq`, la `RegenerateContoursCommand` diferida del mismo paso guarda referencias (`sync`, grupos por manejador) a los ejes del primer `do`.
3. **Impacto:** tras deshacer y rehacer `ARQMIGRAR`, el diario de la regeneración apunta a entidades muertas (`is_alive=False`, que se omiten), y los grupos de selección y el XDATA conciliado pueden no corresponder a los ejes vivos.
4. **Parche**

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

---

### M5 — `_xdata` escribe a medias si el catálogo de niveles es inválido, y la barra de niveles lanza una excepción cada 500 ms

1. **Ubicación**
   - `arquitectura/architectural.py`, `_xdata` (líneas 38-66): `set_xdata` en la l. 49 y `levels.load` en la l. 54.
   - `arquitectura/level_layers.py`, `install_toolbar.refresh` (líneas 225-228), con temporizador de 500 ms (l. 252).
2. **Causa raíz**
   - `levels.load` lanza `CatalogoNivelesInvalido`, y `_xdata` lo invoca **después** de haber escrito el XDATA. En un `undo` (`EditArchitecturalCommand.undo`, `_write_meta('old')`) quedan el registro restaurado pero la capa, `invisible` y el marco sin restaurar, y la excepción corta el resto del `undo`.
   - `refresh()` llama a `load(doc)` sin capturar la excepción dentro de un `QTimer`, lo que produce una traza cada medio segundo.
3. **Impacto:** si el catálogo está dañado, deshacer no es atómico (invariante 2) y la consola se llena de errores. El diseño de fallar en cerrado de `load` es correcto; lo que falla es el orden de las operaciones.
4. **Parche**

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

---

### M6 — No hay límite de tamaño del XDATA de una entidad

1. **Ubicación:** `arquitectura/architectural.py`, `_xdata` (líneas 45-49).
2. **Causa raíz**
   - El JSON se trocea en grupos 1000 de 200 caracteres (correcto para el límite de 255 bytes por grupo), pero no se comprueba el total.
   - DXF/AutoCAD limita el XDATA a unos 16 KiB por entidad, sumando todas las aplicaciones (aquí también `ARQMARCO`). `ezdxf` no lo impone.
   - Los registros de recintos (`boundary`, `islands`, `upper_limit_ids`) y de cubiertas (`outer.vertices`, `edges`, `structure`, `drainage`) crecen con el modelo.
   - Las pruebas `tests/**/*.dxf` tienen como máximo unos 285 bytes, así que el riesgo **no está cubierto** por las pruebas.
3. **Impacto:** si el `.dxf` pasa por otro CAD, el XDATA puede llegar truncado o descartado, lo que desemboca en A1 (pérdida del elemento en `.arqbim`/IFC).
4. **Parche (fallar en cerrado, con un mensaje claro)**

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

Como solución de fondo, conviene un `XRECORD` por elemento enlazado desde el XDATA, que no tiene ese límite.

---

### M7 — Cadena de lectura heredada duplicada: `collect`/`validate_wall`/`junction_report` frente a `exchange.read_model`/`geom.junctions`

1. **Ubicación**
   - `arquitectura/architectural.py`, `collect` (líneas 83-106).
   - `arquitectura/architectural_v10.py`, `junction_report` (líneas 319-334).
   - `arquitectura/__init__.py`, `diagnostico_arq` (líneas 72-83).
2. **Causa raíz**
   - `collect` es un lector paralelo a `exchange.read_model`: no usa `validacion_fuentes.exigir`, lanza `KeyError` si falta `id`, no concilia marcos, ignora muros con `level`/`roof` sin resolver y aborta con el primer error.
   - `junction_report` vuelve a calcular encuentros por intersección de rectas: ignora `bulge` (un muro curvo se trata como su cuerda) y usa su propia tolerancia.
   - Solo los usa `DIAGNOSTICOARQ`, que además anuncia «La unión 3D/IFC sigue pendiente», algo que dejó de ser cierto con la versión 1.6 (`wall_network.py:555-556`).
3. **Impacto:** `DIAGNOSTICOARQ` puede contradecir a `UNIONESARQ`, a `ARQVALIDAR` y al `.arqbim` (recuentos y tipos de encuentro distintos en muros curvos o restringidos). Es código muerto que habría que mantener sincronizado (invariante 4 y punto 5 de coautoría).
4. **Parche**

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

Después, retirar `collect` y `junction_report`, o dejarlos como envoltorios marcados `deprecated` si alguna prueba los importa.

---

### M8 — Tolerancias dispersas que no proceden de `geom/soldadura.py`

1. **Ubicación**
   - `architectural.validate_wall` (1e-8, l. 127-136).
   - `architectural_v10.opening_record` (1e-8, l. 118-121) y `junction_report` (1e-7).
   - `integrity.audit` (`TOL = 1e-6`, l. 32, 235-251).
   - `wall_network._plan_openings` (1e-6 y 1e-9, l. 247, 256, 282, 294).
   - `frame` (`TOL = 1e-9`) y `sync.sync_changes` (`tol=1e-9`).
2. **Causa raíz:** no hay `round()` (el invariante 1 se cumple al pie de la letra), pero cada módulo decide su propia igualdad geométrica en lugar de usar `Soldador.TOLERANCIA = 1e-7`.
3. **Impacto**
   - Creación, validación y regeneración pueden discrepar. Ejemplo: un hueco que sobresale 5·10⁻⁸ m tras un `ESCALA` pasa `ARQVALIDAR` (1e-6), pero la regeneración (1e-9) lo «ajusta a su longitud» y cambia su `offset` con un aviso.
   - Las comprobaciones relativas al muro (longitudes, `offset`) no dependen de la magnitud de las coordenadas UTM, pero una igualdad de 1e-9 m es más estricta que la de `Soldador` y produce rechazos o ajustes que el resto de la cadena no ve.
4. **Parche (ejemplo en los tres puntos de control de huecos)**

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

---

## BAJO

| # | Ubicación | Causa raíz | Impacto | Parche |
|---|---|---|---|---|
| B1 | `wall_network.py` `_new_details` l. 480-483 | `except Exception: continue` alrededor de `column_geometry` | Un pilar metálico o recubierto se queda sin detalle en planta y sin aviso | `except (ValueError, KeyError, TypeError) as exc: self.issues.append(f"Pilar {m.get('name') or m['id'][:8]}: sin detalle ({exc})"); continue` |
| B2 | `wall_network.py` `_do` l. 657-662 | `layers.remove` dentro de `except Exception: pass` durante la reversión | Pueden quedar capas creadas a medias. Lo mitiga en parte `RespaldoCreacion.restaurar` | Acumular los fallos y relanzarlos encadenados, como en `transactions.py:58-75` |
| B3 | `reactor.py` `_geometria` l. 41-47 | Solo se toman las aristas con `start`/`end` (`LineEdge`): se ignoran `ArcEdge`, `EllipseEdge` y `SplineEdge` | Una edición de agarres que solo cambia un arco del contorno de un forjado (HATCH) no dispara la sincronización (el marco cubre los movimientos afines) | Añadir `(a.center, a.radius, a.start_angle, a.end_angle, a.ccw)` para `EdgeType.ARC`, y lo análogo para elipse y spline |
| B4 | `reactor.py` `_fingerprint` l. 52-62 y `_snapshot` l. 70-74 | `except Exception` devuelve `None` o se salta la entidad | Si `_geometria` falla antes y después, la huella es igual y no se detecta el cambio | Restringir a `(AttributeError, TypeError, ValueError)` y devolver una huella única (`object()`) para forzar la sincronización |
| B5 | `__init__.py` l. 64-65, 95, 363-473 | `MuroV10Tool`, `CarpinteriaTool`, `VentanaArqTool` y `PilarBimTool` se importan pero se sustituyen en `TOOL_CLASSES`; `__all__` reexporta `math`, `os`, `defaultdict` y `Path`; `_spec_kwargs()` se ejecuta dos veces (`plugin_spec()` y `PLUGIN`), con dos `ArquitecturaReactor` y dos `AgarresArquitectura` | Código muerto heredado y estado duplicado si el anfitrión usa ambos | Eliminar los nombres muertos de `__all__` y definir `def plugin_spec(): return PLUGIN` |
| B6 | `__init__.py` `unionesarq` l. 139-140; `migration.py` `migrar_arq` l. 119-120 | `except Exception` que solo hace `echo` | Se pierde la traza; en scripts el fallo no se propaga | Registrar con `logging.getLogger(__name__).exception(...)` además del `echo` |
| B7 | `levels.py` `bind` l. 62 | La búsqueda por nombre distingue mayúsculas, pero `validate` exige nombres únicos con `casefold()` | Un registro con `level='planta baja'` no se vincula a «Planta baja» y se le asigna el nivel activo | `v['name'].casefold()==str(record.get('level','')).casefold()` |
| B8 | `level_layers.py` `RouteLevels.do/undo` l. 136-137 y 176-177 | `ensure('ARQ-MUROS', …)` se ejecuta fuera del `try`; `undo` solo comprueba el espacio modelo antes de borrar una capa creada | Una capa queda huérfana si falla `ensure`, o se borra una capa usada en un bloque o espacio papel | Meter el bucle dentro del `try` y comprobar también `doc.blocks` antes de `layers.remove` |
| B9 | `architectural.py:61`, `frame.py:29`, `reactor.py:25`, `levels.py:12`, `integrity.py:30`, `transactions.py:43/57`, `level_layers.py:71` | Siete listas distintas de «tipos BIM» (`roof`, `furniture` y `virtual_partition` aparecen o faltan según la lista). `frame.KINDS` no se usa en producción (solo en `tests/test_ordenes_ingecad.py`). Las claves de registro mezclan inglés y español (`orden_capas`, `cara_exterior`, `legacy_level`, `detalle_escala`, `anclaje` junto a `layers`, `reference`, `level`…) | Riesgo de mantenimiento: un tipo nuevo puede quedar fuera de una de las listas. Hoy el caso de `furniture` en `transactions` lo cubre `muebles.py:191` (`require_new`) | Centralizar en `esquemas_modelo` (`TIPOS_FUENTE = tuple(k for k in ESQUEMAS if k not in ('arq_view','parameters_arq'))`), importarlo en los demás módulos y documentar en `ESQUEMAS` qué claves en español son estables |

---

## Comprobaciones sin hallazgo

- **`validacion_fuentes.py`:** separa presencia y forma sin normalizar. Rechaza `bool` como número y exige puntos finitos. Correcto.
- **`esquemas_modelo.py`:** `offset` aparece a la vez en `LONGITUDES` y `PUNTOS`, pero `unidades_exportacion.escalar_datos` y `magnitudes_modelo.clasificar` lo resuelven por tipo (un escalar es longitud; una lista, coordenadas). No es un defecto.
- **`levels.StoreCatalog`:** guarda las etiquetas exactas antes de la primera ejecución y las restaura; un rehacer no vuelve a capturarlas. Simétrico.
- **`level_layers.locked_snapshot`/`check_locked`:** huella JSON exacta de atributos, vértices y XDATA, sin redondeo. Correcto.
- **`SafeArchitecturalCommand`, salvo M1:** valida antes de ejecutar (`preflight`), revierte en orden inverso y usa `RespaldoCreacion` como red de seguridad. Encadena el error original con `from original`.
- **`RegenerateContoursCommand`:** guarda `baseline_handles`/`baseline_layers`, retira y conserva entidades, deshace `cubiertas` si falla `_do` y restaura el marco de deshacer de la simetría (`marcos_deshacer`). Bien diseñado, salvo B1, B2 y M3.

## Orden de corrección recomendado

1. **A1 + M6:** evitan la pérdida silenciosa de elementos en el flujo `IngeCAD → .arqbim → IFC`.
2. **A2 + M2:** cierran la desincronización entre el dibujo y el XDATA tras órdenes nativas.
3. **M1 y M4:** simetría de `do()`/`undo()`. Antes de M1, verificar `CompositeCommand.undo` en `ingelibre/ingecad`.
4. **M7 y M8:** una sola definición y una sola tolerancia.
5. Bloque BAJO.

Para cada parche hace falta una prueba de regresión en `tests/`, con las fuentes de IngeCAD disponibles (`INGECAD_SRC`).
