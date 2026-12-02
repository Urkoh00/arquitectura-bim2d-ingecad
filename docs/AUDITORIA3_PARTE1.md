# Auditoría 3 — Parte 1: integridad de muros y pilares

Propuesta sobre v1.48.64-dev, commit `4035fc833ee3c494f0649a5f60beb56916cb9849`.
No asigna versión ni incluye las otras seis partes del encargo.

## Qué cambia

- **009. PARTEMURO y BORRATRAMO:** el segundo muro recibe copia profunda de
  composición, categoría, datos de defensa y restricciones admitidas por
  `create_wall`. Conserva la referencia al nivel, forjado o cubierta y obtiene
  su propia identidad. Una curvatura del primer tramo no significativa se retira,
  con el mismo umbral de creación de muros. Los huecos siguen el reanclaje existente.
- **006. -MURO:** el estado BIM se reconstruye desde la salida del normalizador.
  Se conserva el nombre de nivel si ese flujo no lo edita. Así una clave retirada
  por el normalizador no reaparece por un `update` sobre el estado anterior.
  Dibujar a altura fija conserva la asociación normal al nivel que realiza
  `levels.bind`; se eliminan las referencias superiores que dejaron de aplicar.
- **013. Pilares:** pasar a altura fija también elimina `base_offset` y `roof_id`,
  como `edit_wall`. Repetir con doble clic conserva las restricciones y campos
  de recubrimiento, además de sección y propiedades anteriores. No copia centro,
  identidad ni vínculo a la rejilla del pilar de origen.
- **019. LINEASAMURO:** los curvos llevan su clasificación al plan y a la creación,
  con nombre, tipo, categoría y capa correspondientes. La categoría se asocia a
  la hoja clasificada más próxima al punto medio real del arco, con el criterio
  de proximidad que ya utilizaban los rectos. `conversion_ranges` conserva también
  el vector de roles al combinar planes por rango de espesor. Un plan con curvas
  sin clasificación completa se rechaza antes de modificar el dibujo.

## Uso

Las órdenes y sus opciones se mantienen. Partir o borrar un tramo respeta su
composición y límite superior. Un pilar repetido utiliza el mismo nivel superior,
forjado y recubrimiento; su posición se elige de nuevo. Cambiar explícitamente a
altura fija retira los límites anteriores. La conversión de arcos clasificados
como partición o medianera usa ARQ-PARTICIONES o ARQ-MEDIANERAS, respectivamente.

No se agregan atajos ni se cambian las palabras de clasificación. Las pruebas de
asignación gráfica utilizan la clasificación por handle, que es lo que guarda
el selector; no presentan P como un nuevo alias (en el prompt general P es
Paralelismo).

## Pruebas y alcance

Cada hallazgo tiene una reproducción roja anterior y una prueba verde posterior.
Las nuevas pruebas comprueban persistencia DXF, cantidades y contrato, identidad,
Deshacer/Rehacer y copia independiente de las capas. Para el subtramo recto se
controla expresamente la salida de `sub_wall`, incluyendo cero y una curvatura
inferior al umbral, sin introducir redondeo de coordenadas.

El recorrido nativo complementa las pruebas sin ventana con PARTEMURO, repetición
por doble clic, ficha de pilar, -MURO y conversión de arcos. No es el recorrido
rector completo de dos plantas hasta PDF. Las partes 2–6 y el refactor opcional
7 se entregarán separadamente en el orden de revisión del encargo.
