# R37 — conexión al modelo, órdenes y asignación — parcial 18

Las dos reservas descritas al final corresponden al estado de R37 en
v1.48.35-dev. Su cierre se documenta en [RESERVAS_R34B.md](RESERVAS_R34B.md).

Base distribuida v1.48.34-dev. El parcial 17 ya está integrado y no se reaplica.
Este tramo sigue el criterio de apoyos resistentes aportado por el director.
No añade otro generador de barras: consume los descriptores y las identidades
de R34, resuelve la misma cubierta y usa su transacción existente.

## Uso

En Modelo BIM o Modelo Térmico, designe una cubierta o una barra suya y ejecute
`ESTRUCTURAVERIFICAR`. La retícula sigue disponible en Planos 2D, que no ofrece
la verificación. El perfil de trabajo no cambia datos ni geometría.

Las acciones son:

- **Verificar:** consulta el modelo, sin escribir ni crear un Deshacer.
- **Configurar:** fija nieve, viento descendente equivalente, L/300 o L/400,
  densidades del paquete y secciones/clases por papel. Guarda en un Deshacer.
- **Proponer perfiles:** muestra candidatos, sin asignar.
- **Aplicar propuesta:** asigna únicamente los candidatos que pasan. Conserva
  las identidades y agrupa la regeneración en un único Deshacer/Rehacer.
- **CSV:** recibe una ruta escrita; añade registros `verificacion` al despiece
  de R34. Esos registros no duplican piezas, longitudes, volúmenes ni masas.

`-ESTRUCTURAVERIFICAR` usa los mismos campos, normalizadores, comprobación y
acción. No abre cuadros ni selectores de archivos. La ficha comparte exactamente
`campos`, `configurar` y `_aceptar` con la variante de texto. Cambiar el modelo
durante la orden invalida la propuesta y evita sobrescribir datos recientes.

Una clase resistente no se deduce del nombre «madera» o «acero». Los rectángulos
existentes conservan sus dimensiones y densidad; requieren elegir una clase o
una sección de catálogo para tener resistencia. No se transforma el modo de
una sección sin una elección expresa.

## Fuente de las cargas

`structure.verification`, esquema `arq.verificacion-estructura/v1`, guarda solo
las hipótesis de proyecto: nieve, viento, relación de flecha y densidades.
No guarda resultados ni un segundo despiece. Espesores, pendiente, separaciones,
luces y barras se leen de la cubierta resuelta en cada consulta.

Las densidades se pueden tomar inicialmente de la biblioteca común y se guardan
como hipótesis de este proyecto, visibles en Configurar. No se crea otra
biblioteca de materiales. Cambiar la biblioteca externa no altera silenciosamente
un cálculo guardado. Un material nuevo o sin densidad deja `SIN DATOS`; cero
significa desconocido, no una capa sin peso. Se suman todas las capas del paquete.

La carga superficial se expresa por proyección horizontal. Para espesor normal,
el peso usa el factor real de superficie del faldón; para espesor vertical no
lo necesita. Se transforma la carga vertical a longitud real y se toma su
componente transversal para la flexión simple de barras inclinadas. La componente
axil no forma parte de esta comprobación. El viento de la ficha es su equivalente
vertical descendente; no se interpreta como succión ni como presión normal al paño.

## Apoyos, luces y reacciones

| Papel | Modelo adoptado | Condición del resultado |
| --- | --- | --- |
| Par | Eje 3D completo alero–remate; ancho igual a separación de pares | Biapoyado según el criterio del director; un extremo cortado por hueco necesita el brochal de R34 |
| Lima | Eje 3D; medio triángulo de cada faldón incidente, recortado por su dominio y sus huecos | Carga triangular real, además del peso propio y de los pares |
| Brochal | Longitud del miembro R34 y reacciones de pares que terminan sobre él | Requiere que R34 haya resuelto sus enlaces con los miembros de apoyo |
| Cumbrera | Eje entre extremos, con reacciones superiores de ambos faldones | Dos extremos en material de hastiales o pilares; de lo contrario `SIN DATOS` |
| Correa | Secundaria en par-hilera | `SIN DATOS`: no hay apoyos transversales declarados |

Un cruce interior par–correa no entra en el cálculo de apoyos. Las consultas de
contacto son en extremos y con incidencias de paño comunes; las identidades siguen
siendo los UUID/referencias de R34, nunca una coordenada redondeada.

La cumbrera consulta los sólidos actuales de muros y pilares. Se comprueba que
el intradós de su extremo alcance material, no solo una caja en planta. Los huecos
de las caras se respetan. Un muro solo cuenta automáticamente en un borde de
piñón; un pilar debe alcanzar el extremo. Una cumbrera entre limas, sin apoyo
material acreditado, permanece en `SIN DATOS`.

Los esfuerzos y la flecha de reacciones puntuales se calculan como tales:
no se convierten en una carga uniforme media, que podría infravalorar el momento.
La integración analítica admite carga uniforme, triangular y fuerzas puntuales.
Los extremos de momento se buscan con el cortante; la flecha usa el único cero
de pendiente elástica para cargas descendentes. El caso uniforme conserva las
fórmulas y unidades del parcial 17.

## Agrupación y propuesta

Cada grupo usa papel y definición exacta de sección/clase/densidad. Se comprueban
todas sus barras: el crítico es el de mayor aprovechamiento de flexión o flecha,
que no tiene por qué ser siempre el más largo si cambia la carga. Se conserva
también la luz máxima, los UUID de los miembros y el del caso crítico.

La propuesta ordena por área y desempata por masa y código, manteniendo el
material. Recalcula el peso de cada candidato. Se dimensionan primero los pares,
después brochales y limas, y finalmente la cumbrera, con la fuente actualizada de
los papeles anteriores. No se propone para `SIN DATOS` de cargas o apoyos.
Antes de asignar se comprueba el conjunto propuesto; si no pasa, se rechaza sin
asignación parcial silenciosa.

## Geometría de secciones

Los rectángulos usan su sección maciza. IPE, HEB y UPN reutilizan los contornos
con radios ya presentes en `profiles.py`, extruidos en la base perpendicular
al eje de R34. Una sección abierta no se dibuja ni mide como su caja.

Volumen y área geométricos salen de ese contorno facetado. La masa lineal y las
propiedades resistentes son las nominales del catálogo R37, con sus cifras
tabuladas. La densidad del registro de barra es **equivalente**: masa nominal
dividida entre área de malla. Así coincide masa = volumen × densidad en el
despiece y en el contrato; esa densidad no sustituye la del material térmico.

Escalar uniformemente conserva la forma abierta y crea una sección a medida:
longitudes ×s, área y masa lineal ×s², inercia ×s⁴ y módulo ×s³. La ficha no
restablece una talla nominal por abrirla. La designación de cálculo explica
que es una sección escalada. Una edición ordinaria de ancho/canto no convierte
un perfil abierto en un macizo; pide elegir su sección en esta orden.

SHS/RHS conservan sus propiedades resistentes entre las 29 filas, pero no se
asignan: el encargo no aporta radios y no se inventa la geometría de la pared.
No afecta al mínimo automático de este catálogo: cada uno de los cuatro tubos
tiene un IPE de menor área y masa y mayores Iy/Wy, con los mismos E/fd. La prueba
contrasta esa dominancia. Elegir un tubo en la ficha muestra el motivo del rechazo.

## Incidencia reproducida de R34 y pendientes

En el caso B0-04 de patio, resuelto con sus paños manuales, los paños rodean el
hueco mediante contornos recortados: sus listas `holes` están vacías. R34 genera
los brochales recorriendo `faceta.holes`, por lo que **no genera ningún brochal**
para ese caso. Los pares que mueren en ese hueco no tienen el apoyo que presupone
el criterio. R37 los marca `SIN DATOS`, con el motivo, y no los dimensiona como
si hubiera una barra receptora. Tampoco valida un brochal sin enlaces resueltos.

Propuesta para Claude: revisar en R34 los bordes de hueco de la solución completa,
incluidos los que pasan a ser bordes exteriores de los paños, y resolver los
enlaces/longitudes hasta sus miembros de apoyo. Mantener referencias semánticas
y un único generador. Este parcial no añade barras para ocultar esa carencia.

La declaración de nuevos pilares/pórticos y el esquema de correas quedan para
la fase posterior autorizada por el criterio. El motor admite un resolvedor de
apoyos por IDs; `declared_supports` reserva el enganche y rechaza por ahora
enlaces no resueltos, en vez de aceptar coordenadas sueltas o activar otro esquema.

## Alcance normativo y validación

`OK` solo cubre flexión simple y flecha instantánea bajo estas hipótesis. No
certifica el DB-SE completo. Se conserva `Q=max(nieve,viento)` de R37, que no
sustituye las combinaciones concomitantes generales. Succión, estabilidad,
uniones, deformación diferida y comprobación global quedan fuera. Fuentes y
contraste: [núcleo R37](ESTRUCTURA_VERIFICACION_R37.md).

Pruebas: valores SI conocidos; carga puntual y triangular; cambios de pendiente,
retícula, nieve, capas y densidades; candidato mínimo; sólidos abiertos cerrados;
escala; contacto material de apoyos y huecos; persistencia DXF; consulta sin
mutación; paridad de interfaces; vista previa invalidada; un Deshacer/Rehacer.
La extensión recibe copia literal de los módulos puros nuevos mediante el
empaquetador compartido, sin importar IngeCAD al cargar esos módulos.

Las capturas de este tramo proceden de la orden registrada en una ventana real
de IngeCAD, con propuesta visible, paso de `NO CUMPLE` a `OK`, variante de texto,
CSV con ruta escrita y cuadro regenerado. No se modifican los anfitriones ni
se usan planos privados, código Lisp o bibliotecas de SketchUp.
