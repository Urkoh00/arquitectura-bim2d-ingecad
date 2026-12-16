# v1.49.28-dev: resistencia al fuego, ascensores y U de cada forjado

16-12-2026. Base: v1.49.27-dev. Encargo del propietario: resolver dos limitaciones conocidas.

| Limitación de la 1.49.27 | Solución |
| --- | --- |
| La resistencia al fuego no estaba en el modelo: todo salía «REVISAR» | Clase declarada por elemento o por tipología (FUEGOARQ, TIPOLOGIAS) y comparada con lo exigido |
| Los ascensores no estaban en el modelo | ASCENSORARQ: elemento BIM con paradas, comprobado con el DB-SUA 9 y el DB-SI 1 |
| Una sola U para todos los forjados entre viviendas | La de cada forjado, por las capas de su tipología |

## Fuentes

- DB-SI 1: tablas 1.1, 1.2, 2.1 y 2.2, y apartado 1.4 (ascensores). DB-SI 2, apartado 1 (medianeras). DB-SI 6: tablas 3.1 y 3.2. Consultado el texto de 2025.
- DB-SUA 9, apartado 1.1.2, y Anejo A (ascensor accesible).
- DB-HE 1, tabla 3.2, y DA DB-HE/1 (resistencias superficiales).

## Decisiones

- **La clase se declara y no se calcula.** Los anejos del DB-SI dan valores por espesor y revestimiento que el modelo no conoce con seguridad; proponerlos como si fueran ciertos sería peor que pedirlos.
- **Lo no declarado queda «PENDIENTE»**, no «REVISAR»: falta un dato y se dice cuál.
- **Entre una vivienda y las zonas comunes no se exige EI.** La tabla 1.1 solo lo pide entre viviendas. La 1.49.27 lo pedía de más.
- **Flujo ascendente en los forjados.** Es el que da más U de los dos posibles.
- **Sin ascensor cuando hace falta: «INCUMPLE».** La norma admite también una rampa accesible; el panel lo recuerda.
- **Un ascensor, un elemento.** No hay uno por planta: así no pueden discrepar entre sí.

## Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5433 correctas, 6 omitidas, 0 fallos.
  En la pasada completa falló una prueba que respondía a las preguntas de `-TIPOLOGIAS`, porque
  ahora hay una más; se adaptó y se repitió solo su fichero.
- Contactos, forjados, ascensor y contrato: cada caso, junto al origen y girado 27,3° en coordenadas UTM, con el mismo resultado.
- Recorrido completo desde el ZIP: edificio de cuatro plantas y garaje, con ascensor y clases de
  fuego. Importado y reimportado en IngeTrazo 0.6.5.1, con 0 errores de esquema y de reglas en el
  IFC, el ascensor en él y `FireRating` en muros y forjados.

## Qué no se ha comprobado

- Las órdenes nuevas, a mano en Windows.
- Los resultados, frente a un programa reconocido de comprobación de incendios.
- El IFC de IngeTrazo 0.6.5.1 escribe el ascensor sin el tipo ELEVATOR ni sus propiedades: sus reglas de entrega no incluyen esa clase. No se ha comunicado a su programador.
