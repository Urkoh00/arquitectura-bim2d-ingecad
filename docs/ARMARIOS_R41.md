# R41 — Frente en partición con maletero

Propuesta sobre las fuentes adjuntas de **v1.48.37-dev**, para revisión e
integración de Claude. No cambia la versión del plugin ni los anfitriones.

## Uso

1. Dibuje las particiones reales que delimitan el armario.
2. Ejecute `ARMARIOBIM`. El modo inicial es **Frente en partición**
   (`cabinet_mode='tabique'`). Elija tamaño objetivo, apertura, número par
   opcional, altura y maletero. Designe una cara del frontal.
3. Por defecto se llena el tramo libre entre sus mochetas. El reparto
   reutiliza `hojas_en_tabique` y `frente_en_tramo`, sin cambiar sus cálculos:
   2,40 / 0,40 produce seis hojas; 2,00 / 0,40 con par produce cuatro
   hojas de 0,50. Si no cabe una hoja, o dos con par, no se crea nada.

**Longitud máxima** es el tope autorizado por el propietario: se toma
`min(ancho_libre, Lmax)`. Si actúa, se ancla al extremo más próximo al clic.
Las mochetas originales no se mueven; el resto sigue siendo partición real.
La medida máxima se guarda separada del ancho resultante, para que una
regeneración no sustituya la intención por una medida derivada.

Los tamaños 0,30 a 0,80 se ofrecen en la ficha; el control admite otro valor
escrito. Las opciones de inserción se conservan durante la sesión del dibujo.
`-ARMARIOBIM` pregunta los mismos campos por texto y no abre cuadros.

Los modos **Adosado** y **Nicho** siguen disponibles. Un registro anterior sin
modo se interpreta como nicho; abrir su ficha no lo convierte al modo nuevo.
No se implementa ninguna migración.

## Maletero, memoria y edición

El maletero añade una fila superior alineada con las hojas inferiores y un
travesaño en la división, inicialmente a 2,10 m. Su coronación se obtiene de
la coronación del muro y los límites horizontales existentes, tomando el más
bajo: intradós de forjado que cubre el cuerpo o falso techo declarado en el
recinto de acceso. La división debe dejar espacio válido
arriba y abajo; una edición inválida se rechaza con restauración del modelo.
La altura de puertas sin maletero se conserva por separado, para recuperarla
al desactivar el maletero.

La vista previa reutiliza el generador de piezas. Antes de designar un muro
usa la altura prevista en los parámetros y un ancho de ejemplo; al insertar
consulta el tramo y los límites reales. La ficha del frente ya colocado muestra
su ancho resuelto y su número real de hojas, también comprobados en ventana.
No se inventa una geometría independiente de falso techo. Si no hay otro límite
definido, se usa la coronación resuelta del muro. Cambiar un forjado actualiza
también el maletero en la misma regeneración.

La planta no añade proyecciones del maletero. No se propone una línea discontinua:
mantiene la planta anterior y evita confundirla con un límite de recinto.
En alzado y memoria se dibujan las piezas de ambas filas. El maletero y su
división separan tipos, incluso con idénticas dimensiones exteriores.

Para modificar varios frentes, seleccione sus objetos y use **Modificar selección**
en `ARMARIOBIM` o la acción correspondiente de `-ARMARIOBIM`. Esta acción colectiva
cambia apertura, maletero y división; conserva posición, modo y demás propiedades.
Las demás propiedades se editan individualmente desde su ficha.

`MEMORIACARP` → **Armarios** abre la tabla editable de apertura, maletero y división.
Tabla y selección pasan por `cabinets.aplicar_tabla` y la edición común de
propiedades. Un solo Deshacer restaura todos los objetos modificados.
Después se usa **Actualizar** en la memoria dibujada. La representación pasa a
versión 4; el aviso de obsolescencia existente detecta los planos anteriores.

## Modelo y recintos

El frontal es un hueco **pasante**: su profundidad de corte es el espesor del
muro, con independencia del fondo del cuerpo. No se simula mediante un nicho.
`openings.free_span` obtiene el tramo desde los encuentros reales. Al alargar
o mover el muro, la regeneración recalcula ancho y número de hojas dentro de
la misma transacción, conservando la identidad del frente.

`cabinets.red_recintos` abre exclusivamente estos pasos en una copia de la red
de detección de recintos. La red que genera los sólidos conserva las particiones
reales. Así el dormitorio y el fondo del armario pertenecen a un mismo recinto,
sin cambiar el comportamiento de las puertas ordinarias.

El cuerpo participa en **Armarios en superficie útil**: con *Computan* no se
descuenta; con *Descuentan* se resta su huella, recortada por el recinto.
No se suman dos veces las zonas de varios cuerpos que se solapan.

Las hojas y el maletero son piezas cerradas de un único frente `IfcDoor`.
Se mantiene el cuerpo `ARMARIO_FIJO` separado y su volumen, como pide el encargo.
La intervención en `exchange.py` se limita a construir ese modelo de armario
y sus parámetros. No cambia formatos, exportadores, perfiles ni extensiones.

**Propuesta para revisión:** en modo frente en partición, el cuerpo independiente
puede sobrar, porque laterales, trasera y techo ya los forman elementos reales.
Mantenerlo puede duplicar material y cantidades; además su fondo es un dato de
armario, no una medición automática del recinto. Se propone omitir ese cuerpo
en ese modo cuando se acuerde el criterio BIM. Aquí se conserva, sin anticipar
esa decisión ni cambiar los modos anteriores.

## Comprobación y límites

`tests/test_r41_armarios.py` cubre llenado y par, falta de espacio, topes a ambos
extremos, conservación de opciones, fila superior, volumen por piezas, definición
de tipos, tabla y selección, rechazo transaccional, tabique de ayuda, recintos
con ambos criterios, persistencia DXF y ficha con vista previa.
Se incluyen además los casos de forjado y falso techo. El control sin los
cambios de R41 se adjunta en la entrega.

Resultados sobre la base indicada y las versiones objetivo:

- Pruebas específicas: **21 correctas, 0 omitidas, 0 fallos**.
- Batería completa: **2423 correctas, 3 omitidas, 0 fallos**.
- Control sobre la base sin R41: **21 fallos esperados**, sin errores de entorno.

Las tres omisiones existentes necesitan catálogos externos o un dibujo de prueba
aportado por variable de entorno; no se han usado datos privados para activarlas.
Se actualizan las expectativas históricas de modo inicial y versión de memoria,
y se designan tramos libres en los recorridos antiguos que antes insertaban
armarios adosados delante de una puerta. No se elimina ninguna comprobación de
integridad. La ficha también conserva su uso sin documento para consulta.

Los recorridos `ventana_armarios_r41.py` y `ventana_armarios_3d_r41.py` usan ventanas
reales en Linux/XCB y modelos sintéticos. Incluyen capturas con y sin maletero
de planta, alzado, 3D y ficha. Se dibujan cuatro particiones mediante cinco
coordenadas escritas; colocar el frente requiere un clic en su cara y una
aceptación de ficha. La configuración del muro se automatiza y queda registrada;
no se presenta como un recorrido enteramente manual.

La validación 3D usa la extensión existente sin modificarla. El contrato conserva
una entidad de frente y su volumen coincide con la suma de las piezas. Deshacer
y Rehacer conservan su identidad. Esto no certifica el exportador IFC ni una
instalación en Windows. Los resultados completos se adjuntan en la entrega.

No se han usado bibliotecas de SketchUp, código Lisp ni planos privados.
