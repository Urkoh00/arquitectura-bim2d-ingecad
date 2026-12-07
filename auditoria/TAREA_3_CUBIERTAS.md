# Auditoría · Tarea 3 — Cubiertas, estructura, pluviales y envolvente térmica

**Alcance (31 módulos, 9 656 líneas).**
- **Cubiertas:** `cubiertas.py`, `cubiertas_cad.py`, `cubiertas_esquema.py`, `cubiertas_estructura.py`, `cubiertas_estructura_cad.py`, `cubiertas_estructura_tools.py`, `cubiertas_ficha.py`, `cubiertas_muros.py`, `cubiertas_pluviales.py`, `cubiertas_pluviales_cad.py`, `cubiertas_pluviales_tools.py`, `cubiertas_reparto.py`, `cubiertas_representacion.py`, `cubiertas_representacion_cad.py` y `cubiertas_tools.py`.
- **Estructura:** `estructura_apoyos.py`, `estructura_calculo.py`, `estructura_catalogo.py`, `estructura_enlaces.py`, `estructura_modelo.py`, `estructura_secciones.py` y `estructura_tools.py`.
- **Pluviales y pendientes:** `pluviales_hs5.py` y `pendientes.py`.
- **Envolvente térmica:** `higrotermia.py`, `he_envolvente.py`, `he_fichas.py`, `he_huecos.py`, `biblioteca_termica.py`, `catalogo_constructivo.py` y `capas_envolvente.py`.

**Modo:** solo lectura. No se ha modificado ningún `.py`. Los parches son propuestas en formato `diff`.

**Método:**
- Lectura dirigida del código: UUID, `round(`, `except`, imports de host y Qt, magnitudes y unidades.
- Prueba de importación aislada de los 31 módulos. Se bloquean `PySide6`, `core`, `tools`, `ezdxf` y `formats` y se carga el paquete sin su `__init__`.
- Ejecución real de los motores puros de cubierta, pluviales, estructura y cálculo (anexo A).
- IngeCAD y ezdxf no están instalados en este entorno, así que no se ha ejecutado `pytest`. Lo que depende del host se marca como «pendiente de verificar».

## Resumen

| Gravedad | Nº | Hallazgos |
|---|---|---|
| CRÍTICO | 0 | — |
| ALTO | 2 | A1: cubierta, pluviales y estructura aceptan dibujos en mm y calculan como si fueran metros. A2: el informe DB-HE da «CUMPLE» falsos en dibujos en mm. |
| MEDIO | 3 | M1: la identidad de pares y correas se desliza de una barra a otra. M2: `estructura_apoyos` arrastra `core.commands` al importarse. M3: el importador IFC del catálogo ignora la unidad de longitud. |
| BAJO | 8 | B1–B8 |

**Lo que se ha verificado y está bien.**

1. **Trazabilidad de UUID en cubiertas: correcta en lo esencial.**
   - Los UUID se crean solo al crear la fuente (`crear_fuente`) o al resolver (`_identidad_pano`, `sincronizar_identidades` de estructura y pluviales).
   - Nunca se crean al leer: `generar()` lanza error si falta una identidad.
   - Las barras y las piezas de pluviales se emparejan por referencias semánticas (`clave_referencia`): paños, lados y vértices identificados. Nunca por proximidad ni por `round()`.
   - La copia de cubiertas (`ActualizarCubiertas._preparar` más `_remapear_ids`) remapea también las referencias internas de `structure` y `drainage`.
   - **Prueba:** 20 copias con UUID aleatorios reproducen exactamente las mismas bajantes que el original (anexo A, `u3`).
   - Al Rehacer, la identidad de las copias se reutiliza a través de `reactor._guardar_identidades` (`roof_ids`).
2. **Ni un `round()` en la geometría de los 31 módulos.** Los motores usan `TOLERANCIA` y `Soldador` de `geom/soldadura.py`. El único `round()` es un valor térmico (B2).
3. **Excepciones acotadas.** Solo hay dos `except Exception:` en el alcance:
   - `cubiertas_cad.ActualizarCubiertas.do` deshace y relanza: correcto.
   - `biblioteca_termica.py:383` silencia (B1).
4. **Simetría `do()`/`undo()` en `ActualizarCubiertas`.**
   - Guarda puntos, XDATA, ARQMARCO, propiedades DXF, grupos y capas creadas, y lo restaura todo en `undo`.
   - Al Rehacer reenlaza las mismas entidades derivadas, sin regenerar identidades.
5. **Aislamiento de Qt** (prueba de importación con el host bloqueado):

| Resultado | Módulos |
|---|---|
| Puros al importar (26) | `cubiertas`, `cubiertas_esquema`*, `cubiertas_estructura`, `cubiertas_estructura_cad`, `cubiertas_ficha`*, `cubiertas_muros`, `cubiertas_pluviales`, `cubiertas_pluviales_cad`, `cubiertas_reparto`, `cubiertas_representacion`, `cubiertas_representacion_cad`, `estructura_calculo`, `estructura_catalogo`, `estructura_enlaces`, `estructura_modelo`, `estructura_secciones`, `pluviales_hs5`, `pendientes`, `higrotermia`, `he_envolvente`, `he_fichas`*, `he_huecos`, `biblioteca_termica`*, `catalogo_constructivo`*, `capas_envolvente` |
| Dependen del host por diseño: órdenes y herramientas (4) | `cubiertas_cad` (`core.commands`), `cubiertas_tools`, `cubiertas_estructura_tools`, `cubiertas_pluviales_tools` (`tools.base`) |
| **Motor con dependencia indebida (1)** | **`estructura_apoyos`**: arrastra `core.commands` (M2) |
| Herramienta con nombre de motor (1) | `estructura_tools` (`tools.base`, PySide6 diferido) (B6) |

\* Importan PySide6 solo dentro de la función que construye el panel o el diálogo. No contamina el motor.

---

## ALTO

### A1. Cubierta, pluviales y estructura calculan en unidades de dibujo pero sus datos y tablas son métricos, sin exigir metros

- **Ficheros y métodos:**
  - `cubiertas_cad.py`: `crear()` (l. 151) y `editar()` (l. 175).
  - `cubiertas_tools.py`: `_preparar_fuente()` (l. 29).
  - `pluviales_hs5.py`: `canalon`, `bajante` y `minimo_sumideros`.
  - `cubiertas_reparto.preparar()` (l. 73).
  - `estructura_calculo.verificar_acciones()` y `peso_paquete()`.
  - `estructura_modelo.preparar()` y `verificar()`.

**Causa raíz.**
- El resto del plugin exige metros de forma explícita: FORJADO (`slabs.py:109`), RECINTO (`wall_tools.py:1974`), LINEASAMURO (`conversion_plan.py:318`) y EXPORTARBIM (`bim_export.py:108`). `quality.py:145` también lo exige: «el plugin trabaja en metros».
- CUBIERTAARQ y sus cálculos derivados no comprueban `$INSUNITS`. Sin embargo, todo el subsistema está escrito en metros:
  - **Valores por defecto:**
    - `crear_fuente(espesor=0.2)`.
    - `configuracion()` de estructura: `spacing_s=0.6`, `width=0.08`.
    - `configuracion()` de pluviales: `max_run=16.0` y `wall=0.002`. `magnitudes_modelo.unidad_propia` declara estas dos en metros.
  - **Tablas DB-HS 5:** en m².
  - **Cálculo estructural:** luz en m, `luz*1000/relacion` en mm, `espesor*densidad*0.00981` en kN/m².
- `unidades_exportacion.copia_en_metros` convierte las cubiertas en mm solo al exportar. Dentro del dibujo, la ficha, el cuadro, el dimensionado HS 5 y la comprobación previa trabajan en mm.

**Prueba.** Ejecución real del motor puro (anexo A, `u1` y `u2`) con la misma cubierta de 10 × 8 m dibujada en m y en mm:

| | Dibujo en m | Dibujo en mm |
|---|---|---|
| Pluviales | `resuelto`, 80 m² | `ValueError: Demasiados puntos de recogida en un colector` (HS 5 recibe 8·10⁷ «m²» y pide 533 334 sumideros). La cubierta **no se puede resolver**. |
| Par C24 60×120, luz 4 m (comprobación previa) | σ = 14,49 MPa, flecha 24,8 mm | σ = 1,3·10¹² MPa, flecha 2,5·10¹⁸ mm |
| `type_name` del miembro IFC | `… 0.08 x 0.18 m` | `… 80.0 x 180.0 m` (si las secciones se escalan) |

**Impacto en el flujo `IngeCAD → .arqbim → IngeTrazo → IFC`.**
- En un dibujo en mm:
  - Una cubierta con pluviales queda bloqueada al resolverse.
  - Sin pluviales, se crea con espesor 0,2 mm, vuelo y separaciones en mm, y una comprobación estructural sin sentido. El informe de estructura sale como «NO CUMPLE» por razones absurdas.
- El `.arqbim` exportado con `--escalar-mm` sí sale en metros, porque se resuelve de nuevo en la copia. Pero lo que el usuario validó en pantalla no es lo que se exporta: incumple el principio de fuente única.

**Parche** (guarda común; el mismo criterio que FORJADO y RECINTO):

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

**Notas.**
- `ActualizarCubiertas` **no** debe llevar la guarda. Si la llevara, bloquearía la regeneración de dibujos en mm que ya existen, y `copia_en_metros` necesita leerlos.
- Pendiente de verificar en el host: la orden que muestra la ficha de pluviales y estructura sin pasar por `cubiertas_tools` (si la hay) debe llamar también a `exigir_metros`.

### A2. El informe DB-HE 1 (`BIBLIOTECAHE envolvente`) da «CUMPLE» falsos en dibujos en mm

- **Ficheros y métodos:**
  - `he_envolvente.py`: `filas()` (l. 189) y `_opaco()`.
  - `higrotermia.comprobar()` (l. 73).
  - `biblioteca_termica.resistencia_capa()` (l. 266).

**Causa raíz.**
- `resistencia_capa` devuelve `espesor / λ` y espera el espesor en metros. Lo dice el docstring de `comprobar`: «`[(material, espesor_m)]`».
- `_opaco` toma `registro["layers"]`, es decir, los espesores del muro o de la cubierta en unidades de dibujo, sin conversión ni guarda.
- En un dibujo en mm, una hoja de 0,3 m se lee como 300 «m»:
  - R crece unas 1000 veces y U tiende a 0.
  - Se escribe `estado_U = "CUMPLE"` para cualquier composición.
  - El análisis de condensaciones de `comprobar` queda falseado igual.

**Impacto.** Este es el fallo más peligroso del alcance, porque **no da error**:
- El CSV de cumplimiento DB-HE 1 dice «CUMPLE» en elementos que podrían incumplir.
- No afecta a la geometría IFC (la copia exportada está en metros).
- Sí afecta al cumplimiento normativo declarado y a los psets HE que se basan en él.

**Parche:**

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

`he_fichas` ya muestra el `motivo` en lugar de los resultados cuando `preparar` lanza `ValueError`, así que la guarda se integra sin cambios en la interfaz.

---

## MEDIO

### M1. La identidad (y el GlobalId) de pares y correas cambia de barra física al editar el contorno

- **Fichero:** `cubiertas_estructura.py`.
- **Métodos:** `descriptores()` (l. 258): estaciones en l. 348-375. También `sincronizar_identidades()`.

**Causa raíz.**
- La referencia semántica de un par o una correa es `{"facet_ids", "station": estacion, "borders"}`.
- `estacion` es el índice de la retícula **contado desde el mínimo de la proyección del paño** (`posicion = minimo + (estacion + 0.5) * paso`).
- Si el paño crece o se recorta por el lado del mínimo, todos los índices se desplazan. La identidad se queda con el índice y no con la barra.

**Prueba** (anexo A, `u4`): una cubierta a cuatro aguas de 6 × 8 m que se alarga 0,6 m (un paso) por la izquierda.
- 46 pares pasan a ser 48.
- Se conservan 42 identificadores, pero **21 de ellos pasan a otra posición física**.
- Sin embargo, hay 33 posiciones físicas que existen antes y después.

**Impacto en el flujo.**
- Los `IfcMember` conservan su GlobalId pero «saltan» de sitio.
- El diff de revisiones de IngeTrazo y las herramientas IFC (BCF, mediciones vinculadas, comentarios) ven una reubicación masiva en lugar de «+2 barras».
- Se pierde cualquier dato que el usuario o terceros hayan colgado del GlobalId.
- No rompe la estanqueidad ni el contrato, pero contradice la promesa de «trazabilidad de UUID».

**Parche.**
- **Qué cambia:** la retícula se ancla al vértice identificado que ya orienta el paño (`structure.frames[].start_vertex_id`, creado por `preparar_marcos`), no al mínimo geométrico. La estación pasa a ser la coordenada entera de la retícula respecto a ese vértice: es una referencia semántica, no se cuantiza una coordenada para identificar.
- **Qué hay que asumir:** el trazado de las retículas cuyo vértice ancla no esté en el mínimo cambia una vez. Habría que migrar o volver a resolver las cubiertas existentes (las barras reciben ID nuevos una sola vez).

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

### M2. `estructura_apoyos` (motor de estructura) importa `cubiertas_cad`, y con él `core.commands`

- **Fichero:** `estructura_apoyos.py`, l. 4 (`from . import cubiertas_cad as CAD`). Se usa solo en `resolver()` (l. 53), por `CAD.nivel()`.

**Causa raíz.**
- `nivel()` es una función pura (busca un nivel en el catálogo), pero vive en el módulo de la orden CAD.
- `cubiertas_cad.py:7` importa `core.commands.Command` al cargarse.

**Impacto.**
- Incumple el invariante 3: los motores `estructura_*` no deben depender del host.
- `desde_elementos()` es pura y la podría consumir `ingetrazo_ext` (que solo tiene los `elements` del contrato), pero el módulo no se puede importar fuera de IngeCAD.
- Tampoco se puede probar sin el host.
- **Prueba:** importación aislada → `ImportError: bloqueado core.commands`.

**Parche:**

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

### M3. `catalogo_constructivo` importa espesores IFC sin leer la unidad de longitud del fichero

- **Fichero:** `catalogo_constructivo.py`, `soluciones_de()` (l. 370). El espesor se lee en l. 401 (`espesor = _numero(c[1])`).

**Causa raíz.**
- `IfcMaterialLayer.LayerThickness` está en la unidad de longitud del proyecto IFC (`IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.)` es frecuente).
- El importador lo toma como metros. Cuando el pset declara `Espesor` en mm y no coincide, solo avisa y conserva el valor de la capa («vale la capa»).

**Impacto.**
- Con un IFC en mm, las capas del catálogo salen 1000 veces más gruesas.
- Al aplicarlas a un tipo de muro, el espesor total ya no cuadra (`capas_envolvente.colocar`: «las capas no suman su espesor»).
- En la comprobación HE ocurre lo mismo que en A2: U ≈ 0 y CUMPLE.

**Pendiente de verificar:** la unidad de los IFC del catálogo CEC que se usan en realidad. Si todos están en metros, el riesgo es latente.

**Parche:**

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

`_numero` y la forma de los atributos (`a[1]` y `a[2]`) siguen el analizador STEP del propio módulo. Hay que contrastarlo con un IFC real en mm.

---

## BAJO

### B1. `biblioteca_termica.py:383`: `except Exception` silencia cualquier fallo de `require_document`

- **Método:** la rama `zona` de la orden BIBLIOTECAHE.
- **Causa:** `compat.require_document` solo lanza `RuntimeError` cuando no hay dibujo. `he_fichas.py:112` ya captura la lista acotada correcta.
- **Impacto:** un error real (por ejemplo, un `AttributeError` del contexto) hace que la zona se guarde solo en la sesión y no en el DXF, sin avisar. La zona no viaja con el `.arqbim`.

```diff
-            except Exception:
+            except (RuntimeError, ValueError, AttributeError):
                 doc = None
```

### B2. `biblioteca_termica.py:183`: `round(sc * FACTOR_G, 6)` al importar vidrios

- **Qué es:** no es geometría, pero cuantiza un dato físico (g) que luego se compara con `g_objetivo` en `he_huecos`. Un valor que esté justo en el límite puede cambiar de estado.
- **Parche:** guardar el valor exacto y redondear solo al presentarlo.

```diff
-                                      "g": None if sc is None else round(sc * FACTOR_G, 6)}
+                                      "g": None if sc is None else sc * FACTOR_G}
```

### B3. `cubiertas_cad.ActualizarCubiertas.do` (l. 401-418): las aristas `roof_edge` estrenan `uuid4` cuando su clave es ambigua

- **Causa:** si dos aristas comparten `(facet_ids, source_edge_ids)` (multiplicidad mayor que 1), cada regeneración les asigna un `uuid4` nuevo.
- **Impacto:** solo en el CAD. `roof_edge` no se exporta a IFC (no está en `exchange`), pero sí aparece en `arq_properties` y cambia en cada regeneración.
- **Parche:** añadir el ordinal estable de la arista dentro de su clave. Las aristas se ordenan por su referencia de extremos en `clasificar_aristas`.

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

Se declara `vistos_clave = {}` junto a `multiplicidad`. El orden de `anteriores` es el de creación, por lo que se conserva entre regeneraciones.

### B4. La pendiente se presenta con dos implementaciones distintas

- **Dónde:** `cubiertas_representacion_cad._texto_pendiente` (l. 69) y `pendientes.mostrar`.
- **Causa:** el plano usa `%.0f` y `%.1f°`. La ficha y el esquema usan `.10g`. Una pendiente de pluvial o de cubierta del 0,5 % aparece como «0%» en el plano y como «0.5%» en la ficha.
- **Parche:** que la representación delegue en `pendientes`, con un parámetro de precisión.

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

Si se quiere conservar la precisión corta del rótulo, se añade `mostrar(valor, unidad, cifras=…)` en `pendientes.py`. Esa precisión es solo de presentación, no de geometría.

### B5. `magnitudes_modelo.ADIMENSIONALES` no declara `arm` ni `division`

- **Prueba:** `campos_sin_clasificar(modelo)` sobre una cubierta con pluviales devuelve `drainage.identities.N.reference.arm` (anexo A, `u5`).
- **Qué son:** índices de brazo de la red (`cubiertas_pluviales`) y de división (`cubiertas_reparto`). Son adimensionales.
- **Impacto:** hoy ninguno, porque `escalar_datos` no los escala. Pero la auditoría dimensional de esquemas los reporta como campos sin unidad y oculta problemas reales.

```diff
-    'frame_fraction', 'color', 'index', 'row', 'column', 'station',
+    'frame_fraction', 'color', 'index', 'row', 'column', 'station', 'arm', 'division',
```

### B6. Nomenclatura y coautoría Claude/Codex

**`estructura_tools.py`:**
- Es una herramienta de UI (`from tools.base import Tool`; PySide6 diferido).
- Encaja en el patrón `estructura_*` que el invariante 3 reserva a motores puros.
- **Propuesta:** renombrarlo `estructura_ordenes.py` (o moverlo a `cubiertas_estructura_tools.py`) y dejar un alias de importación una versión.

**Claves en inglés y castellano:**
- `clasificar_aristas` devuelve `"rol"` con valores en castellano (`"cumbrera"`, `"piñon"`, `"alero"`). La fuente persistida usa `"role"` con valores en inglés (`"eave"`, `"gable"`).
- Las filas de pluviales llevan las dos claves (`{**original, "role": original["rol"]}` en `cubiertas_pluviales.descriptores`).
- `representation.pendiente_unidad` es una clave en castellano dentro de un registro en inglés.
- Nada de esto se persiste mal, pero cualquier consumidor de `.arqbim` (`roof_source` va completo en `params`) tiene que conocer los dos idiomas.
- **Propuesta:** documentar en `esquemas_modelo` que `rol` es una clave derivada que no se persiste, y no añadir más claves en castellano a los registros persistidos.

```diff
--- a/arquitectura/cubiertas_pluviales.py
+++ b/arquitectura/cubiertas_pluviales.py
-            filas.append({**original, "role": original["rol"], "segments": [],
+            filas.append({**original, "segments": [],
```

Esto exige cambiar los lectores de `fila["role"]` por `fila["rol"]` en `cubiertas_pluviales_cad.py` (l. 96, 253 y 266; las l. 33, 44, 100, 136 y 231 leen piezas, no filas, y no cambian).

### B7. La copia de cubiertas depende del orden del espacio modelo

- **Dónde:** `cubiertas_cad.ActualizarCubiertas._preparar`, l. 254.
- **Causa:** cuando dos cubiertas tienen el mismo `id`, **la primera recorrida** conserva la identidad y la segunda recibe UUID nuevos.
- **Por qué funciona hoy:** COPY y pegar añaden la entidad al final.
- **Riesgo:** un `reenlazar()` (que también añade al final) o un `.dxf` reordenado por otra aplicación podría dar la identidad del original a la copia. Las barras, los pluviales y los GlobalId IFC cambiarían de dueño.
- **Parche:** decidir por el manejador más antiguo, que es estable.

```diff
-        for entidad, anterior in fuentes:
+        for entidad, anterior in sorted(fuentes, key=lambda f: int(f[0].dxf.handle, 16)):
```

**Pendiente de verificar:** que el host no reutilice manejadores al deshacer un borrado.

### B8. Algunas decisiones por defecto dependen del orden léxico de UUID aleatorios

- **Dónde:**
  - `cubiertas_pluviales.preparar_orientaciones` (l. 194): `inicio = min(extremos, key=clave_referencia)` fija el sentido del colector.
  - `cubiertas_estructura.preparar_marcos` (l. 169-175): `sorted(...)[0]` elige el lado que orienta la retícula.
- **Qué pasa:** el resultado es determinista para un modelo dado y se persiste (`directions` y `frames`), pero lo decide el azar del `uuid4`.
- **Prueba:** en 20 copias (`u3`) no hubo diferencias en una cubierta rectangular, porque el reparto de áreas iguales es simétrico. En faldones asimétricos con `max_run`, el número de estación (y su identidad) depende del sentido.
- **Propuesta:** elegir el inicio por un criterio geométrico declarado (por ejemplo, el extremo de menor cota y, si empatan, el primero en el anillo), en lugar de por UUID.

---

## Anexo A · Reproducciones (motor puro, sin IngeCAD)

Todos los scripts cargan el paquete sin su `__init__` (que importa el host):

```python
# h.py
import sys, types
ROOT='/home/user/arquitectura-bim2d-ingecad/arquitectura'
pkg=types.ModuleType('arquitectura'); pkg.__path__=[ROOT]; sys.modules['arquitectura']=pkg
```

### `u1`: pluviales con 10 × 8 m en m y en mm (A1)

```python
import h
from arquitectura import cubiertas as C, cubiertas_pluviales as P
for k in (1, 1000):
    m = C.crear_fuente([(0,0),(10*k,0),(10*k,8*k),(0,8*k)], nivel_id='n1', pendiente=0.5, espesor=0.2*k)
    m['drainage'] = P.configuracion(); m['drainage']['ground_offset'] = -3.0*k
    m = C.resolver(m); print(k, P.medir(m)['estado'])
# 1 resuelto
# 1000 -> ValueError: Demasiados puntos de recogida en un colector
```

### `u2`: comprobación previa con luz 4 m en m y en mm (A1)

```python
import h
from arquitectura import estructura_calculo as K, estructura_catalogo as CAT
p = next(x for x in CAT.catalogo() if x['material']=='madera')          # C24 60x120
for k in (1, 1000):
    g = K.peso_paquete([{'material':'t','thickness':0.02*k}], {'materiales':{'t':{'densidad':600.0}}})
    r = K.verificar_acciones(p, 4.0*k, g*0.6*k + p['peso']*0.00981, 1.0*0.6*k)
    print(k, r['sigma'], r['flecha'])
# 1    14.49 MPa   24.76 mm
# 1000 1.337e12 MPa 2.498e18 mm
```

### `u3`: 20 copias con UUID remapeados (verificación positiva)

- Usa una copia literal de `cubiertas_cad._remapear_ids` y vuelve a resolver.
- Compara las posiciones de las bajantes con el original.
- **Resultado:** `copias con bajantes en otra posición: 0/20`.

### `u4`: identidad deslizante de pares (M1)

```python
import h, copy
from arquitectura import cubiertas as C, cubiertas_estructura as E
m = C.crear_fuente([(0,0),(6,0),(6,8),(0,8)], nivel_id='n1', pendiente=0.5)
m['structure'] = E.configuracion(); m['structure']['correas'] = False; m['structure']['limas'] = False
m = C.resolver(m)
pares = lambda mm: {b['id']: (round(b['a'][0],3), round(b['a'][1],3))   # round solo para comparar en el test
                    for b in E.generar(mm) if b['role']=='par'}
a = pares(m); n = copy.deepcopy(m)
for v in n['outer']['vertices']:
    if v['xy'][0] == 0: v['xy'][0] = -0.6
b = pares(C.resolver(n))
# pares antes 46 después 48; IDs conservados 42, de ellos con otra posición 21;
# posiciones físicas comunes 33
```

### `u5`: campos sin clasificar (B5)

`magnitudes_modelo.campos_sin_clasificar` de una cubierta con estructura, verificación y pluviales devuelve `drainage.identities.0..7.reference.arm`.

### Prueba de aislamiento

Se ejecuta `importlib.import_module` sobre cada módulo con `builtins.__import__` interceptado para `PySide6`, `core`, `tools`, `ezdxf` y `formats`. Los resultados están en la tabla del resumen.

## Pendiente de verificar con el host

1. Que ninguna orden muestre la ficha de cubierta, pluviales o estructura sin pasar por `cubiertas_tools._preparar_fuente` (para A1).
2. Unidad real de los IFC del catálogo CEC (M3).
3. Política de manejadores de ezdxf e IngeCAD al deshacer borrados (B7).
