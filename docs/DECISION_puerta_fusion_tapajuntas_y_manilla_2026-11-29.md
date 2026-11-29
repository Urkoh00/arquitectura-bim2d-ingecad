# Decisión — puerta: fusión de la base del plugin con tapajuntas y manilla de Croquis2D

Fecha: 2026-11-29. Decisión del propietario sobre el comparador de puertas que adjuntó Codex
(`Comparacion_Puertas.pdf`). A aplicar **al integrar** el adaptador de Codex (parches de
tapajuntas y proyección de manilla en planta); **no** integrado todavía.

## Las tres puertas comparadas (mismo hueco 820 mm; cerco y hoja pedidos 45 mm)
- **Croquis2D v9 recibido:** métricas **mal** por escalado de un bloque de 1 m (cerco 36,9 mm,
  hoja 746,2 mm), pero con **tapajuntas** (ambas jambas y caras) y **manillas** (una en L por
  cara) **bien planteadas**.
- **Croquis2D v9.1 corregido (Codex):** métricas **correctas** (cerco 45, hoja 730), pero la
  **manilla interior está mal dibujada** (los dos símbolos quedan asimétricos/pegados).
- **Arquitectura v1.48.47-dev:** métricas **correctas** (cerco 45, hoja nominal 730; nuestro
  motor de carpintería), pero el símbolo de planta **no dibuja tapajuntas ni manillas**.

## Decisión
La puerta correcta es la **fusión**:

1. **Base = Arquitectura v1.48.47-dev.** Geometría, métricas y validaciones del **motor del
   plugin** (hoja/hueco/paso independientes, cerco y fondo propios, mano/hoja, recto/curvo,
   holguras 3D). **Es la definición única**; no se sustituye por el bloque escalado de Croquis2D.
2. **+ los dos tapajuntas** (montantes a ambas jambas y caras, con ancho/grueso/caras/material
   y remate superior), calculados sobre las **caras reales del muro** y el **retranqueo del
   cerco** (no cuatro offsets fijos ni escalados con la hoja). Entran en
   `openings.carpentry_parts` para compartir memoria, alzado, contrato y cantidades.
3. **+ la manilla del Croquis2D v9 RECIBIDO** (una en L por cara, proyección simplificada en
   planta), **no** la de la v9.1 corregida (manilla interior mal dibujada). El símbolo de
   planta de la manilla se **deriva del motor** (alturas, hoja principal, `handles_mode`,
   `handles`, mano y lado), tomando como referencia de **dibujo** el trazo de la v9.

## Implicaciones al integrar (pendiente, con test)
- Al integrar los parches del adaptador de Codex (tapajuntas + proyección de manilla),
  **verificar y corregir** el trazo de la manilla interior para que quede **simétrico y
  correcto** como en la v9 recibida (la v9.1 lo dibuja mal).
- Mantener el aspa roja solo como marca de **inserción** en las láminas/miniaturas, **sin**
  exportarla al dibujo.
- Reutilizar el motor; **no** duplicar reglas de mano/hoja ni el bloque escalado.
- Pruebas: comparar **medidas antes/después** (no solo contar puertas), cuatro mano/lado,
  muro recto y curvo, retranqueo, una/dos hojas, tapajuntas en una/ambas caras, igualdad de
  memoria y volumen como suma de piezas, persistencia y Deshacer/Rehacer.
