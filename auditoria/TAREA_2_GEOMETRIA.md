# Tarea 2 — Auditoría de geometría: encuentros, sólidos estancos y núcleo geométrico

- **Versión auditada:** `1.48.90-dev`, rama `claude/amazing-fermi-y6us1e`.
- **Alcance:** `arquitectura/geom/*` (19 módulos), `sections.py`, `profiles.py`, `openings.py`, `curved_carpentry.py`, `defensas.py`, `manillas.py`, `slabs.py` y `space_envelope.py` (7 050 líneas).
- **Pregunta central:** ¿los encuentros de muros, rectos y curvos, producen sólidos estancos compatibles con el guardián de hermeticidad de IngeTrazo, sin `round()` ni Qt?
- **Modo:** solo lectura; no se ha modificado ningún `.py`. Los parches son propuestas.
- **Contraste con el manual (`Manual_Arquitectura_Ingecad_v1.48.90-dev.docx`):** §546 dice que la extensión «comprueba que cada sólido sea estanco», y §1467 que «los edificios girados en coordenadas UTM ya no dan sólidos abiertos al pasar a IngeTrazo». Las mediciones de abajo **contradicen §1467** para muros curvos con huecos, defensas y recintos con forjado parcial.

## Método de verificación

`arquitectura/geom` es Python puro, así que se ejecutó **sin IngeCAD**: se cargó el paquete sin pasar por `arquitectura/__init__.py`. Cada sólido se comprobó con **el mismo criterio que el validador de la extensión** (`ingetrazo_ext/arquitectura_bim.py`, `validate_contract.boundary`): `Soldador(1e-7)`, cada arista con exactamente dos usos y orientaciones opuestas. También se comparó el volumen de las caras (`face_volume`) con el volumen exacto de las celdas. Las escenas se probaron cerca del origen y en coordenadas UTM (`700000, 4600000`, `345678,9, 4123456,7`), con giros de 0° a 333°.

Los scripts de prueba están en el anexo A, para convertirlos en pruebas de regresión.

## Resumen

| Gravedad | Nº | Hallazgos |
|---|---|---|
| **CRÍTICO** | 1 | C1 Sólidos abiertos en coordenadas UTM: muros curvos con huecos (372 de 384 casos), defensas giradas y recintos con forjado parcial. El validador de la extensión rechaza el `.arqbim` |
| **ALTO** | 3 | A1 El encuentro entre arcos del mismo círculo es numéricamente inestable (error de área hasta 0,43 m², sólido abierto) · A2 Tolerancias incoherentes en `solids` (1e-6 / 1e-7 / 1e-9) · A3 `round()` sigue siendo la identidad de los vértices en `polygon.key`, `plan_outline`, `_fix_tjunctions` y `curves` |
| **MEDIO** | 3 | M1 IngeCAD no comprueba la hermeticidad antes de exportar, y el comprobador está duplicado · M2 `geom` depende de módulos de dominio superiores · M3 `except Exception` en `bands.column_inputs` |
| **BAJO** | 6 | B1–B6 |

**Lo que sí se cumple:**

- **Sin Qt:** ningún módulo del alcance importa `PySide6`, `QVector3D` ni `QMatrix4x4`. `slabs.py` importa `core.*` (órdenes de IngeCAD), pero no es un motor puro (B5).
- **Muros rectos:** son estancos y su volumen es exacto en todos los casos probados, incluidos los girados en UTM.
- **Otros elementos:** la carpintería curva (`curved_carpentry`), los forjados con huecos, las bandas de altura con muros rectos y `manillas.solido` son estancos también en UTM. `manillas.solido` ya une las piezas en coordenadas locales antes de colocarlas, que es la técnica correcta.
- **Encuentros:** un tabique recto en T contra un muro curvo no produce solape ni holgura (solape de 3·10⁻¹² m² en UTM) y ambos sólidos son estancos.
- **`round()` permitido:** `defensas.py:134` (`PorcentajeHuecos`) es presentación, no geometría.

---

## CRÍTICO

### C1 — Sólidos abiertos en proyectos georreferenciados (UTM): muros curvos con huecos, defensas y envolventes de recinto

1. **Ubicación**
   - `arquitectura/geom/solids.py`: `_cells` (29-81), `_snap` (295-316), `boundary` (130-157), `wall_solid` (319-323) y `layered_wall_solid` (326-333).
   - `arquitectura/defensas.py` `railing_solid` (150-216) y `arquitectura/space_envelope.py` `resolve` (60-120): construyen sus celdas en coordenadas absolutas.
   - `arquitectura/exchange.py` `build` (258 y siguientes): resuelve todo el modelo en coordenadas absolutas.

2. **Medición**

   | Familia | Cerca del origen | UTM |
   |---|---|---|
   | Muro curvo con puerta o ventana (8 giros × 4 posiciones UTM × 4 curvaturas × 3 combinaciones de huecos) | estanco | **372 de 384 abiertos** (de 3 a 89 aristas no cerradas por muro) |
   | Muro curvo sin huecos | estanco | estanco |
   | Defensa recta, girada 13°–118° | estanca | **abierta** |
   | Recinto con forjado superior parcial (`space_envelope.resolve`), girado 13° y 27° | estanco | **abierto** |
   | Muro curvo en bandas de altura (`layered_wall_solid`, la ruta de `exchange`) con puerta | estanco | **abierto** |

   Las aristas abiertas son **micro-aristas de 1e-7 a 1e-6 m**: pares de vértices casi coincidentes que `Soldador(1e-7)` no une y que `_fix_tjunctions` (tolerancia de 1e-9) no reconoce como uniones en T.

3. **Causa raíz**
   - La corrección de R25 (`boundary` trabaja en coordenadas locales) llega **demasiado tarde**: las celdas ya se recortaron en absolutas. `_cells` recorta los tramos del muro curvo por las jambas radiales (`spec.point(s, 0)` con `x≈7·10⁵`, `y≈4,6·10⁶`, donde el paso de un `double` es de unos 10⁻⁹ m). `railing_solid` y `resolve` construyen montantes y recortes de forjado también en absolutas.
   - El ruido de 10⁻⁹ m queda incorporado a los vértices. Después, los recortes coplanares de `boundary` (`convex_difference`/`merge`) generan astillas cuyos vértices están entre 1e-7 y 1e-6 m.
   - El problema se agrava por A2 (tolerancias incoherentes). Es una ruptura del principio «nunca un encuentro válido en 2D que genere huecos en 3D».

4. **Impacto en el flujo `IngeCAD → .arqbim → IngeTrazo → IFC`**
   - `validate_contract` rechaza el fichero entero («sólido abierto o caras mal orientadas»).
   - Si se omitiera la validación, el guardián de IngeTrazo devuelve `volume=None` y `check_scene` lanza «Sólido no estanco».
   - En la práctica, **cualquier proyecto georreferenciado con un muro curvo con carpintería, una barandilla girada o un recinto bajo un forjado parcial no se puede exportar**.

5. **Parche verificado**
   - **De raíz:** resolver el modelo en un origen local entero y devolver las caras a absolutas al final.
   - Verificado sobre las cuatro familias en UTM: **64 de 64 estancos**, frente a 51 de 96 con el código actual (anexo A, `e8.py`).
   - Para muros, el mismo cambio dentro de `solids` lleva los **384 casos a 0 abiertos**, con el volumen exacto conservado (anexo A, `e4.py`).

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

**Corrección de fondo, recomendada porque cubre también defensas, recintos, cubiertas y pilares:** en `exchange.build`, restar a todos los registros un origen entero de proyecto (por ejemplo `floor(min x / 1000) · 1000`) antes de `solve_records`, generar las caras y devolverlas a absolutas con `_a_absolutas` justo antes de escribir el contrato. El contrato no cambia, porque IngeTrazo ya recentra con su propio `survey_offset`.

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

---

## ALTO

### A1 — El encuentro entre dos arcos del mismo círculo es numéricamente inestable

1. **Ubicación:** `arquitectura/geom/curves.py`, `_circle_circle` (114-126), al que llama `junctions._corner` (576-581) en cada nudo entre muros curvos consecutivos.
2. **Causa raíz**
   - Dos muros del mismo círculo (por ejemplo, un recinto circular partido en tres muros por el límite de 350°) tienen centros calculados por dos caminos (`arc_of`) que difieren en ruido. La condición `dd < 1e-12` no los reconoce como el mismo círculo.
   - Con `dd≈1e-10` y `r0−r1≈1e-11`, `a = (r0²−r1²+dd²)/(2dd)` vale cualquier cosa, y se devuelven «intersecciones» en puntos arbitrarios del círculo. Si una cae dentro del límite de inglete, la esquina es falsa. Si no, `_simple` la rechaza y se recurre a `strip()`, que hace un corte recto en lugar del radial.
3. **Medición:** 108 círculos (2–5 muros, tres orientaciones, tres posiciones, ruido 0/1e-10/1e-7):
   - **Código actual:** 21 con aviso «encuentro degenerado», sólido abierto o error de área de más de 5·10⁻³ m². El peor error es de **0,429 m²** (el error esperable por facetado es de 0,0014 m²). En UTM hay casos con exceso de **+0,20 m²** (solape entre muros contiguos).
   - **Con el parche:** quedan 5, con un peor error de 0,001 m². Esos 5 casos tienen un extremo dibujado con un error de 1e-7 y se cierran con A2 y C1 (4 de 5 solo con A2).
4. **Impacto:** huecos o solapes entre muros curvos contiguos en 3D/IFC, superficies y volúmenes incorrectos en las mediciones, y muros abiertos que el guardián rechaza.
5. **Parche**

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

---

### A2 — Tolerancias incoherentes dentro del generador de sólidos

1. **Ubicación:** `arquitectura/geom/solids.py`:
   - `_snap`: `SNAP = 1e-6` (l. 292).
   - `_boundary_local`: `Soldador()`, es decir, 1e-7 (l. 165 y 177).
   - `_fix_tjunctions`: distancia al cuadrado menor que `1e-18`, es decir, 1e-9 (l. 252), y `t ∈ (1e-9, 1−1e-9)`.
   - `polygon.clip_halfplane`, `_split_edges`: 1e-9.
2. **Causa raíz**
   - `_snap` mueve vértices hasta 1e-6 m, así que una arista desplazada puede dejar un vértice vecino a 1e-7–1e-6 m de su recta.
   - `_fix_tjunctions` solo inserta vértices a menos de 1e-9 m, y el soldado final une a 1e-7. Resultado: uniones en T sin partir y micro-aristas sin unir.
   - Es la otra mitad de C1 y de los 5 casos residuales de A1.
3. **Medición:** con las cuatro familias de C1 en UTM y origen, usar `SNAP` en las dos tolerancias sube de **51 a 86 estancos de 96**. Sumado a C1 llega al 100 %.
4. **Impacto:** sólidos abiertos que dependen del orden de recorte y de la posición, difíciles de reproducir.
5. **Parche**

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

Hay que mover `SNAP = 1e-6` antes de `_boundary_local`, o importarlo de `soldadura` como `TOLERANCIA_SOLIDOS`. Así habría **una sola constante** compartida por `_snap`, `Soldador` y las uniones en T, y el validador de la extensión, que suelda a 1e-7, seguiría viendo vértices distintos (separados al menos 1e-6).

---

### A3 — `round()` sigue siendo la identidad de los vértices en el núcleo (invariante 1)

**Inventario de `round()` en el alcance:**

| Ubicación | Uso | Coordenadas | Veredicto |
|---|---|---|---|
| `geom/polygon.py:25-26` `key()` → `round(p, 9)` | Identidad de vértices en `dedupe`, `_split_edges`, `boundary_edges` (cancelación de aristas), `loops_from_edges` y `merge` | **Absolutas** en `junctions.solve` (`loops` → `footprint` del `.arqbim`), `spaces.components` (recintos) y `plan_outline`; locales dentro de `solids.boundary` | **Infracción** |
| `geom/junctions.py:664` `round(v, 7)` | Elimina aristas duplicadas entre redes verticales | Absolutas | **Infracción** |
| `geom/junctions.py:690-691` `round(·, 7)` | Agrupa aristas colineales del mismo muro | Absolutas: `cross(u, a)` vale unos 4,6·10⁶ en UTM | **Infracción** |
| `geom/solids.py:118` | Valores redondeados en la clave del plano | No se usan (se agrupa con `Soldador`) | Código muerto (B1) |
| `geom/solids.py:230` | Clave de diccionario en `_fix_tjunctions` | Locales | **Infracción** (corregida en A2) |
| `geom/curves.py:157`, `185` | Agrupa cuerdas en arcos DXF y encadena segmentos | Absolutas | **Infracción** (solo 2D) |
| `defensas.py:134` | `PorcentajeHuecos` | — | Permitido (presentación) |

1. **Causa raíz**
   - En `y ≈ 4,6·10⁶` el paso del `double` es de 9,3·10⁻¹⁰ m, prácticamente el escalón de `round(·, 9)`. Dos cálculos del mismo vértice que difieren en una unidad caen en celdas distintas casi siempre: es el mismo defecto que R25 corrigió solo en `solids`.
   - Además, `loops_from_edges` (l. 329-330) cierra en silencio un lazo que no encuentra continuación (`if not cand: break`) y lo devuelve como si fuera válido.
2. **Medición:** la misma planta de prueba (rectángulo, tabique en T y muro curvo) da **80 segmentos de planta cerca del origen y 84 en UTM girado**, con la geometría idéntica. Las huellas de recintos (`components`) no cambiaron en las pruebas: el riesgo existe, pero no se ha reproducido ahí.
3. **Impacto:** en 2D aparecen líneas sobrantes o partidas en el contorno de los muros en planta. En el contrato, `footprint` y recintos pueden partirse o perder huecos interiores en proyectos UTM. Es una desincronización 2D/3D pendiente de manifestarse.
4. **Parche**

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

Para `curves.arcs_in` y `_chains`, lo mismo: claves con `Soldador`. Ojo: `polygon.dedupe` usa `key` entre vecinos consecutivos, así que basta comparar con `math.dist(p, q) <= TOLERANCIA`.

---

## MEDIO

### M1 — IngeCAD exporta sin comprobar la hermeticidad, y el comprobador está duplicado

1. **Ubicación:** `arquitectura/exchange.py` (`build`, `_element`). El comprobador existe en `ingetrazo_ext/arquitectura_bim.py`, `validate_contract.boundary` (unas 20 líneas), y otra vez en `tests/test_solids.py:7-20`, `tests/test_muros_curvos_v2.py:70-84` y `tests/test_soldadura_lejos_del_origen.py:47-60`, con criterios distintos (dos usan `round(·, 9)`).
2. **Causa raíz:** el error de C1 solo aflora al importar en IngeTrazo, y cada copia del comprobador puede discrepar. Las pruebas con `round` no habrían detectado C1. Contraviene el invariante 4 (no duplicar).
3. **Impacto:** el usuario descubre el fallo fuera de IngeCAD, sin el elemento resaltado (`integrity.highlight` no se usa para esto).
4. **Parche:** una sola función en `geom/soldadura.py`, que usen el exportador, la extensión y las pruebas.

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

---

### M2 — El núcleo `geom` depende de módulos de dominio superiores (invariante 3)

1. **Ubicación**
   - `geom/solids.py:54`: `from ..openings import cut_band`.
   - `geom/bands.py:29-30, 37, 69`: `..recubrimientos_pilar`, `..sections`.
2. **Causa raíz:** `geom` debería ser la capa base pura, pero importa (de forma diferida) módulos del plugin. `openings` importa a su vez `cabinets`, que en sus funciones importa `PySide6` y `transactions` (`core.*`). Hoy funciona porque las importaciones de nivel superior son puras, pero es una dependencia circular (`openings → geom.junctions`, `geom.solids → openings`).
3. **Impacto:** riesgo de que la importación de `geom` en IngeTrazo, o fuera de IngeCAD, arrastre Qt o `core` tras un cambio inocente en `openings`/`cabinets`.
4. **Parche:** mover `cut_band` (que solo usa `spec` y el registro) a `geom/bandas_hueco.py` y dejar en `openings` un reexporte. `column_inputs`/`solve_records` deberían recibir las funciones de pilar inyectadas, por ejemplo con `solve_records(walls, columns, partitions, *, geometria_pilar=None, en_altura=None)`.

---

### M3 — `except Exception` en `bands.column_inputs` oculta errores de recubrimiento de pilares

1. **Ubicación:** `arquitectura/geom/bands.py:34-41`.
2. **Causa raíz:** cualquier error al calcular el núcleo del pilar (dato dañado, perfil desconocido) se convierte en `core, cover = None, 0.0` sin aviso.
3. **Impacto:** los muros dejan de recuperar el recubrimiento que tienen dentro (`_give_back_covering`), y cambia el reparto de superficie entre pilar y muro en 2D, 3D e IFC sin que nadie lo sepa.
4. **Parche**

```diff
-        except Exception:  # noqa: BLE001  (an old record: the footprint is all)
-            core, cover = None, 0.0
+        except (KeyError, TypeError, ValueError) as exc:   # registro antiguo
+            core, cover = None, 0.0
+            avisos.append(f'Pilar {cid}: recubrimiento no interpretable ({exc}); '
+                          'se usa su huella completa')
```

`avisos` debería pasar a `combined.warnings` en `solve_records`.

---

## BAJO

| # | Ubicación | Causa raíz | Impacto | Parche |
|---|---|---|---|---|
| B1 | `geom/solids.py:118, 125` | `round(nx,R)`, `round(ny,R)` y `round(c,R)` se guardan en la tupla del plano, pero la agrupación usa `Soldador` y `_to3d` los descarta | Código muerto que parece una infracción del invariante 1 | `out.append((("v", nx, ny, c), sign, rect))` y adaptar `_to3d`/`_boundary_local` (`plane[1:4]`) |
| B2 | `geom/solids.py:225-257` | `_fix_tjunctions` recorre todos los vértices por cada arista, O(V·E) | En muros curvos largos, cientos de vértices: coste cuadrático en cada exportación | Índice por celdas (`Soldador._celdas`) o caja de la arista, como `_split_edges` |
| B3 | `openings.py:385-396` `cut_polygon(extra=1e-3)` frente a `curves.CHORD = 1e-3` | El sobrante del corte iguala la flecha máxima de cuerda: en el caso límite, la cuerda del corte toca la cara facetada del muro | Posibles astillas de longitud nula en las jambas en planta (solo 2D) | `extra = 2 * CV.CHORD` |
| B4 | `curved_carpentry.py:58` frente a `geom/curves.py:22` | La carpintería curva factoriza con flecha de hasta 2 mm y el muro con 1 mm | Verificado: no hay solape (la carpintería va entre jambas radiales comunes), pero la cara del cerco y la del muro no coinciden en IFC | Usar `min(facet_sagitta, CV.CHORD)` o documentar la diferencia |
| B5 | `slabs.py:7-8` | El módulo mezcla órdenes de IngeCAD (`core.commands`, `core.actions`) con geometría pura (`elements`, `region`), y `space_envelope.boundaries` lo importa | `space_envelope` no se puede usar fuera de IngeCAD aunque sea cálculo | Separar `slabs_modelo.py` (lectura y geometría) de `slabs.py` (órdenes) |
| B6 | `slabs.py:86-100` `EditSlab.undo` | Igual que la Tarea 1-A2: `_xdata` reescribe `ARQMARCO` y `undo` no restaura el marco anterior | Deshacer no es byte a byte simétrico | Guardar y restaurar `ARQMARCO`, como `wall_network._apply_columns` |

---

## Orden de corrección recomendado

1. **C1** (origen local en `exchange.build`, o al menos en `solids.wall_solid`/`layered_wall_solid`) **+ A2** (una sola tolerancia en `solids`). Desbloquea la exportación de proyectos UTM. En las pruebas, el 100 % de los casos queda estanco.
2. **A1:** esquinas entre arcos del mismo círculo.
3. **M1:** `es_estanco` único en `soldadura` y llamada en `exchange._element`, para que el fallo se vea en IngeCAD y con el elemento identificado.
4. **A3:** retirar `round()` de `polygon.key`, `plan_outline` y `curves`.
5. M2, M3 y el bloque BAJO.

Cada corrección necesita su prueba de regresión. Las familias del anexo A, convertidas en `pytest`, cubren C1, A1 y A2 sin IngeCAD.

---

## Anexo A — Reproducción (Python puro, sin IngeCAD)

```python
# Carga arquitectura.geom sin ejecutar arquitectura/__init__.py (que exige IngeCAD)
import sys, types, math, importlib
from collections import Counter
pkg = types.ModuleType('arquitectura'); pkg.__path__ = ['arquitectura']; sys.modules['arquitectura'] = pkg
J = importlib.import_module('arquitectura.geom.junctions')
S = importlib.import_module('arquitectura.geom.solids')
SO = importlib.import_module('arquitectura.geom.soldadura')

def cerrado(faces):                      # criterio de validate_contract
    s = SO.Soldador(); usos, sen = Counter(), Counter()
    for o, hs in faces:
        for l in [o, *hs]:
            k = [s.indice(p) for p in l]
            for a, b in zip(k, k[1:] + k[:1]):
                if a != b:
                    c = (min(a, b), max(a, b)); usos[c] += 1; sen[c] += 1 if a < b else -1
    return all(n == 2 for n in usos.values()) and not any(sen.values())

for off in ((0, 0), (700000, 4600000)):
    w = J.Wall('c', (off[0] + 10, off[1]), (off[0] + 10, off[1] + 8), 0.3, bulge=0.3)
    r = J.solve([w])
    f, v = S.wall_solid(r.walls['c']['pieces'], w.a, w.u, 0, 2.7,
                        [dict(offset=1, width=0.9, sill=0, height=2.1)], spec=w)
    print(off, 'estanco' if cerrado(f) else 'ABIERTO')
# Resultado en 1.48.90-dev: (0, 0) estanco · (700000, 4600000) ABIERTO
```

Resultados de las baterías ejecutadas:

| Prueba | Actual | Con parche |
|---|---|---|
| `e4`: muros curvos con huecos, 384 casos UTM | 372 abiertos | 0 (C1 en `solids`) |
| `e7`: 4 familias × 24 escenarios | 51 de 96 estancos | 86 de 96 (A2) |
| `e8`: mismo conjunto resuelto en local y devuelto a UTM | — | 64 de 64 (C1 en `exchange`) |
| `e10`: 108 recintos circulares | 21 defectuosos, peor error 0,429 m² | 5 defectuosos, peor error 0,001 m² (A1) |
| `e12`: los 5 residuales de A1 | — | 4 de 5 con A2 |
