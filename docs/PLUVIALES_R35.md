# R35 — pluviales derivadas de la cubierta

> **Anexo histórico** (nota de la v1.49.71-dev). Las huellas de PDF y el estado del código que cita son los de su fecha; desde entonces se publicaron otras copias de los documentos y `perfiles.PUBLICADOS` publica todos los perfiles. Las huellas vigentes, cotejadas con `scripts/comprobar_fuentes.py`, están en `arquitectura_ingecad/normativa_fuentes.py`.

Propuesta para revisión de Claude sobre v1.48.30-dev. R32/R33/R34 ya están
integrados y no se reaplican. La red procede de la solución única de cubierta;
no hay una segunda red editable. La receta `drainage` se guarda con su fuente,
se resuelve con ella y regenera sus derivados dentro del mismo Deshacer.

## Fuente y alcance normativo

Se contrastó el documento oficial [DB-HS](https://www.codigotecnico.org/pdf/Documentos/HS/DBHS.pdf),
edición de 14-06-2022, consultado el 27-11-2026, sección HS 5, páginas impresas
119 y 136. SHA-256 del PDF consultado:
`68df3caacc95f71aee2ec1ba7b2c65ae66155c21e3a8785521b8fdd4fd640d3b`.

`pluviales_hs5.py` transcribe las tablas 4.7 y 4.8 y sus capacidades completas.
No usa una raíz de la pendiente ni satura silenciosamente en el último diámetro.
La intensidad multiplica el área horizontal por `i/100`. Una pendiente entre
columnas usa la inferior; por encima del máximo se conserva la columna del
4 %, sin extrapolar. Por debajo del 0,5 % tabulado se rechaza. Si se supera
la capacidad máxima se subdivide entre más recogidas, dentro de un límite
explícito; nunca se declara suficiente el mayor diámetro sin comprobarlo.

El canalón rectangular tiene sección hidráulica un 10 % mayor que la
semicircular nominal, conservando un ancho y un calado que cumplen esa área.
La representación facetada circunscribe la luz circular nominal para no
reducirla por facetado. Se propone una superficie de filtro de cazoleta de
1,75 veces la sección nominal de su conexión; el detalle de rejilla no se modela.
Se aplica el mínimo de recogidas de la tabla 4.6; para 500 m² se adopta el
criterio de una por 150 m² (cuatro, coincidente con la fila anterior).

**A–E son los preajustes editables del encargo**, 60/85/100/130/160 mm/h. No son
zonas geográficas oficiales: el apéndice B usa zona A o B e isoyeta. La ficha,
el CSV y el contrato los denominan preajustes. La intensidad de proyecto debe
contrastarse con la localidad; el valor inicial 100 mm/h es una referencia.
No se afirma cumplimiento global de HS 5 por aceptar esos valores iniciales.

Por instrucción posterior del propietario se abandona la versión 13 del código
aportado: no se porta, distribuye ni compara en R35. Las tablas, la geometría y
el reparto de áreas se implementan aquí a partir del CTE y las API del plugin.
No se añade código de terceros; se conserva la procedencia ya documentada de
las funciones de base de R30/R33/R34. No hay dependencias de producto nuevas.

## Áreas tributarias y trazado

`geom/tributarias.py` sigue la dirección opuesta a `eje_d`, la máxima pendiente
descendente. Recorta celdas del paño contra las características que llegan a
cada borde. En un paño no convexo resta las sombras de salidas anteriores:
el agua no cruza un vacío para alcanzar otro alero. Las comparaciones de tiempos
afines asignan la primera salida real, sin muestreo ni cajas envolventes.
Los quiebros transmiten el caudal al paño siguiente con el cambio de dirección.
Los ciclos, paños planos sin proyecto de pendientes o salidas no definidas se
rechazan; no se inventa un desagüe por proximidad.

Se comprueba que las tributarias disjuntas cubran la proyección horizontal.
Cada limahoya es un colector con descarga propia: su área no vuelve a sumarse
al alero. Esto es una solución de trazado con recogida independiente, no una
conexión oculta entre ambos. Cada tramo recibe su parte real del polígono
tributario; no se supone reparto uniforme `área/n` al añadir bajantes.

El máximo de tramo es 16 m por defecto, editable. Los tramos se subdividen
también por capacidad y mínimo de puntos de recogida. Si hay pendiente natural
suficiente, la salida está en el extremo bajo; en un borde horizontal se
forman dos brazos con caída al centro de cada tramo. Las bajantes alcanzan
`ground_offset`, cota de suelo **respecto al nivel**, no una altura de tubo fija.
Las cazoletas aparecen en patios, medianeras ocultas y limahoyas. Una medianera
lleva sección rectangular hacia el interior, nunca canalón exterior.

Los nudos coincidentes se ensamblan con `TOLERANCIA` y se dimensionan con su
área conjunta. Su identidad usa las referencias de todos sus colectores;
el índice transitorio del soldador no es un identificador BIM. Las orientaciones
guardan incidencias identificadas para mantener las estaciones en simetrías.
No se usa `round()` para puntos, perfiles, estaciones ni identidad.

## Modelo, órdenes y perfiles

`PLUVIALCUBIERTA` / `-PLUVIALCUBIERTA` permiten Generar/actualizar, Cuadro, CSV
y Retirar. Se puede designar la cubierta, una pieza, su rótulo o el cuadro.
Ambas variantes comparten `campos`, `cambiar`, `configurar`, validación y
transacción. La variante con guion no abre cuadros ni selectores; CSV recibe
la ruta escrita. El cuadro espera el punto de inserción antes de cambiar nada.

Los rótulos C1, C2… son etiquetas de presentación; no identifican objetos BIM.
El CSV incluye su referencia semántica y distingue `pieza`, `tributaria` (total
por colector) y `tramo` (detalle de cada recogida). Los totales de superficie
se toman de `tributaria`; no se suman otra vez las filas de detalle. Medidas:
longitud en m, DN en mm, superficies en m², intensidad en mm/h y pendiente en %.
La longitud de canalón es real 3D; dos brazos son dos piezas del mismo tramo.
Cada brazo declara solo su área tributaria real. Ambos mantienen el diámetro
conservador elegido para el tramo completo; esa elección no duplica su área BIM.

Planos 2D ofrece el trazado, máximo de tramo, suelo y cuadro geométrico.
Modelo BIM/Térmico ofrece además intensidad, sección, pendiente, material,
espesor, CSV y cuadro con dimensionado. Los perfiles solo regulan lo ofrecido;
aceptar en Planos 2D conserva los datos ocultos. Un cuadro ya creado mantiene
su contenido al cambiar de perfil. El contrato siempre describe el mismo modelo.

## 3D, IFC y límites comprobados

Las piezas tienen sólidos de pared: canalón abierto, bajante hueca y cazoleta
troncocónica. Los volúmenes representan material, no el volumen de agua o aire.
Son una representación de trazado: uniones, taladros, reservas en cubierta,
impermeabilización, rejillas, rebosaderos, comprobación de embalsamiento y
colectores enterrados requieren el proyecto y los detalles correspondientes.

Se usa `IfcBuildingElementProxy` con `ObjectType` y `ARQ_Pluviales` en el
contrato: el anfitrión actual no admite `IfcPipeSegment`/`IfcPipeFitting` en su
matriz de clases. No se disfraza la instalación como vigas para eludirlo.
Nivel, UUID fuente, materiales y HS 5 persisten en `.arqbim` e IGZ. La extensión
propia los coloca en `ARQ-PLUVIALES`, sin crear una capa de armarios para ellos.

**Identificador pendiente:** el escritor IFC estándar de IngeTrazo 0.6.3.2
exporta la geometría proxy, pero omite `ObjectType`, asociación de material y
`ARQ_Pluviales`. También conserva su limitación ya conocida de una planta única
`Storey`. Un IFC con cero errores EXPRESS no acredita que lleve esos datos.
La prueba registra las pérdidas explícitamente, exige su conservación en IGZ
y verifica sólidos y volúmenes en IFC con la precisión del escritor. No se
modifica el anfitrión, no se envía ninguna comunicación ni se presenta este IFC
como entrega profesional de instalaciones.

## Pruebas y reproducción

Tablas y fronteras por cada fila; cuatro aguas y pendientes desiguales, L,
vuelo, piñones, patio manual, paño U, quiebro y limahoya cerrada. Los oráculos
de área usan Shapely solo en desarrollo. Se comprueban continuidad de IDs,
copias/simetrías/matrices, tres ciclos de Deshacer/Rehacer, DXF, CSV, perfiles,
paridad ficha/texto, esquema JSON, sólidos cerrados y cadena oficial IGZ/IFC.
Los controles sobre la base sin R35 fallan funcionalmente, sin importar módulos
nuevos ni provocar errores de preparación.

Con `INGECAD_SRC` e `INGETRAZO_SRC` a IngeCAD 0.8.0 e IngeTrazo 0.6.3.2:
`QT_QPA_PLATFORM=offscreen python -m pytest -q`. La batería usa perfil térmico.
`scripts/generar_pluviales_r35.py <salida>` crea solo modelos propios.
Los dos recorridos `tests/ventana_pluviales*_r35.py` reciben salida y carpeta
de modelos, con Qt xcb, DISPLAY y directorios XDG escribibles. Las capturas
son nativas Linux; no se afirma ensayo en Windows ni se usan planos privados.
No se usó ninguna biblioteca de SketchUp (SDK/OpenSKP).
