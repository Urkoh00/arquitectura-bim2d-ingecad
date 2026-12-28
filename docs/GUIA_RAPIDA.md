---
title: "Guía rápida — ARQBIM-CTEX para IngeCAD"
subtitle: "Perfil Planos 2D · de la planta al BIM, con un ejemplo completo"
---

# Para quién es esta guía

Para delineantes, aparejadores, arquitectos e ingenieros que ya manejan un CAD.
No vas a aprender a dibujar líneas: eso ya lo sabes. Vas a aprender a dibujar
**objetos arquitectónicos**. La diferencia es que aquí un muro no son dos líneas
paralelas, sino un `IfcWall` con su eje, espesor, altura, material, nivel y sus
**relaciones** con los demás elementos; una puerta reconoce su muro anfitrión y le
abre el hueco; un recinto conoce su superficie útil. **La planta 2D, el 3D y el
IFC salen de una sola definición**, de modo que lo que resuelves en planta es
exactamente lo que se construye en el modelo.

Trabajas igual de rápido que en CAD —rastreo, referencias a objetos, coordenadas,
un solo Deshacer por orden— pero el plano queda cargado de información desde el
primer trazo.

**Instalación.** Descomprime el ZIP en una carpeta cualquiera y copia **solo**
`arquitectura_ingecad` en la carpeta de plugins de IngeCAD 0.8.2.1; reinícialo y
activa *Arquitectura*. El perfil por defecto es **Planos 2D**. Guía de la
versión **1.49.73-dev**.

> Unidades en **metros**; las medidas admiten coma o punto (`0,25`). Donde se pide
> un **punto**, la coma separa X de Y: `3,4` es el punto (3, 4).
>
> El rótulo junto al cursor es un resumen: el mensaje completo, con todas las
> opciones, está en la línea de órdenes.

# El ejemplo que vas a levantar

Una **vivienda unifamiliar con garaje adosado**:

- **Salón-comedor y cocina** en un espacio único, con **separación virtual** entre
  la cocina y el salón (sin tabique real, pero contando como recintos distintos).
- **Dos dormitorios**, **baño** y **aseo**, con un **distribuidor**.
- **Garaje** adosado. En este ejemplo se resuelve **solo adosado**, con acceso
  propio (puerta de vehículo y peatonal); opcionalmente podría comunicarse con la
  vivienda mediante una puerta de paso.
- Cubierta, acotación, amueblado, cuadro de superficies, fachadas, secciones y
  memoria de carpintería.

![Planta de ejemplo: vivienda unifamiliar con garaje](guia_rapida_planta.png)

El recorrido completo lleva una media hora la primera vez. Cada fase deja el
modelo coherente y con un solo Deshacer por orden.

# Fase 0 — Proyecto y tipos (`PARAMETROSARQ`, `TIPOSMURO`)

1. **`PARAMETROSARQ`**: fija la **escala** (1:50), la **precisión**, el **norte**
   (orienta fachadas y, luego, el soleamiento) y, si vas a sacar datos
   energéticos, la **provincia, el municipio y la altitud** (con `PROYECTOARQ`, en
   el perfil Modelo Térmico): de ellos salen la zona climática, el clima de cada
   mes y la zona de radón.
2. **`TIPOSMURO`**: define los tipos que usarás —*fachada* 0,25 (con sus capas),
   *partición* 0,10, *medianera* si la hay—. Cada tipo lleva su composición, lo
   que después da el U para la ficha térmica.

# Fase 1 — Niveles (`NIVELES`)

**`NIVELES`**: crea **Planta baja** (cota 0,00, altura libre 2,70, canto de
forjado). Si el garaje queda a distinta cota, decláralo aquí. El nivel activo es
donde cae lo que dibujes; con **`NIVELASIGNAR`** reasignas una selección.

# Fase 2 — Muros de la vivienda (`MURO`, y la edición)

1. **`MURO`**: elige tipo *fachada* y la **cara de referencia** por la que dibujas.
   Recorre el perímetro de la vivienda (10,00 × 8,00) y cierra. Los **encuentros en
   esquina se resuelven solos**, sin huecos ni solapes, y en planta y en 3D igual.
2. Tabiques interiores: **`MURO`** con tipo *partición* para separar dormitorios,
   baño, aseo y distribuidor.
3. Herramientas que ya esperas de un CAD:
   - **`MUROCURVO`** (inicio, fin y punto de paso) y **`CURVAMURO`** para curvar o
     enderezar uno existente.
   - **`MUROPARALELO`** a una cara dada.
   - Edición: **`ESTIRAMURO`**, **`PIVOTAMURO`**, **`PARTEMURO`** (abre un vano),
     **`UNIRMURO`**, **`DIVIDEMURO`**, **`BORRATRAMO`**.
   - Tras editar un encuentro, **`UNIONESARQ`** regenera uniones; **`DIAGNOSTICOARQ`**
     muestra los avisos del motor de encuentros.

# Fase 3 — Garaje adosado (`MURO` + puerta de paso)

Dibuja el garaje (4,50 × 5,00) **adosado** a la fachada, con sus muros. Si quieres
**paso interior**, deja luego una puerta entre el distribuidor y el garaje (Fase 5);
si lo quieres solo adosado, no pongas esa puerta. El garaje puede llevar su propio
tipo de muro y, si procede, su cota.

# Fase 4 — Pilares (`PILAR`)

**`PILAR`** donde haga falta (esquinas, luces grandes). Es un `IfcColumn`; en
fachada se retranquea hacia dentro para no crear un puente térmico. Un perfil
metálico conserva siempre su sección de catálogo, también al escalar.

# Fase 5 — Carpintería (`CARPINTERIA`, `PUERTAARQ`, `VENTANAARQ`, `HUECOARQ`)

**`CARPINTERIA`** abre el cuadro con pestañas de **puertas**, **ventanas** y
**huecos**. Elige el modelo, ancho, hojas y ángulo, y **pincha la cara del muro**:
la carpintería **reconoce el muro anfitrión, abre el hueco** y conserva su
identidad (`IfcDoor` / `IfcWindow`). Coloca:

- la **puerta de entrada**, las **puertas de paso** (dormitorios, baño, aseo) y, si
  quieres, la **puerta de paso al garaje**;
- **ventanas** en salón, dormitorios y baño.

Arriba de la ficha, elige la **apertura** en los dibujos. En la segunda fila puedes
añadir **contraventana, mallorquina o persiana**: se dibuja en planta y alzado, se
mide y sale en el IFC.

Órdenes vinculadas sueltas: **`PUERTAARQ`**, **`VENTANAARQ`**, **`HUECOARQ`**. Para
ajustar una con cotas en vivo, **`MOVERCARP`**.

# Fase 6 — Armario empotrado (`ARMARIOBIM`)

**`ARMARIOBIM`**, modo **«Frente en partición»**: dibuja el tabique del fondo del
armario en un dormitorio y **pincha su cara frontal**; el frente llena el tramo
entre mochetas con hojas iguales del tamaño que elijas (puedes forzar número par y
añadir **maletero**). El armario queda **dentro del dormitorio**, sin partir el
recinto.

# Fase 7 — Separación virtual cocina/salón (`PARTICIONVIRTUAL`)

**`PARTICIONVIRTUAL`**: traza el límite entre la **cocina** y el **salón-comedor**.
No es un muro —no hay tabique— pero delimita dos recintos, de modo que el cuadro de
superficies los cuente por separado. Es la forma correcta de separar ambientes en
un espacio abierto.

# Fase 8 — Recintos y cuadro de superficies (`RECINTO`, `SUPERFICIES`)

1. **`RECINTO`**: pincha dentro de cada estancia (salón, cocina, dormitorios, baño,
   aseo, distribuidor, garaje). Se crea el espacio BIM (`IfcSpace`) con su
   superficie útil según el **Decreto 10/2019** de Extremadura.
2. **`SUPERFICIES`**: inserta el **cuadro de superficies** útiles y construida, con
   la escalera ya descontada. Si en `PARAMETROSARQ` marcaste cómo computan los armarios, se respeta ese criterio.

# Fase 9 — Amueblado (`BLOQUE`)

**`BLOQUE`** inserta mobiliario (camas, sofá, mesa, cocina, sanitarios). Con la
opción `Recinto`, pulsa dentro de una estancia y se amuebla sola según su uso: cada
mueble contra una pared, con paso delante, sin invadir las puertas ni tapar las
ventanas. Es una propuesta. El amueblado no altera superficies
ni recintos.

# Fase 10 — Cubierta y muro hasta cubierta (`CUBIERTAARQ`)

**`CUBIERTAARQ`** sobre el contorno: define aleros, pendiente y cota, y genera la
cubierta. Los **muros suben hasta la cubierta** siguiendo el faldón o el piñón, de
la misma definición que la planta. (Forjados y sus huecos, con **`FORJADO`** y
**`HUECOFORJADO`**.)

**`VENTANATEJADO`** y **`BUHARDILLA`** se colocan con un punto sobre el faldón: abren su
hueco en la cubierta y salen en planta, alzados, 3D, IFC y mediciones. Para moverlas,
copiarlas o borrarlas, use las órdenes de siempre.

# Fase 11 — Acotación (`COTAMUROS`)

**`COTAMUROS`** genera las **cotas automáticas a través de los muros** (exteriores e
interiores). Son cotas de los objetos: si luego mueves un muro, la cadena se vuelve
a medir sola.

# Fase 12 — Fachadas y secciones (`ALZADOARQ`, `SECCIONARQ`)

- **`ALZADOARQ`**: genera cada **fachada** desde el modelo (norte, sur, este, oeste),
  con sus huecos y la cubierta.
- **`SECCIONARQ`**: traza la línea de corte y obtén la **sección**, también con la
  cubierta y los muros coronados. Sale de la misma definición: lo cortado coincide
  con el 3D, con un solo Deshacer. Con `Q` la línea de corte puede ser **quebrada**.
- **`COTASVISTA`**: pone las **cotas de alturas** (huecos, plantas o forjados y total).
  Con la opción `O` de las dos órdenes anteriores, las vistas nacen ya acotadas.

# Fase 13 — Memoria de carpintería (`MEMORIACARP`)

**`MEMORIACARP`** genera el **plano de carpintería**: fichas por modelo, alzados
acotados, mano y tabla. Dos carpinterías iguales comparten modelo (misma marca),
lo que luego permite agruparlas como tipo en el IFC.

# Fase 14 — Validación (`ARQVALIDAR`)

**`ARQVALIDAR`** comprueba la integridad CAD y BIM: encuentros resueltos, recintos
cerrados, huecos con su muro, identidad conservada; y avisa de lo que convenga
revisar. Pásalo antes de dar por bueno el plano.

# Datos para la certificación energética (CE3X / CERMA)

En el perfil **Modelo Térmico** (acumulativo sobre Planos 2D) el mismo modelo
aporta los datos que un técnico transcribe a **CE3X** o **CERMA**, sin volver a
medir:

- **Zona climática** del proyecto (de `PROYECTOARQ`), y **uso** (de `USOSARQ`).
- **Superficie** útil y **superficie habitable** (del cuadro de `SUPERFICIES`).
- **Cerramientos por orientación** (N/S/E/O respecto al norte del dibujo):
  superficie de muro y de hueco de cada fachada, que es justo como CE3X/CERMA
  agrupan la envolvente.
- **Transmitancia U** de cada cerramiento, a partir de las capas de su tipo
  (`TIPOSMURO` + biblioteca térmica), con su comprobación frente al U_límite de la
  zona en la ficha de muro.
- **Condensaciones** en las fachadas, con el clima mensual de la provincia y el
  balance anual del agua.
- **Huecos**: superficie, orientación y, cuando se complete, factor solar y
  permeabilidad.

El mismo perfil tiene el panel del CTE, `CUMPLIMIENTOCTE`. Lo que el plano no
contiene —solución de radón, reacción al fuego de las fachadas, instalaciones
contra incendios, entorno para los bomberos, plazas de aparcamiento, rayo, saneamiento, agua caliente y fotovoltaica— se
declara en **`DATOSCTE`**. La clase de vidrios y suelos, en **`CLASESSUA`**. Las
bajantes de aguas residuales se colocan con **`BAJANTEARQ`** y la iluminación de
los recintos se declara con **`ILUMINACIONARQ`**.

Las mediciones salen con **`MEDICIONESARQ`**: asigne las partidas de su base de
precios y exporte el BC3 para su programa de presupuestos.

> Hoy el plugin **expone** estos datos (zona, usos, superficies por orientación, U
> por cerramiento) para que los introduzcas en CE3X/CERMA. La **exportación
> automática** a esos programas y a HULC es un objetivo posterior (perfil Modelo
> Térmico), no entra en esta primera versión 2D.

# Después

- Llevar el edificio a **IFC o a IngeTrazo**: en el perfil *Modelo BIM*,
  **`EXPORTARBIM`** escribe el IFC, el `.arqbim` de IngeTrazo o los dos, **sin
  redibujar nada**. Si sigues en IngeTrazo, reimporta siempre en el **mismo documento**.
- Convertir un plano de líneas existente en muros y huecos: **`LINEASAMURO`**.
- Rejilla de ejes y pilares en intersecciones: **`EJES`**, **`PILARESENEJES`**.

> El **manual completo** (`MANUAL.md`, dentro del ZIP) detalla cada orden, sus
> opciones y sus límites. Esta versión es **experimental**: no la uses todavía en
> proyectos reales. El plano de esta guía es un **esquema de referencia**, no un
> proyecto de ejecución.


# Herramientas de documentación de la v1.49.66

- `PROYECCIONESARQ`: seleccione la planta y genere los trazos de forjado/alero por encima y escalera que llega desde abajo. No se imprimen por defecto; Actualizar los regenera cuando la fuente cambie.
- `SELECCIONARQ`: combine clase, tipo, categoría de muro, planta, espesor y fase para obtener una selección nativa.
- `AYUDAARQ`: busque una orden y pulse Ejecutar o haga doble clic. `-AYUDAARQ ejecutar ORDEN` lo hace por texto.
- `COTAPENDIENTE`: fuente, punto de superficie e inserción; Estado y Actualizar mantienen el porcentaje derivado.
- `COTACADENA`: cota de partida, extremos siguientes e Intro; la cadena se confirma en un Deshacer. El barrido sigue siendo `COTAMUROS`.
- Antes de FORMATO y en el cuadro de impresión aparecen avisos informativos. Revise las capas auxiliares y las vistas pendientes antes de entregar un PDF.

Se conservan los datos acústicos y la opción simplificada del DB-HR de la v1.49.65. Un informe sin avisos no justifica por sí solo el cumplimiento normativo.

### Botones de opciones (1.49.73-dev)

Puede pulsar las opciones de la línea de órdenes o escribir su nombre completo.
Las listas numeradas siguen aceptando `#1`, `#2`, etc. Las letras entre paréntesis
son las abreviaturas que corresponden a cada botón; si dos opciones compartían
una abreviatura, ahora se distinguen. Una abreviatura ambigua pide el nombre
completo. EJES y REJILLA piden los intervalos o el ángulo al elegir su opción;
EDITAREJE pide la nueva marca después de designar el eje.
