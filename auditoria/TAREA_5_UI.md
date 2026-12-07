# Tarea 5 — Auditoría de la capa de interfaz (solo lectura)

**Alcance:** `bim_dialogs.py`, `arq_properties.py`, `paleta_arq.py`, `altura_ficha.py`,
`configuracion_ficha.py`, `element_sheets.py`, `ayuda*.py`, `diagnostico.py`, `double_click.py`,
`crear_similar.py`, `tabulador.py`, `temp_dims.py`, `linea_*.py`, `perfiles.py`, `presentacion.py`.

**Objetivos:**
- Paridad entre las fichas Qt y las órdenes `-ORDEN`.
- Fugas de señales y temporizadores.
- Compatibilidad headless.

**Método:**
- Lectura del código.
- Pruebas dinámicas con PySide6 6.12.1 en `QT_QPA_PLATFORM=offscreen`, con `tools`/`core` sustituidos por stubs (anexo A).
- No se ha modificado ningún `.py`.

## Resumen

| Gravedad | Nº | Hallazgos |
|---|---|---|
| CRÍTICO | 0 | — |
| ALTO | 0 | — |
| MEDIO | 2 | M1 selectores de archivo sin `available()`; M2 `-BIBLIOTECAHE` sin he/zona/verano/envolvente |
| BAJO | 4 | B1 import incondicional de PySide6 en `sincronizar_arq`; B2 filtro de tabulador sin desinstalación; B3 «Crear similar» de puertas inicia CARPINTERIA; B4 `ayuda_panel` importa PySide6 en el nivel de módulo |

La capa de interfaz está sana:
- Las fichas modales se liberan.
- Las señales son locales a cada diálogo.
- Las variantes `-ORDEN` nunca abren un diálogo.

Los defectos están en los bordes. Hay selectores de archivo fuera de `bim_dialogs.available()` y una variante de texto que cubre menos acciones que su orden original.

## Verificaciones positivas

1. **Control headless de las fichas.**
   - `bim_dialogs.available(ctx)` (l.635-643) devuelve False si:
     - `ctx.sin_dialogos` es verdadero, que es lo que fija `linea_campos.ContextoLinea`;
     - no hay `QApplication`;
     - no hay ventana padre.
   - `arq_properties.editar_propiedades` (l.162-229), `diagnostico.ejecutar`, `ayuda.mostrar_ayuda` e `importar_plantagen` consultan `available()` antes de crear widgets y, si no hay diálogos, responden por `echo`.
   - Comprobado offscreen:
     - `available(ventana)` devuelve True.
     - `available(ContextoLinea)` devuelve False.
2. **Las variantes `-ORDEN` no abren diálogos.**
   - `linea_ordenes.crear_variantes` y las clases explícitas (`-BLOQUE`, `-CUBEDIT`, `-EDITAREJE`, `-ARQDIAG`, …) recogen todos los datos con `Campo` y validan.
   - Llaman directamente a la función de dominio. Por ejemplo, `linea_archivos._sincronizar` llama a `terminar_sincronizacion` sin pasar por `roundtrip.sincronizar_arq`.
3. **Paridad por diseño en muros y alturas.**
   - La ficha Qt de muro (`bim_dialogs.py:265-286`) y `linea_fichas.campos_muro` normalizan con la misma `normalizar_muro`.
   - Las restricciones de altura comparten `altura_ficha`:
     - `instalar` para el diálogo;
     - `campos_referencia` para el texto.
4. **Todas las herramientas con ficha tienen una variante `-`.**
   - Herramientas: MURO, PILAR, PILARESENEJES, CARPINTERIA/PUERTAARQ/VENTANAARQ/HUECOARQ, ARMARIOBIM, FORJADO, RECINTO, EJES, REJILLA, EDITARARQ, EDITAREJE, PROPIEDADESARQ, BLOQUE, MEMORIACARP, LINEASAMURO y las vistas.
   - Excepciones deliberadas:
     - DEFENSA (`sheet=False`).
     - CATALOGOEC, que ya acepta argumentos de texto.
5. **Perfiles coherentes.** `perfiles.minimo_de` hace `lstrip("-")`, así que `-X` y `X` se filtran juntas. `filtrar_ordenes` sustituye la variante fuera de perfil por un mensaje en lugar de «orden desconocida».
6. **No hay fugas de diálogos ni de señales.** Prueba offscreen, anexo A:
   - `_dialog` con una lambda que captura un documento, creado 5 veces: no queda ningún `QDialog` hijo y todos los documentos se liberan (comprobado con `weakref`).
   - `problems_form` ×4: no sobrevive ninguno.
   - `ayuda.dialogo` ×4: no sobrevive ninguno.
   - Las conexiones son intra-diálogo:
     - `element_sheets` l.96-97/122-123;
     - `altura_ficha` l.178-182;
     - `ayuda` l.409/450-451.
   - `problems_form` conecta `currentRowChanged` con `IG.highlight(ctx, …)`; la conexión muere con el diálogo.
   - La reconexión `accepted` de `bim_dialogs.py:1620-1621` desconecta antes de conectar.
7. **Temporizadores.**
   - En el alcance no hay ningún `QTimer`.
   - Fuera del alcance, los de `level_layers` (l.252 y l.330):
     - tienen dueño Qt (el widget o la aplicación) y referencias débiles al host;
     - se detienen cuando cambia `_MONITOR_OWNER` en una recarga.
   - Patrón correcto.
8. **Imports de módulos puros.**
   - `paleta_arq`, `perfiles`, `double_click`, `linea_*` y `altura_ficha` no importan PySide6 en el nivel de módulo.
   - `ayuda_esquemas` trabaja sobre un `Document.new()` propio; el `$INSUNITS=6` de la l.105 no toca el dibujo del usuario.
9. **Identidades en «Crear similar».** `crear_similar` pasa el registro como preajuste. Las herramientas consumidoras regeneran el `id`, y lo cubre un test: no se reutilizan UUID, cumpliendo la invariante 1.

---

## MEDIO

### M1 — Siete selectores de archivo ignoran `available()` / `sin_dialogos`

**Ubicación:**

| Fichero | Función | Líneas |
|---|---|---|
| `biblioteca_termica.py` | `_elegir_fichero` | l.289-300 |
| `catalogo_constructivo.py` | `_elegir_ficheros` | l.685-697 |
| `bim_export.py` | `_choose_path` | l.44-60 |
| `levels.py` | — | l.355, l.407 |
| `grid_tools.py` | — | l.230 |
| `parameters_arq.py` | — | l.498 |
| `roundtrip.py` | `sincronizar_arq` (selector y diálogo de conflictos) | l.132-158 |

**Causa raíz:**
- Cada selector decide si puede abrir Qt con `QApplication.instance() is not None`.
- Ese criterio no coincide con el contrato del plugin, que es `bim_dialogs.available(ctx)` y además consulta `sin_dialogos` y que haya ventana padre.
- `importar_plantagen.py:95-98` ya usa el patrón correcto; los demás son copias anteriores (coautoría Claude+Codex).

**Impacto real:**
- Cualquier proceso que tenga una `QApplication` sin ventana bloquearía indefinidamente en un `QFileDialog` modal, en lugar de responder «indique una ruta». Casos:
  - pruebas offscreen;
  - scripts de lote;
  - un host que llame a la orden original desde un `ContextoLinea`.
- Ejemplos de órdenes afectadas:
  - `EXPORTARBIM` sin ruta, que es el primer paso del flujo `IngeCAD -> .arqbim -> IngeTrazo -> IFC`;
  - `BIBLIOTECAHE importar` sin ruta;
  - `SINCRONIZARARQ` con conflictos.
- En la IU interactiva no se nota. Las variantes `-ORDEN` no pasan por estos selectores.

**Parche:**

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

Aplicar el mismo cambio (`QApplication.instance() is None` por `not available(ctx)`) en `levels.py:355,407`, `grid_tools.py:230` y `parameters_arq.py:498`.

**Test sugerido:**
1. Con `QApplication` offscreen y un `ctx` con `sin_dialogos=True`, `bim_export._choose_path(ctx)` devuelve None sin crear ningún `QFileDialog`.
2. Se monkeypatchea `QFileDialog.getSaveFileName` para que lance una excepción si se le llama.

### M2 — `-BIBLIOTECAHE` no ofrece `he`, `zona`, `verano` ni `envolvente`

**Ubicación:** `linea_archivos.py`, clase de `NOMBRES_ARCHIVOS`, rama `else` del formulario (l.56-77) y `_biblioteca` (l.107-122).

**Causa raíz:**
- El formulario de texto se escribió cuando `biblioteca_termica.biblioteca_he` solo tenía `estado/importar/buscar/u`.
- Después se añadieron estas acciones (docstring l.311-323, ramas l.328-436) sin actualizar la variante:
  - `he Nombre [/ techo|suelo] [zona X]`;
  - `zona [X]`;
  - `verano`;
  - `envolvente ruta.csv`.
- `perfiles.MINIMO["BIBLIOTECAHE"] = TERMICO` se aplica igual a las dos órdenes, de modo que la diferencia es de funcionalidad, no de perfil.

**Impacto real:**
- Quien trabaja por línea de órdenes o con macros sobre `-ORDEN` no puede:
  - comprobar el CTE DB-HE 1 (U frente a U_lim, Glaser);
  - fijar la zona climática;
  - exportar el CSV de envolvente.
- La zona alimenta las fichas de tipo de muro. Si no se fija, los muros se evalúan con la zona por defecto C.
- La orden original sí lo hace (acepta argumentos sin diálogo). Paridad rota entre las dos órdenes.

**Parche:**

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

> **Pendiente de verificar:** la gramática exacta de `verano` (l.328-436), por si necesita argumentos adicionales. Revisar si no es solo informativa.

---

## BAJO

### B1 — `roundtrip.sincronizar_arq` importa PySide6 incondicionalmente

**Ubicación:** `roundtrip.py`, `sincronizar_arq`, l.131.

**Causa raíz:** el `from PySide6.QtWidgets import …` está en la cabecera de la función, antes de comprobar si hay argumentos.

**Impacto real:**
- `SINCRONIZARARQ ruta.arqcambios` en un entorno sin PySide6 (servidor, CI mínimo) lanza `ImportError` aunque no necesite ningún widget.
- `-SINCRONIZARARQ` no se ve afectada, porque va directa a `terminar_sincronizacion`.
- El retorno IngeTrazo→IngeCAD sigue disponible por texto, de ahí la gravedad BAJO.
- **Parche:** el mismo que M1 (import condicionado a `hay_ventana`).

### B2 — El filtro global del tabulador no se desinstala

**Ubicación:** `tabulador.py`, `install(ctx)`, l.55-80.

**Causa raíz:**
- `app.installEventFilter(_FILTER)` se ejecuta una sola vez y se guarda en el global `_FILTER`.
- No hay `uninstall()` al descargar el plugin.
- Si se recarga el módulo, el nuevo global vale None y se instala un segundo filtro. El antiguo sigue vivo, con `services` caducados.

**Impacto real:**
- Funcional casi nulo: el primer filtro que consume el Tab gana, y el `except Exception: return False` interno evita romper el teclado.
- Pero el filtro antiguo retiene la ventana y los servicios anteriores, y puede actuar con un contexto obsoleto tras una recarga en caliente.
- No afecta al flujo de datos `.arqbim`.

**Parche:**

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

### B3 — «Crear similar» de una puerta o ventana siempre arranca CARPINTERIA

**Ubicación:** `double_click.py`, `crear_similar` (l.37-52), diccionario tipo→herramienta.

**Causa raíz:** `kind == 'opening'` se asigna solo a `'CARPINTERIA'`. Las demás categorías ya se refinan (`DEFENSA` y `MUROCURVO` en l.39-43); las carpinterías no.

**Impacto real:** el usuario obtiene la herramienta genérica en lugar de PUERTAARQ/VENTANAARQ. Los datos sí se copian (CARPINTERIA acepta `type`), por lo que no se pierde información. Es una incoherencia de interfaz.

**Parche:**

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

> **Pendiente de verificar:** que `opening_tools` registra PUERTAARQ/VENTANAARQ con `self.name` igual a esos nombres, para que `preset(self.name)` encuentre el preajuste.

### B4 — `ayuda_panel.py` importa PySide6 en el nivel de módulo

**Ubicación:** `ayuda_panel.py`, l.5-7.

**Causa raíz:** es el único módulo del alcance con import Qt en cabecera.

**Impacto real:**
- Hoy es nulo: solo lo importa `ayuda.dialogo` (l.378), que ya está detrás de `available()`.
- Riesgo latente: un futuro `from .ayuda_panel import …` en la cabecera de `ayuda.py` rompería `AYUDAARQ`/`-AYUDAARQ` headless.
- **Recomendación:** añadir un comentario en la cabecera («importar solo dentro de funciones protegidas por `available()`») o un test que importe `ayuda` sin PySide6.

---

## Pendiente de verificar

- **`presentacion.py`, `configuracion_ficha.py` y `temp_dims.py`:**
  - Revisión estática sin hallazgos: no tienen `QTimer` ni conexiones globales.
  - No se ejercitaron offscreen porque dependen de la ventana real del host.
- **Gramática de `BIBLIOTECAHE verano`,** para completar el parche de M2.
- **Comportamiento de `ContextoLinea` cuando un host real** ofrece `QApplication` y ventana a la vez. M1 asume que el host puede invocar la orden original con `sin_dialogos=True` (macros); confirmar con IngeCAD.

## Anexo A — Reproducción de la prueba de fugas (offscreen)

```python
# QT_QPA_PLATFORM=offscreen, venv con PySide6 6.12.1 + ezdxf,
# meta-path finder que sustituye tools/core por stubs.
import gc, weakref
from PySide6.QtWidgets import QApplication, QMainWindow, QDialog
app = QApplication([]); win = QMainWindow()
from arquitectura import bim_dialogs as B

class Doc: pass
refs = []
def una_vez(ctx):
    doc = Doc(); refs.append(weakref.ref(doc))
    dlg = B._dialog(ctx, 'x', 'ayuda')
    dlg.accepted.connect(lambda: doc)      # captura del documento
    return None                            # sin exec(): igual liberación
for _ in range(5):
    una_vez(ctx_con_ventana)
gc.collect(); app.processEvents()
assert not win.findChildren(QDialog)       # 0 diálogos residuales
assert all(r() is None for r in refs)      # 0 documentos retenidos
assert B.available(ctx_con_ventana) and not B.available(ContextoLinea(...))
```

Resultado: 0 `QDialog` y 0 documentos supervivientes con `_dialog`, `problems_form` y `ayuda.dialogo`.

Una primera ejecución con las variables en ámbito de módulo mostró diálogos residuales. Se debía a las referencias del propio script, no al plugin.
