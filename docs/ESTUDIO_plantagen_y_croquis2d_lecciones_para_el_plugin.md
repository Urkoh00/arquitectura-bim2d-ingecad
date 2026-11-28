# Estudio a fondo — plantagen y Croquis2D: qué aprender para mejorar el plugin

Fecha: 2026-11-28 (estudio de director). Programas del propietario:
**plantagen 1.7** (generador de plantas por solver) y **Croquis2D OpenCV v7**
(reconocimiento de imagen → CAD). Ambos corren y producen resultados; aquí se extrae
lo **útil para nuestro plugin de autoría BIM**, con la regla de **no duplicar** motores
que ya tenemos ni añadir sus dependencias pesadas.

## 0. Los tres paradigmas (y por qué conviven)
- **Nuestro plugin:** *autoría* — el arquitecto dibuja objetos BIM; dueños de encuentros,
  3D e IFC.
- **plantagen:** *generativo* — propone distribuciones a partir de un programa (solver
  `ortools`).
- **Croquis2D:** *reconocimiento* — convierte una foto/croquis en geometría (OpenCV).

Los dos últimos son **front-ends** que convergen en **un mismo puente** hacia nuestra
autoría (ejes/líneas clasificadas → objetos BIM). No se absorben enteros; se les toma la
**definición 2D** y nosotros resolvemos el resto.

## 1. Encuentros entre muros
- **Croquis2D** (`ResolvedorEncuentrosMuros`): esquinas en L limpias y arcos; resuelve
  caras al exportar. **Nosotros** ya tenemos `geom/junctions.py` (más robusto, con la
  garantía 2D=3D y el blindaje de simetría de R44). **Veredicto:** el nuestro es superior;
  **no adoptar** su resolutor. Lección menor: su criterio de «muro continuo entre nodos,
  T como unión» coincide con el que pedimos a plantagen v1.8 — buena confirmación.

## 2. Muros curvos
- **Croquis2D** (`MURO_CURVO`): recto→arco con flecha (bulge) y mochetas curvas.
  **Nosotros** ya tenemos `MUROCURVO`/`CURVAMURO` con `bulge` como autoridad (y R44 cubre
  su simetría). **Veredicto:** paridad; nada que adoptar, pero su parametrización por
  **flecha** es idéntica a la nuestra — coherente.

## 3. Cotas / acotación  ← **lección aprovechable**
- **Croquis2D** (`GeneradorCotasCAD`): genera **tres cadenas exteriores** —**ejes,
  parciales y total**— más cotas interiores, ancladas a muros, pilares y huecos, en una
  capa propia de cotas/textos.
- **Nosotros** (`COTAMUROS`): cotas automáticas a través de los muros. **Acción sugerida:**
  comprobar si `COTAMUROS` produce las **tres jerarquías** (eje / parcial / total); si solo
  da una, adoptar el esquema de **tres cadenas**, que es el convenio profesional. Es mejora
  de grafismo directa.
- **Aviso técnico:** su `_unicos` usa `round(v,2)` para agrupar puntos de cota — es
  redondeo **de medición/visual**, aceptable; **no** confundir con identificar puntos (ahí
  nuestra regla de no-`round()` sigue intacta).

## 4. Capas y grosores de línea  ← **lección aprovechable**
- **Croquis2D** (`TablaEspecificaciones.capas`): **13 capas normalizadas**, cada una con
  **(color ACI, grosor de línea)**. El grafismo del plano sale legible porque cada tipo de
  elemento tiene su **grosor** (muro exterior grueso, tabique fino, cotas finas, etc.).
- **Nosotros:** tenemos capas `ARQ-*` pero el **grosor de línea por tipo** no está
  formalizado de forma consistente (y hubo un PR de «grosor de polilínea en regen» en
  IngeCAD). **Acción sugerida:** definir una **tabla capa→(color, grosor)** y aplicarla al
  regenerar, para planos impresos con jerarquía de líneas. Mejora de grafismo de alto valor
  y bajo coste.

## 5. Tablas y cuadros  ← **lección aprovechable**
- **plantagen** (`compare_solutions`/`format_compare_text`): **tabla comparadora** compacta
  (cobertura, uniones, muros, perímetro, ventanas, circulación, errores, avisos, validación)
  con **variante recomendada**. Grafismo tabular limpio y una conclusión.
- **Nosotros** (`SUPERFICIES`): dibuja el «CUADRO DE SUPERFICIES ÚTILES». **Acción sugerida:**
  (a) **unificar un estilo de tabla** (cabecera, alineación de números a la derecha, fila de
  totales) para superficies, carpintería (`MEMORIACARP`) y futuras mediciones; (b) añadir un
  **cuadro de comprobaciones** por recinto (superficie mínima, círculo inscrito, ventilación)
  al estilo de la tabla de validación de plantagen, para que el plano «hable» del
  cumplimiento.

## 6. Previsualización / miniatura
- **plantagen** (`render_schematic_png`): miniatura esquemática de la planta (recintos,
  puertas, ventanas, circulación). **Acción sugerida (menor):** una **previsualización**
  rápida del estado del dibujo (o del cuadro de recintos) ayudaría en diálogos; opcional.

## 7. Amueblado paramétrico  ← **ya encargado (R46)**
- **Croquis2D** (`GeneradorAmueblado`): coloca piezas **paramétricas por tipo y tamaño de
  recinto** (cocina, baño, salón, dormitorio), cada una `{kind, ancho, fondo, ángulo,
  húmedo}`. **Es la mejor idea reaprovechable** y ya está encargada a Codex (**R46**) como
  biblioteca paramétrica 2D, con clase IFC y parámetros para el 3D futuro. El
  **auto-amueblado por recinto** va como 2ª parte de R46.

## 8. Accesibilidad y barridos
- **Croquis2D** (`VerificadorAccesibilidadSUA`): barridos de puerta 90°, pasos, pasillos,
  evacuación DB-SI ≤25 m, habitabilidad. **Nosotros** ya tenemos comprobaciones (recinto,
  círculo inscrito, SUA) y R46 pedirá respetar barridos al auto-amueblar. **Acción sugerida:**
  cotejar su lista de comprobaciones con la nuestra (`integrity.py`/habitabilidad) y cubrir
  huecos concretos (p. ej. **evacuación ≤25 m** si no lo hacemos). Posible encargo futuro.

## 9. Mediciones / presupuesto
- **Croquis2D** (`GeneradorMedicionesBC3`): CSV + **BC3 (FIEBDC-3)**. **Nosotros** sacamos
  CSV (superficies, cubierta, estructura, pluviales). **Acción sugerida (futura, baja
  prioridad):** un **exportador BC3** del plugin reaprovecharía nuestras mediciones; es un
  formato estándar de presupuesto en España. (Su BC3 actual tiene un bug de separadores —
  ver el arreglo entregado— así que tomar la **idea**, no el código.)

## 10. Lo que NO adoptamos
- Sus **motores de encuentros, curvos, 3D** (los tenemos y mejores).
- Sus **dependencias pesadas**: `ortools` (plantagen) y `OpenCV` (Croquis2D) **no entran**
  en el plugin; se quedan en cada front-end y solo cruza el resultado.
- Su **exportación 3D/IFC propia**: rompería «una sola definición»; el 3D/IFC es nuestro vía
  IngeTrazo.

## Resumen de acciones sugeridas (para futuros encargos, no ahora)
| Prioridad | Mejora de grafismo/función | Origen |
|---|---|---|
| Alta | Tabla **capa→(color, grosor de línea)** aplicada al regenerar | Croquis2D §4 |
| Alta | Cotas en **tres cadenas** (eje/parcial/total) si faltan | Croquis2D §3 |
| Media | **Estilo de tabla unificado** + cuadro de comprobaciones por recinto | plantagen §5 |
| Media (R46) | **Biblioteca paramétrica de amueblado** 2D + auto-amueblado | Croquis2D §7 |
| Baja | Previsualización/miniatura de planta | plantagen §6 |
| Baja | Cobertura de **evacuación ≤25 m** (DB-SI) si falta | Croquis2D §8 |
| Baja | Exportador **BC3** desde nuestras mediciones | Croquis2D §9 |

Ninguna de estas, salvo **R46** (encargada), toca la 1.0.0. Son hoja de ruta para mejorar
el plugin con lo aprendido, cuando pasemos la congelación del 3-12.
