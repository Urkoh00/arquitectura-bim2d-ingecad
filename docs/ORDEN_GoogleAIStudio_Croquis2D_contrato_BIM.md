# Orden de ejecución — Google AI Studio · Croquis2D: adaptarlo a Arquitectura (IngeCAD)

**Dirección:** Claude (director). **Ejecuta:** Google AI Studio, en **Croquis2D**.
**Base:** la versión v7 que ya **corrige** Claude (compila; ver
`EXPLICACION_ARREGLO_sintaxis.md`). Fecha: 2026-11-28.

## 0. Qué queremos (contexto)

Croquis2D funciona bien como **reconocimiento de imagen → CAD** (OpenCV). Queremos
conectarlo a nuestro plugin de **autoría BIM** (IngeCAD «Arquitectura») como **front-end**,
igual que plantagen. Principio rector del proyecto: **2D, 3D e IFC proceden de una sola
definición** (la del muro por su eje). **Croquis2D define por eje; Arquitectura resuelve
encuentros, 3D e IFC.** No cambies el reconocimiento; adapta la **salida** a nuestro
contrato y no dupliques lo que ya hacemos nosotros.

> Reparto: tú (Croquis2D) entregas el **mismo contrato JSON** que plantagen; nuestro
> importador (lo hace Codex, encargo R45) lo convierte en objetos BIM. Un **único puente**
> para los dos front-ends.

## 1. Corregir y estabilizar (bloqueante)
- Incorpora el **arreglo de sintaxis** ya hecho (línea 1759 del BC3 y las 7 escrituras del
  exportador 3D) y **re-exporta sin corrupción** (que ningún `\n` se convierta en salto de
  línea real dentro de las cadenas). Verifica con `python -m py_compile` **los dos módulos**.
- Corrige el `SyntaxWarning` del `~K` BC3 (línea 1756): separadores FIEBDC-3 como **barras
  invertidas literales** (cadena «raw»), no `\x02`/`\x03`.

## 2. Emitir el contrato puente BIM (igual que plantagen)
Añade una salida **`planta_bim_vN.json`** con el esquema **`bim_bridge` 1.0.0** (el mismo
que plantagen; ver `ESQUEMA_BIM_BRIDGE.md`), **en metros**:
- **`muros[]`**: **eje** (`x1,y1,x2,y2` del centro del muro) + `espesor` + `tipo` +
  `referencia` + `altura` + `cota_base` + `nivel`. **Da el eje, no las dos caras.** Mapea tu
  clasificación de **13 capas** a tipos genéricos (`muro_exterior`, `muro_medianero`,
  `tabique_interior`…). El espesor ya lo mides por `distanceTransform`: úsalo.
- **`huecos[]`**: `clase` (puerta/ventana) + **`muro_id` existente** + `center_s` (abscisa
  real en metros sobre el eje del muro anfitrión) + `ancho` + `alto` + `mano`/`sentido`.
  **Integridad obligatoria:** todo `muro_id` debe estar en `muros[]`; `0 ≤ center_s ≤
  longitud`. (Es el punto frágil: ánclalo bien, sobre todo en huecos perimetrales.)
- **`recintos[]`**: `semilla` interior + `uso` + `cota`/`nivel` + `humedo` +
  `requiere_ventana`.
- **`separaciones_virtuales[]`**: ambientes abiertos (cocina–salón) como línea entre dos
  recintos, no muro.
- **Escala:** usa tu `CALIBRAR_ESCALA` (2 puntos → metros_por_pixel) para entregar **todo en
  metros**. Declara `unidades: "m"` en la cabecera.

## 3. OpenCV se queda en Croquis2D
El **reconocimiento** (cv2/numpy) ocurre en Croquis2D; a nuestro plugin solo cruza el
**JSON plano**. Nuestro plugin **no debe depender de OpenCV**.

## 4. Modo «solo-BIM»
Opción para escribir **solo** `planta_bim_vN.json` y **no** generar (ni forzar) tu propio
**3D (OBJ/DXF 3D)**, **BC3**, ni el **DXF de dobles líneas de muro con caras resueltas**:
eso lo hace Arquitectura y chocaría con nuestra regeneración.

## 5. Qué NO hacer (límites)
- **No** exportes caras resueltas / `wall_polygons` ni el DXF de muro con sus dos líneas
  «para ayudar»: solo ejes.
- **No** generes 3D ni IFC desde Croquis2D (rompe «una sola definición»).
- **No** dupliques el motor de encuentros: la **T es una unión** que resuelve Arquitectura;
  exporta un muro **continuo entre nodos**, no partido en la T.
- Tu `ResolvedorEncuentrosMuros`, `Exportador3DIngecad`, `VerificadorAccesibilidadSUA` y
  `GeneradorMedicionesBC3` siguen siendo tuyos para tu uso autónomo, pero **no cruzan** al
  plugin.

## 6. Convenios
- **Metros**; tipos de muro y usos con **nombres genéricos** (sin marcas comerciales en los
  valores del JSON).
- Ids **estables** por elemento; añade `origen: "croquis2d"` y, si quieres, la referencia de
  la imagen de origen, para que el importador pueda regenerar sin duplicar.
- Cabecera **SPDX GPL-3.0-or-later**; textos en español.

## 7. Criterios de aceptación
- De una **imagen de croquis** de ejemplo sale un `planta_bim_v1.json` que **pasa el test de
  contrato**: todo muro con `eje` y `espesor>0`; todo hueco con `muro_id` existente y
  `center_s` en rango; toda `semilla` fuera de muros; `unidades="m"`; sin `wall_polygons`,
  caras, DXF de muro ni IFC.
- La capa que emite el JSON funciona **sin** que el plugin cargue OpenCV.
- Ambos módulos compilan (`py_compile`), sin la corrupción de cadenas.

---
*Con este contrato, el importador `ARQIMPORTAPLANTAGEN` (que Codex construye en Arquitectura,
R45) sirve también para Croquis2D: un solo puente, dos front-ends (generativo y de
reconocimiento). Si prefieres, podemos renombrar el esquema a algo neutro (`bim_bridge`)
ya que lo comparten los dos.*
