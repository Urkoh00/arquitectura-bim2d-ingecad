# Estudio — Qué puede aportar al plugin el LISP «Arquitectura BIM CTE Unificado 2.8.1»

Fecha: 2026-11-29. Autor del estudio: Claude (director). El LISP es de Codex/propietario.

## 0. Qué es y cómo lo he estudiado

- **Entrega:** `ARQLISP_2.8.1_2026-11-29` (rama privada `deliveries/igz01-coordenadas`).
  SHA256 del ZIP verificado: `92c16dab…60fc9` (coincide con `SHA256SUMS`).
- **Tamaño:** el LSP principal tiene **~24.100 líneas**, **138 órdenes** (`defun c:`) con
  sus alias y **~668 funciones**. Es una **suite CTE unificada** para BricsCAD 2026.
- **Cómo lo estudio:** como **referencia de comportamiento** (igual que Dibac), por su
  catálogo de órdenes (`ordenes.csv`), su manual (`MANUAL_2.8.1.md`) y su mapa de
  funciones (`funciones.csv`). **No copio su código propietario**: lo aprovechable se
  reimplementaría en Python sobre la arquitectura de IngeCAD/IngeTrazo. No lo corrijo —eso
  es de Codex.
- **Madurez (palabras del propio manual):** la mayoría de comprobaciones CTE son **«ayudas
  de revisión orientativas»**, el IFC/IDS/BCF es **experimental**, las **fronteras térmicas
  IFC están desactivadas** (el generador anterior inventaba forjados y repetía áreas), el
  despiece estructural se rotula **«PRELIMINAR: APOYOS SIN VERIFICAR»** y el cálculo de
  **varias cubiertas no está resuelto**. Por tanto, el valor principal para nosotros es el
  **conocimiento de dominio** (fórmulas, tablas, umbrales, flujos y descomposición
  normativa), **no código listo para producción**.

## 1. Mapa de capacidades frente al plugin

### 1.1 Ya cubierto por el plugin (poca aportación; útil para **contrastar**)
Muros rectos/curvos, muro paralelo, pilares, carpintería, recintos (y auto), forjados,
cubierta con estructura y pluviales, plantas/niveles, cuadro de superficies, memoria de
carpintería, secciones/alzados, cruces y encuentros de muros, acotación, exportación BIM.

Observación de contraste a nuestro favor: el **núcleo del plugin resuelve los encuentros
geométricamente** (bandas, soldadura, huella única 2D/3D), mientras el LISP declara su
**«aceptación geométrica pendiente»** y rotula su medición como orientativa. Donde el plugin
ya es fuerte, el LISP confirma el enfoque pero no aporta geometría mejor.

### 1.2 Aportaciones claras (lo que el plugin no tiene o tiene más débil)

1. **Suite de comprobaciones CTE — el mayor diferencial.** El LISP organiza por documento
   básico, con fórmulas y tablas, un conjunto que en el plugin hoy solo existe como
   **documentos** `NORMATIVA_*`, no como órdenes:
   - **DB-HE** (energía): HE1 transmitancia/`K`, HE0/HE2/RITE predimensionado y balance,
     HE3/VEEI iluminación, HE4/HE5 solar térmica y fotovoltaica.
   - **DB-HS** (salubridad): HS1 (humedad), HS3 (ventilación), HS4-5, **HS6 radón**,
     puentes térmicos `PT`.
   - **DB-SI** (incendios): SI1/2/6 y **SI3 evacuación con grafo**.
   - **DB-SUA** (seguridad de uso), **DB-HR** acústica e **higrotermia/condensaciones**
     (ISO 13788, preliminar, con riesgo de moho).
   - **ACV/huella de carbono**.
   Aun siendo «orientativas», estas rutinas son una **especificación reutilizable** de
   fórmulas, umbrales y tablas para implementarlas bien en el **perfil térmico** del plugin.

2. **Cubierta avanzada.** Sobre lo que el plugin ya tiene (cubierta + estructura +
   pluviales), el LISP añade: **mansardas** (`CUBMANSARDA`), **lucernarios**
   (`CUBLUCERNARIO`), **remates y detalles** (`CUBREMATES`), **encuentro muro–cubierta por
   faldón** (`ENC_CUB`/`HASTIAL`/`PINON`: extiende o recorta muros contra los faldones),
   despiece/predimensionado con **nieve** (`s_k`, nieve impedida) y pluviales con **rechazo
   por capacidad** (canalón semicircular, bajante circular).

3. **openBIM / interoperabilidad** (todo experimental, pero buen objetivo para IngeTrazo):
   **IDS** (requisitos de información), **BCF** (incidencias + visor 3D), **IFC4 geométrico**
   y **validación textual de IFC** (identificadores repetidos, referencias sin destino).

4. **Ayudas de modelado y configuración:** **alineación** (`ALI`), **zona climática**
   declarada (`ZONA_CTE`), instalación de **doble clic**, control de **reactores**.

## 2. Directamente útil AHORA (M5-b, cubierta)

- **`esquema_cubierta.png`**: un **esquema analítico** (planta a cuatro aguas + sección
  transversal) que rotula cumbrera, pendiente en %, cota de alero y de cumbrera, incremento
  y proyección. Es **exactamente el tipo de figura aclaratoria** que el propietario pide
  para el cuadro de cubierta. Queda como **referencia para la figura** del encargo M5-b a
  Codex (`ENCARGO_CODEX_M5b_figura_cubierta_y_DCL.md`).
- El **flujo `CUBIERTA`** del LISP (pendiente general + edición por lados para
  medianeras/piñones, pendientes distintas, cambios de pendiente y desniveles) **confirma el
  diseño que ya implementé** en M5-b (pendiente y vuelo únicos por defecto + detalle por
  faldón bajo demanda). Su **DCL** (descrito en `ACEPTACION_BRICSCAD.md`) es la referencia a
  confrontar en ese encargo.
- **Unidades de pendiente:** el LISP usa **%** (p. ej. 32 %); nuestro diálogo usa **m/m**.
  Conviene que el campo acepte ambas (y lo rotule), para quien venga del LISP.

## 3. Cautelas

- **No copiar código propietario**: reimplementar sobre IngeCAD/IngeTrazo (objetivo §4 del
  proyecto).
- **Madurez**: CTE orientativo, IFC experimental, fronteras térmicas desactivadas. No
  presentar ningún resultado como «cumple». El plugin ya es cauto (rótulos «comprobación
  previa», medición defendible = CSV del plugin); mantener esa honestidad.
- **Multicubierta** no resuelto en el LISP: es un hueco que el plugin/IngeTrazo deberían
  cubrir, no heredar.

## 4. Recomendación priorizada

1. **Perfil térmico — checkers CTE en Python** usando el LISP como especificación:
   empezar por **HE1/`K`** (transmitancia por cerramiento) y **HS** (HS5 pluviales ya
   parcial en el plugin), que conectan con datos que el plugin ya tiene (capas, materiales,
   recintos, orientación/Norte en grados —ya corregido—).
2. **Cubierta** — añadir **mansarda, lucernario y remates** y el **encuentro muro–cubierta
   por faldón**, reutilizando el esqueleto de cubierta y el núcleo de encuentros.
3. **openBIM (en IngeTrazo)** — **IDS + BCF** como objetivo de interoperabilidad; el IFC4 y
   las fronteras térmicas, solo cuando sean defendibles.
4. **Ya en curso** — usar `esquema_cubierta.png` y el DCL del LISP como referencia para la
   **figura de M5-b** (encargo a Codex).

> Resumen de una línea: el LISP no nos da geometría ni código de producción, pero sí un
> **mapa completo del CTE** y de la **cubierta avanzada** que podemos convertir, pieza a
> pieza y reimplementado, en las órdenes del **perfil térmico** y en mejoras de cubierta del
> plugin.

## 5. Revisión del código de la corrección 2.8.1 (hallazgos para Codex)

Verificaciones objetivas sobre el LSP (`ARQUITECTURA_BIM_CTE_UNIFICADO-2.8.1.lsp`), el de
referencia 2.8 y los tres `cambios/*.lsp`. No soy quien corrige el LISP; esto son
observaciones para que Codex las confirme.

**Lo que sale limpio (corrobora la corrección):**
- **Paréntesis equilibrados** en los cinco ficheros (comprobado ignorando cadenas y
  comentarios de línea y de bloque `;| |;`). Profundidad final 0 en todos.
- **No redefine `FBOUNDP`** ni otras primitivas (`car`, `cdr`, `type`, `eval`…): la
  afirmación del informe se sostiene. La comprobación de disponibilidad usa nombre propio
  `arq:funcion-disponible-p` por `vl-catch-all-apply` + `type`, correcta.
- **No hay órdenes `c:` duplicadas** (ninguna orden definida dos veces).
- **No se asigna el símbolo protegido `T`** en los cambios (el informe ya detecta y evita
  el `(setq t …)` de la nota).
- **Lógica numérica contrastada con el CTE:** el coeficiente de nieve `cub:ae-snow-mu1`
  (μ1 = 1 hasta 30°, lineal a 0 en 60°, y 1 con deslizamiento impedido) coincide con
  DB-SE-AE 3.5.3; la tabla K de HE1 (`ene:k-lim-residencial`, índice ALFA=0…E=5) es
  coherente: C→0,53 y E máx→0,62, como dice el informe; `hs6:ceil-div` corrige bien el
  redondeo hacia arriba.

**Observaciones a confirmar (menores, no fallos en uso normal):**
1. **`cte:zona-idx` con zona desconocida → C (índice 3).** Su rama por defecto `(T 3)`
   convierte **cualquier zona no reconocida en la C**, justo lo que el comentario de su
   función hermana `cte:zona-letra` dice evitar («No convertir una zona desconocida en C:
   alteraria todos los limites»). En uso normal queda **enmascarado** porque `*CTE-ZONA*`
   nace válido (`"C4"`, línea 576) y `cte:set-zona` valida y revierte una zona inválida.
   Pero si algún camino fija `*CTE-ZONA*` por `setq` directo a un valor inválido, los
   límites `U`/`K` pasarían a ser los de la zona C **en silencio**, en vez de rechazar.
   Sugerencia: que `cte:zona-idx` devuelva `nil` (o lance aviso) ante zona no reconocida,
   coherente con `cte:zona-letra`.
2. **Variable muerta** en `ene:k-lim-residencial`: calcula `letra (cte:zona-letra)` y no la
   usa (usa `indice`). Inofensivo; limpieza.

Nada de esto bloquea la carga ni contradice el informe; son matices de robustez para que
Codex los valore.
