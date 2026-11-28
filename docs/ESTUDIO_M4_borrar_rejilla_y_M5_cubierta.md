# Estudio — M4 (borrar la rejilla completa) y M5 (cubierta: designación y diálogo)

Fecha: 2026-11-28. Estudio de director para preparar la implementación. Perfil `planos`.

## M4 · Borrar la rejilla completa de una vez

**Qué pide el propietario.** Borrar **toda** la rejilla sin designar elemento a elemento.
Propuesta suya: **borrar los elementos de la capa asignada**.

**Código.** La rejilla se dibuja en **`G.LAYER`** (`grid_tools.py`), con ejes, burbujas y
cotas, y la crea un `SafeArchitecturalCommand` con `G.RegenerateGrid()`.

**Solución propuesta (sencilla y robusta).** Una orden **`BORRARREJILLA`** (o una opción
«Borrar todo» en la edición de rejilla) que:
- selecciona **todas las entidades en `G.LAYER`** (o del grupo/rejilla activa si hay
  varias), y las borra en **un solo Deshacer** (`SafeArchitecturalCommand` con el borrado
  + limpieza de los datos de rejilla);
- si hubiera **varias rejillas**, permitir elegir cuál (por grupo/identidad) o «todas».
- No tocar otras capas; no borrar pilares insertados en los ejes salvo que se pida.

**Esfuerzo.** Pequeño-medio. **→ Claude.** Test: creada una rejilla, la orden deja la capa
`G.LAYER` vacía en un Deshacer y lo restaura; no afecta a otras capas.

## M5 · Cubierta: designación y diálogo

### M5-a · Bug de designación (prioridad alta) — corrección

**Síntoma.** `CUBIERTAARQ` pide una **polilínea cerrada**; **no acepta designar los muros
exteriores**, y si se dibuja la polilínea **sobre la cara exterior** de los muros, **falla
porque elige el muro** en vez de la polilínea.

**Causa (código).** `cubiertas_tools.py :: CubiertaTool.on_selection` solo acepta una
`LWPOLYLINE` **cerrada y sin metadata**. Cuando en el punto de designación coinciden la
polilínea y un muro (que **sí** tiene metadata), la selección devuelve el muro y la orden
no encuentra la polilínea.

**Propuesta (dos mejoras).**
1. **Filtrar la selección hacia la polilínea:** cuando en la designación hay varias
   entidades, **preferir la `LWPOLYLINE` cerrada sin metadata** frente al muro, en vez de
   quedarse con la primera. (El usuario quiere la polilínea que dibujó sobre el muro.)
2. **Aceptar designar el contorno exterior de los muros:** permitir seleccionar **muros**
   y **construir el contorno** de la cubierta a partir de su **cara exterior** (reutilizando
   la geometría de caras que ya calcula el núcleo para los encuentros), sin obligar a
   dibujar una polilínea a mano. Es lo que el propietario pide («no acepta designar los
   muros exteriores»).

**Esfuerzo.** (1) pequeño (filtro de selección) — **→ Claude**, prioridad alta. (2) medio
(contorno desde muros) — **→ Claude o Codex**, tras (1). Test: con una polilínea sobre la
cara del muro, `CUBIERTAARQ` toma la **polilínea**; y designando muros exteriores se genera
el contorno correcto.

### M5-b · Reestructurar el diálogo de cubierta (confrontar con el DCL del LISP)

**Síntoma.** El cuadro de diálogo es **difícil de entender**. En la mayoría de casos
**todos los faldones tienen la misma pendiente** y no hace falta desplegar **todas las
aristas**.

**Propuesta.**
- **Rediseñar** el diálogo con una **figura aclaratoria** (esquema de faldones/aristas) y
  un flujo simple: primero **pendiente única** por defecto (un solo campo), y solo bajo
  demanda («pendientes por faldón / por arista») **desplegar** el detalle.
- Alero, vuelo y cota en campos claros; previsualización del esquema.
- **Confrontar con el `DCL` del LISP de cubierta** del propietario (ver
  `DEFICIENCIAS_LISP_cubiertas_v8`, `ESTUDIO_cubiertas_avanzadas_estructura_pluviales_remates`):
  tomar de su diálogo lo que funcione (orden de campos, pendiente única, nomenclatura de
  faldones) y mejorarlo, **sin copiar código propietario** y **sin nombres comerciales**.

**Esfuerzo.** Pieza mayor de UX. **Plan:** Claude redacta el estudio del DCL y el rediseño
(campos, figura, flujo) → **encargo a Codex** para implementarlo con la figura y las
pruebas. No bloquea M5-a (el bug se corrige antes, por separado).

## Orden propuesto dentro de M4/M5
1. **M5-a (1)** filtro de selección de la polilínea (rápido, corrige el bug).
2. **M4** borrar rejilla por capa.
3. **M5-a (2)** contorno de cubierta desde muros exteriores.
4. **M5-b** rediseño del diálogo (estudio del DCL → encargo).
