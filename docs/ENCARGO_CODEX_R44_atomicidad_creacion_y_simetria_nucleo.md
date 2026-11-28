# Encargo a Codex — R44: atomicidad del Deshacer en creación y simetría / invariantes del núcleo geométrico

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.41-dev** (último commit de Claude,
identidad `Urkoh00`). Batería: **2465 passed, 3 skipped, 0 fallos** con
`QT_QPA_PLATFORM=offscreen INGECAD_SRC=/…/ingecad INGETRAZO_SRC=/…/ingetrazo`.

**Qué ya integró Claude de tu auditoría profunda** (no rehacer): escritura atómica
de los CSV de medición (`arquitectura/escritura.py`), `ARQVALIDAR` que no se
interrumpe con un recinto abierto (`quality._space_issues`), y el resumen de
`EXPORTARBIM` sin la orden inexistente `MEDICIONES` (cita `SUPERFICIES` y los CSV
de cubierta/estructura/pluviales).

**Qué queda abierto y es este encargo:** los dos puntos que tú mismo dejaste sin
cerrar — la **atomicidad del Deshacer en rutas de creación** y la **simetría de
muros / invariantes del núcleo geométrico**. No disponemos de tus diffs de esos
dos (se perdieron en la transferencia); por eso los especificamos aquí de nuevo.

---

## Reglas permanentes (no negociables)

1. **Identidad de TODOS los commits** (autor y *committer*):
   `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`. «Unverified» en GitHub
   es lo esperado; no reescribir a identidad de ninguna IA.
2. **Nunca `round()`** para identificar puntos, ejes, vértices o huellas
   (fingerprints). Para comparar posiciones, tolerancia explícita
   (`geom.soldadura.TOLERANCIA` o la que proceda). El redondeo solo vale para
   *cantidades* de Pset/medición.
3. **Sin nombres comerciales** en código, comentarios, UI o tests (ni de CAD, ni
   de programas de cálculo, etc.). **Sin librerías ni SDK de terceros** para el
   núcleo; el plugin no lee ni escribe formatos propietarios.
4. **Cada cambio con su test que falla primero** (rojo → verde). Código y mensajes
   en español.
5. **Entregar para revisión de Claude** (parches `git am` sobre v1.48.41-dev + un
   informe). **No publicar nada** sin el visto bueno expreso del propietario.

---

## Hallazgo A — Atomicidad del Deshacer en la creación de elementos

### Situación
La ruta principal de creación/edición ya es atómica:
`arquitectura/transactions.py :: SafeArchitecturalCommand.do` aplica los
subcomandos y, si uno falla, **revierte en orden inverso los ya aplicados antes de
`History.record()`** (incluye `preflight`, `check_locked` y `require_new`).
`apply_architectural_change(...)` envuelve en ese comando `[NewLayerCommand…,
change, ArchitecturalRegeneration()]`.

El riesgo que señalaste es el de **rutas de creación que NO pasan por
`apply_architectural_change` / `SafeArchitecturalCommand`**: una orden que ejecuta
su comando directamente (`ctx.execute(...)` / `history.execute(...)`), añade una o
varias entidades al *modelspace* y hace trabajo posterior que puede fallar
(regeneración, huecos, asociación de recinto, cotas, vistas derivadas), dejando una
**entidad huérfana sin paso de Deshacer** o un Deshacer que no restaura por
completo.

### Qué se pide
1. **Inventario**: enumera en el informe cada orden que **crea** elementos
   (MURO, MUROCURVO, MUROPARALELO, PILAR, CARPINTERIA/PUERTAARQ/VENTANAARQ/HUECOARQ,
   ARMARIOBIM, FORJADO, CUBIERTAARQ, RECINTO, PARTICIONVIRTUAL, ESCALERA, DEFENSA,
   LINEASAMURO, EJES/PILARESENEJES, y cualquier derivado) y di **por qué ruta**
   registra su Deshacer: `SafeArchitecturalCommand`, otro comando compuesto con
   reversión, o ejecución directa sin reversión.
2. **Corrige** las rutas que no sean atómicas para que una creación sea **todo o
   nada**: o se envuelven en `SafeArchitecturalCommand` (o un equivalente que
   revierta los subpasos aplicados antes de registrar), o el comando implementa un
   `undo` autosuficiente que elimina lo que su `do` llegó a crear aunque falle a
   mitad. Sin `round()`, sin tocar ids de elementos ajenos.
3. **No cambies** el comportamiento de las órdenes que ya son atómicas.

### Criterios de aceptación (tests)
- **Arnés de fallo inyectado**: para cada orden de creación del inventario, un test
  que **fuerza un fallo a mitad** (p. ej. parcheando el paso posterior —
  regeneración de contornos, apertura de hueco, asociación de recinto, cota o vista
  derivada— para que lance), y comprueba:
  - **0 entidades huérfanas**: el nº de entidades del *modelspace* y los ids
    arquitectónicos vuelven a ser **exactamente** los de antes de la orden.
  - **Un solo Deshacer**: si la orden llegó a registrarse, un único Undo restaura
    el estado previo (geometría, XDATA, capas y grupos); si falló antes de
    registrar, no queda nada que deshacer.
  - **Sin ids nuevos colgando** ni grupos 1000 a medias.
- La batería completa sigue **verde** (2465+).

---

## Hallazgo B — Simetría de muros e invariantes del núcleo geométrico

### Situación
Las transformaciones nativas de IngeCAD (mover, girar, escalar, **simetría**,
copiar) se leen del *marco* del elemento y se aplican a sus datos:

`arquitectura/sync.py :: sync_changes` → `frame.read_frame(e)` / `frame.moved(fr)`
→ `frame.reconcile(e, m, notes)` → **`frame.transform_record(m, aff, entity, …)`**.

La reflexión se detecta por `Affine.mirrored` (`det < 0`) y, para muros, la rama de
`transform_record` (aprox. líneas **154-192**) recalcula eje, espesor, `bulge`,
`reference` y `cara_exterior`. El caso que señalaste —**simetría respecto a la
propia línea de referencia del muro**— es el delicado: el eje se mapea sobre sí
mismo (`a,b` invariantes), pero el muro **cambia de lado**; si `reference`/
`cara_exterior`/charnela de los huecos no se intercambian de forma coherente, la
planta 2D y el modelo 3D dejan de coincidir (huecos/solapes en 3D que no se ven en
planta). Dijiste además que **los invariantes del núcleo geométrico siguen
abiertos**.

### Principio que hay que garantizar (huella única)
La representación 2D, la geometría 3D (planta por bandas) y el IFC proceden de **una
sola definición**. Por tanto, tras **cualquier** transformación nativa —y en
particular una simetría respecto a **cualquier** eje, incluido el propio eje del
muro— debe cumplirse:

- **I1 — Coherencia 2D/3D:** el contorno 2D regenerado (`wall_network` /
  `geom.junctions.plan_items`) y la planta por bandas (`geom.bands.solve_records`)
  del modelo transformado coinciden con los de aplicar la **misma** transformación
  al modelo original. Sin huecos ni solapes nuevos en los encuentros.
- **I2 — Caras y lados:** `reference` (eje/izquierda/derecha) y `cara_exterior`
  quedan del lado correcto; en una reflexión se intercambian izquierda↔derecha de
  forma consistente con el sentido del eje.
- **I3 — Huecos:** cada carpintería conserva su muro anfitrión, su posición a lo
  largo del eje y su **charnela/mano** reflejada correctamente (`hinge`/`side`).
- **I4 — Curvos:** en muro curvo, el `bulge` cambia de signo con la reflexión y el
  arco queda idéntico al de transformar el original (la geometría dibujada es la
  autoridad).
- **I5 — Identidad y Deshacer:** la transformación mantiene el id del elemento (una
  **copia** sí recibe id nuevo con `copied_from`), y un **solo Deshacer** restaura
  exactamente el estado previo. **Sin `round()`** para identificar puntos/caras.

### Qué se pide
1. Un **test de propiedad** (parametrizado) que, para un repertorio de muros —
   `reference` ∈ {eje, izquierda, derecha}; **recto y curvo**; con y sin **hueco**;
   aislado y en **esquina** (encuentro en L) — aplique una simetría respecto a
   varios ejes: horizontal, vertical, a 37°, **el propio eje del muro** y una
   perpendicular a él; y verifique I1–I5 comparando contra aplicar la misma
   `Matrix44` de reflexión al modelo original (como ya hace, por ejemplo,
   `tests/test_r19_quality.py` con `ezdxf.transform` + `Matrix44.z_rotate`).
2. **Corrige** `frame.transform_record` / `frame.reconcile` (y lo que haga falta en
   `sync.sync_changes`) donde el test destape incoherencias, respetando las reglas
   (sin `round()` para identidad; tolerancia explícita; la geometría dibujada es la
   autoridad del eje/bulge).
3. Deja constancia en el informe de **qué invariante fallaba** y con qué eje, y de
   que la batería completa queda **verde**.

### Criterios de aceptación
- El test de propiedad pasa para **todas** las combinaciones, con énfasis en la
  simetría respecto al **propio eje** y a una **perpendicular** al eje.
- Para al menos un caso en esquina, se comprueba explícitamente **I1** (contorno
  regenerado y planta por bandas idénticos a transformar el original) — es el que
  evita «correcto en planta, con huecos en 3D».
- Batería completa **verde** (2465+), sin regresión en los tests de marco/sync
  existentes (`frame`, `sync`, `test_r19_quality`, conversión, etc.).

---

## Entrega
- Parches **`git am`** sobre **v1.48.41-dev**, identidad `Urkoh00`, cada cambio con
  su test.
- Un **informe** con: inventario del Hallazgo A; invariante(s) que fallaban en el
  Hallazgo B y con qué ejes; y la salida de la batería completa.
- **No publicar.** Claude revisa (checksums, `round`/nombres comerciales/terceros,
  identidad, batería con ambos anfitriones) e integra con bump de versión.
