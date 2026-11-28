# Encargo a Codex — R47: carpintería DB-HE 1 (huecos), cerrar la envolvente

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.42-dev** (identidad `Urkoh00`).
Batería base: **2758 passed, 3 skipped, 0 fallos**. Dirección: Claude. Ejecuta: Codex.
**Perfil:** `termico` (acumulativo). **Es posterior a la 1.0.0**: **no** entra en
`perfiles.PUBLICADOS` (sigue `("planos",)`); no debe afectar a la congelación del 3-12.

## 0. Contexto
Nuestra higrotermia (R36, `arquitectura/higrotermia.py`) ya comprueba **muros y cubiertas**:
`u_lim(elemento, zona)` con la tabla DB-HE 1 (3.1.1.a) **incluida la fila `hueco`**
(3,20 / 2,70 / 2,30 / 2,10 / 1,80 / 1,80 por zona α…E) y `comprobar(...)` devuelve U, U_lim y
condensaciones. Falta llevar DB-HE 1 a las **carpinterías (huecos)** para **cerrar la
envolvente**. El programa del propietario «ArqLISP BIM CTE 2.8» ya lo resuelve (config
`U_HUECO_LIM`, `CLASE_AIRE`, control solar `q_sol`/`g_lim`, U y cerco por hueco); **portamos
ese criterio** a Python/IngeCAD, sin nombres comerciales.

## 1. Tarea
Añadir la comprobación **DB-HE 1 del hueco** a la **ficha de carpintería** y al **CSV
térmico**, reutilizando `higrotermia.u_lim("hueco", zona)` y la zona del proyecto
(`parameters_arq.zona_cte` / `BIBLIOTECAHE zona`, R36b):

1. **Transmitancia del hueco `Uh`** frente a `U_H,lim` de la zona → **INCUMPLE si
   `Uh > U_H,lim`**. `Uh` es dato de la carpintería (marco+vidrio); permite entrada en la
   ficha con un valor por defecto por tipo, y guárdalo en los datos ARQ del hueco.
2. **Clase de permeabilidad al aire** del hueco frente a la **mínima exigida por zona**
   (≥3 en zonas C/C4; ≥4 donde proceda) → INCUMPLE si la clase es menor.
3. **Control solar de verano**: **factor solar modificado `g`** del hueco frente a `g_lim`
   (p. ej. ≤0,40 en severidad de verano 4), **considerando el dispositivo de sombra**
   (retranqueo de la mocheta, lamas, contraventana, voladizo). Porta el criterio del
   ArqLISP (`q_sol`/`g_perp`): el retranqueo ya lo conoce el hueco (jamba/mocheta).

Salida: en la **ficha del hueco** (cumple/incumple por los tres criterios, con los valores)
y en el **CSV** de la envolvente, junto a muros y cubiertas, de modo que la envolvente
quede **completa (muro + hueco)** en DB-HE 1.

## 2. Configuración de proyecto
La zona de invierno ya se fija con `BIBLIOTECAHE zona` (R36b). El **control solar** necesita
la **severidad de verano** (y, si aplica, el **uso** del edificio). Amplía la configuración
de proyecto (`PARAMETROSARQ` / `BIBLIOTECAHE`) para fijar la severidad de verano; si no está
fijada, **avisa** (no supongas), como hace R36b con la zona.

## 3. Reutilización (no duplicar)
- `higrotermia.py`: la fila `hueco` de `U_LIM` y `u_lim(...)`; añade ahí (o en un módulo
  hermano) la lógica de clase de aire y control solar, con la misma forma que `comprobar`.
- La **ficha de carpintería** existente (`bim_dialogs.opening_properties` / `_update_he`) y
  el patrón de la ficha de muro (que ya muestra HE); **no** crees un diálogo nuevo paralelo.
- La zona y el uso del proyecto (`parameters_arq`), sin reinventar la persistencia.

## 4. Reglas permanentes
1. **Identidad** de TODOS los commits (autor y committer): `Urkoh00
   <343099309+Urkoh00@users.noreply.github.com>`. «Unverified» es lo esperado.
2. **Nunca `round()`** para identidad; redondeo solo en cantidades/fichas.
3. **Sin nombres comerciales**; **sin terceros**; Python estándar + lo del plugin.
4. **Cada cambio con su test que falla primero**; código y textos en español.
5. **Entregar para revisión de Claude** (ZIP + `SHA256SUMS` + parches `git am` sobre
   v1.48.42-dev + informe). **No publicar.**

## 5. Criterios de aceptación (tests)
- **Uh vs U_H,lim**: casos cumple/incumple por zona (reutilizando la fila `hueco`); test.
- **Clase de aire**: cumple/incumple según la mínima por zona; test.
- **Control solar**: `g`/`q_sol` vs `g_lim` **con y sin** dispositivo de sombra (el
  retranqueo cambia el resultado); test.
- **Sin zona/severidad fijada**: la ficha **avisa**, no supone (como R36b); test.
- La ficha del hueco y el **CSV** muestran los tres criterios; test.
- **Batería completa verde** (≥2758).

## 6. Hoja de ruta CTE posterior (no en este encargo)
Tras R47, por este orden: **R48** puentes térmicos DA DB-HE/2 (retranqueo ≥5 cm,
continuidad, ψ) en muro/pilar y mochetas; **R49** habitabilidad Decreto 10/2019 + DB-SUA 9
sobre `RECINTO` (superficie útil, altura libre ≥2,50, iluminación/ventilación ≥10 %,
círculos inscribibles y giro Ø1,50); **R50** exportación **BC3** (FIEBDC-3) desde nuestras
mediciones. Todo del perfil `termico`, post-1.0.
