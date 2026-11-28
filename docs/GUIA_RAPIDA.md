---
title: "Guía rápida — Arquitectura para IngeCAD"
subtitle: "Perfil Planos 2D · dibuja tu primer plano BIM en 15 minutos"
---

# Antes de empezar

Esta guía te lleva paso a paso a dibujar una vivienda sencilla de ejemplo con el
perfil **Planos 2D**. Cada muro, pilar, puerta, ventana, armario y recinto que
dibujes es desde el principio un **objeto BIM** (con su clase IFC, su geometría,
sus propiedades y sus relaciones), listo para llevarse a IngeTrazo más adelante.

No necesitas saber BIM para seguirla: dibujas como en cualquier CAD y el plugin
pone la inteligencia. Al terminar tendrás una planta acotada, con sus recintos,
su cuadro de superficies, su cubierta y una sección, todo coherente.

**Instalación.** Descomprime el ZIP de la versión (por ejemplo
`Arquitectura_IngeCAD_v1.48.40-dev.zip`) en la carpeta de extensiones de IngeCAD
0.8.0 y reinícialo. El perfil activo por defecto es **Planos 2D**.

> Las unidades de esta guía son **metros**. Escribe los valores con punto decimal
> (`0.25`). Donde se te pida un punto, puedes teclear coordenadas o pinchar en
> pantalla; el rastreo y las referencias a objetos de IngeCAD funcionan al colocar.

# El ejemplo que vas a dibujar

Una vivienda de una pieza de **6,00 × 4,00 m** (medidas exteriores), con muro de
fachada de 25 cm, una puerta, una ventana, un pilar en una esquina, un armario
empotrado en un tabique y una cubierta a dos aguas. Así queda la planta:

![Planta de ejemplo de la guía rápida](guia_rapida_planta.png)

# Paso 1 — Prepara el proyecto (`PARAMETROSARQ`)

Ejecuta **`PARAMETROSARQ`**. Fija la **escala** del plano (por ejemplo 1:50) y la
**precisión de medidas**. Deja el resto por defecto. Aquí también viven el norte y,
cuando trabajes el modelo térmico, la **zona climática** (que se guarda en el
dibujo, no se pierde al cerrar).

# Paso 2 — Define la planta (`NIVELES`)

Ejecuta **`NIVELES`**. Crea el nivel **Planta baja** con su **cota** (0,00) y su
**altura libre** (por ejemplo 2,70 m) y el canto del forjado. El nivel activo es
donde se colocará lo que dibujes.

# Paso 3 — Dibuja los muros de fachada (`MURO`)

Ejecuta **`MURO`**. Elige el **tipo** (espesor 0,25, categoría *fachada*) y la
**cara de referencia** por la que dibujas (interior o exterior). Marca las cuatro
esquinas del rectángulo de 6,00 × 4,00 y cierra. El plugin **resuelve los
encuentros** en las esquinas automáticamente: no quedan ni huecos ni solapes, y la
planta y el futuro 3D salen de la misma definición.

- Para un tabique interior usa `MURO` con un tipo de menor espesor (0,10,
  categoría *partición*).
- ¿Un muro curvo? **`MUROCURVO`** (inicio, fin y un punto de paso).
- ¿Un muro paralelo a una cara existente? **`MUROPARALELO`**.
- Edición: **`ESTIRAMURO`**, **`PARTEMURO`**, **`UNIRMURO`**, **`DIVIDEMURO`**.
  Si tras editar un encuentro quieres rehacer las uniones, **`UNIONESARQ`**.

# Paso 4 — Añade un pilar (`PILAR`)

Ejecuta **`PILAR`**. Indica la posición (una esquina) y rellena la ficha (sección
y material). El pilar es un `IfcColumn`; en fachada respeta el retranqueo del
aislamiento.

# Paso 5 — Coloca puertas y ventanas (`CARPINTERIA`)

Ejecuta **`CARPINTERIA`**. Elige **puerta** o **ventana**, su ancho y sus hojas, y
**pincha la cara del muro**: la carpintería **reconoce su muro anfitrión, abre el
hueco** y conserva su identidad BIM (`IfcDoor` / `IfcWindow`). Coloca una puerta de
0,80 en un lado y una ventana de 1,20 en la fachada.

- Para mover una carpintería con cotas en vivo: **`MOVERCARP`**.
- Para las fichas, cotas y tabla de la carpintería: **`MEMORIACARP`**.

# Paso 6 — Empotra un armario (`ARMARIOBIM`)

Ejecuta **`ARMARIOBIM`**. En el modo inicial **«Frente en tabique»**, dibuja antes
el tabique del fondo del armario y **pincha su cara frontal**: el frente llena el
tramo entre mochetas con hojas iguales del tamaño que elijas (puedes forzar número
par y añadir **maletero**). El armario queda **dentro del recinto**, sin partirlo.

# Paso 7 — Crea el recinto y el cuadro de superficies (`RECINTO`, `SUPERFICIES`)

Ejecuta **`RECINTO`** y pincha dentro de la vivienda: se crea el espacio BIM
(`IfcSpace`), con su superficie útil según el Decreto 10/2019 de Extremadura.
Después, **`SUPERFICIES`** inserta el **cuadro de superficies útiles**.

# Paso 8 — Pon la cubierta (`CUBIERTAARQ`)

Ejecuta **`CUBIERTAARQ`** sobre el contorno de la vivienda: define los aleros, la
pendiente y la cota, y genera la cubierta a dos aguas. Los **muros suben hasta la
cubierta** automáticamente, siguiendo el faldón o el piñón.

# Paso 9 — Acota y genera una sección (`COTAMUROS`, `SECCIONARQ`)

- **`COTAMUROS`** inserta las cotas automáticas a través de los muros.
- **`SECCIONARQ`** (y **`ALZADOARQ`**) genera una sección (o un alzado) desde el
  modelo, **incluida la cubierta**, con un solo Deshacer. La sección sale de la
  misma definición que la planta: lo que ves cortado coincide con el 3D.

# Paso 10 — Valida (`ARQVALIDAR`)

Ejecuta **`ARQVALIDAR`**: comprueba la integridad CAD y BIM (encuentros resueltos,
recintos cerrados, huecos con su muro, identidad conservada) y te avisa de lo que
convenga revisar. Es el chequeo que conviene pasar antes de dar por bueno el plano.

# Qué viene después

- **Más elementos:** forjados con huecos (`FORJADO`, `HUECOFORJADO`), escaleras
  (`ESCALERA`), barandillas (`DEFENSA`), rejilla de ejes (`EJES`).
- **Convertir un plano existente** de líneas en muros y huecos: **`LINEASAMURO`**.
- **Llevarlo a 3D e IFC:** en el perfil *Modelo BIM* (posterior a esta versión),
  **`EXPORTARBIM`** genera el `.arqbim` que IngeTrazo importa y exporta a IFC, sin
  redibujar nada.

> El manual completo (`MANUAL.md`, también dentro del ZIP) detalla cada orden, sus
> opciones y sus límites. Esta versión es **experimental**: no la uses todavía en
> proyectos reales.
