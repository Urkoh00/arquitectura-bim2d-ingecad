# Evaluación de un motor de esqueleto externo — v1.49.66-dev

## Recomendación

**No adoptar como sustituto del motor actual.** Conservarlo como contraste independiente para casos de pendiente uniforme. El motor actual resuelve los casos ensayados y ya permite velocidades por lado y arranques diferenciados. La API externa evaluada solo recibe exterior y patios. No se integra código ni se añade ninguna dependencia al plugin.

## Procedencia y método

Se estudia la distribución upstream `py_straight_skeleton` 0.1.0, copyright 2024 ICON, licencia BSD-3-Clause. No se ha recibido ni verificado una copia modificada de esa biblioteca dentro del plugin de referencia; las conclusiones de ejecución se limitan a esta distribución upstream.

- Paquete: `py_straight_skeleton-0.1.0-py3-none-any.whl`.
- SHA-256: `f9602b88d09147bf69551ec81e209281eca3e295a40b7d6e26ee0921b8c8d317`.
- Fuente reproducible: https://pypi.org/project/py-straight-skeleton/0.1.0/ .
- Cinco repeticiones por motor y caso; mediana sin contar importaciones. Cada caso/motor vive en un subproceso con límite de 15 segundos.
- Coincidencia de aristas: distancia de Hausdorff de sus uniones en XY, sin cuantizar coordenadas. Se conserva también la diferencia de longitud.
- Planos: residuo máximo de z frente al plano impuesto por cada lado y su pendiente. Para pendiente uniforme, el tiempo de propagación equivale a cota con velocidad uno.
- Superficie: suma de proyecciones de los paños. Los ocho contornos, resultados y trazas se entregan en JSON.
- Tiempos locales orientativos, con otra batería ejecutándose: no son una garantía de prestaciones ni un estudio estadístico amplio.

| Caso | Motor actual, ms | Externo, ms o resultado | Hausdorff XY, m | Residuo planos actual/externo, m |
| --- | ---: | --- | ---: | --- |
| rectangulo | 0.1523 | 0.2297 | 0 | 0 / 0 |
| L | 0.2231 | 0.4848 | 0 | 0 / 0 |
| U | 0.3809 | 0.8766 | 0 | 0 / 0 |
| T | 0.3024 | 0.8887 | 0 | 0 / 0 |
| patio | 0.6015 | 0.9806 | 0 | 0 / 0 |
| casi_colineal | 0.2055 | 0.4159 | 2.22e-13 | 0 / 5e-07 |
| franja_estrecha | 0.1682 | error | No comparable | 1.89e-16 / — |
| pendientes_distintas | 0.1877 | no_admite_pesos | No comparable | 3.33e-16 / — |

## Interpretación

- L, U, T y patio coinciden en aristas, superficie y planos en estos casos. No se concluye por ello que todos los contornos con patio estén resueltos.
- En el contorno casi colineal, las aristas XY coinciden dentro de 2,3e-13 m, pero la biblioteca externa deja un residuo máximo de plano de aproximadamente 5e-7 m; el actual da cero en esta muestra. No se modifican las tolerancias del modelo para ocultarlo.
- La franja válida de 10 m por 1e-5 m produce un `ValueError` de tiempo cero en la biblioteca externa; el motor actual termina y conserva su área. Es un caso extremo sintético, no un fallo observado en un plano ordinario.
- Las pendientes distintas no se comparan como si fueran iguales: la API externa no admite pesos. Reinterpretar después los tiempos de un esqueleto no ponderado no desplaza correctamente las limas ni las cumbreras.
- En esta muestra el actual es más rápido. No se ha medido el rendimiento con miles de lados ni el consumo máximo de memoria.

## Integración y licencia

BSD-3-Clause permite una integración compatible con GPL-3.0-or-later conservando los avisos y sin usar la autoría para promocionar el derivado. El fichero LICENSE real dice BSD-3-Clause aunque el clasificador de METADATA figure como Other/Proprietary: debe prevalecer la revisión del texto de licencia, no ese clasificador.

El paquete declara matplotlib como dependencia para su distribución, aunque el cálculo probado no la importa. Adoptarlo exigiría revisar y aislar esa dependencia de visualización; no se añade al núcleo. La integración también necesitaría pesos, arranques, correspondencia con los lados y vértices estables del modelo, piñones y validación de superficies, huecos y volúmenes. No se ha implementado un adaptador de producción.

La utilidad más clara es mantener un banco de contraste exterior al núcleo y ampliar los casos de pruebas. No se copian algoritmos del plugin que sirvió como referencia.
