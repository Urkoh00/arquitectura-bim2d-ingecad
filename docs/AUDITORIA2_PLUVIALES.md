# Segunda auditoría: reparto de pluviales (propuesta sobre v1.48.62-dev)

El caso pendiente se conserva. `pluviales_hs5.proponer_reparto` devuelve el número
mínimo, DN por bajante y área real por bajante. Comprueba las tablas 4.7 y 4.8:
la capacidad limitante es la menor de sus máximos para la pendiente solicitada.
La intensidad corrige el área una sola vez. No hay diámetros extrapolados.
Por debajo del 0,5 % se rechaza la pendiente con el motivo de la tabla 4.7.
Las tablas y su fuente oficial no se han cambiado.

## Uso

PLUVIALCUBIERTA muestra el reparto y ofrece «Aceptar el reparto de bajantes
propuesto», con **No** inicial. La variante -PLUVIALCUBIERTA muestra la propuesta
actual antes de esa pregunta, sin diálogos. Aceptar la ficha sin aceptar el
reparto conserva la red pendiente y la cubierta. Cancelar no modifica nada.

Tras aceptar se regeneran recogidas, canalones, bajantes, mediciones, cuadro y
contrato mediante la edición de cubierta existente, con un único Deshacer.
El DXF conserva la aceptación de esa propuesta concreta. Cambiar captación,
geometría, intensidad, pendiente, sección o separación máxima exige otra aceptación.
No se cambia un diámetro ni se agregan recogidas en segundo plano.

## Colocación y límites

El mínimo hidráulico se calcula **por área servida**. El trazado mantiene las
recogidas que ya exigen el tramo máximo y la tabla 4.6. Si una excede capacidad,
se subdivide en el mínimo de partes iguales; no es una optimización global que
elimine recogidas existentes. La cifra se presenta por tramo afectado.

Cada subdivisión conserva su área por recorte de las tributarias existentes:
no supone que el área sea proporcional a la longitud del colector. Las fronteras
se calculan por bisección de esa misma medición. Las referencias nuevas incluyen
la referencia del colector, estación original y división; nunca coordenadas
redondeadas. Se conserva el tope de 4096 recogidas por colector: una propuesta
que lo exceda se informa como no aplicable y permanece pendiente.

`cubiertas_reparto.py` es compartido con la extensión por el empaquetador; no
importa IngeCAD. La huella SHA-256 identifica la decisión completa, no una entidad
ni una coincidencia de puntos. El perfil cambia la oferta, no los datos físicos.
No se certifica aquí el proyecto completo de evacuación.
