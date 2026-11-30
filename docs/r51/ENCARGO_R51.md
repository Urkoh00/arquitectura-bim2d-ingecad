# Encargo a Codex — R51: segunda pasada de detalle 3D para las piezas mínimas de R49

**Base:** `arquitectura-bim2d-ingecad` en **v1.48.51-dev** (identidad `Urkoh00`). Dirección: Claude, como director del proyecto, revisa e integra.

## 0. Contexto

En la verificación independiente de R49 (render isométrico propio de las 77 piezas con 3D, `docs/ATLAS_3D_R49_verificacion_propia.png`) se confirmó que **todas** producen sólidos estancos con volumen>0 y con el punto de inserción correcto (esquina **posterior-izquierda sobre el suelo**). No hay piezas rotas ni descolocadas.

No obstante, **~7 piezas** se modelan todavía como una caja simple (6 caras) y conviene darles volumen y detalle, para que la lectura 3D y las vistas derivadas sean reconocibles. Este encargo es **solo** esa segunda pasada: **no** se tocan las demás piezas, el contrato, los anclajes ni los nombres.

## 1. Piezas objetivo y detalle 3D propuesto (mínimo; puedes mejorar)

Conserva para cada una su clase IFC actual, su anclaje (`punto_insercion="superior_izquierda"`, `base=0`) y su presupuesto de vértices (<=80 por símbolo; pocos arcos). Cada pieza sigue derivando planta, alzado y sección de **una sola definición** (`muebles_trazos`/`muebles_piezas`/`muebles_modelo`).

- **`ducha`** (plato de ducha): añadir **pendiente al sumidero** (rebaje suave hacia un punto/rejilla) y una **rejilla/sumidero** marcada; opcionalmente el **rociador** como pieza fina sobre el fondo. Mantener el plato como volumen bajo (~0,05-0,10 m).
- **`panel_ducha`** (columna de ducha): modelar la **columna** con **rociador superior** y **mando/grifería** intermedia (volúmenes pequeños salientes), no un simple prisma vertical.
- **`mampara`** (pantalla de ducha): añadir **perfil de marco** perimetral (fino) y, si procede, el **espesor del vidrio**; que no sea una lámina de una sola cara.
- **`split`** (`IfcAirTerminal`/`IfcUnitaryEquipment`): frente con **lamas de impulsión** inferiores y arista frontal **redondeada/achaflanada**; fondo plano para apoyar en pared.
- **`cuadro_electrico`** (`IfcDistributionBoard`): **puerta frontal** rehundida con **tirador** y, si cabe, ranura de bisagra; no un bloque liso.
- **`contadores`** (caja de contadores): **puerta/registro** frontal y una **rejilla de ventilación** marcada.
- **`electrodomestico`** (genérico): es un **placeholder** por diseño. Opción mínima: una **línea/ranura de puerta** y un **tirador** tenues para que se lea como electrodoméstico genérico, **sin** parecerse a un modelo concreto. Si el propietario prefiere mantenerlo neutro, déjalo como está y decláralo en el informe.

## 2. Reglas (heredadas de R46/R49, obligatorias)

- **Sin nombres comerciales** (símbolos y nombres genéricos). **Sin bibliotecas de terceros** en el núcleo. Documentación y código en **español** (el inglés solo en código destinado a upstream, que aquí no aplica).
- **Nunca `round()`** para identificar vértices, ejes o puntos (sí para cantidades/visualización).
- **Cada cambio con su test**: que el sólido siga siendo estanco (volumen>0), que respete el presupuesto de vértices, que el anclaje siga en la esquina posterior-izquierda al suelo, y que planta/alzado/sección sigan saliendo de la misma definición.
- **No cambiar** el contrato de exportación, los `punto_insercion`, las clases IFC ni las demás 70 piezas.

## 3. Criterios de aceptación

- Las 7 piezas objetivo (o las que el propietario decida) con volumen/detalle reconocible en el render isométrico y en las miniaturas, sin perder estanqueidad ni anclaje.
- **Batería completa verde** contra la última IngeTrazo ensayada (hoy 0.6.4.2).
- Entrega para revisión de Claude: **ZIP + `SHA256SUMS` + parches `git am`** sobre la base indicada, identidad `Urkoh00`. **Sin PR, sin incidencias, sin push**: la entrega se deposita solo en la rama privada autorizada.
- Informe que distinga lo modelado de lo que se deja intencionadamente neutro (p. ej. `electrodomestico`).

## 4. Fuera de alcance

No se tocan muros, pilares, carpinterías ni el resto de la biblioteca. No es una ampliación del catálogo (no se añaden piezas nuevas): es una mejora de fidelidad 3D de piezas ya existentes.
