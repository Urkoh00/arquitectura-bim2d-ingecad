# R34 — subestructura derivada de la cubierta

Propuesta sobre v1.48.28-dev. La cubierta sigue siendo la única definición
editable. `structure` guarda la receta de despiece, no otra red de barras.
`cubiertas.resolver` resuelve los paños y asigna sus identidades; la lectura,
el dibujo, la escena y la medición solo consumen esa solución.

## Reutilización estudiada antes de modelar

Se estudiaron OpenTrace BIM (`lelopes05/opentrace-bim`, árbol
`e05d218e4d2aa49527e4ebcdb0e922843a69ff9e`) y MyHouse (`darioila/myHouse`, árbol
`198e80f603ef678a981ada08a14c39713546ca04`), GPL-3.0-or-later.

OpenTrace describe la viga mediante eje espacial, sección y un marco con ancho
horizontal y canto perpendicular al eje. `OpenTrace_BIM/beam_model.py`, blob
`64fecde211b4b4ce18136d0915b34e1b0546293f`, SHA-256
`48af604650e496d5785457dcd7a00486656f007d5db790720044fd9d203c799e`, es la
procedencia de la convención de `_ring_frames` y el cierre de `build_body`
adaptados en `geom/barras.py`. Su README acredita el proyecto a Leandro Lopes;
el módulo original no añade una línea de copyright individual. Se mantienen
esa atribución y la licencia «o posterior», sin inventar un titular ni un año.

MyHouse (`myhouse/travi.py`, blob `513b92065388a9967aa23a34ffad7b63168df78a`)
usa extremos XY, cotas inicial/final y sección rectangular, con canto vertical.
Se estudió su geometría y etiquetado IFC, sin copiar código. Ambos constructores
dependen de objetos de escena y tipos del anfitrión; no producen directamente
nuestro `.arqbim`. Eje y sección son interoperables como descripción, pero no
se reutiliza su registro ni se importa su extensión al cargar el plugin.

La adaptación rectangular mínima usa listas y `math` con precisión doble,
sin `QVector3D` en los cálculos ni dependencia de una extensión instalada.
Nuestro aporte es el despiece desde las incidencias y la base (s,d) de R33.
La procedencia completa se fija en el manifiesto de entrega. No se modificó
ningún anfitrión ni se usó ninguna biblioteca de SketchUp, SDK u OpenSKP.

## Generación y medida

`ESTRUCTURACUBIERTA` abre la ficha. `-ESTRUCTURACUBIERTA` pregunta por texto y
no abre diálogos ni selectores; CSV recibe la ruta escrita terminada en `.csv`.
Ambas llaman a `campos`, `cambiar`, `configurar` y la misma transacción CAD.
Puede designarse una cubierta, una barra o el cuadro para localizar su fuente.
Generar, retirar y colocar el cuadro se deshacen en un solo paso. Cambiar la
pendiente o el contorno recompone las barras dentro de la edición de cubierta.

- Cumbreras y limas clasificadas: `IfcBeam`; las limas son opcionales.
- Pares: `IfcMember`/`RAFTER` en d, separados en s.
- Correas: `IfcMember`/`PURLIN` en s, separadas en d.
- Brochales: `IfcMember`/`MEMBER` en los `holes` reales de cada paño. No se
  inventan huecos. La función está preparada y probada con un paño perforado.

Las separaciones se miden en proyección horizontal. Se empieza a media
separación desde el mínimo local y se excluyen las estaciones sobre los bordes
con `soldadura.TOLERANCIA`. Cada recta se recorta contra el paño y sus huecos.
Una cubierta plana no define d: se rechaza activar pares o correas en ella;
puede conservar brochales con esas dos opciones desactivadas.

Sección real rectangular, normal al eje: el sólido tiene seis caras y volumen
`longitud_real * ancho * canto`. El eje baja lo necesario para que toda la
sección quede bajo el intradós, también en las limas de planos incidentes.
No se recortan uniones, ingletes ni cruces entre barras: es cubicación **bruta
de piezas**, no una estimación de resistencia ni de mecanizado.

`cubiertas.medir()['estructura']`, cuadro, CSV y contrato comparten el despiece.
Se agrupa por papel, material, dimensiones y densidad exactos, sin redondearlos
para identificar perfiles. Da piezas, longitudes, m³ de madera y kg de acero
con la densidad elegida. El cuadro y CSV añaden los ml de aristas de R33.
El CSV distingue registros `barra` y `arista`; estos últimos no suman piezas,
masa ni volumen. Unidades: m, m², m³ y kg. Valores por defecto: 0,08 × 0,18 m,
madera 500 kg/m³; cambiar a acero propone 7850 kg/m³, editable.

## Identidad, persistencia y perfiles

La referencia semántica contiene papel, UUID de facetas/lados, incidencias de
los extremos y estación entera. No se identifica por puntos, proximidad ni
posición en una lista. Las listas de incidencias se canonicalizan como conjuntos:
al copiar cambian sus UUID y su orden léxico puede cambiar. Una referencia
lateral a vértices fuente conserva el sentido de s al reflejar. Copia, simetría,
matriz y tres ciclos de Deshacer/Rehacer se comprueban contra el contrato entero.

El registro `structure` viaja en XDATA de la cubierta y en su fuente `.arqbim`;
las barras son derivadas y siguen su nivel y sus mecanismos de capa. Los
perfiles solo regulan lo ofrecido: nunca alteran estos datos ni el contrato.
Planos 2D ofrece separaciones, descenso, generación y cuadro geométrico.
Modelo BIM/Térmico ofrece además sección, material, densidad, CSV y la opción
de cuadro con cubicación. Un cuadro ya creado conserva su contenido al cambiar
de perfil; aceptar una ficha en Planos 2D conserva los datos ocultos.

La extensión propia acepta `IfcBeam`/`IfcMember`, eje, sección, material, nivel,
caras cerradas y cantidades desde la misma definición. Se limita al despiece
geométrico; no afirma aptitud estructural del modelo.

## Límite comprobado del escritor IFC del anfitrión

La prueba de cadena oficial usa IngeTrazo 0.6.3.2, guarda y relee IGZ, exporta
IFC4 y valida EXPRESS: 41 barras, cero errores. Comprueba materiales, sólidos,
clases y tipos predefinidos. El UUID fuente persiste en IGZ; el escritor deriva
sus GlobalId del namespace y UID nativos, estables entre dos exportaciones del
mismo IGZ. No se afirma que el GlobalId IFC coincida con el del contrato.

Hay dos límites del anfitrión, sin modificarlo ni abrir comunicaciones:

- **Identificador pendiente:** `core.bim.class_quantities` mide IfcBeam y
  IfcMember por la mayor dimensión de su caja XYZ. Una lima real de 4,5 m del
  caso sintético da `Length=3,098995` m; 32 de las 41 barras tienen diferencias.
  En las vigas también repercute en `CrossSectionArea = volumen / longitud`.
  El contrato, despiece, cuadro y CSV mantienen la longitud real. No usar esas
  longitudes IFC para medir hasta que el escritor atienda al eje/sección.
- El escritor estándar usa una única planta `Storey` a 0 m, aunque la escena
  y el IGZ conserven las etiquetas de nivel. Es la limitación de plantas ya
  estudiada en PR1585, no una pérdida introducida por R34. La comprobación
  verifica el nivel en el contrato y el IGZ, sin presentar la planta IFC como
  equivalente al nivel del plugin.

Las coordenadas del anfitrión pasan por float32 y se serializan a seis
decimales en STEP. El error máximo observado de volumen es 9,04e-7 m³;
la prueba acota su efecto con superficie por desplazamiento de vértices,
además de comprobar el volumen geométrico del contrato con precisión doble.
La entrega incluye el caso y `IFC_RESULTADO.json`, con las longitudes exactas
comparadas, para revisión de Claude. No se corrige el escritor del anfitrión.

## Reproducción

`python -m pytest -q tests/test_r34_*.py`, con `INGECAD_SRC`, `INGETRAZO_SRC` y
`QT_QPA_PLATFORM=offscreen`. La batería usa el perfil térmico; las pruebas de
ficha fuerzan explícitamente los tres perfiles. Generación propia:
`python scripts/generar_estructura_r34.py <carpeta>`.
Los recorridos de ventana usan Qt xcb y fuentes sintéticas, sin planos privados.
