# v1.49.38-dev: ventanas de tejado, buhardillas, sección quebrada y cotas de alturas

17-12-2026. Base: v1.49.37-dev. Encargo del propietario, a partir del estudio de facilidad de uso.

## Qué se ha hecho

| Función | Dónde | Antes |
| --- | --- | --- |
| Ventana de tejado | `VENTANATEJADO` | No existía |
| Buhardilla a dos aguas, a un agua o plana | `BUHARDILLA` | No existía |
| Sección quebrada | `SECCIONARQ`, opción `Q` | Solo una línea recta |
| Cotas de alturas | `COTASVISTA`, u opción `O` al crear la vista | Se acotaba a mano |

## Cómo se resuelve la buhardilla

Sus paredes nacen en la cara superior del faldón y mueren en la inferior de su cubierta. Su cubierta se prolonga hasta
encontrar el faldón. El hueco es el interior de la buhardilla hasta esa línea, y se corta en vertical. Son celdas con suelo y
techo planos, como la cubierta, así que no hay huecos ni solapes entre piezas.

## Datos térmicos

La U de la ventana y la de las paredes y la cubierta de la buhardilla se escriben en su ficha. La K del edificio las cuenta
con su superficie real. Sin esos datos, la comprobación queda pendiente; no se supone ninguno. La ganancia solar de los
huecos de la cubierta no se calcula.

## Error corregido

IngeCAD deshace una simetría sin devolver el marco que el plugin guarda en la entidad. La siguiente orden sobre una cubierta
partía de ese marco y fallaba con «Contorno CAD de cubierta alterado». Ahora se usa la transformación de la propia orden,
como ya hacían los muros.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6185 correctas, 0 fallos, 6 omitidas.
- Sólidos cerrados y volumen exacto del hueco en tres giros, con tres formas de buhardilla, en el origen y en coordenadas UTM.
- IFC sin errores de esquema ni de reglas. Cada sólido, con sus huecos restados, mide lo mismo en IfcOpenShell.
- Un dibujo hecho con la v1.49.37, con cubierta y vistas, da el mismo modelo y sus vistas siguen al día.
- Llega a IngeTrazo con sus huecos y rellenos. Ese IngeTrazo no escribe los huecos en su IFC; el IFC directo del plugin, sí.
- El área cortada de una sección quebrada es la suma de las secciones rectas de sus tramos.
- Recorrido en la ventana real de IngeCAD 0.8.0 (Linux): fichas, colocar, mover, borrar, doble clic, alzados, sección, guardar y abrir.

## Qué falta

- Probar las órdenes a mano en Windows.
- Buhardillas que continúan la fachada o que ocupan dos faldones; tapajuntas y remates.
- Brochales de los huecos.
- Ganancia solar de los huecos de la cubierta, y su lugar en `MEMORIACARP`, en la habitabilidad y en el DB-SUA 2.
