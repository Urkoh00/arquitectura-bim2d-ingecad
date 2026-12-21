# v1.49.43-dev: cota a vecinos con candado, menú contextual, ficha única, caracol y zona por municipio

18-12-2026. Base: v1.49.42-dev. Encargo del propietario: «cota a vecinos con candado, menú contextual, ficha única y puntos nuevos en la escalera y escalera de caracol», con el documento reconocido de zonas climáticas de Extremadura adjunto.

## Qué se ha hecho

| Función | Dónde | Antes |
| --- | --- | --- |
| Cota a los muros vecinos | Cotas de la selección de un muro; `COTAVECINO` | Solo longitud y espesor |
| Candado de la cota | Botón junto a la cota; `COTAVECINO` > `C` | No existía |
| Menú del botón derecho | Menú de IngeCAD, sección «Arquitectura» | Solo las órdenes de IngeCAD |
| Ficha única | `FICHAARQ`, `-FICHAARQ` | Una ficha por elemento; la paleta, solo para una clase |
| Escalera de caracol | `ESCALERAARQ` > De caracol | No existía |
| Puntos nuevos en el recorrido | Agarres de punto nuevo; `PUNTOESCALERA` | Había que dibujarla de nuevo |
| Zona climática por municipio | `PROYECTOARQ` en Badajoz y Cáceres | Tabla del Anejo B por la altitud |

## Fuentes

- **CTE-DR-052/16**, «Zonificación climática de Extremadura por municipios para su uso en el Código Técnico de la Edificación», documento reconocido por la Dirección General de Agenda Urbana y Arquitectura (resolución de 28-07-2021). Aportado por el propietario. Se han extraído sus 387 municipios (165 de Badajoz y 222 de Cáceres) con `scripts/generar_zonas_extremadura.py`; el módulo guarda la huella SHA-256 del PDF. El PDF no se incluye.
- DB-HE, apartado 4: los documentos reconocidos de las comunidades pueden fijar la zona por municipio.
- DB-SUA 1, 4.1 y 4.2.1 punto 3: tramos curvos (huella a 50 cm del borde interior y en el borde exterior).
- IFC4: `IfcStairTypeEnum.SPIRAL_STAIR`.
- Estudio de facilidad de uso (17-12-2026): cota a vecinos con candado (CreaBIM, OpenCalque); menú contextual y ficha unificada (hoja de ruta B2).

## Decisiones

- **Candado.** Lo guarda el muro que sigue. Tras cualquier edición, en la misma regeneración, el muro se traslada lo que haga falta para recuperar la distancia, estirando sus encuentros. Si se mueven los dos, no cambia nada. Una medida bloqueada no se edita: hay que quitar el candado.
- **Menú.** IngeCAD 0.8.0 no tiene un gancho para el menú del botón derecho. El plugin lo completa sin sustituir nada suyo; queda anotada una propuesta para IngeCAD (C-19), sin enviar.
- **Ficha de varios.** Solo se aplica lo que cambia en la ficha. Nunca se copia lo que sitúa o identifica a cada elemento.
- **Caracol.** Se calcula con un objeto que se comporta como el recorrido de siempre, así que reutiliza sus peldaños, sólidos, comprobaciones, pasamanos y hueco. Menos de una vuelta.
- **Zona por municipio.** Prevalece sobre la tabla; sin municipio, la tabla con la altitud.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 6332 correctas, 0 fallos, 6 omitidas. Las 189 pruebas que usan IngeTrazo pasan también con IngeTrazo 0.6.6 (1 omitida).
- Cota a vecinos en el origen y en UTM girado 27°: traslado exacto, esquinas y T estirados, un Deshacer. Candado: el muro sigue al vecino movido con su cota y con la paleta.
- Ficha de varios: cambia solo lo cambiado en tres muros y en dos ventanas.
- Caracol: sectores iguales, contrahuellas radiales, sólido cerrado y planta igual al sector de corona, en el origen y en UTM, a izquierdas y a derechas; IFC con `SPIRAL_STAIR` y geometría válida.
- Puntos nuevos: en un lado, antes del arranque y después de la llegada; quitar hasta dejar dos.
- Los 387 municipios, nombres con artículo («Albuera, La»), con y sin tildes.
- Recorrido en la ventana real de IngeCAD 0.8.0: PROYECTOARQ con Fregenal de la Sierra, cota a vecino escrita y candado, menú del botón derecho, FICHAARQ con una mezcla, caracol con su ficha, PUNTOESCALERA con Deshacer y Rehacer.

## Qué falta

- Probarlo a mano en Windows.
- Caracol de más de una vuelta y núcleo como pilar.
- Zona por municipio de otras comunidades con documento reconocido.
