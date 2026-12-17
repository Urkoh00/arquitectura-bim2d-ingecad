# v1.49.39-dev: fijos y montantes, brochales, ventanas de cubierta en memoria y habitabilidad, agarres de la escalera

17-12-2026. Base: v1.49.38-dev. Encargo del propietario.

## Qué se ha hecho

| Función | Dónde | Antes |
| --- | --- | --- |
| Fijos laterales y montante superior | Ficha de puertas y ventanas, `-PROPIEDADESARQ` | No existían |
| Brochales en los huecos de la cubierta | `ESTRUCTURACUBIERTA`, `ESTRUCTURAVERIFICAR` | Solo un aviso |
| Ventanas de tejado y de buhardilla en el plano de carpintería | `MEMORIACARP` (marca T y V) | No figuraban |
| Las mismas, en la habitabilidad y en el DB-HS 3 | Panel de cumplimiento | No contaban |
| Arrastrar los puntos del recorrido de una escalera | Agarres | Había que dibujarla de nuevo |

## Fijos y montantes

El hueco es el de siempre: `width` y `height` lo miden entero. La parte que se abre se calcula como una carpintería propia
(`fijos.modulo`), así que su apertura, su manilla, sus símbolos y su protección son los mismos que sin fijos. El cerco es
uno solo, con todas las luces. Los fijos iluminan y no ventilan; una puerta con fijos es una puerta de vidrio para el
DB-SUA 2. En IFC se declara `PartitioningType` USERDEFINED con la descripción de sus fijos.

## Brochales

Cada hueco recibe dos brochales, en su borde bajo y en el alto, del par entero de un lado al del otro. Los pares cortados
acaban en ellos. Sus apoyos son referencias a esos pares, no puntos sueltos: si se mueve la ventana, los brochales la siguen
con la misma identidad. El cálculo lleva la reacción de cada par cortado al brochal, y la del brochal a los pares de los
lados. El peso de la buhardilla no se calcula: sus brochales y los pares que la reciben quedan «SIN DATOS».

Se corrige un error: sin brochales, un par cortado se comprobaba como si estuviera apoyado en el borde del hueco. Ahora
sale «SIN DATOS» con su motivo.

Un dibujo hecho con la 1.49.38 se lee y se exporta igual que antes: sus brochales aparecen cuando se vuelve a aceptar
su cubierta o su estructura. Hasta entonces, `ARQVALIDAR` avisa de los pares cortados.

## Ventanas de la cubierta

Una ventana es del recinto que hay justo debajo de su hueco. Se recorren recintos y forjados de arriba abajo: si un forjado
queda entre los dos, la ventana ilumina el bajo cubierta, no el recinto. Si coge dos recintos, se reparte por su área. En la
memoria, las de tejado tienen la marca T y su ficha va vista sobre el faldón; la de una buhardilla es una V propia, con el
antepecho medido desde el faldón. La marca se guarda en la propia pieza y la rotula el dibujo de la cubierta.

## Agarres de la escalera

Cada punto del recorrido tiene un agarre, y otro en el centro del lado más largo mueve la escalera entera. La vista previa
cambia el bloque de la escalera por uno de paso, sin tocar sus datos; al soltar se edita con un solo Deshacer, junto con el
hueco del forjado. Una escalera simétrica lo sigue siendo, y sus pasamanos no cambian de lado.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6230 correctas, 0 fallos, 6 omitidas.
- Fijos: 128 combinaciones de tipo, apertura, lado, hojas, tapajuntas y protección, en coordenadas UTM y giradas; sólidos cerrados y sin solapes.
- Brochales: en el origen y en UTM girado, apoyos sobre los pares enteros, reacciones transmitidas y aviso cuando faltan.
- Memoria y habitabilidad: reparto entre dos recintos, forjado entre medias, marcas estables al mover y nuevas al cambiar medidas, Deshacer.
- Agarres: cada punto en el origen y en UTM, compensada y con mesetas; la vista previa coincide con lo que se guarda.
- Recorrido en la ventana real de IngeCAD 0.8.0 (Linux): ficha con fijos, brochales, recinto bajo la cubierta, agarre real con vista previa, soltar, Deshacer y memoria.
- Un dibujo de la v1.49.38 con ventanas de tejado, buhardilla, estructura, escalera y plano de carpintería da el mismo modelo; solo pide actualizar el plano de carpintería, que ahora incluye las ventanas de la cubierta.
- BIMvision abrió sin errores los IFC de muestra de las v1.49.36 a v1.49.38 (comprobación del propietario).

## Qué falta

- Probar las órdenes a mano en Windows.
- Peso de la buhardilla en sus brochales; brochales cuando el hueco está junto a una lima o a un borde.
- Añadir o quitar puntos de una escalera desde el agarre (quitar, llevándolo sobre el de al lado).
- Fijos en carpinterías curvas y travesaños que dividan un fijo.
