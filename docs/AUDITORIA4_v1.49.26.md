# Auditoría 4: correcciones de la v1.49.26-dev

La auditoría revisó la v1.49.25-dev (`0d029ce`) en seis partes: motor geométrico; cubiertas, estructura y pluviales; CTE; fichas, edición y LINEASAMURO; intercambio con IngeTrazo; resto de ficheros y manual. Cada corrección tiene una prueba en `tests/test_auditoria4_*.py`.

## Medidas antes y después

| Ensayo | v1.49.25 | v1.49.26 |
| --- | --- | --- |
| Plantas en UTM con contorno distinto al del origen | 219 de 300 | 0 de 300 |
| Sólidos abiertos en esas plantas | 61 | 0 |
| Plantas en UTM con recintos fundidos | 135 de 400 | 0 de 400 |
| Plantas con pilares en los encuentros, giradas en UTM, con recintos fundidos | 62 de 150 (motor ya corregido en parte) | 0 de 800 |
| Muebles girados en UTM con el sólido abierto, que impedían exportar | 19 de 508 | 0 de 2540 |
| Edificio con todas las piezas, girado en UTM | — | 120 giros sin diferencias |
| Cubiertas rectangulares, en L y en U ya resueltas | — | 399 casos sin diferencias |
| Cambio de un elemento en IngeTrazo con unos 1000 elementos | 1,8 s | 4 ms |

## Cambios de comportamiento

- Los perfiles metálicos no cambian de sección al escalar.
- Las condensaciones usan el clima de enero de la provincia (DA DB-HE/2, tabla C.1). La condensación intersticial en enero da «REVISAR», porque el criterio es el balance anual. Sin provincia, «PENDIENTE».
- Las medianeras se comparan con su límite y dan «REVISAR» si lo superan.
- K puede cambiar donde un lado de un recinto es en parte fachada y en parte interior.
- Al reimportar en IngeTrazo, un elemento movido vuelve a su posición de IngeCAD y se nombra en un aviso.

## Límites

- Los defectos del escritor IFC de IngeTrazo 0.6.5.1 no se corrigen aquí: dependen de su repositorio. El manual los enumera en «Limitaciones conocidas».
- Las fichas y los gestos de ratón se han probado sin pantalla, con los programas reales cargados; no sustituyen una prueba manual.
- No se ha hecho ningún cambio en IngeCAD ni en IngeTrazo.

## Batería

5314 pruebas correctas, 6 omitidas y 0 fallos, con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1.
