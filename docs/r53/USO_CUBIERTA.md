# Cubierta: edición y representación de R53

Propuesta sobre v1.48.57-dev, pendiente de integración por Claude.

1. Ejecute CUBIERTAARQ sobre el contorno admitido por el motor. La ficha agrupa
   Cubierta, Lados, Contorno y paños y Representación. A la derecha, la planta y
   la sección proceden de los mismos paños que la medición.
2. Escriba la pendiente con unidad: `32%`, `18°` o `0,32 m/m`. Sin sufijo,
   `32` significa 32 %. El selector cambia cómo se muestra el dato, sin cambiarlo.
3. Para variar un borde, active el detalle por lado. Medianera no genera un
   faldón; el resto de bordes debe permitir cerrar la cubierta. Un cierre
   imposible se rechaza conservando la geometría anterior.
4. En Representación elija curvas, equidistancia, flechas, cotas y nombres.
   El cuadro se pide aparte y tiene un punto de inserción local modificable.
   En cubiertas nuevas estas salidas nacen activadas, salvo el cuadro.
5. Si necesita canalones y bajantes, genere la red con PLUVIALCUBIERTA. La
   casilla de la ficha gobierna su dibujo en planta. Las piezas reales alimentan
   secciones y alzados. El cuadro y el CSV incluyen sus posiciones y pendientes.
   Un diámetro no resuelto no puede considerarse un dimensionado válido.
6. CUBEDIT abre la ficha de una cubierta existente al designar su contorno o
   una de sus entidades derivadas. Regenera con un solo Deshacer y conserva
   su identidad. -CUBEDIT ofrece las mismas operaciones por línea.
7. CUBCSV y -CUBCSV solicitan una ruta escrita y exportan las superficies
   proyectadas y reales por faldón, con una fila TOTAL. No abren un selector de
   archivos ni modifican el dibujo.

Los patios y desniveles no admitidos por el modo automático siguen requiriendo
el flujo manual existente o una ampliación posterior del motor. Este parcial no
los convierte en cubiertas automáticas ni sustituye un cálculo normativo.
