# Encargo a Codex — R45: importador de plantagen en Arquitectura (`ARQIMPORTAPLANTAGEN`)

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.42-dev** (último commit integrado,
identidad `Urkoh00`). Batería: **2758 passed, 3 skipped, 0 fallos** con
`QT_QPA_PLATFORM=offscreen INGECAD_SRC=/…/ingecad INGETRAZO_SRC=/…/ingetrazo ARQ_PERFIL=termico`.

**Dirección:** Claude. **Ejecuta:** Codex, en Arquitectura. Diseño del puente por
Claude; implementación con tests por Codex.

---

## 0. Qué aplicación vamos a integrar (contexto)

**plantagen** es un **generador automático de plantas**: a partir de un programa de
estancias (áreas, adyacencias, reglas), un solver propone distribuciones y las
compara. Es un plugin de IngeCAD aparte, propiedad del cliente (desarrollado con la
IA Grok). **No** lo metemos en nuestro plugin ni dependemos de su solver.

La integración es por **contrato**: plantagen **define por eje** y nos entrega un
**JSON puente**; **Arquitectura** lo convierte en objetos BIM y, desde ahí, resuelve
encuentros, 3D e IFC por el flujo normal. Principio rector del proyecto: **2D, 3D e
IFC proceden de una sola definición** (la del muro por su eje).

> Reparto: en paralelo, Grok robustece el JSON en plantagen v1.8 (integridad de
> huecos, pasillo como recinto, separaciones virtuales declarativas, capa fina sin
> solver, test de contrato, modo «solo-BIM»). **Tu trabajo es el lado host: el
> importador.** No tocas plantagen; codificas **contra el esquema**, no contra un
> build concreto, y validas la entrada a la defensiva.

**Importante — alcance y plazo:** esto es una **capacidad posterior a la 1.0.0**. No
debe entrar en el perfil **Planos 2D publicado** ni poner en riesgo la congelación
del 3-12. Añade la orden pero **no** la incluyas en `perfiles.PUBLICADOS` (sigue
siendo `("planos",)`); déjala en un perfil no publicado (p. ej. `bim`) o tras una
puerta de activación, de modo que la 1.0 no la exponga.

---

## 1. El contrato JSON (esquema `plantagen_bim_bridge` 1.0.0)

Entrada: un fichero `planta_bim_vN.json`. Estructura (en **metros**):

```json
{
  "cabecera": { "schema": "plantagen_bim_bridge", "schema_version": "1.0.0",
                "unidades": "m", "altura_muro_m": 2.7, "cota_nivel_m": 0.0,
                "nivel_por_defecto": "planta_baja" },
  "muros": [ { "id": "W001",
               "eje": { "x1": .., "y1": .., "x2": .., "y2": .. },
               "espesor": 0.30, "tipo": "muro_exterior|muro_medianero|tabique_interior|…",
               "referencia": "eje", "cara_exterior": true,
               "altura": 2.7, "cota_base": 0.0, "nivel": "planta_baja" } ],
  "huecos": [ { "id": "D1", "clase": "puerta|ventana", "muro_id": "W001",
                "center_s": 1.25, "ancho": 0.80, "alto": 2.1,
                "mano": "izquierda|derecha", "sentido_apertura": "hacia_dentro|hacia_fuera" } ],
  "recintos": [ { "id": "salon", "uso": "salon", "semilla": { "x": .., "y": .. },
                  "cota": 0.0, "nivel": "planta_baja", "humedo": false,
                  "requiere_ventana": true, "area_m2": 28.0 } ],
  "separaciones_virtuales": [ { "id": "SV_a_b", "recinto_a": "..", "recinto_b": "..",
                                "linea": { "x1": .., "y1": .., "x2": .., "y2": .. } } ],
  "circulacion": { }, "validacion": { }
}
```

Tipos de muro genéricos: `muro_exterior`, `muro_medianero`, `tabique_interior`,
`tabique_ligero`, `tabique_acustico`, `tabique_humedo`. Usos: `salon`, `cocina`,
`dormitorio`, `bano`, `aseo`, `pasillo`, `garaje`, `estudio`, `trastero`, `estancia`.
El JSON **no** trae `wall_polygons`, caras resueltas, DXF de muro ni IFC.

---

## 2. Tarea: `ARQIMPORTAPLANTAGEN`

Una orden (y su módulo, p. ej. `arquitectura/importar_plantagen.py`) que lee el JSON
y crea los objetos BIM reutilizando las APIs existentes. **No** escribas un motor
nuevo; **reutiliza**:

- **Muros:** por cada `muros[]`, `architectural_v10.create_wall(a=(x1,y1), b=(x2,y2),
  thickness=espesor, height=altura, base=cota_base, reference=referencia, bulge=0.0,
  **bim)` con el `tipo` mapeado a categoría/tipo de muro (sin nombres comerciales).
  El eje del muro creado debe ser `(x1,y1)→(x2,y2)` para que `center_s` de los huecos
  cuadre con el `offset` nuestro.
- **Huecos:** por cada `huecos[]`, localiza el muro por `muro_id` y
  `architectural_v10.create_opening(wall, offset=center_s, width=ancho, sill=<0 para
  puerta / sill para ventana>, height=alto, kind='puerta'|'ventana', **bim)`. Mapea
  `mano`/`sentido_apertura` a nuestra charnela/mano.
- **Recintos:** por cada `recintos[]`, crea el recinto **por semilla** (la vía de la
  orden `RECINTO`, dejando que `geom/spaces.py` cierre el contorno contra los muros),
  con `use=uso`, `height`, `base=cota`, `level=nivel`.
- **Separaciones virtuales:** por cada `separaciones_virtuales[]`,
  `particiones_virtuales.create([(x1,y1),(x2,y2)], name=id)`.
- **Un solo Deshacer:** envuelve toda la importación en un único grupo
  (`transactions.apply_architectural_change` / un compuesto seguro), y a continuación
  deja el **flujo normal**: regeneración de encuentros (`UNIONESARQ`) → 3D → IFC
  (`EXPORTARBIM`). Nada de resolver caras tú.

### Identidad y ciclo de vida
- Prefijo estable de id para lo generado: `PG-W001`, `PG-D003`, etc., distinguible de
  lo dibujado a mano.
- Metadato de **origen** en las propiedades/XDATA ARQ: `origen="plantagen"` + `variante`.
- **Reimportación limpia:** una segunda importación debe poder **borrar solo lo marcado
  `origen=plantagen`** y volver a crear, sin duplicar lo dibujado a mano. (Un solo
  Deshacer para la operación completa.)

### Validación defensiva (filosofía ARQVALIDAR: informar, no reventar)
Antes de crear, valida el contrato y **avisa** (no abortes con traza) ante:
- `cabecera.unidades != "m"` (convierte si viene en mm y lo declara; si no, avisa);
- `hueco.muro_id` que **no existe** en `muros[]`;
- `center_s` fuera de `[0, longitud_del_muro]`, o `center_s ± ancho/2` fuera del tramo;
- `semilla` que cae **dentro** de un muro o pilar;
- `schema`/`schema_version` desconocidos.
Importa lo válido y reporta lo omitido, como hace `EXPORTARBIM`/`ARQVALIDAR`.

---

## 3. Reglas permanentes (no negociables)

1. **Identidad de TODOS los commits** (autor y *committer*):
   `Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`. «Unverified» es lo esperado.
2. **Nunca `round()`** para identificar puntos, ejes, vértices o huellas; tolerancia
   explícita para comparar posiciones. El redondeo solo para cantidades de medición.
3. **Sin nombres comerciales** en código, UI, comentarios o en los **valores** del
   modelo (tipos/materiales genéricos). «plantagen» puede nombrarse como la app de
   origen en la orden/ayuda/metadato `origen`, pero no como marca en los elementos.
4. **Sin terceros nuevos** en el núcleo: el importador lee **solo el JSON**; **nada de
   ortools**, nada de importar código de plantagen.
5. **No dupliques** `geom/junctions.py` ni el motor de encuentros; la T y las uniones
   las resuelve Arquitectura a partir de los ejes.
6. **Cada cambio con su test que falla primero**; código y textos en español.
7. **Entregar para revisión de Claude** (ZIP + `SHA256SUMS` + parches `git am` sobre
   v1.48.42-dev + informe). **No publicar** fuera de la rama autorizada.

---

## 4. Criterios de aceptación (tests)

- **Fixture + ida y vuelta mínima:** un `planta_bim_v1.json` de referencia (lo genera
  plantagen; incluye en el ZIP uno de ejemplo) con **huecos perimetrales**,
  **cocina–salón abierto** (separación virtual) y **pasillo**. El test:
  1. importa y comprueba que se crean **N muros, M huecos, R recintos** con la
     geometría esperada (eje, espesor, altura, cota; huecos en su muro con el `offset`
     correcto; recintos cerrados por semilla; separaciones virtuales colocadas);
  2. la importación ocupa **un solo Deshacer** y lo restaura por completo;
  3. tras `UNIONESARQ`, el contorno regenerado es coherente (sin líneas sin muro);
  4. `EXPORTARBIM` produce un **IFC de humo** con esos muros/huecos/recintos.
- **Reimportación:** una segunda importación con `origen=plantagen` **sustituye** lo
  marcado sin duplicar lo dibujado a mano.
- **Validación defensiva:** casos rojos (muro_id inexistente, center_s fuera de rango,
  semilla dentro de muro, unidades != m) se **informan** y no abortan la importación.
- La **orden no entra en el perfil publicado** (`perfiles.PUBLICADOS == ("planos",)`
  sigue igual); test que lo fije.
- **Batería completa verde** (≥2758) con ambos anfitriones.

---

## 5. Orden de trabajo recomendado
1. Lector + validador defensivo del contrato (sin crear nada aún) + sus tests rojos.
2. Creación de **muros** por eje (un solo Deshacer) + test de geometría.
3. **Huecos** anclados por `center_s` + test de posición/mano.
4. **Recintos** por semilla + **separaciones virtuales** + test de cierre.
5. Metadato `origen`/prefijo y **reimportación** limpia + test.
6. Ida y vuelta con `UNIONESARQ` → `EXPORTARBIM` (IFC de humo) + test.
7. Gate del perfil (fuera de `PUBLICADOS`) + batería completa.

Entregar cuando 1–6 estén verdes; el gate de perfil va en la misma entrega.

---

## Addenda (2026-11-28) — Convención de orientación `mano` / dentro–fuera (confirmada)

Pregunta de Codex: el esquema no fija desde qué cara se interpreta «mano» ni qué lado
es «dentro». **Convención confirmada por el director**, anclada al **eje dirigido** del
muro `a(x1,y1) → b(x2,y2)` y a su **normal izquierda** (la misma de `frame.py`):

- **Lado:** *izquierdo* = normal a la izquierda del sentido `a→b`; *derecho* el opuesto.
- **`mano`:** `izquierda` = bisagra en la **jamba inicial** (junto a `a`); `derecha` =
  jamba **final** (junto a `b`).
- **`sentido_apertura` / dentro (uniforme fachada y partición):** `hacia_dentro` = la hoja
  barre hacia el **lado izquierdo** del eje; `hacia_fuera` = hacia el **derecho**.
  *dentro = izquierda del eje* en los dos casos (sin caso especial de fachada).
- **Responsabilidad:** el **front-end** (plantagen/Croquis2D) emite `mano` y
  `sentido_apertura` ya **correctos respecto al eje tal como lo exporta** (conoce el
  interior por sus recintos / `left_space`/`right_space`). El **importador los aplica
  literalmente** respecto al eje; **no reinterpreta por geometría** ni reorienta ejes.
- **Mapeo al plugin:** equipara `mano`/`sentido` a la bisagra/lado (`hinge`/`side`) de
  `create_opening`/la carpintería; como `side` se define respecto a la **normal izquierda**
  del muro, `hacia_dentro` ↔ lado izquierdo encaja directamente. Documéntalo en el importador.

Esta convención se traslada también a la orden a Google AI Studio (Croquis2D) y a la de
Grok (plantagen v1.8), para que ambos front-ends emitan `mano`/`sentido` con el mismo
criterio.
