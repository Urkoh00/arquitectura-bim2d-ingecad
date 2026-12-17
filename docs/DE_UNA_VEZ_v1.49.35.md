# v1.49.35-dev: hacer de una vez lo que se hacía pieza a pieza

17-12-2026. Base: v1.49.34-dev. Encargo del propietario: las cinco funciones de la tabla del estudio de facilidad de uso
(copiar plantas, acotar el exterior, rotular carpinterías, cuatro alzados y cuatro muros por dos esquinas).

## Qué se ha hecho

| Función | Orden | Antes |
| --- | --- | --- |
| Copiar una planta a otras | `COPIARPLANTA`, `CN` | No había |
| Acotar todo el exterior | `COTAEXTERIOR`, `CX` | Dos clics por fachada, solo rectas |
| Rotular carpinterías, muros y pilares | `ETIQUETAARQ`, `ET` | Solo la marca, y solo con el plano de carpintería |
| Cuatro alzados | `ALZADOARQ` > `U` | Cuatro veces cuatro puntos |
| Cuatro muros | `MURO` > `U` | Cinco puntos |

El comportamiento se ha estudiado en otros programas. El código es propio y se apoya en lo que ya había: las cotas ligadas,
las vistas derivadas, las marcas de carpintería y las capas por nivel.

## Defectos encontrados y corregidos

- `COTAMUROS` leía los muros de todas las plantas, que están superpuestas en el dibujo. En un edificio de dos plantas
  distintas, la cadena mezclaba las dos.
- Un muro que atraviesa dos plantas mostraba en cada plano los huecos de las dos.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5991 correctas, 0 fallos, 6 omitidas.
- Recorrido en la ventana real de IngeCAD 0.8.0, escribiendo las órdenes: cuatro muros, cotas, etiquetas, copia a dos
  plantas con su ficha y cuatro alzados.
- El IFC de un edificio copiado a tres plantas es válido, sin errores de esquema ni de reglas.
- Edificio girado y en coordenadas UTM.
- El propietario ha abierto en un visor de internet el IFC de ejemplo de la v1.49.34: capas, huecos y tabique correctos.
- Copia de armarios, muros curvos, barandillas, fases, huecos de forjado, escaleras, mobiliario y particiones virtuales.

## Qué falta

- Probar las órdenes a mano en Windows.
- Cotas interiores por recintos y cotas de alturas en alzados y secciones (v1.49.38).
- Cotas de muros curvos.
- Copiar las cotas y las etiquetas junto con la planta.
