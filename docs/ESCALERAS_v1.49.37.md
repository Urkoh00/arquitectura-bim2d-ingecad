# v1.49.37-dev: escaleras por su recorrido, compensadas, con pasamanos y hueco del forjado

17-12-2026. Base: v1.49.36-dev. Encargo del propietario, a partir del estudio de facilidad de uso.

## Qué se ha hecho

| Función | Dónde | Antes |
| --- | --- | --- |
| Escalera por su recorrido | `ESCALERAARQ`, forma «Por su recorrido» | Solo recta, en L y en U |
| Peldaños compensados | L, U y por recorrido | Solo mesetas |
| Pasamanos y barandillas | Ficha de la escalera, cada lado por separado | Un recordatorio |
| Hueco del forjado | Se abre, sigue a la escalera y se cierra | Se dibujaba a mano |

## Cómo se compensa

Los peldaños se reparten iguales sobre la línea de huella. El giro de cada esquina se reparte de forma uniforme entre el
arco de esa línea y los peldaños que se elijan antes y después. El resultado sirve para cualquier ángulo hasta 135°, para
giros seguidos en el mismo sentido y para recorridos en Z. Si el lado estrecho de un peldaño baja de 1 cm, no se dibuja.

## Norma aplicada

DB-SUA con comentarios, de los ficheros aportados por el propietario: SUA 1, 4.1 punto 2 (uso restringido), 4.2.1 punto 3
(tramos curvos), 4.2.2 puntos 2 y 5 (usos excluidos y anchura útil), 4.2.4 (pasamanos); y SUA 2, 1.1 (altura libre de 2,20 m).

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6106 correctas, 0 fallos, 6 omitidas.
- 480 escaleras de 10 formas y 3 anchuras, en coordenadas UTM y reflejadas: sólidos cerrados y volumen exacto.
- Los peldaños llenan la planta de la escalera sin huecos ni solapes.
- IFC sin errores de esquema ni de reglas; llega a IngeTrazo con sus pasamanos y sale en su IFC.
- Un dibujo hecho con la v1.49.36 da las mismas escaleras: mismos identificadores, medidas y sólidos.
- Recorrido en la ventana real de IngeCAD 0.8.0 (Linux): ficha, puntos, ajuste, Deshacer, mover, sección, guardar y abrir.

## Qué falta

- Probar la orden a mano en Windows.
- Tramos en arco, escalera de caracol, bocel, zancas y tabicas abiertas.
- Cambiar los puntos del recorrido con agarres.
- Barandilla en el borde del hueco, en la planta de arriba.
