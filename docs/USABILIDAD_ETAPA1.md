# Usabilidad: etapa 1 — agarres de muros y paleta contextual

Base: v1.48.78-dev (`401a224`). Autorización del propietario: 5-12-2026.

Esta etapa ofrece edición directa de muros rectos y una sección Arquitectura
en la paleta nativa de propiedades. Sigue pendiente completar las etapas 2,
3 y 4. La perspectiva geométrica está autorizada; la imagen fotorrealista
queda excluida de todas las etapas.

## Muros

Al seleccionar el contorno del muro aparecen tres agarres sobre su referencia:
inicio, fin y centro. El centro traslada el muro; cada extremo deja fijo el
opuesto. Se admiten las referencias y la entrada de puntos del anfitrión.
Durante el gesto se anticipa en amarillo el segmento de referencia; al confirmar
se reconstruyen las caras y símbolos del muro. Esc cancela la previsualización.
En un dibujo cuyos contornos se generaron antes de instalar esta versión,
ejecute `UNIONESARQ` para regenerar los portadores de los agarres.

El propietario del muro conserva su identidad, tipo, espesor, altura y planta.
Las carpinterías conservan la distancia al extremo fijo. Al trasladar el muro
lo acompañan sus carpinterías. Los muros rectos de la misma planta que comparten
un extremo conservan la esquina, prolongándose o acortándose. Los recintos se
recalculan por las caras interiores, también al Deshacer y Rehacer.

Si una puerta deja de caber o una esquina está bloqueada, el gesto se rechaza
con un mensaje. No se crean longitudes nulas ni se eliminan carpinterías.
El rechazo del agarre consume el gesto nativo sin cambiar el modelo; el
anfitrión puede conservar un paso vacío de historial para ese gesto rechazado.

Los encuentros en T requieren reglas adicionales y se completan en la etapa 2.
Una esquina vinculada a un muro curvo se rechaza en esta etapa; no se rompe
silenciosamente. Los muros curvos conservan sus órdenes de edición existentes.

## Paleta

La sección Arquitectura muestra las propiedades del propietario aunque se haya
seleccionado una línea de su contorno. Seleccionar varias caras del mismo muro
no multiplica las ediciones. Una selección homogénea puede editar sus propiedades
comunes en una transacción. Si un elemento no admite el cambio, se rechaza la
operación completa antes de modificar el resto.

Muros: nombre, planta y tipo; longitud, coordenadas del centro, espesor, altura
y referencia. La planta y el tipo se muestran en lectura; se conservan las
fichas completas para sus operaciones específicas. El espesor de un tipo con
capas y una altura derivada de un límite superior también están en lectura.

Puertas y ventanas: nombre, planta y tipo; ancho de referencia, posición sobre
el muro, altura, antepecho, bisagra y lado de apertura. El ancho de referencia
es la medida que utiliza la ficha con su convención de carpintería; no debe
confundirse con el ancho libre de hoja. Las manillas, cercos y tapajuntas se
conservan. Los armarios mantienen su ficha específica.

El doble clic conserva su comportamiento anterior en esta entrega. Su revisión
y la continuidad de colocación se abordarán con la segunda etapa, evitando
cambiar dos interacciones a la vez sin documentarlo.

## Comprobaciones

Las pruebas nuevas verifican los tres agarres, referencias de dibujo, vanos,
identidades, edición por paleta, selección múltiple, cancelación, capas bloqueadas,
separación de plantas, conservación de esquinas, áreas interiores analíticas y
Deshacer/Rehacer. La prueba de visibilidad DXF reproduce un fallo previo:
Deshacer añadía el atributo `invisible=0` cuando originalmente no existía.

`tests/ventana_usabilidad1.py` recorre selección por clic real, tres agarres,
previsualización, Esc, traslado con puerta, Deshacer/Rehacer, paleta y reapertura
DXF en la ventana nativa. Guarda capturas y resultados, sin planos privados.

No se ha incorporado código, símbolos ni recursos de OpenCalque. El estudio
de su interacción sirvió como referencia de la propuesta.
