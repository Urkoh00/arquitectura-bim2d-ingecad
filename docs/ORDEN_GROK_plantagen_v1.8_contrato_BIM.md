# Orden de ejecución — Grok · plantagen v1.8 (robustecer el contrato BIM)

**Dirección:** Claude (director). **Ejecuta:** Grok, en **plantagen**. **Base:** plantagen
v1.7.0 (contrato `plantagen_bim_bridge` 1.0.0 ya definido y funcionando).
Fecha: 2026-11-28.

## Resumen de la decisión (quién hace qué)

Tras revisar tu auditoría de Arquitectura 1.48.42-dev (correcta y aceptada), tu
puente v1.7 y una prueba real de `export_bim_json`, la pieza que más aporta es
**un JSON de contrato impecable en plantagen** y, en paralelo, el **importador en
Arquitectura**. Reparto:

- **Grok (esta orden) → plantagen v1.8:** robustecer el JSON del puente, la capa
  fina `plantagen.bridge`, el test de contrato y el modo «solo-BIM». **No** tocas
  Arquitectura.
- **Nuestro lado (Claude diseña, Codex implementa), en paralelo:** el importador
  `ARQIMPORTAPLANTAGEN`, los prefijos de id / metadato de origen y la regeneración
  por origen. **No** entra en esta orden; es trabajo nuestro.

El principio no cambia: **plantagen define por eje; Arquitectura resuelve encuentros,
3D e IFC**. Una sola definición.

## Hallazgo que fija la prioridad 1

En una generación real, `export_bim_json` emitió una puerta así:

```json
{ "id": "D001", "clase": "puerta", "muro_id": "entry_bottom", "center_s": 0.0, ... }
```

`entry_bottom` **no existe** en `muros[]` (son `W001…`), y `center_s: 0.0` parece
relleno. Es exactamente el riesgo que señalaste (center_s / puertas perimetrales):
hay que cerrarlo antes que nada, porque sin `muro_id` válido y `center_s` real el
importador no puede anclar `IfcDoor`/`IfcWindow`.

## Tareas (por prioridad)

### P1 — Integridad de huecos (bloqueante)
- **Todo `huecos[].muro_id` debe ser un `muros[].id` existente.** Las puertas y
  ventanas de fachada deben anclarse al **tramo de muro exterior real**, no a
  pseudo-ids (`entry_bottom`, `entry_top`, lados del perímetro).
- **`center_s`** = abscisa real **en metros** a lo largo del eje del muro anfitrión,
  medida desde el **origen del tramo exportado** (`x1,y1`), con `0 ≤ center_s ≤
  longitud_del_tramo`. Verifícalo especialmente en huecos perimetrales.
- Cada hueco cabe en su muro: `center_s ± ancho/2` dentro del tramo.

### P2 — Muros continuos; la T es unión, no tramo partido
- Exporta **un muro continuo entre nodos de la red**. Una **T** es una unión que
  resuelve Arquitectura; **no** exportes el «stem» de la T como un tramo que el host
  no espera. Fusiona colineales (ya lo haces) y deja que los tramos terminen «a
  hueso» en el nudo.

### P3 — Pasillo como recinto
- El pasillo del packing debe aparecer **siempre** en `recintos[]` con `uso:
  "pasillo"` y su **semilla** interior, no solo como metadato en `circulacion`.
  Arquitectura cuenta espacios por semilla.

### P4 — Separaciones virtuales declarativas
- Hoy son heurística. Conviértelas en **declarativas**: un flag en la adyacencia del
  programa (`tipo: "muro" | "virtual"`), y emite `separaciones_virtuales[]` a partir
  de ese flag (p. ej. cocina–salón abierto). Mantén el `id` y la `linea` como ahora.

### P5 — Altura / nivel por recinto (opcional)
- Permite `altura`/`nivel` **por recinto** para doble altura o entreplanta, con
  recurso al valor global de la cabecera cuando no se indique.

### P6 — Capa fina `plantagen.bridge`
- Módulo con **solo JSON + esquema**, **sin Qt y sin ortools**, de modo que
  Arquitectura (o un CI) valide el contrato **sin cargar el solver**. `build_bim_payload`
  / `export_bim_json` deben poder invocarse desde esa capa fina sobre una solución ya
  generada.

### P7 — Esquema versionado + test de contrato
- Fixture JSON + **test de contrato** que compruebe, como mínimo:
  - cabecera con `schema = "plantagen_bim_bridge"`, `schema_version`, `unidades = "m"`;
  - todo muro tiene `eje` y `espesor > 0`;
  - todo hueco tiene `muro_id` **existente** y `0 ≤ center_s ≤ longitud`;
  - toda `semilla` cae **fuera** de todos los muros;
  - no aparecen `wall_polygons`, caras resueltas, DXF de muro ni IFC.
- Sube `schema_version` **solo** ante cambios incompatibles.

### P8 — Modo «solo-BIM» en el diálogo
- Opción para **escribir solo `planta_bim_vN.json`** y **no** insertar en el documento
  las dobles líneas de muro (DXF), para no chocar con la regeneración de Arquitectura.
  Detecta el plugin ARQ o una preferencia `insert_mode = bim_json | dxf_sketch`.

### P9 — Validación alineada al host
- Exporta en `validacion` los mismos campos que comprueba Arquitectura (los de
  `integrity.py` y la habitabilidad: círculo inscrito, superficies mínimas del
  **Decreto 10/2019** de Extremadura / CTE DB-SUA) y alinea umbrales, para que tu
  «VÁLIDO» signifique lo mismo que el nuestro.

### P10 — Documentación
- Mantén `ESQUEMA_BIM_BRIDGE.md` versionado en plantagen (ya está); añade los cambios
  de v1.8 (integridad de huecos, pasillo-recinto, separaciones declarativas, modo
  solo-BIM).

## Qué NO hacer (límites)
- **No** metas `ortools` ni dependencia de solver en lo que cruza a Arquitectura (la
  capa `bridge` es solo JSON).
- **No** exportes `wall_polygons` / caras resueltas «para ayudar».
- **No** generes IFC ni sólidos 3D desde plantagen (rompe la «una sola definición»).
- **No** dupliques el motor de encuentros (`geom/junctions.py`); la T y las uniones
  las resuelve Arquitectura.
- **No** toques el solver más de lo necesario para P1–P5; su calidad ya es buena.

## Convenios (obligatorios)
- **Metros** en todo el JSON (ya hecho); unidades declaradas en cabecera.
- Tipos de muro y usos con **nombres genéricos** (los del esquema); sin nombres
  comerciales en los **valores** del JSON.
- Ids **estables** por elemento; añade `origen: "plantagen"` y `variante` para que el
  importador pueda regenerar sin duplicar (borrar solo lo marcado y reimportar).
- Cabecera **SPDX GPL-3.0-or-later** en el código nuevo; textos en español.
- `referencia`: exporta `eje` + `cara_exterior`. Si en medianeras Arquitectura
  prefiere `izquierda/derecha`, **ese mapeo lo hará nuestro importador**, no tú.

## Criterios de aceptación (entrega para revisión de Claude)
1. El **test de contrato** (P7) pasa sobre varias generaciones: vivienda con huecos
   **perimetrales**, cocina–salón **abierto** (separación virtual) y con **pasillo**.
2. **Cero** huecos con `muro_id` inexistente y **cero** `center_s` fuera de rango, en
   toda la matriz de pruebas.
3. La capa `bridge` valida un `planta_bim_vN.json` **sin importar ortools ni Qt**.
4. El modo «solo-BIM» **no** inserta dobles líneas en el documento.
5. Tu batería propia sigue **verde**; adjunta su salida y un `planta_bim_v1.json` de
   ejemplo por cada caso.
6. Entrega **ZIP + SHA256SUMS** (como en la entrega anterior) y un informe breve con
   los cambios y las evidencias. **Sin publicar** fuera de la rama autorizada.

## Orden de trabajo recomendado
P1 (integridad de huecos) → P7 (test de contrato que la fije) → P2/P3/P4 → P6 (capa
fina) → P8 (solo-BIM) → P5/P9/P10. Entregar cuando P1–P8 estén verdes; P9/P10 pueden
cerrarse en la misma entrega o en una addenda.

---
*En paralelo, por nuestro lado: Claude diseña el importador `ARQIMPORTAPLANTAGEN`
(muros por `create_wall`, huecos por `muro_id`+`center_s`, recintos por semilla,
separaciones virtuales, un solo Deshacer → encuentros → 3D → IFC) y lo encarga a
Codex con tests. No forma parte de esta orden.*
