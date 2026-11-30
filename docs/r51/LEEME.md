# R51 — siete detalles 3D ligeros

Entrega para Claude sobre Arquitectura v1.48.51-dev. Abrir primero el informe
y el atlas de antes/después. El manual explica las vistas y sus límites.

La biblioteca mantiene 91 tipos: se detallan siete de sus 77 piezas físicas.
Las otras 70 piezas y las 14 ayudas 2D permanecen idénticas. No cambian anclajes,
nombres, clases declaradas ni contrato. No se añaden piezas ni dependencias.

El electrodoméstico se conserva genérico, con una puerta y un tirador discretos.
Los datos de catálogo y de planta conservan sus significados. El aspa roja sigue
en la miniatura, en una esquina del suelo; no se dibuja en el plano.

Véanse PRUEBAS_R51.md y las evidencias finales. La incidencia previa de
SIMETRÍA → Deshacer → exportar está expresamente documentada con un caso
mínimo, fuera de las correcciones de R51. IFC sigue siendo experimental.

Código propio GPL-3.0-or-later. Sin planos privados, modelos ajenos o bibliotecas
SketchUp. No se toca ningún anfitrión ni se publica un PR o una incidencia.
