# Cubiertas — R30 (26-11-2026)

Propuesta sobre v1.48.25-dev para revisión de Claude. Este R30 sustituye al
encargo previo de cubiertas convexas; no incluye LINEASAMURO.

## Uso

Dibuje una polilínea cerrada de lados rectos y ejecute **CUBIERTAARQ**. Puede
preseleccionarla o designarla al comenzar. Al aceptar, se convierte en una
cubierta en un solo paso de Deshacer. **-CUBIERTAARQ** pregunta los mismos datos
por texto, sin abrir fichas ni selectores de archivos.

Para editar, designe el contorno, una lima o la cumbrera y use CUBIERTAARQ,
PROPIEDADESARQ o doble clic. La ficha ofrece:

- Nivel, desfase y espesor con criterio vertical o normal.
- Coordenadas locales de cada vértice existente, conservando su identidad.
- Cada lado como alero, piñón o borde manual; pendiente en m/m, arranque y vuelo.
- En manual, cantidad de paños y sus contornos/patios, punto XYZ del plano,
  pendientes X/Y y números de lados de origen. Las coordenadas de un punto se
  separan con espacios; los puntos con `;` y los patios con `/`.

La numeración de la ficha solo ayuda a designar; los datos guardan UUID de
anillos, vértices, lados y paños. Para cambiar el número de vértices del contorno
puede crear otro contorno o preparar la fuente con las funciones del plugin,
conservando explícitamente las identidades supervivientes. La ficha actual
mueve los vértices existentes; no los sustituye por proximidad.

Pasar a manual es una decisión explícita. Puede tomar como punto de partida los
paños de la solución automática. El programa no cambia el modo al leer ni adopta
una solución manual como si la hubiera obtenido el esqueleto automático.

En **Planos 2D** se ofrece la geometría. **Modelo BIM** añade nombre, material y
clase; **Modelo Térmico** ofrece los estratos existentes. Los datos se guardan
en todos los perfiles. Cambiar el perfil no borra ni transforma nada. La orden
EXPORTARBIM continúa reservada al perfil BIM; no se habilita en la 1.0 2D.

## Muro hasta cubierta

En MURO o en su ficha, elija **Hasta cubierta** y la cubierta superior. La altura
resultante es de solo lectura. En un muro nuevo se calcula cuando se conocen
los extremos del tramo, no antes. La superficie superior del muro sigue el
intradós de los faldones, incluido el triángulo del piñón. `Height` es la altura
máxima derivada; el volumen integra la altura variable real de la huella y
resta los huecos. Un hueco debe caber bajo el faldón en toda su anchura y fondo,
no basta con caber en la altura máxima.

Cambiar pendiente, vuelo, contorno o nivel actualiza cubierta y muros dependientes
en un solo Deshacer/Rehacer. Se rechaza una edición propia del plugin si deja
un muro fuera de la cubierta o sin altura positiva. El fallo revierte toda la
operación y no añade un paso parcial al historial. Los muros de altura fija
conservan ese modo. Las defensas conservan su control de altura propio; su
geometría de barandilla no admite el recorte por cubierta en esta propuesta.
NIVELASIGNAR permite conservar la cota absoluta de la cubierta;
NIVELES rechaza quitar un nivel que aún tiene cubiertas.

## Qué se resuelve y qué se rechaza

| Referencia B0 | Resultado de esta propuesta |
| --- | --- |
| 01: 8 × 6, pendiente 0,5 | Automático: cumbrera z=1,5; integral local 27 m³ |
| 02: pendientes 0,5 y 1, piñones | Automático: x=4, z=2; integral 48 m³ |
| 03: planta L | Automático: encuentro (1,1,0,5); integral 14/3 m³ |
| 04: patio | Manual: 84 m² y 31,5 m³, patio abierto. Automático rechazado con motivo |
| 05: vuelo de 0,5 | Automático: soporte 48 m², planta 63 m², integral 245/6 m³ |
| 06: arranques a distinta cota | Manual: x=4, z=2, integral 56 m³. Automático rechazado |
| 07: dos piñones | Automático: dos paños y cierres de 4,5 m²; integral 36 m³ |
| 08: tramo colineal | T/2 rechazado; 2T conserva ambos lados y la integral 27 m³ |

Se valida la solución devuelta, incluso si el esqueleto acaba: dominio completo,
patios, ausencia de solapes y concordancia de cotas en las incidencias. Cualquier
otro dominio que no supere estas comprobaciones se rechaza con motivo; no se
entrega una cubierta parcial ni se repara un contorno inválido en silencio.

## Fuente y geometría

La fuente `arq.cubierta/v1` vive en XDATA mediante `metadata` y `_xdata`, igual
que los demás elementos. `solution` guarda el resultado y la huella SHA-256 de
todo el JSON canónico de entrada salvo `solution`, sin redondear y sin números
no finitos. `manual_facets` es una ampliación opcional del esquema para los paños
prescritos manualmente: pertenecen a la fuente y también invalidan la huella.

El contorno fuente precede al vuelo. El contorno dibujado y las aristas interiores
son derivados de la solución. No hay una segunda red editable de limas. Las
aristas conservan identidad cuando sobreviven sus incidencias identificadas; una
incidencia ambigua no se enlaza a otra por sus coordenadas. Editar directamente
los grips del contorno derivado, sin un marco representable, se detecta: deshaga
y edite sus vértices fuente con CUBIERTAARQ.

Los paños definen sus planos superiores. En espesor vertical, el intradós desciende
el espesor declarado. En espesor normal desciende verticalmente
`espesor * sqrt(1 + gx² + gy²)`, cuya distancia normal al plano es el espesor.
Si las pendientes difieren, el intradós por paños puede tener un encuentro
escalonado; sus caras de cierre se incluyen en el sólido. No se impone un inglete
constructivo diferente sin una definición explícita. Los sólidos se comprueban
cerrados, incluidos esos encuentros. La extensión oculta únicamente las costuras
coplanares de triangulación: las limas y cumbreras reales siguen visibles.

Se distinguen área de soporte, área proyectada, área real de paños e integral de
altura sobre cero local. Esta última no es volumen de material ni NetVolume de
un recinto. El forjado soporte opcional conserva su propia entidad y medición;
no se copia ni se suma a la cubierta.

## Procedencia y revisión

El frente se adapta directamente de **«Tejados y tejas» v1.3**, de **Pesi**,
`PESI3D/ingetrazo-roof-tiles/roof_tile_tool.py`. Copyright **(C) 2026 Pesi
(pesi3d.de)**, **GPL-3.0-or-later**. Árbol original
`324fd60ff00039b8069479dd5154e923fa63fb21`, blob
`8eba7e28983b8bd61f62bfbad0e596b4ffc65bd6`.

Se leyeron el frente y el recorrido completos antes de adaptarlos. La otra
extensión citada confirma el crédito, pero no es la base de esta copia. El
original perturba vértices para separar empates; se elimina esa perturbación.
También rechaza los anillos horarios: admitir varios polígonos no acredita
resolver patios. No se atribuye al original una capacidad que la prueba no muestra.

Las mejoras se preparan en un paquete separado para que Claude revise su posible
ofrecimiento a los autores; no se envían. Se conserva la procedencia en el módulo,
la guía y el manifiesto. No se añade dependencia al plugin ni se modifica IngeCAD
ni IngeTrazo. No se ha usado ninguna biblioteca de SketchUp, ni SDK ni OpenSKP.

## Límite de la API nativa — identificador pendiente

IngeCAD 0.8.0 registra la orden CAD y después ejecuta los reactores; si falla un
reactor, captura el error y conserva la orden CAD. Por eso **BORRA nativo sobre
una cubierta aún referenciada** no puede rechazarse atómicamente desde ese hook.
El plugin avisa por la línea de órdenes y pide Deshacer; ARQVALIDAR también lo
señala y el exportador no fabrica la altura de un muro sin cubierta. Un solo
Deshacer recupera exactamente el modelo anterior. Está reproducido y probado.
Las órdenes propias del plugin sí revierten la edición completa al fallar.

Posible aportación al anfitrión, sin implementar ni comunicar: un reactor
transaccional con rechazo que revierta también la orden origen, o un preflight
público de comandos. No se modifica History ni se sustituye una fábrica interna.
