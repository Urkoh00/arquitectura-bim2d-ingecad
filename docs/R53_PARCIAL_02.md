# R53 parcial 02 — niveles, alturas y cubiertas

Propuesta para revisión de Claude, 2-12-2026. Base recibida: v1.48.59-dev.
No se cambia el número de versión: lo asigna Claude al integrar.

## Base y aplicación

El ZIP 1.48.59 conserva las mejoras de Claude (abreviaturas, LEYENDAARQ,
superficies por planta y ARQVALIDAR con localización), pero no contiene el parcial
01 aceptado. La entrega separa sus 16 parches adaptados, como requisito previo,
de los parches nuevos del 02. No aplicar el requisito previo sobre una base que
ya integre el parcial 01. Los hashes de Git de esta entrega son locales, creados
sobre las fuentes ZIP; no se presentan como commits del repositorio privado.

## Alturas de muros y pilares (B.7)

En la ficha y su variante de línea se elige Altura fija o Hasta un nivel. Este
último modo permite Cota nominal de planta o Cara inferior del forjado. La segunda
opción exige elegir un forjado real del nivel superior y guarda su UUID.
Se conservan los desfases de base y de coronación:

- Cota nominal: altura = cota superior + desfase superior − cota base − desfase base.
- Cara inferior: altura = base real del forjado + desfase superior − cota base − desfase base.

La ficha muestra la altura resultante. No se reasigna una referencia inválida al
primer forjado. Borrar un forjado utilizado o producir altura no positiva rechaza
la operación y conserva el modelo. Altura fija sigue siendo el modo por defecto.
Engrosar un forjado manteniendo su cara superior acorta los elementos vinculados
a su cara inferior; los vinculados a la cota nominal conservan su altura.
Planta, caras 3D, cantidades y contrato usan el mismo dato resuelto. Las pruebas
incluyen el volumen de recinto afectado y Deshacer/Rehacer con UUID conservados.

Se reutilizan las fichas MURO/PILAR y sus variantes de línea existentes. No se
añaden alias ni combinaciones de teclas. La edición de forjado por línea conserva
su recorrido existente en -PROPIEDADESARQ; el gráfico es propio de NIVELES.

## Figura acotada en NIVELES (B.6)

Seleccionar una fila de la tabla y un forjado real permite ver cota nominal,
caras superior e inferior, espesor y altura libre. Si hay varios forjados debe
elegirse el que se quiere estudiar. La altura libre solo se muestra si también
hay un único forjado real en la planta inferior inmediata; de lo contrario queda
Sin definir. No se infiere que una cota nominal sea una cara de forjado.

El espesor se puede proponer en la misma ficha. La figura se actualiza sin tocar
el dibujo; Cancelar lo conserva. Aceptar aplica espesor, cotas y elementos
vinculados en un solo Deshacer. El espesor conserva la cara superior del forjado.

## Patios y arranques automáticos (B.5 / incidencia 002)

CUBIERTAARQ admite designar conjuntamente la polilínea exterior y las de patios.
Deben ser contornos cerrados sin arcos, con un único exterior y patios interiores
válidos. Solo se consumen al aceptar; Deshacer repone todos los contornos.

El motor existente se amplía con fusión y extinción simultánea de frentes. El
patio cuadrado B0 conserva 84 m² de planta y 31,5 m³ de integral de altura. Se
comprueba también un patio rectangular y rotaciones de 30° y 90°, sin solapes,
sin rellenar el patio y sin depender de los ejes globales.

Los arranques distintos se resuelven para contorno convexo sin patios si sus
planos dan una cubierta continua compatible con todos los aleros. B0-06 produce
cumbrera x=4, z=2 e integral 56 m³, también girado 30°. Los nodos iniciales se
obtienen de las rectas de cada lado a su cota; los paños se recortan al dominio
real y se vuelven a validar. No se introducen faldones ficticios ni saltos
verticales. Un alero demasiado alto, aleros contiguos incompatibles, desniveles
con patio o con contorno cóncavo se rechazan con motivo antes de dibujar.

No se afirma resolver cualquier combinación de patios, pendientes y cotas. Toda
salida tiene que superar las comprobaciones de cobertura, solapes y cotas. La
prueba B0 original conserva sus referencias físicas; se retira de su comprobador
la antigua prohibición de arranques distintos en automático, ahora demostrados.

## Confirmaciones y siguiente parcial

El menú Legado y el aviso de límite virtual no editable en IngeTrazo permanecen
cubiertos por el parcial 01. Se conservan las mejoras de Claude en la base 59.
Quedan para el parcial 03: recortar los ejes de rejilla antes de los círculos,
conversión mm→m confirmada de todo el modelo al exportar y estado hidráulico
pendiente cuando se supera la tabla. No se modifican parcialmente esas rutas ni
se dan por cerradas las incidencias 005 y de capacidad hidráulica.

No se modifica IngeCAD ni IngeTrazo, no se incorporan dependencias nuevas al núcleo
y no se utilizan dibujos privados. El frente conserva sus créditos y licencia;
la propuesta de mejoras para sus autores se entrega sin enviarla.
