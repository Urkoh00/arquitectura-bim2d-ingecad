# Usabilidad, mejora 4 — biblioteca y vistas guiadas

Versión **1.48.86-dev**, 6-12-2026. Base **1.48.85-dev**, `d638f7148443ec3e06320772d8228f06c026a6f0`.

## Qué se aprovecha de la referencia

El estudio de OpenCalque sugiere selección visual rápida, inserción repetida y
obtención guiada de alzados. Se reimplementan como interacción sobre las piezas
existentes, sin copiar sus bloques ni código. El catálogo conserva sus 142
entradas y sus presupuestos de geometría; los objetos físicos siguen siendo
3D y generan planta, alzados, secciones y contrato desde una sola definición.
Las ayudas solo 2D permanecen como tales. Se conserva el aspa roja, solo en
las imágenes de selección, y las cuatro esquinas de inserción en el suelo.
No se añaden curvas ni caras a los bloques para estos nuevos controles.

## Biblioteca

Favoritos y doce recientes guardan solo identificadores de tipos conocidos.
Son preferencias locales del plugin, independientes del dibujo y del historial.
Cambiar de filtro no regenera miniaturas. La colocación continua es opcional,
con una inserción/UUID/Undo por punto, y reutiliza recursos de bloque idénticos.
Ultimo propone el tipo y sus parámetros iniciales manteniendo la planta y
montaje actuales. No restaura una posición antigua. Si falla el guardado de
preferencias se avisa y se conserva la inserción válida. Cancelar o rechazar
una inserción no registra un reciente.

## Alzado por cara

ALZADOARQ y -ALZADOARQ conservan sus cuatro puntos habituales. Cara añade una
selección de cara longitudinal recta de un único muro; testa, eje, encuentro
compartido o curva producen un aviso. Alcance, inicialmente 2 m, fija la
posición de observación desde la cara elegida, no una medida del edificio.
El ancho sigue el eje completo del muro con su offset real. La guía conserva
su identificador, la cara lo/hi respecto a la normal izquierda del eje dirigido
y la planta activa al crearla. Cambiar después la planta activa no cambia la
vista. La cota inferior es el nivel elegido; la superior, el siguiente nivel
real, o la coronación real del muro si no hay uno superior. Se incluyen muros
que atraviesan la planta aunque nazcan más abajo.

El alzado recorta el espacio desde el observador hasta detrás del espesor del
muro. No elige automáticamente un recinto ni garantiza que no aparezca una
pieza de otro recinto si comparte esa franja. Un alcance menor permite aislar
el equipamiento que interesa. Los objetos se recortan por sus caras reales.
La dirección y la previsualización usan las mismas caras del contrato y el
mismo proyector que el dibujo definitivo. El ratón solo desplaza segmentos ya
calculados, sin reconstruir el modelo ni crear entidades temporales.

Actualizar sigue la misma cara y planta con su identidad. Una fuente borrada
o inválida no se sustituye por el muro más próximo. Se rechaza la operación
atómicamente, se avisa y se pide volver a designar. Una guía dañada se muestra
como aviso de lectura; no se interpretan sus campos para rellenar la ficha. La ficha muestra guía,
planta y alcance en lectura. Las notas independientes se conservan; solo se
sustituyen los detalles generados de esa vista. Crear/Actualizar se deshacen
en una operación; Deshacer/Rehacer conserva identificadores y referencias.

## Límites

La perspectiva geométrica de conjunto queda para una entrega separada, como
se comunicó al comenzar esta mejora. Se excluye toda imagen fotorrealista.
No se añaden desarrollos de muros curvos, vistas asociativas ni comprobación
normativa. No se modifican IngeCAD 0.8.0 ni IngeTrazo 0.6.4.2 ni se ensayan
versiones anteriores. Las superficies útiles siguen medidas por las caras
interiores de los muros y particiones; esta entrega no altera esos cálculos.

## Verificación

Las pruebas cubren biblioteca y preferencias sin contaminar documentos,
identidades, recursos compartidos, cancelación, Undo/Redo, seis combinaciones
de cara/referencia en dos orientaciones, alcance físico, recorte vertical,
fuentes inválidas y actualización sin perder notas. La entrega acompaña
batería completa, recorrido nativo con capturas y DXF realmente reabierto,
reaplicación de parches y comprobación del paquete y sus copias compartidas.
