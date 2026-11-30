# Uso de las piezas detalladas de R51

Propuesta sobre Arquitectura v1.48.51-dev. Las órdenes y los tipos existentes
conservan sus nombres. No se añade una orden ni una pieza al catálogo.

En **BLOQUE**, elegir el tipo, sus medidas y la planta como habitualmente.
Las miniaturas muestran ahora el volumen detallado y conservan el aspa roja
en la esquina posterior izquierda al suelo. El aspa pertenece a la ficha:
no es una entidad que se inserte en el plano.

Las siete piezas revisadas son: Plato de ducha, Panel de ducha, Mampara,
Unidad interior de climatización, Cuadro eléctrico, Caja de contadores y
Electrodoméstico genérico. El tirador y la puerta de este último son neutros.

El selector de vista permite comprobar **Planta**, **Alzado**, **Lateral**,
**Sección** y **Axonométrica**. En el plato, la sección muestra la caída del
fondo hacia el sumidero; en mampara se ve el espesor de vidrio y marco. Un corte
que no atraviesa un tirador no debe mostrar ese tirador en la sección.

Las dimensiones siguen siendo ancho, fondo y alto de la huella. No se aumentan
para añadir un mando o un tirador: los detalles se contienen en esa envolvente.
Los equipos conservan `base=0` por defecto; si deben ir elevados, usar el
montaje sobre la planta existente, sin cambiar el punto de inserción.

La planta, los alzados y las secciones derivados y el contrato BIM se obtienen
de la misma definición paramétrica. Las piezas siguen siendo esquemas de
arquitectura; no son modelos de fabricación ni contienen un dimensionado de
instalaciones. La exportación IFC mantiene las reservas de la base.

R51 no modifica datos ni ofrece funciones adicionales según el perfil.
La nueva apariencia también está disponible en Planos 2D. No se requiere
ninguna biblioteca o material descargado para estos diseños.

Los dibujos de versiones previas no se migran automáticamente. Al revisar
un dibujo anterior, comprobar sus bloques con la regeneración existente antes
de dar por actualizadas sus representaciones; no se renumeran identidades ni
se fuerza una conversión de archivos fuera del alcance de esta entrega.

**Reserva de edición previa:** tras deshacer una simetría, comprobar la
exportación antes de usarla: puede conservar el marco reflejado aunque el
INSERT vuelva a su sitio. Se entrega el caso mínimo para su corrección general
por Claude; R51 no cambia esa parte del plugin.
